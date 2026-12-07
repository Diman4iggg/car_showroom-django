from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import Client as TestClient, TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import NewsArticle, SliderSettings
from sales.models import Client, Order, OrderItem
from .models import Car, CarCategory, Manufacturer


def create_car(name='Camry', price=Decimal('100000.00'), stock=2):
    category, _ = CarCategory.objects.get_or_create(name='Sedan')
    manufacturer, _ = Manufacturer.objects.get_or_create(name='Toyota', defaults={'country': 'Japan'})
    return Car.objects.create(
        name=name,
        category=category,
        manufacturer=manufacturer,
        year=2024,
        price=price,
        stock=stock,
        fuel_type='petrol',
    )


class CatalogViewTests(TestCase):
    def test_home_includes_the_scroll_arrival_scene(self):
        response = self.client.get(reverse('showroom:index'))
        self.assertContains(response, 'data-showroom-arrival')
        self.assertContains(response, 'core/img/arrival-car.webp')
        self.assertContains(response, 'core/img/arrival-people.webp')
        self.assertContains(response, 'core/js/showroom-arrival.js')

    @patch('showroom.views.get_exchange_rates', return_value={'ok': False})
    def test_catalog_uses_model_photo_only_when_vehicle_has_no_upload(self, _rates):
        car = create_car()
        car.year = 2023
        car.save(update_fields=['year'])
        url = reverse('showroom:index')
        self.assertContains(self.client.get(url), 'core/img/cars/toyota-camry.jpg')
        response = self.client.get(url)
        self.assertContains(response, 'core/js/car-tilt.js')
        self.assertContains(response, 'class="car-card-slot" data-car-tilt')
        detail = self.client.get(reverse('showroom:car_detail', args=[car.pk]))
        self.assertContains(detail, 'core/img/cars/toyota-camry.jpg')
        self.assertContains(detail, 'CC BY-SA 4.0')

        car.image = 'cars/custom-camry.jpg'
        car.save(update_fields=['image'])
        response = self.client.get(url)
        self.assertContains(response, 'cars/custom-camry.jpg')
        self.assertNotContains(response, 'core/img/cars/toyota-camry.jpg')

    @patch('showroom.views.get_exchange_rates', return_value={'ok': False})
    def test_catalog_paginates_filtered_and_sorted_results(self, _rates):
        matches = [
            create_car(name=f'City {i}', price=Decimal(10000 + i)) for i in range(7)
        ]
        create_car(name='Other model')
        filters = {'q': 'City', 'sort': 'price_desc', 'min_price': '10000'}
        url = reverse('showroom:index')
        ordered = list(reversed(matches))

        for number, expected in enumerate((ordered[:3], ordered[3:6], ordered[6:]), 1):
            with self.subTest(page=number):
                response = self.client.get(url, {**filters, 'page': number})
                self.assertEqual(response.context['cars'], expected)
                self.assertEqual(response.context['catalog_page'].paginator.count, 7)
                self.assertContains(response, f'aria-current="page" aria-label="Страница {number}"')

        response = self.client.get(url, {**filters, 'page': 2})
        self.assertContains(response, 'q=City&amp;sort=price_desc&amp;min_price=10000&amp;page=3#catalog')

    @patch('showroom.views.get_exchange_rates', return_value={'ok': False})
    def test_catalog_handles_invalid_page_and_empty_results(self, _rates):
        car = create_car()
        url = reverse('showroom:index')
        self.assertEqual(self.client.get(url, {'page': 'bad'}).context['cars'], [car])
        empty = self.client.get(url, {'q': 'no matching vehicle', 'page': 9})
        self.assertEqual(empty.status_code, 200)
        self.assertNotContains(empty, 'catalog-pagination')
        self.assertContains(empty, 'Ничего не найдено')

    @patch('showroom.views.get_exchange_rates', return_value={'ok': False})
    def test_homepage_renders_default_slider_without_creating_settings(self, _rates):
        response = self.client.get(reverse('showroom:index'))

        self.assertContains(response, 'data-delay="5"')
        self.assertContains(response, 'data-auto="true"')
        self.assertContains(response, 'data-stop-mouse-hover="true"')
        self.assertContains(response, '<figure data-slide', count=3)
        self.assertContains(response, 'core/img/banner-promotions.png')
        self.assertContains(response, f'href="{reverse("core:promo_codes")}"')
        self.assertFalse(SliderSettings.objects.exists())

    @patch('showroom.views.get_exchange_rates', return_value={'ok': False})
    def test_admin_can_save_slider_settings_used_on_homepage(self, _rates):
        user = User.objects.create_superuser('slider-admin', 'slider@example.com', 'test-password')
        self.client.force_login(user)
        add_url = reverse('admin:core_slidersettings_add')

        invalid = self.client.post(add_url, {'delay': 0})
        self.assertTrue(invalid.context['adminform'].form.errors['delay'])
        self.assertFalse(SliderSettings.objects.exists())
        saved = self.client.post(add_url, {'delay': 2, 'loop': 'on', 'pags': 'on'})

        self.assertEqual(saved.status_code, 302)
        self.assertEqual(self.client.get(add_url).status_code, 403)
        response = self.client.get(reverse('showroom:index'))
        for attribute in ('delay="2"', 'loop="true"', 'navs="false"', 'pags="true"',
                          'auto="false"', 'stop-mouse-hover="false"'):
            self.assertContains(response, f'data-{attribute}')

    @patch('showroom.views.get_exchange_rates')
    def test_homepage_contains_css_animation_and_static_preloader(self, mocked_rates):
        mocked_rates.return_value = {'ok': False, 'error': 'offline'}

        response = self.client.get(reverse('showroom:index'))

        self.assertContains(response, 'core/css/animation.css')
        self.assertContains(response, 'class="drive-scene"')
        self.assertContains(response, 'id="drive-brand-title"')
        self.assertContains(response, 'class="drive-headlight"')
        self.assertContains(response, 'class="preloader-disc ', count=2)
        self.assertContains(response, 'class="preloader-stage"')

    @patch('showroom.views.get_exchange_rates')
    def test_catalog_filters_cars_by_query(self, mocked_rates):
        mocked_rates.return_value = {'ok': False, 'error': 'offline'}
        create_car(name='Camry')
        create_car(name='Corolla')

        response = self.client.get(reverse('showroom:index'), {'q': 'Camry'})

        self.assertEqual(response.status_code, 200)
        cars = response.context['cars']
        self.assertEqual(len(cars), 1)
        self.assertEqual(cars[0].name, 'Camry')

    @patch('showroom.views.get_exchange_rates')
    def test_catalog_adds_usd_and_eur_prices(self, mocked_rates):
        mocked_rates.return_value = {'ok': True, 'usd': 0.3, 'eur': 0.25}
        create_car(price=Decimal('100000.00'))

        response = self.client.get(reverse('showroom:index'))

        car = response.context['cars'][0]
        self.assertEqual(car.price_usd, Decimal('30000.00'))
        self.assertEqual(car.price_eur, Decimal('25000.00'))

    @patch('showroom.views.get_exchange_rates')
    def test_home_page_shows_latest_published_article(self, mocked_rates):
        mocked_rates.return_value = {'ok': False, 'error': 'offline'}
        NewsArticle.objects.create(
            title='Old news',
            summary='Old summary',
            body='Old body',
            published_at=timezone.now() - timedelta(days=1),
        )
        latest = NewsArticle.objects.create(
            title='Latest showroom news',
            summary='Latest summary',
            body='Latest body',
            published_at=timezone.now(),
        )

        response = self.client.get(reverse('showroom:index'))

        self.assertEqual(response.context['latest_article'], latest)
        self.assertContains(response, 'Latest showroom news')

    def test_car_detail_shows_car_information_and_semantic_markup(self):
        car = create_car(name='Camry', price=Decimal('100000.00'))
        car.description = 'Comfortable family sedan'
        car.save(update_fields=['description'])

        response = self.client.get(reverse('showroom:car_detail', args=[car.id]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['car'], car)
        self.assertContains(response, 'Comfortable family sedan')
        self.assertContains(response, 'itemscope')
        self.assertContains(response, 'itemprop="name"')
        self.assertContains(response, 'core/js/car-speech.js')
        self.assertContains(response, 'data-speech-toggle hidden')

    def test_car_detail_returns_404_for_unavailable_car(self):
        car = create_car()
        car.is_available = False
        car.save(update_fields=['is_available'])

        response = self.client.get(reverse('showroom:car_detail', args=[car.id]))

        self.assertEqual(response.status_code, 404)


class SliderDelayTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser('delay-admin', password='test-password')
        cls.staff = User.objects.create_user('delay-staff', is_staff=True)

    @patch('showroom.views.get_exchange_rates', return_value={'ok': False})
    def test_form_is_rendered_only_for_admin_and_updated_delay_survives_reload(self, _rates):
        home = reverse('showroom:index')
        self.assertNotContains(self.client.get(home), 'id="slider-delay-form"')
        self.client.force_login(self.staff)
        self.assertNotContains(self.client.get(home), 'id="slider-delay-form"')
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(home), 'id="slider-delay-form"')
        self.assertEqual(self.client.post(reverse('showroom:slider_delay'), {'delay': 3}).json(), {'delay': 3})
        self.assertContains(self.client.get(home), 'data-delay="3"')

    def test_guests_and_staff_cannot_post_delay(self):
        url = reverse('showroom:slider_delay')
        self.assertEqual(self.client.post(url, {'delay': 3}).status_code, 403)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post(url, {'delay': 3}).status_code, 403)
        self.assertFalse(SliderSettings.objects.exists())

    def test_invalid_delay_cannot_overwrite_existing_settings(self):
        SliderSettings.objects.create(delay=7, loop=False, navs=False)
        self.client.force_login(self.admin)
        url = reverse('showroom:slider_delay')
        self.assertEqual(self.client.get(url).status_code, 405)
        for value in ('', '0', '3601', '2.5', 'text'):
            with self.subTest(value=value):
                self.assertEqual(self.client.post(url, {'delay': value}).status_code, 400)
        self.assertEqual(SliderSettings.objects.get().delay, 7)
        self.assertEqual(self.client.post(url, {'delay': 8}).status_code, 200)
        settings = SliderSettings.objects.get()
        self.assertEqual(settings.delay, 8)
        self.assertFalse(settings.loop)
        self.assertFalse(settings.navs)

    def test_delay_requires_csrf_token_even_for_admin(self):
        client = TestClient(enforce_csrf_checks=True)
        client.force_login(self.admin)
        response = client.post(reverse('showroom:slider_delay'), {'delay': 3})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(SliderSettings.objects.exists())


