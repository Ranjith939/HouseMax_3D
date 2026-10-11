from django import forms
from django.contrib.auth import authenticate, password_validation

from .models import Address, Preferences, User

INPUT = "input"


class StyledFormMixin:
    """Give every widget the shared .input class used by the templates."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput | forms.CheckboxSelectMultiple):
                continue
            widget.attrs.setdefault("class", INPUT)


class LoginForm(StyledFormMixin, forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={"autocomplete": "email", "placeholder": "you@example.com"}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))

    def __init__(self, *args, request=None, **kwargs):
        self.request = request
        self.user = None
        kwargs.setdefault("auto_id", "signin_%s")  # the sign-up form shares the page
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        email, password = cleaned.get("email"), cleaned.get("password")
        if email and password:
            self.user = authenticate(self.request, email=email.strip().lower(), password=password)
            if self.user is None:
                raise forms.ValidationError("Invalid email or password.")
        return cleaned


class RegisterForm(StyledFormMixin, forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]
        widgets = {"email": forms.EmailInput(attrs={"autocomplete": "email"})}

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("auto_id", "signup_%s")
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean_password(self):
        password = self.cleaned_data["password"]
        password_validation.validate_password(password, User(email=self.data.get("email", "")))
        return password

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class ProfileForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "phone", "bio"]
        widgets = {"bio": forms.Textarea(attrs={"rows": 3})}


class AddressForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Address
        fields = ["type", "name", "address", "city", "state", "zip_code", "country", "is_default"]
        widgets = {"address": forms.Textarea(attrs={"rows": 2})}


class PreferencesForm(StyledFormMixin, forms.ModelForm):
    favorite_style = forms.ChoiceField(choices=[("", "Select a style")] + [(s, s) for s in Preferences.STYLES],
                                       required=False)
    budget_range = forms.ChoiceField(choices=[("", "Select a budget")] + [(b, b) for b in Preferences.BUDGETS],
                                     required=False)
    room_types = forms.MultipleChoiceField(choices=[(r, r) for r in Preferences.ROOM_TYPES], required=False,
                                           widget=forms.CheckboxSelectMultiple)

    class Meta:
        model = Preferences
        fields = ["favorite_style", "budget_range", "room_types"]
