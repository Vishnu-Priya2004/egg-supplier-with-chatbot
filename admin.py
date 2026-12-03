"""ADMIN: the built-in management site at /admin/ (log in with your superuser)."""
from django.contrib import admin
from .models import EggProduct


@admin.register(EggProduct)  # makes EggProduct appear in the admin site
class EggProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'price_per_tray', 'quantity', 'in_stock')  # columns in the list
    list_editable = ('quantity',)  # edit quantity directly in the list, no need to open each row
