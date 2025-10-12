"""
Django App Configuration for Masters Management
"""
from django.apps import AppConfig


class MastersAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.masters_app'
    label = 'masters_app'
    verbose_name = 'Masters Management'
    
    def ready(self):
        """
        Import signals when app is ready
        """
        try:
            import apps.masters_app.signals  # Changed from 'from apps.masters_app import signals'
        except ImportError:
            pass