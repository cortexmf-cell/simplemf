from django.apps import AppConfig


class MandatesManagementConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.mandates_management'
    verbose_name = 'Mandates Management'

    def ready(self):
        """Import signals when app is ready"""
        from . import signals
