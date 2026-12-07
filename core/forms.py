from django import forms
from django.core.validators import RegexValidator, URLValidator

from .models import ContactEmployee, Review, Vacancy


class ContactEmployeeForm(forms.ModelForm):
    phone = forms.CharField(
        label='Телефон', max_length=30, widget=forms.TextInput(attrs={'type': 'tel'}),
        validators=[RegexValidator(
            r'\A(?:\+375\s*(?:\([0-9]{2}\)|[0-9]{2})|8\s*(?:\(0?[0-9]{2}\)|0?[0-9]{2}))[\s-]*[0-9](?:[\s-]*[0-9]){6}\Z',
            'Введите белорусский номер, например +375 (29) 111-22-33.',
        )],
    )
    photo_url = forms.CharField(
        label='URL фотографии', max_length=200, widget=forms.URLInput,
        validators=[
            RegexValidator(r'\Ahttps?://[^/?#\s]+/[^?#\s]*\.(?:php|html|png)\Z',
                           'URL должен начинаться с http:// или https:// и заканчиваться на .php, .html или .png.'),
            URLValidator(schemes=['http', 'https']),
        ],
    )

    class Meta:
        model = ContactEmployee
        fields = ('full_name', 'position', 'work_description', 'phone', 'email', 'photo_url')
        widgets = {'work_description': forms.Textarea(attrs={'rows': 3, 'maxlength': 1000})}


class VacancyForm(forms.ModelForm):
    class Meta:
        model = Vacancy
        fields = ['title', 'description', 'is_active']
        widgets = {
            'title': forms.TextInput(attrs={
                'maxlength': 150,
                'required': True,
                'aria-describedby': 'title-help',
                'autocomplete': 'off',
            }),
            'description': forms.Textarea(attrs={
                'rows': 6,
                'required': True,
            }),
        }


class ReviewForm(forms.ModelForm):
    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_text(self):
        text = self.cleaned_data['text'].strip()
        if len(text) < 10:
            raise forms.ValidationError('Отзыв должен содержать не менее 10 символов.')
        return text

    def save(self, commit=True):
        review = super().save(commit=False)
        if self.user is not None:
            review.author_name = self.user.username
        if commit:
            review.save()
        return review

    class Meta:
        model = Review
        fields = ['rating', 'text']
        widgets = {
            'rating': forms.NumberInput(attrs={
                'min': 1,
                'max': 5,
                'required': True,
            }),
            'text': forms.Textarea(attrs={
                'rows': 5,
                'placeholder': 'Ваш отзыв',
                'maxlength': 1000,
                'minlength': 10,
                'aria-describedby': 'review-text-help',
                'required': True,
            }),
        }
