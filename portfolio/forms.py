from django import forms
from .models import ContactMessage


class ContactForm(forms.ModelForm):
    message = forms.CharField(
        max_length=5000,
        widget=forms.Textarea(attrs={"placeholder": "Write your message", "rows": 5}),
    )

    class Meta:
        model = ContactMessage
        fields = ["name", "email", "subject", "message"]

        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name", "placeholder": "Your name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email", "placeholder": "you@example.com"}),
            "subject": forms.TextInput(attrs={"placeholder": "What is this about?"}),
        }
