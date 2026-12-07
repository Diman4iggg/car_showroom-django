from django import forms

from core.models import SliderSettings


class SliderDelayForm(forms.Form):
    delay = SliderSettings._meta.get_field('delay').formfield(min_value=1, max_value=3600)