class BuyCarViewTests(TestCase):
    def test_client_can_create_order_for_available_car(self):
        user = User.objects.create_user('client1', 'client1@example.com', 'StrongPass12345')
        user.profile.role = 'client'
        user.profile.save()
        client = Client.objects.create(
            user=user,
            last_name='Ivanov',
            first_name='Ivan',
            birth_date=date(1990, 1, 1),
            phone='+375 (29) 123-45-67',
            email='client1@example.com',
            city='Minsk',
            address='Lenina 1',
        )
        car = create_car(stock=2)
        self.client.force_login(user)

        response = self.client.post(reverse('showroom:buy_car', args=[car.id]))

        self.assertRedirects(response, reverse('accounts:profile'))
        order = Order.objects.get(client=client)
        self.assertEqual(order.status, 'new')
        self.assertTrue(OrderItem.objects.filter(order=order, car=car, quantity=1).exists())
        car.refresh_from_db()
        self.assertEqual(car.stock, 1)

    def test_employee_cannot_buy_car(self):
        user = User.objects.create_user('employee1', 'employee1@example.com', 'StrongPass12345')
        user.profile.role = 'employee'
        user.profile.save()
        car = create_car(stock=2)
        self.client.force_login(user)

        response = self.client.post(reverse('showroom:buy_car', args=[car.id]))

        self.assertRedirects(response, reverse('showroom:index'), fetch_redirect_response=False)
        self.assertEqual(Order.objects.count(), 0)
