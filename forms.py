"""FORMS: turn a model into an HTML form with validation, with almost no code."""
from django import forms
from .models import EggProduct


class EggProductForm(forms.ModelForm):
    class Meta:
        model = EggProduct
        # Only these fields appear on the Add/Edit page ('updated_at' is automatic).
        fields = ['name', 'price_per_tray', 'quantity', 'low_stock_limit']
