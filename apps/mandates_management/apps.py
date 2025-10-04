from django.apps import AppConfig


class MandatesManagementConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'mandates_management'
    label = 'starmf_mandate'
    verbose_name = 'StarMF Mandate Management'

    def ready(self):
        """Import signals when app is ready"""
        from . import signals
