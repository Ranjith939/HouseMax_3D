from django import forms

from accounts.forms import StyledFormMixin
from accounts.models import Address

ADDRESS_FIELDS = ("name", "address", "city", "state", "zip_code", "country")


class CheckoutForm(StyledFormMixin, forms.Form):
    saved_address = forms.ModelChoiceField(queryset=Address.objects.none(), required=False,
                                           empty_label="Enter a new address")
    name = forms.CharField(max_length=120, required=False, label="Full name")
    address = forms.CharField(max_length=500, required=False, widget=forms.Textarea(attrs={"rows": 2}))
    city = forms.CharField(max_length=80, required=False)
    state = forms.CharField(max_length=80, required=False)
    zip_code = forms.CharField(max_length=20, required=False, label="PIN code")
    country = forms.CharField(max_length=60, required=False, initial="India")
    phone = forms.CharField(max_length=20, required=False)
    save_address = forms.BooleanField(required=False, label="Save this address to my profile")
    notes = forms.CharField(max_length=1000, required=False, widget=forms.Textarea(attrs={"rows": 2}),
                            label="Delivery notes")

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields["saved_address"].queryset = user.addresses.all()
        default = user.addresses.filter(is_default=True).first()
        if default and not self.is_bound:
            self.initial["saved_address"] = default.pk
        self.initial.setdefault("phone", user.phone)

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("saved_address"):
            return cleaned
        for field in ADDRESS_FIELDS:
            if not (cleaned.get(field) or "").strip():
                self.add_error(field, "Required.")
        return cleaned

    def shipping_address(self):
        saved = self.cleaned_data.get("saved_address")
        data = saved.as_dict() if saved else {f: self.cleaned_data[f].strip() for f in ADDRESS_FIELDS}
        data["phone"] = self.cleaned_data.get("phone", "")
        return data

    def maybe_save_address(self):
        if self.cleaned_data.get("saved_address") or not self.cleaned_data.get("save_address"):
            return
        Address.objects.create(user=self.user, is_default=not self.user.addresses.exists(),
                               **{f: self.cleaned_data[f].strip() for f in ADDRESS_FIELDS})
