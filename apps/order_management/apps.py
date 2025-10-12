from django.apps import AppConfig


class OrderManagementConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.order_management'
    verbose_name = 'Order Management'

    def ready(self):
        """Import signals when the app is ready"""
        try:
            import apps.order_management.signals  # noqa F401
        except ImportError:
            pass
