
from django import forms
from django.core.exceptions import ValidationError

from .models import ContactMessage


class ContactMessageForm(forms.ModelForm):

    # Honeypot field: real customers should leave this empty.
    website = forms.CharField(
        required=False,
        label="",
        widget=forms.TextInput(attrs={
            "autocomplete": "off",
            "tabindex": "-1",
            "class": "contact-honeypot-input",
        }),
    )

    class Meta:
        model = ContactMessage

        fields = [
            "name",
            "email",
            "subject",
            "message",
        ]

        labels = {
            "name": "Full Name",
            "email": "Email Address",
            "subject": "Subject",
            "message": "Your Message",
        }

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "contact-input",
                "placeholder": "Enter your full name",
            }),

            "email": forms.EmailInput(attrs={
                "class": "contact-input",
                "placeholder": "Enter your email address",
            }),

            "subject": forms.TextInput(attrs={
                "class": "contact-input",
                "placeholder": "What is your project about?",
            }),

            "message": forms.Textarea(attrs={
                "class": "contact-textarea",
                "placeholder": "Describe your project or business needs...",
                "rows": 6,
            }),
        }

    def clean(self):
        cleaned_data = super().clean()

        # Reject submissions where the honeypot is filled.
        if cleaned_data.get("website"):
            raise ValidationError(
                "Unable to process this submission."
            )

        return cleaned_data
