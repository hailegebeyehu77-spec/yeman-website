from django import forms
from django.core.exceptions import ValidationError

from .models import ContactMessage


class ContactMessageForm(forms.ModelForm):
    # Honeypot: hidden from people, filled in by bots.
    website = forms.CharField(
        required=False,
        label="Leave this field empty",
        widget=forms.TextInput(
            attrs={"autocomplete": "off", "tabindex": "-1", "class": "contact-honeypot-input"}
        ),
    )

    class Meta:
        model = ContactMessage
        fields = ["name", "email", "subject", "message"]
        labels = {
            "name": "Full name",
            "email": "Email address",
            "subject": "What do you need help with?",
            "message": "Tell us a little more",
        }
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "contact-input",
                    "placeholder": "Your name",
                    "autocomplete": "name",
                }
            ),
            "email": forms.EmailInput(
                attrs={
                    "class": "contact-input",
                    "placeholder": "you@company.com",
                    "autocomplete": "email",
                    "inputmode": "email",
                }
            ),
            "subject": forms.TextInput(
                attrs={
                    "class": "contact-input",
                    "placeholder": "A website, a management system, an improvement…",
                    "autocomplete": "off",
                }
            ),
            "message": forms.Textarea(
                attrs={
                    "class": "contact-textarea",
                    "placeholder": "Your business, the challenge you face and the outcome you want.",
                    "rows": 6,
                }
            ),
        }

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("website"):
            raise ValidationError("Unable to process this submission.")
        return cleaned_data
