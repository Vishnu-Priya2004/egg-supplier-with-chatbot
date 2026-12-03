"""NOTIFICATIONS: sends WhatsApp messages to the supplier through Twilio."""
import logging

from django.conf import settings

logger = logging.getLogger(__name__)


def _wa(number):
    """Twilio wants WhatsApp numbers written as 'whatsapp:+91...'."""
    number = (number or '').strip()
    return number if number.startswith('whatsapp:') else f'whatsapp:{number}'


def whatsapp_configured():
    """True only if all four settings (from your .env file) have a value."""
    return all([
        settings.TWILIO_ACCOUNT_SID,
        settings.TWILIO_AUTH_TOKEN,
        settings.TWILIO_WHATSAPP_FROM,
        settings.SUPPLIER_WHATSAPP_TO,
    ])


def send_whatsapp(body):
    """Send a WhatsApp message to the supplier. Never raises: a failed alert
    must not stop the stock update from being saved. Returns True on success."""
    if not whatsapp_configured():
        logger.warning('WhatsApp is not configured, skipping message: %s', body)
        return False
    try:
        # Imported here (not at the top) so the app still starts if twilio is not installed.
        from twilio.rest import Client

        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        client.messages.create(
            from_=_wa(settings.TWILIO_WHATSAPP_FROM),  # Twilio's sandbox number
            to=_wa(settings.SUPPLIER_WHATSAPP_TO),     # your phone
            body=body,
        )
        return True
    except Exception:
        # Log the full error in the terminal, but keep the website working.
        logger.exception('Could not send WhatsApp message')
        return False
