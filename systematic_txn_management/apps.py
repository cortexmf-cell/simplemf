from django.apps import AppConfig


class SystematicTxnManagementConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'systematic_txn_management'
    verbose_name = 'SxP (SIP/SWP/STP) Management'

    def ready(self):
        """
        Import signals when the app is ready
        """
        import sxp.signals  # noqa
