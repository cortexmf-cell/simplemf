"""
Signal handlers for Masters models.
"""

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.core.cache import cache
from . import models
import logging

logger = logging.getLogger(__name__)


# ==================== Cache Invalidation ====================

@receiver(post_save, sender=models.Scheme)
def invalidate_scheme_cache(sender, instance, **kwargs):
    """Invalidate scheme-related caches."""
    cache_keys = [
        f'scheme_bse_{instance.scheme_bse_code}',
        f'scheme_isin_{instance.scheme_isin}',
        f'scheme_{instance.id}',
        f'schemes_amc_{instance.amc_id}',
        'active_schemes',
    ]
    cache.delete_many(cache_keys)
    logger.info(f"Invalidated cache for scheme: {instance.scheme_bse_code}")


@receiver(post_save, sender=models.NAV)
def invalidate_nav_cache(sender, instance, **kwargs):
    """Invalidate NAV-related caches."""
    cache_keys = [
        f'latest_nav_scheme_{instance.scheme_id}',
        f'nav_scheme_{instance.scheme_id}_date_{instance.nav_date}',
    ]
    cache.delete_many(cache_keys)
    logger.info(f"Invalidated NAV cache for scheme: {instance.scheme.scheme_bse_code} on {instance.nav_date}")


@receiver(post_save, sender=models.SystemConfiguration)
def invalidate_config_cache(sender, instance, **kwargs):
    """Invalidate configuration cache."""
    cache.delete(f'config_{instance.config_key}')
    cache.delete('all_configs')
    logger.info(f"Invalidated config cache: {instance.config_key}")


@receiver(post_save, sender=models.HolidayCalendar)
def invalidate_holiday_cache(sender, instance, **kwargs):
    """Invalidate holiday cache."""
    cache_keys = [
        f'holiday_{instance.holiday_date}_{instance.holiday_type}',
        f'holidays_{instance.holiday_type}',
        'all_holidays',
    ]
    cache.delete_many(cache_keys)
    logger.info(f"Invalidated holiday cache for: {instance.holiday_date}")


# ==================== Data Validation and Normalization ====================

@receiver(pre_save, sender=models.Bank)
def normalize_bank_data(sender, instance, **kwargs):
    """Normalize bank data before saving."""
    if instance.ifsc_code:
        instance.ifsc_code = instance.ifsc_code.strip().upper()
    if instance.micr_code:
        instance.micr_code = instance.micr_code.strip()
    if instance.bse_bank_code:
        instance.bse_bank_code = instance.bse_bank_code.strip().upper()


@receiver(pre_save, sender=models.Scheme)
def normalize_scheme_data(sender, instance, **kwargs):
    """Normalize scheme data before saving."""
    if instance.scheme_bse_code:
        instance.scheme_bse_code = instance.scheme_bse_code.strip().upper()
    if instance.scheme_isin:
        instance.scheme_isin = instance.scheme_isin.strip().upper()
    if instance.parent_scheme_code:
        instance.parent_scheme_code = instance.parent_scheme_code.strip().upper()


@receiver(pre_save, sender=models.AMC)
def normalize_amc_data(sender, instance, **kwargs):
    """Normalize AMC data before saving."""
    if instance.amc_code:
        instance.amc_code = instance.amc_code.strip().upper()


@receiver(pre_save, sender=models.Country)
def normalize_country_data(sender, instance, **kwargs):
    """Normalize country data before saving."""
    if instance.country_code:
        instance.country_code = instance.country_code.strip().upper()


# ==================== Logging ====================

@receiver(post_save, sender=models.Scheme)
def log_scheme_changes(sender, instance, created, **kwargs):
    """Log scheme creation and updates."""
    if created:
        logger.info(f"New scheme created: {instance.scheme_bse_code} - {instance.scheme_name}")
    else:
        logger.info(f"Scheme updated: {instance.scheme_bse_code}")


@receiver(post_save, sender=models.NAV)
def log_nav_updates(sender, instance, created, **kwargs):
    """Log NAV updates."""
    if created:
        logger.info(
            f"NAV added for {instance.scheme.scheme_bse_code}: "
            f"Date={instance.nav_date}, NAV={instance.nav}"
        )


@receiver(post_save, sender=models.HolidayCalendar)
def log_holiday_changes(sender, instance, created, **kwargs):
    """Log holiday calendar changes."""
    if created:
        logger.info(
            f"Holiday added: {instance.holiday_date} - {instance.description} "
            f"(Type: {instance.holiday_type})"
        )