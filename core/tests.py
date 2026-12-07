from datetime import timedelta
from io import StringIO

from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import ReviewForm
from .series_lab import logarithm_series, series_branches
from .models import CompanyHistoryEvent, CompanyInfo, ContactEmployee, FAQ, NewsArticle, PrivacyPolicy, PromoCode, Review, Vacancy


class AgeCheckTests(TestCase):
    def test_shared_layout_renders_birth_date_dialog_and_reopen_button(self):
        response = self.client.get(reverse('core:contacts'))
        self.assertContains(response, 'core/js/age-check.js')
        self.assertContains(response, 'type="date" min="0001-01-01" required')
        self.assertContains(response, 'data-open-age-check')


class RadioLabTests(TestCase):
    def test_radio_lab_exposes_builder_and_preview(self):
        response = self.client.get(reverse('core:radio_lab'))
        self.assertContains(response, 'core/js/radio-lab.js')
        self.assertContains(response, 'type="checkbox" data-add-radio')
        self.assertContains(response, 'data-preview')


class CubeLabTests(TestCase):
    def test_cube_lab_exposes_both_modes_and_result_tables(self):
        url = reverse('core:cube_lab')
        response = self.client.get(url)
        self.assertContains(response, f'href="{url}"')
        self.assertContains(response, 'core/js/cube-lab.js')
        self.assertContains(response, 'value="prototype"')
        self.assertContains(response, 'value="class"')
        self.assertContains(response, 'data-cube-items')
        self.assertContains(response, 'data-cube-result')


class SeriesLabTests(TestCase):
    def test_series_converges_on_both_branches(self):
        for x in (-2, 2):
            with self.subTest(x=x):
                point = next(point for branch in series_branches(32) for point in branch if point['x'] == x)
                self.assertAlmostEqual(logarithm_series(x, 1), 2 / x)
                self.assertAlmostEqual(point['series'], point['exact'], places=12)

    def test_chart_and_table_use_points_outside_the_undefined_interval(self):
        response = self.client.get(reverse('core:series_lab'), {'terms': '8'})
        left, right = response.context['branches']
        self.assertEqual(response.context['terms'], 8)
        self.assertEqual((len(left), len(right)), (80, 80))
        self.assertTrue(all(point['x'] < -1 for point in left))
        self.assertTrue(all(point['x'] > 1 for point in right))
        self.assertContains(response, 'id="series-points" type="application/json"')
        self.assertContains(response, 'chart.umd.min.js')
        self.assertContains(response, 'data-series-replay')
        self.assertContains(response, 'data-series-download')

    def test_unknown_term_count_falls_back_to_default(self):
        response = self.client.get(reverse('core:series_lab'), {'terms': '-3'})
        self.assertEqual(response.context['terms'], 4)


class EmployeeTableTests(TestCase):
    valid_data = {
        'full_name': 'Иванов Иван',
        'position': 'Консультант',
        'work_description': 'Помогает выбрать автомобиль',
        'phone': '+375 (29) 111-22-33',
        'email': 'ivanov@example.com',
        'photo_url': 'https://example.com/photo.php',
    }

    def test_public_table_loads_contacts_but_cannot_add_them(self):
        employee = ContactEmployee.objects.create(**self.valid_data)
        table = self.client.get(reverse('core:employee_table'))
        self.assertContains(table, 'data-employee-table')
        self.assertNotContains(table, 'data-create')

        url = reverse('core:employee_table_data')
        data = self.client.get(url).json()['employees']
        self.assertEqual([row['id'] for row in data], [employee.pk])
        self.assertEqual(data[0]['photo'], employee.photo_url)
        self.assertEqual(self.client.post(url, self.valid_data).status_code, 403)
        self.assertEqual(ContactEmployee.objects.count(), 1)

    def test_admin_can_add_each_supported_phone_format(self):
        user = User.objects.create_superuser('contacts-admin', 'admin@example.com', 'test-password')
        self.client.force_login(user)
        self.assertContains(self.client.get(reverse('core:employee_table')), 'data-create')
        url = reverse('core:employee_table_data')
        for phone in ('80291112233', '8 (029) 1112233', '+375 (29) 111-22-33', '+375 (29) 111 22 33'):
            with self.subTest(phone=phone):
                response = self.client.post(url, {**self.valid_data, 'phone': phone})
                self.assertEqual(response.status_code, 201, response.content)
                self.assertEqual(response.json()['employee']['phone'], phone)
        self.assertEqual(ContactEmployee.objects.count(), 4)

    def test_admin_can_add_employee_with_direct_local_png_url(self):
        user = User.objects.create_superuser('png-admin', 'admin@example.com', 'test-password')
        self.client.force_login(user)
        photo_url = 'http://127.0.0.1:8002/static/core/img/contact-sales-consultant.png'
        response = self.client.post(reverse('core:employee_table_data'), {
            **self.valid_data, 'photo_url': photo_url,
        })
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()['employee']['photo'], photo_url)
        self.assertEqual(ContactEmployee.objects.get().photo_url, photo_url)

    def test_admin_cannot_save_invalid_phone_or_photo_url(self):
        user = User.objects.create_superuser('contacts-admin', 'admin@example.com', 'test-password')
        self.client.force_login(user)
        response = self.client.post(reverse('core:employee_table_data'), {
            **self.valid_data, 'phone': '1234', 'photo_url': 'example.com/photo.html',
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()['errors']), {'phone', 'photo_url'})
        self.assertFalse(ContactEmployee.objects.exists())


