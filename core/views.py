from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.decorators import user_passes_test
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.templatetags.static import static
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .forms import ContactEmployeeForm, ReviewForm, VacancyForm
from .series_lab import DEFAULT_TERMS, TERM_OPTIONS, series_branches
from .models import (
    CompanyInfo,
    ContactEmployee,
    FAQ,
    NewsArticle,
    PrivacyPolicy,
    PromoCode,
    Review,
    Vacancy,
)


def base_context():
    return {
        'current_date': timezone.localtime().strftime('%d/%m/%Y'),
    }


def about(request):
    context = base_context()
    context['company_info'] = (
        CompanyInfo.objects.prefetch_related('history_events').order_by('-updated_at').first()
    )
    return render(request, 'core/about.html', context)


def news(request):
    context = base_context()
    paginator = Paginator(NewsArticle.objects.filter(is_published=True), 7)
    context['articles'] = paginator.get_page(request.GET.get('page'))
    return render(request, 'core/news.html', context)


def news_detail(request, pk):
    context = base_context()
    context['article'] = get_object_or_404(NewsArticle, pk=pk, is_published=True)
    return render(request, 'core/news_detail.html', context)


def faq(request):
    context = base_context()
    context['questions'] = FAQ.objects.all()
    return render(request, 'core/faq.html', context)


def contacts(request):
    context = base_context()
    context['employees'] = ContactEmployee.objects.all()
    return render(request, 'core/contacts.html', context)


def employee_table(request):
    context = base_context()
    if request.user.has_perm('core.add_contactemployee'):
        context['employee_form'] = ContactEmployeeForm()
    return render(request, 'core/employee_table.html', context)


def tinker_photo(request):
    return redirect(static('core/img/tinker.png'))


def radio_lab(request):
    return render(request, 'core/radio_lab.html', base_context())


def cube_lab(request):
    return render(request, 'core/cube_lab.html', base_context())


def series_lab(request):
    terms = {str(value): value for value in TERM_OPTIONS}.get(request.GET.get('terms'), DEFAULT_TERMS)
    branches = series_branches(terms)
    return render(request, 'core/series_lab.html', {
        **base_context(),
        'branches': branches,
        'terms': terms,
        'term_options': TERM_OPTIONS,
    })


def employee_data(employee):
    return {
        'id': employee.pk,
        'name': employee.full_name,
        'position': employee.position,
        'description': employee.work_description,
        'phone': employee.phone,
        'email': employee.email,
        'photo': employee.picture_url,
    }


@require_http_methods(['GET', 'POST'])
def employee_table_data(request):
    if request.method == 'GET':
        return JsonResponse({'employees': [employee_data(employee) for employee in ContactEmployee.objects.all()]})

    if not request.user.has_perm('core.add_contactemployee'):
        return JsonResponse({'error': 'У вас нет права добавлять сотрудников.'}, status=403)

    form = ContactEmployeeForm(request.POST)
    if not form.is_valid():
        return JsonResponse({'errors': dict(form.errors)}, status=400)
    return JsonResponse({'employee': employee_data(form.save())}, status=201)


def privacy(request):
    context = base_context()
    context['policy'] = PrivacyPolicy.objects.order_by('-updated_at').first()
    return render(request, 'core/privacy.html', context)


def vacancies(request):
    context = base_context()
    if request.user.is_superuser:
        context['vacancies'] = Vacancy.objects.all()
    else:
        context['vacancies'] = Vacancy.objects.filter(is_active=True)
    return render(request, 'core/vacancies.html', context)


@user_passes_test(lambda user: user.is_superuser)
def vacancy_create(request):
    if request.method == 'POST':
        form = VacancyForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Вакансия добавлена.')
            return redirect('core:vacancies')
    else:
        form = VacancyForm()

    return render(request, 'core/vacancy_form.html', {'form': form, 'title': 'Добавить вакансию'})


@user_passes_test(lambda user: user.is_superuser)
def vacancy_update(request, pk):
    vacancy = get_object_or_404(Vacancy, pk=pk)
    if request.method == 'POST':
        form = VacancyForm(request.POST, instance=vacancy)
        if form.is_valid():
            form.save()
            messages.success(request, 'Вакансия обновлена.')
            return redirect('core:vacancies')
    else:
        form = VacancyForm(instance=vacancy)

    return render(request, 'core/vacancy_form.html', {'form': form, 'title': 'Редактировать вакансию'})


@user_passes_test(lambda user: user.is_superuser)
def vacancy_delete(request, pk):
    vacancy = get_object_or_404(Vacancy, pk=pk)
    if request.method == 'POST':
        vacancy.delete()
        messages.success(request, 'Вакансия удалена.')
        return redirect('core:vacancies')

    return render(request, 'core/vacancy_confirm_delete.html', {'vacancy': vacancy})


def reviews(request):
    context = base_context()
    context['reviews'] = Review.objects.filter(is_published=True)
    profile = getattr(request.user, 'profile', None)
    context['can_add_review'] = request.user.is_authenticated and profile and profile.role == 'client'
    return render(request, 'core/reviews.html', context)


@login_required
def add_review(request):
    context = base_context()
    profile = getattr(request.user, 'profile', None)
    if not profile or profile.role != 'client':
        messages.error(request, 'Оставлять отзывы могут только авторизованные клиенты.')
        return redirect('core:reviews')

    if request.method == 'POST':
        form = ReviewForm(request.POST, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Отзыв добавлен.')
            return redirect('core:reviews')
    else:
        form = ReviewForm(user=request.user)

    context['form'] = form
    return render(request, 'core/add_review.html', context)


def promo_codes(request):
    context = base_context()
    today = timezone.localdate()
    context['promo_today'] = today
    context['active_promos'] = PromoCode.objects.filter(
        is_active=True,
        starts_at__lte=today,
        ends_at__gte=today,
    )
    context['archived_promos'] = PromoCode.objects.exclude(
        is_active=True,
        starts_at__lte=today,
        ends_at__gte=today,
    )
    return render(request, 'core/promo_codes.html', context)
