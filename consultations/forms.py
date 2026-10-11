from django import forms

from accounts.forms import StyledFormMixin

from .models import DesignConsultation, Enquiry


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


class EnquiryForm(StyledFormMixin, forms.ModelForm):
    website = forms.CharField(required=False, widget=forms.TextInput(attrs={"tabindex": "-1", "autocomplete": "off"}))

    class Meta:
        model = Enquiry
        fields = ["name", "email", "phone", "enquiry_type", "subject", "message", "budget", "reference"]
        labels = {"enquiry_type": "What's it about?", "message": "Tell us about your project or question",
                  "budget": "Budget range (optional)", "reference": "Project or order reference (optional)"}
        widgets = {"message": forms.Textarea(attrs={"rows": 6})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["budget"].choices = [("", "Prefer not to say"), *self.fields["budget"].choices[1:]]

    def clean_message(self):
        message = self.cleaned_data["message"].strip()
        if len(message) < 10:
            raise forms.ValidationError("Please add a little more detail (at least 10 characters).")
        return message

    def is_spam(self):
        return bool(self.data.get("website"))