class ReviewFormTests(TestCase):
    def test_review_text_must_have_at_least_ten_characters(self):
        form = ReviewForm(data={
            'author_name': 'Ivan',
            'rating': 5,
            'text': 'short',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('text', form.errors)

    def test_review_form_accepts_valid_data(self):
        form = ReviewForm(data={
            'rating': 5,
            'text': 'Great showroom service',
        })

        self.assertTrue(form.is_valid())


class ReviewModelTests(TestCase):
    def test_review_rating_cannot_be_greater_than_five(self):
        review = Review(author_name='Ivan', rating=6, text='Great showroom service')

        with self.assertRaises(ValidationError):
            review.full_clean()


class PromoCodeModelTests(TestCase):
    def test_end_date_cannot_be_before_start_date(self):
        today = timezone.localdate()
        promo = PromoCode(
            code='INVALID-DATES',
            description='Invalid period',
            discount_percent=10,
            starts_at=today,
            ends_at=today - timedelta(days=1),
        )

        with self.assertRaises(ValidationError):
            promo.full_clean()


class CoreViewTests(TestCase):
    def test_columns_article_command_is_repeatable_and_keeps_existing_text(self):
        from core.management.commands.add_columns_article import TITLE

        storages = {
            **settings.STORAGES,
            'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
        }
        with self.settings(STORAGES=storages):
            call_command('add_columns_article', stdout=StringIO())
            article = NewsArticle.objects.get(title=TITLE)
            self.assertGreater(len(article.body), 2500)
            self.assertGreaterEqual(len(article.body.split('\n\n')), 6)
            self.assertTrue(article.image.storage.exists(article.image.name))
            article.body = 'Edited by the author'
            article.save()

            call_command('add_columns_article', stdout=StringIO())

            article.refresh_from_db()
            self.assertEqual(article.body, 'Edited by the author')
            self.assertEqual(NewsArticle.objects.filter(title=TITLE).count(), 1)

    def test_content_pages_render_database_records(self):
        CompanyInfo.objects.create(title='About', text='About text')
        NewsArticle.objects.create(
            title='News',
            summary='Summary',
            body='Body',
            image='news/test.jpg',
            published_at=timezone.now(),
        )
        FAQ.objects.create(question='Question?', answer='Answer')
        ContactEmployee.objects.create(
            full_name='Ivan Ivanov',
            position='Manager',
            work_description='Sales',
            phone='+375 (29) 123-45-67',
            email='ivan@example.com',
        )
        PrivacyPolicy.objects.create(title='Privacy', text='')
        Vacancy.objects.create(title='Manager', description='Sales')
        Review.objects.create(author_name='Ivan', rating=5, text='Great showroom service')

        for url_name in ['about', 'news', 'faq', 'contacts', 'privacy', 'vacancies', 'reviews']:
            response = self.client.get(reverse(f'core:{url_name}'))
            self.assertEqual(response.status_code, 200)

    def test_news_page_shows_article_image(self):
        article = NewsArticle.objects.create(
            title='New car arrived',
            summary='Short summary',
            body='Full article',
            image='news/car.jpg',
            published_at=timezone.now(),
        )

        response = self.client.get(reverse('core:news'))

        self.assertContains(response, '/media/news/car.jpg')
        self.assertContains(response, reverse('core:news_detail', args=[article.pk]))
        self.assertContains(response, 'Читать далее')
        self.assertNotContains(response, 'Full article')

    def test_news_detail_shows_full_article(self):
        article = NewsArticle.objects.create(
            title='New car arrived',
            summary='Short summary.',
            body='Full article text.',
            image='news/car.jpg',
            published_at=timezone.now(),
        )

        response = self.client.get(reverse('core:news_detail', args=[article.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Full article text.')
        self.assertContains(response, '<article itemscope')

    def test_news_paginates_published_articles_without_losing_records(self):
        now = timezone.now()
        articles = [
            NewsArticle.objects.create(
                title=f'Article {index}', summary='Summary.', body='Full article.',
                published_at=now - timedelta(days=index),
            )
            for index in range(9)
        ]
        NewsArticle.objects.create(title='Draft', summary='Draft.', body='Draft.', is_published=False)

        first = self.client.get(reverse('core:news'))
        second = self.client.get(reverse('core:news'), {'page': 2})

        self.assertEqual(list(first.context['articles']), articles[:7])
        self.assertEqual(list(second.context['articles']), articles[7:])
        self.assertEqual(first.context['articles'].paginator.count, 9)
        self.assertNotContains(first, 'Draft')
        self.assertContains(first, 'rel="next"')
        self.assertContains(second, 'rel="prev"')

    def test_news_accepts_empty_catalog_and_invalid_page_numbers(self):
        response = self.client.get(reverse('core:news'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Новости пока не добавлены.')

        article = NewsArticle.objects.create(title='Only article', summary='Summary.', body='Body.')
        for page in ['abc', '0', '-1', '999']:
            with self.subTest(page=page):
                response = self.client.get(reverse('core:news'), {'page': page})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(list(response.context['articles']), [article])

    def test_unpublished_news_detail_returns_not_found(self):
        article = NewsArticle.objects.create(
            title='Draft',
            summary='Draft summary.',
            body='Draft body.',
            is_published=False,
        )

        response = self.client.get(reverse('core:news_detail', args=[article.pk]))

        self.assertEqual(response.status_code, 404)

    def test_faq_uses_native_expandable_elements_and_added_date(self):
        question = FAQ.objects.create(
            question='Что такое тест-драйв?',
            answer='Пробная поездка на выбранном автомобиле.',
        )

        response = self.client.get(reverse('core:faq'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<details')
        self.assertContains(response, '<summary itemprop="name">Что такое тест-драйв?</summary>')
        self.assertContains(response, 'https://schema.org/FAQPage')
        self.assertContains(response, question.created_at.strftime('%d/%m/%Y'))
        self.assertNotContains(response, 'Изменено:')

    def test_contacts_page_shows_employee_cards_with_full_information(self):
        employee = ContactEmployee.objects.create(
            full_name='Ivan Ivanov',
            position='Sales manager',
            work_description='Helps clients choose a car.',
            phone='+375 (29) 123-45-67',
            email='ivan@example.com',
            photo='contacts/ivan.jpg',
        )

        response = self.client.get(reverse('core:contacts'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'class="employee-grid"')
        self.assertContains(response, 'class="employee-card"')
        self.assertContains(response, '/media/contacts/ivan.jpg')
        self.assertContains(response, 'Helps clients choose a car.')
        self.assertContains(response, 'href="mailto:ivan@example.com"')
        self.assertContains(response, 'href="tel:+375291234567"')
        self.assertContains(response, 'https://schema.org/Person')

    def test_privacy_page_has_semantic_sections_and_revision_date(self):
        policy = PrivacyPolicy.objects.create(
            title='Privacy policy',
            text='We process data only for stated purposes.',
        )

        response = self.client.get(reverse('core:privacy'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<article>')
        self.assertContains(response, 'Какие данные мы обрабатываем')
        self.assertContains(response, 'Цели обработки')
        self.assertContains(response, 'Права пользователя')
        self.assertContains(response, policy.updated_at.strftime('%d/%m/%Y'))
        self.assertContains(response, 'href="mailto:privacy@carshowroom.example"')

    def test_about_page_contains_semantic_and_responsive_content(self):
        company = CompanyInfo.objects.create(title='Our history', text='Company history')
        CompanyHistoryEvent.objects.create(company=company, year=2024, description='Company opened')

        response = self.client.get(reverse('core:about'))

        self.assertContains(response, '<article itemscope')
        self.assertContains(response, '<picture>')
        self.assertContains(response, 'media="(max-width: 700px)"')
        self.assertContains(response, 'banner-credit.png')
        self.assertContains(response, 'banner-test-drive.png')
        self.assertContains(response, '<blockquote')
        self.assertContains(response, '<q cite=')
        self.assertContains(response, '<i lang="en">')
        self.assertContains(response, '<em>')
        self.assertContains(response, '<b>Важно:</b>')
        self.assertContains(response, '<wbr>')
        self.assertContains(response, '<iframe')
        self.assertContains(response, '<video')
        self.assertContains(response, '<object')
        self.assertContains(response, '<embed')
        self.assertContains(response, 'company-tour.webm')
        self.assertContains(response, '<audio controls preload="metadata">')
        self.assertContains(response, '<dfn title=')
        self.assertContains(response, 'core/audio/company-intro.wav')
        self.assertContains(response, '2024')
        self.assertContains(response, 'Сертификат качества')
        self.assertContains(response, 'Логотип CarShowroom')
        self.assertContains(response, 'download="CarShowroom-details.txt"')
        self.assertContains(response, 'id="global-attributes"')
        self.assertContains(response, 'contenteditable="true"')
        self.assertContains(response, 'spellcheck="true"')
        self.assertContains(response, 'translate="no"')
        self.assertContains(response, 'data-demo-purpose="global-attributes"')
        self.assertContains(response, 'itemref="global-attribute-extra"')
        self.assertContains(response, '<p hidden>')
        self.assertContains(response, 'onclick=')
        self.assertContains(response, 'type="button"')

    def test_anonymous_user_cannot_add_review(self):
        response = self.client.get(reverse('core:add_review'))

        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_client_add_review_saves_username_as_author(self):
        user = User.objects.create_user('client_ivan', 'client@example.com', 'StrongPass12345')
        self.client.force_login(user)

        response = self.client.post(reverse('core:add_review'), data={
            'author_name': 'Fake Name',
            'rating': 5,
            'text': 'Great showroom service',
        })

        self.assertRedirects(response, reverse('core:reviews'))
        self.assertTrue(Review.objects.filter(author_name='client_ivan').exists())
        self.assertFalse(Review.objects.filter(author_name='Fake Name').exists())

    def test_employee_cannot_add_review(self):
        user = User.objects.create_user('employee', 'employee@example.com', 'StrongPass12345')
        user.profile.role = 'employee'
        user.profile.save()
        self.client.force_login(user)

        response = self.client.post(reverse('core:add_review'), data={
            'rating': 5,
            'text': 'Great showroom service',
        })

        self.assertRedirects(response, reverse('core:reviews'))
        self.assertFalse(Review.objects.filter(author_name='employee').exists())

    def test_review_form_displays_readonly_author_and_field_help(self):
        # Arrange
        user = User.objects.create_user('review_reader', password='StrongPass12345')
        self.client.force_login(user)

        # Act
        response = self.client.get(reverse('core:add_review'))

        # Assert
        self.assertContains(response, 'class="review-form"')
        self.assertContains(response, 'value="review_reader"')
        self.assertContains(response, 'readonly aria-describedby="author-help"')
        self.assertContains(response, 'aria-describedby="review-text-help"')
        self.assertContains(response, 'core/css/reviews.css')
        self.assertContains(response, 'id="review-company" type="text" value="CarShowroom" disabled')
        self.assertContains(response, 'type="radio"', count=2)
        self.assertContains(response, 'id="review-show-help" type="checkbox" checked')

    def test_review_form_rejects_invalid_rating_and_text_without_creating_review(self):
        # Arrange
        user = User.objects.create_user('review_invalid', password='StrongPass12345')
        self.client.force_login(user)

        for rating, text in [(0, 'Valid review text'), (6, 'Valid review text'), (5, 'short')]:
            with self.subTest(rating=rating, text=text):
                # Act
                response = self.client.post(reverse('core:add_review'), {'rating': rating, 'text': text})

                # Assert
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context['form'].errors)
                self.assertContains(response, 'class="errorlist"')
                self.assertFalse(Review.objects.exists())

    def test_reviews_page_has_semantic_rating_and_publication_date(self):
        review = Review.objects.create(
            author_name='client_anna',
            rating=5,
            text='The consultant answered every question.',
        )

        response = self.client.get(reverse('core:reviews'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'https://schema.org/Review')
        self.assertContains(response, '<blockquote itemprop="reviewBody">')
        self.assertContains(response, f'id="rating-{review.pk}"')
        self.assertContains(response, 'itemprop="datePublished"')

    def test_promo_codes_splits_active_and_archived(self):
        today = timezone.localdate()
        PromoCode.objects.create(
            code='ACTIVE',
            description='Active discount',
            discount_percent=10,
            starts_at=today - timedelta(days=1),
            ends_at=today + timedelta(days=1),
        )
        PromoCode.objects.create(
            code='OLD',
            description='Old discount',
            discount_percent=10,
            starts_at=today - timedelta(days=10),
            ends_at=today - timedelta(days=5),
        )

        response = self.client.get(reverse('core:promo_codes'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['active_promos'].values_list('code', flat=True)), ['ACTIVE'])
        self.assertEqual(list(response.context['archived_promos'].values_list('code', flat=True)), ['OLD'])
        self.assertContains(response, 'https://schema.org/Offer')
        self.assertContains(response, '<data value="10">10%</data>')
        self.assertContains(response, 'itemprop="priceValidUntil"')

    def test_promo_code_is_active_on_both_boundary_dates(self):
        today = timezone.localdate()
        PromoCode.objects.create(
            code='TODAY',
            description='Valid for one day',
            discount_percent=15,
            starts_at=today,
            ends_at=today,
        )

        response = self.client.get(reverse('core:promo_codes'))

        self.assertEqual(list(response.context['active_promos'].values_list('code', flat=True)), ['TODAY'])

    def test_promo_archive_distinguishes_expired_disabled_and_future_codes(self):
        today = timezone.localdate()
        for code, start, end, active in [
            ('EXPIRED', -10, -1, True),
            ('DISABLED', -1, 10, False),
            ('FUTURE', 2, 10, True),
        ]:
            PromoCode.objects.create(
                code=code, description='Offer details', discount_percent=10,
                starts_at=today + timedelta(days=start), ends_at=today + timedelta(days=end),
                is_active=active,
            )

        response = self.client.get(reverse('core:promo_codes'))

        self.assertEqual(len(response.context['active_promos']), 0)
        self.assertEqual(len(response.context['archived_promos']), 3)
        for label in ['Срок действия завершён', 'Промокод отключён.', 'Начало действия']:
            self.assertContains(response, label)

    def test_superuser_can_create_update_and_delete_vacancy_from_frontend(self):
        admin = User.objects.create_superuser('admin', 'admin@example.com', 'StrongPass12345')
        self.client.force_login(admin)

        create_response = self.client.post(reverse('core:vacancy_create'), data={
            'title': 'Sales manager',
            'description': 'Work with showroom clients',
            'is_active': 'on',
        })

        self.assertRedirects(create_response, reverse('core:vacancies'))
        vacancy = Vacancy.objects.get(title='Sales manager')

        update_response = self.client.post(reverse('core:vacancy_update', args=[vacancy.pk]), data={
            'title': 'Senior sales manager',
            'description': 'Work with VIP clients',
            'is_active': '',
        })

        self.assertRedirects(update_response, reverse('core:vacancies'))
        vacancy.refresh_from_db()
        self.assertEqual(vacancy.title, 'Senior sales manager')
        self.assertFalse(vacancy.is_active)

        delete_response = self.client.post(reverse('core:vacancy_delete', args=[vacancy.pk]))

        self.assertRedirects(delete_response, reverse('core:vacancies'))
        self.assertFalse(Vacancy.objects.filter(pk=vacancy.pk).exists())

    def test_regular_user_cannot_open_vacancy_create_page(self):
        user = User.objects.create_user('client', 'client@example.com', 'StrongPass12345')
        self.client.force_login(user)

        response = self.client.get(reverse('core:vacancy_create'))

        self.assertEqual(response.status_code, 302)

    def test_vacancies_page_hides_archived_items_and_has_job_posting_markup(self):
        active = Vacancy.objects.create(title='Consultant', description='Help clients choose a car')
        Vacancy.objects.create(title='Archived vacancy', description='Not available', is_active=False)

        response = self.client.get(reverse('core:vacancies'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, active.title)
        self.assertNotContains(response, 'Archived vacancy')
        self.assertContains(response, 'https://schema.org/JobPosting')
        self.assertContains(response, 'itemprop="datePosted"')
        self.assertNotContains(response, 'Редактировать')
