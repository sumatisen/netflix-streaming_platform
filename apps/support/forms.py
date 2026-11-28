from django import forms

from .models import SupportInquiry


class SupportInquiryForm(forms.ModelForm):
    class Meta:
        model = SupportInquiry
        fields = ("name", "email", "topic", "message")
