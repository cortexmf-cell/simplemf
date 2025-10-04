from django.apps import AppConfig


class UccManagementConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'ucc_management'
    verbose_name = 'UCC Management'

    def ready(self):
        # Import signals when app is ready
        import ucc_management.signals

