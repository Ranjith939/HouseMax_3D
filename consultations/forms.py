from django import forms

from accounts.forms import StyledFormMixin

from .models import DesignConsultation


class ConsultationForm(StyledFormMixin, forms.ModelForm):
    # Honeypot: real people never see or fill this field.
    website = forms.CharField(required=False, widget=forms.TextInput(attrs={"tabindex": "-1", "autocomplete": "off"}))

    class Meta:
        model = DesignConsultation
        fields = ["name", "email", "phone", "room_type", "style", "budget", "timeline", "message"]
        widgets = {"message": forms.Textarea(attrs={
            "rows": 4,
            "placeholder": "Describe your space, what you're looking to achieve, any specific requirements...",
        })}
        labels = {"room_type": "Room type", "style": "Preferred style", "budget": "Budget range",
                  "timeline": "Project timeline", "message": "Tell us about your project"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("room_type", "style", "budget", "timeline"):
            self.fields[name].choices = [("", "Select…"), *self.fields[name].choices[1:]]

    def is_spam(self):
        return bool(self.data.get("website"))
