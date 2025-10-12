from django.db.models.signals import pre_save, post_save, post_delete
from django.dispatch import receiver
from django.core.cache import cache
from django.db import transaction
from .models import (
    AMC, RTA, Scheme, SchemeTransactionDetail, NAV,
    Country, Bank, BankBranch, ErrorCode, HolidayCalendar,
    TaxCode, OccupationCode, ThresholdConfiguration, SystemConfiguration
)


@receiver(pre_save, sender=AMC)
def amc_pre_save(sender, instance, **kwargs):
    if instance.pk:
        try:
            old_instance = sender.objects.get(pk=instance.pk)
            if old_instance.amc_code != instance.amc_code:
                cache_key = f'amc_{old_instance.amc_code}'
                cache.delete(cache_key)
        except sender.DoesNotExist:
            pass


@receiver(post_save, sender=AMC)
def amc_post_save(sender, instance, created, **kwargs):
    cache_key = f'amc_{instance.amc_code}'
    cache.delete(cache_key)
    cache.delete('amc_list_active')


@receiver(post_delete, sender=AMC)
def amc_post_delete(sender, instance, **kwargs):
    cache_key = f'amc_{instance.amc_code}'
    cache.delete(cache_key)
    cache.delete('amc_list_active')


@receiver(pre_save, sender=RTA)
def rta_pre_save(sender, instance, **kwargs):
    if instance.pk:
        try:
            old_instance = sender.objects.get(pk=instance.pk)
            if old_instance.rta_code != instance.rta_code:
                cache_key = f'rta_{old_instance.rta_code}'
                cache.delete(cache_key)
        except sender.DoesNotExist:
            pass


@receiver(post_save, sender=RTA)
def rta_post_save(sender, instance, created, **kwargs):
    cache_key = f'rta_{instance.rta_code}'
    cache.delete(cache_key)
    cache.delete('rta_list_active')


@receiver(post_delete, sender=RTA)
def rta_post_delete(sender, instance, **kwargs):
    cache_key = f'rta_{instance.rta_code}'
    cache.delete(cache_key)
    cache.delete('rta_list_active')


@receiver(pre_save, sender=Scheme)
def scheme_pre_save(sender, instance, **kwargs):
    if instance.pk:
        try:
            old_instance = sender.objects.get(pk=instance.pk)
            if old_instance.scheme_bse_code != instance.scheme_bse_code:
                cache_key = f'scheme_{old_instance.scheme_bse_code}'
                cache.delete(cache_key)
            if old_instance.scheme_isin != instance.scheme_isin:
                cache_key = f'scheme_isin_{old_instance.scheme_isin}'
                cache.delete(cache_key)
        except sender.DoesNotExist:
            pass


@receiver(post_save, sender=Scheme)
def scheme_post_save(sender, instance, created, **kwargs):
    cache_key = f'scheme_{instance.scheme_bse_code}'
    cache.delete(cache_key)
    cache_key = f'scheme_isin_{instance.scheme_isin}'
    cache.delete(cache_key)
    cache.delete(f'scheme_list_amc_{instance.amc_id}')
    cache.delete('scheme_list_active')


@receiver(post_delete, sender=Scheme)
def scheme_post_delete(sender, instance, **kwargs):
    cache_key = f'scheme_{instance.scheme_bse_code}'
    cache.delete(cache_key)
    cache_key = f'scheme_isin_{instance.scheme_isin}'
    cache.delete(cache_key)
    cache.delete(f'scheme_list_amc_{instance.amc_id}')
    cache.delete('scheme_list_active')


@receiver(post_save, sender=SchemeTransactionDetail)
def scheme_transaction_detail_post_save(sender, instance, created, **kwargs):
    cache_key = f'scheme_txn_{instance.scheme_id}_{instance.transaction_type}'
    cache.delete(cache_key)


@receiver(post_delete, sender=SchemeTransactionDetail)
def scheme_transaction_detail_post_delete(sender, instance, **kwargs):
    cache_key = f'scheme_txn_{instance.scheme_id}_{instance.transaction_type}'
    cache.delete(cache_key)


@receiver(post_save, sender=NAV)
def nav_post_save(sender, instance, created, **kwargs):
    cache_key = f'nav_{instance.scheme_id}_latest'
    cache.delete(cache_key)
    cache_key = f'nav_{instance.scheme_id}_{instance.nav_date}'
    cache.delete(cache_key)


@receiver(post_delete, sender=NAV)
def nav_post_delete(sender, instance, **kwargs):
    cache_key = f'nav_{instance.scheme_id}_latest'
    cache.delete(cache_key)
    cache_key = f'nav_{instance.scheme_id}_{instance.nav_date}'
    cache.delete(cache_key)


