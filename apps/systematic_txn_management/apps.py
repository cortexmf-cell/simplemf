from django.apps import AppConfig


class SystematicTxnManagementConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.systematic_txn_management'
    verbose_name = 'SxP (SIP/SWP/STP) Management'

    def ready(self):
        try:
            import apps.systematic_txn_management.signals  # noqa
        except ImportError:
            pass