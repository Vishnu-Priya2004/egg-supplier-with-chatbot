"""MODELS: each class here becomes a table in the database.

After changing a model, run:  python manage.py makemigrations eggs
                              python manage.py migrate
"""
from django.db import models


class EggProduct(models.Model):
    """One type of egg the supplier sells (e.g. White Eggs, Brown Eggs)."""

    name = models.CharField(max_length=100)                      # shown to customers
    price_per_tray = models.DecimalField(max_digits=8, decimal_places=2)  # in rupees
    quantity = models.PositiveIntegerField(default=0)            # trays currently available
    low_stock_limit = models.PositiveIntegerField(default=10)    # at or below this = "low stock"
    updated_at = models.DateTimeField(auto_now=True)             # set automatically on every save

    # @property lets templates and code write product.in_stock (no brackets).
    # Stock status is calculated from quantity, so it can never get out of sync.
    @property
    def in_stock(self):
        return self.quantity > 0

    @property
    def low_stock(self):
        # Low means some left, but not many: 1 up to the limit.
        return 0 < self.quantity <= self.low_stock_limit

    def __str__(self):
        # What the Django admin shows as the product's label.
        return self.name
