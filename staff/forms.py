from django import forms

from accounts.forms import StyledFormMixin
from catalog.models import Product


class ProductForm(StyledFormMixin, forms.ModelForm):
    tags = forms.CharField(required=False, help_text="Comma separated")

    class Meta:
        model = Product
        fields = ["name", "description", "price", "category", "subcategory", "image_url", "tags", "popularity",
                  "rating", "trending", "stock_quantity", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and not self.is_bound:
            self.initial["tags"] = ", ".join(self.instance.tags)
        self.fields["subcategory"].queryset = self.fields["subcategory"].queryset.select_related("category")

    def clean_tags(self):
        return [t.strip().lower() for t in self.cleaned_data["tags"].split(",") if t.strip()][:20]

    def clean(self):
        cleaned = super().clean()
        sub, cat = cleaned.get("subcategory"), cleaned.get("category")
        if sub and cat and sub.category_id != cat.pk:
            self.add_error("subcategory", "Subcategory must belong to the selected category.")
        for field, top in (("popularity", 1), ("rating", 5)):
            value = cleaned.get(field)
            if value is not None and not 0 <= value <= top:
                self.add_error(field, f"Must be between 0 and {top}.")
        return cleaned
