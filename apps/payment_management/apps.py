# """
# Django App Configuration for Payment Management
# """
# from django.apps import AppConfig


# class PaymentManagementConfig(AppConfig):
#     default_auto_field = 'django.db.models.BigAutoField'
#     name = 'payment_management'
#     verbose_name = 'Payment Management'
    
#     def ready(self):
#         """
#         Import signals when app is ready
#         """
#         try:
#             from apps.payment_management import signals  # noqa
#         except ImportError:
#             pass