from django.apps import AppConfig


class EggsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'eggs'

    def ready(self):
        # Runs once when Django starts. Importing signals here registers the
        # WhatsApp stock-alert listeners; without this import they would never fire.
        from . import signals  # noqa: F401