@receiver(post_save, sender=Country)
def country_post_save(sender, instance, created, **kwargs):
    cache_key = f'country_{instance.country_code}'
    cache.delete(cache_key)
    cache.delete('country_list_active')


@receiver(post_delete, sender=Country)
def country_post_delete(sender, instance, **kwargs):
    cache_key = f'country_{instance.country_code}'
    cache.delete(cache_key)
    cache.delete('country_list_active')


@receiver(pre_save, sender=BankBranch)
def bank_branch_pre_save(sender, instance, **kwargs):
    if instance.pk:
        try:
            old_instance = sender.objects.get(pk=instance.pk)
            if old_instance.ifsc_code != instance.ifsc_code:
                cache_key = f'bank_branch_{old_instance.ifsc_code}'
                cache.delete(cache_key)
        except sender.DoesNotExist:
            pass


@receiver(post_save, sender=BankBranch)
def bank_branch_post_save(sender, instance, created, **kwargs):
    cache_key = f'bank_branch_{instance.ifsc_code}'
    cache.delete(cache_key)
    cache.delete(f'bank_branches_{instance.bank_id}')


@receiver(post_delete, sender=BankBranch)
def bank_branch_post_delete(sender, instance, **kwargs):
    cache_key = f'bank_branch_{instance.ifsc_code}'
    cache.delete(cache_key)
    cache.delete(f'bank_branches_{instance.bank_id}')


@receiver(post_save, sender=ErrorCode)
def error_code_post_save(sender, instance, created, **kwargs):
    cache_key = f'error_code_{instance.error_code}'
    cache.delete(cache_key)
    cache.delete(f'error_codes_{instance.module}')


@receiver(post_delete, sender=ErrorCode)
def error_code_post_delete(sender, instance, **kwargs):
    cache_key = f'error_code_{instance.error_code}'
    cache.delete(cache_key)
    cache.delete(f'error_codes_{instance.module}')


@receiver(post_save, sender=HolidayCalendar)
def holiday_calendar_post_save(sender, instance, created, **kwargs):
    cache_key = f'holiday_{instance.holiday_date}_{instance.holiday_type}'
    cache.delete(cache_key)
    cache.delete('holidays_list')


@receiver(post_delete, sender=HolidayCalendar)
def holiday_calendar_post_delete(sender, instance, **kwargs):
    cache_key = f'holiday_{instance.holiday_date}_{instance.holiday_type}'
    cache.delete(cache_key)
    cache.delete('holidays_list')


@receiver(post_save, sender=TaxCode)
def tax_code_post_save(sender, instance, created, **kwargs):
    cache_key = f'tax_code_{instance.tax_code}'
    cache.delete(cache_key)
    cache.delete('tax_codes_active')


@receiver(post_delete, sender=TaxCode)
def tax_code_post_delete(sender, instance, **kwargs):
    cache_key = f'tax_code_{instance.tax_code}'
    cache.delete(cache_key)
    cache.delete('tax_codes_active')


@receiver(post_save, sender=OccupationCode)
def occupation_code_post_save(sender, instance, created, **kwargs):
    cache_key = f'occupation_code_{instance.occupation_code}'
    cache.delete(cache_key)
    cache.delete('occupation_codes_active')


@receiver(post_delete, sender=OccupationCode)
def occupation_code_post_delete(sender, instance, **kwargs):
    cache_key = f'occupation_code_{instance.occupation_code}'
    cache.delete(cache_key)
    cache.delete('occupation_codes_active')


@receiver(post_save, sender=ThresholdConfiguration)
def threshold_configuration_post_save(sender, instance, created, **kwargs):
    cache_key = f'threshold_{instance.threshold_type}'
    cache.delete(cache_key)
    if instance.member_id:
        cache.delete(f'threshold_member_{instance.member_id}')
    if instance.scheme_id:
        cache.delete(f'threshold_scheme_{instance.scheme_id}')


@receiver(post_delete, sender=ThresholdConfiguration)
def threshold_configuration_post_delete(sender, instance, **kwargs):
    cache_key = f'threshold_{instance.threshold_type}'
    cache.delete(cache_key)
    if instance.member_id:
        cache.delete(f'threshold_member_{instance.member_id}')
    if instance.scheme_id:
        cache.delete(f'threshold_scheme_{instance.scheme_id}')


@receiver(post_save, sender=SystemConfiguration)
def system_configuration_post_save(sender, instance, created, **kwargs):
    cache_key = f'config_{instance.config_key}'
    cache.delete(cache_key)
    cache.delete('system_configs_all')


@receiver(post_delete, sender=SystemConfiguration)
def system_configuration_post_delete(sender, instance, **kwargs):
    cache_key = f'config_{instance.config_key}'
    cache.delete(cache_key)
    cache.delete('system_configs_all')