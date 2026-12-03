"""SIGNALS: Django calls these functions automatically around a model save.

Together they send a WhatsApp alert when a product NEWLY becomes low or out of stock.
Because they listen to the model itself, alerts fire from the dashboard, the edit
form and the Django admin alike, with no extra code in the views.
"""
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import EggProduct
from .notifications import send_whatsapp


def _status(quantity, limit):
    """Reduce a quantity to one of three states so we can compare before vs after."""
    if quantity == 0:
        return 'out'
    if quantity <= limit:
        return 'low'
    return 'ok'


@receiver(pre_save, sender=EggProduct)
def remember_old_state(sender, instance, **kwargs):
    """Runs just BEFORE saving: read the old values from the database and keep them
    on the object, because after saving the old values are gone."""
    old = None
    if instance.pk:  # a new product has no pk yet, so there is nothing to compare
        old = (
            sender.objects.filter(pk=instance.pk)
            .values_list('quantity', 'low_stock_limit')
            .first()
        )
    instance._old_state = old


@receiver(post_save, sender=EggProduct)
def alert_on_stock_change(sender, instance, created, **kwargs):
    """Runs just AFTER saving: compare old status with new status."""
    old = getattr(instance, '_old_state', None)
    if created or old is None:
        return  # brand-new product: no alert

    old_status = _status(*old)
    new_status = _status(instance.quantity, instance.low_stock_limit)
    if new_status == old_status:
        return  # e.g. 50 -> 40 is still "ok": do not spam the supplier

    if new_status == 'out':
        send_whatsapp(f'OUT OF STOCK: {instance.name} has run out. Time to restock.')
    elif new_status == 'low':
        send_whatsapp(
            f'LOW STOCK: {instance.name} has only {instance.quantity} tray(s) left '
            f'(alert level: {instance.low_stock_limit}).'
        )
    # Going back to 'ok' (restocked) sends nothing.
