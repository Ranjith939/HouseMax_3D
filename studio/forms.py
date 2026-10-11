from django import forms

from accounts.forms import StyledFormMixin
from catalog.models import MaterialFinish

from .models import FURNITURE, PALETTES, DesignSession
from .services import normalise_upload

MAX_UPLOAD = 10 * 1024 * 1024


class UploadForm(StyledFormMixin, forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["room_type"].required = self.fields["style"].required = True
        self.fields["room_type"].choices = [("", "Select a room"), *self.fields["room_type"].choices[1:]]
        self.fields["style"].choices = [("", "Select a style"), *self.fields["style"].choices[1:]]

    class Meta:
        model = DesignSession
        fields = ["room_photo", "room_type", "style"]
        labels = {"room_photo": "Photo of your room"}
        help_texts = {"room_photo": "JPEG, PNG or WebP up to 10 MB. Location data is removed when you upload."}
        widgets = {"room_photo": forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png,image/webp"})}

    def clean_room_photo(self):
        photo = self.cleaned_data["room_photo"]
        if photo.size > MAX_UPLOAD:
            raise forms.ValidationError("That photo is over 10 MB. Please choose a smaller one.")
        try:
            return normalise_upload(photo)
        except Exception as exc:  # noqa: BLE001 - Pillow raises many types for bad files
            raise forms.ValidationError("That file doesn't look like a photo we can read.") from exc


class BriefForm(StyledFormMixin, forms.ModelForm):
    palette = forms.ChoiceField(choices=[(k, v[0]) for k, v in PALETTES.items()], required=False,
                                widget=forms.RadioSelect)
    furniture = forms.MultipleChoiceField(choices=FURNITURE, required=False, widget=forms.CheckboxSelectMultiple)
    materials = forms.ModelMultipleChoiceField(queryset=MaterialFinish.objects.all(), required=False,
                                               widget=forms.CheckboxSelectMultiple)

    class Meta:
        model = DesignSession
        fields = ["title", "room_type", "style", "palette", "materials", "furniture", "budget", "notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 3, "placeholder": "Anything to keep, avoid or include…"}),
                   "palette": forms.RadioSelect}
        labels = {"title": "Name this design", "notes": "Notes for the designer"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["room_type"].required = True
        self.fields["style"].required = True
        self.fields["palette"].widget.attrs.pop("class", None)
        self.fields["budget"].choices = [("", "No preference"), *self.fields["budget"].choices[1:]]
        for name, label in (("room_type", "Select a room"), ("style", "Select a style")):
            self.fields[name].choices = [("", label), *self.fields[name].choices[1:]]
