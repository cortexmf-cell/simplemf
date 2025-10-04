from django.apps import AppConfig


class UccManagementConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.ucc_management'
    verbose_name = 'UCC Management'

    def ready(self):
        # Import signals when app is ready
        import apps.ucc_management.signals

