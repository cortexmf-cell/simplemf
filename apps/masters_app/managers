from django.db import models
from django.db.models import Q, Count, Max, Min, Avg
from django.utils import timezone


class AMCManager(models.Manager):
    def active(self):
        return self.filter(is_active=True)
    
    def get_by_code(self, amc_code):
        return self.get(amc_code=amc_code.upper(), is_active=True)


class RTAManager(models.Manager):
    def active(self):
        return self.filter(is_active=True)
    
    def get_by_code(self, rta_code):
        return self.get(rta_code=rta_code.upper(), is_active=True)


class SchemeCategoryManager(models.Manager):
    def active(self):
        return self.filter(is_active=True)
    
    def by_type(self, category_type):
        return self.filter(category_type=category_type, is_active=True)


class SchemeSubCategoryManager(models.Manager):
    def active(self):
        return self.filter(is_active=True)
    
    def by_category(self, category):
        return self.filter(category=category, is_active=True)


class SchemeManager(models.Manager):
    def active(self):
        return self.filter(is_active=True)
    
    def get_by_bse_code(self, bse_code):
        return self.select_related(
            'amc', 'rta', 'sub_category', 'sub_category__category'
        ).get(scheme_bse_code=bse_code.upper(), is_active=True)
    
    def get_by_isin(self, isin):
        return self.select_related(
            'amc', 'rta', 'sub_category'
        ).filter(scheme_isin=isin.upper(), is_active=True)
    
    def by_amc(self, amc):
        return self.filter(amc=amc, is_active=True)
    
    def by_plan(self, plan):
        return self.filter(scheme_plan=plan, is_active=True)
    
    def by_sub_category(self, sub_category):
        return self.filter(sub_category=sub_category, is_active=True)
    
    def with_sip(self):
        return self.filter(sip_flag=True, is_active=True)
    
    def with_swp(self):
        return self.filter(swp_flag=True, is_active=True)
    
    def with_stp(self):
        return self.filter(
            Q(stp_in_flag=True) | Q(stp_out_flag=True),
            is_active=True
        )
    
    def nfo_schemes(self):
        return self.filter(scheme_offer_status='NFO', is_active=True)
    
    def open_schemes(self):
        return self.filter(scheme_offer_status='OPEN', is_active=True)


class SchemeTransactionDetailManager(models.Manager):
    def active(self):
        return self.filter(is_active=True)
    
    def for_scheme(self, scheme):
        return self.filter(scheme=scheme, is_active=True)
    
    def for_transaction_type(self, transaction_type):
        return self.filter(transaction_type=transaction_type, is_active=True)
    
    def effective_on(self, date):
        return self.filter(
            effective_start_date__lte=date,
            is_active=True
        ).filter(
            Q(effective_end_date__isnull=True) | Q(effective_end_date__gte=date)
        )
    
    def for_scheme_transaction(self, scheme, transaction_type, date):
        return self.filter(
            scheme=scheme,
            transaction_type=transaction_type,
            effective_start_date__lte=date,
            is_active=True
        ).filter(
            Q(effective_end_date__isnull=True) | Q(effective_end_date__gte=date)
        ).first()


class NAVManager(models.Manager):
    def latest_nav(self, scheme):
        return self.filter(scheme=scheme).order_by('-nav_date').first()
    
    def nav_on_date(self, scheme, nav_date):
        return self.filter(scheme=scheme, nav_date=nav_date).first()
    
    def nav_range(self, scheme, start_date, end_date):
        return self.filter(
            scheme=scheme,
            nav_date__range=[start_date, end_date]
        ).order_by('nav_date')


class CountryManager(models.Manager):
    def active(self):
        return self.filter(is_active=True)
    
    def get_by_code(self, country_code):
        return self.get(country_code=country_code.upper(), is_active=True)


class BankManager(models.Manager):
    def active(self):
        return self.filter(is_active=True)
    
    def get_by_ifsc_prefix(self, ifsc_prefix):
        return self.get(ifsc_prefix=ifsc_prefix.upper(), is_active=True)


class BankBranchManager(models.Manager):
    def active(self):
        return self.filter(is_active=True)
    
    def get_by_ifsc(self, ifsc_code):
        return self.select_related('bank', 'branch_country').get(
            ifsc_code=ifsc_code.upper(),
            is_active=True
        )
    
    def by_bank(self, bank):
        return self.filter(bank=bank, is_active=True)
    
    def by_city(self, city):
        return self.filter(branch_city__iexact=city, is_active=True)


class ErrorCodeManager(models.Manager):
    def active(self):
        return self.filter(is_active=True)
    
    def get_by_code(self, error_code):
        return self.get(error_code=error_code, is_active=True)
    
    def by_module(self, module):
        return self.filter(module=module, is_active=True)


class HolidayCalendarManager(models.Manager):
    def active(self):
        return self.filter(is_active=True)
    
    def is_holiday(self, date, holiday_type=None):
        query = Q(holiday_date=date, is_active=True)
        if holiday_type:
            query &= Q(holiday_type=holiday_type)
        return self.filter(query).exists()
    
    def holidays_in_range(self, start_date, end_date, holiday_type=None):
        query = Q(
            holiday_date__range=[start_date, end_date],
            is_active=True
        )
        if holiday_type:
            query &= Q(holiday_type=holiday_type)
        return self.filter(query).order_by('holiday_date')
    
    def next_working_day(self, date, holiday_type='TRADING'):
        from datetime import timedelta
        current_date = date
        while True:
            current_date += timedelta(days=1)
            if current_date.weekday() < 5:
                if not self.is_holiday(current_date, holiday_type):
                    return current_date


class TaxCodeManager(models.Manager):
    def active(self):
        return self.filter(is_active=True)
    
    def get_by_code(self, tax_code):
        return self.get(tax_code=tax_code, is_active=True)
    
    def for_individual(self):
        return self.filter(investor_type='INDIVIDUAL', is_active=True)
    
    def for_non_individual(self):
        return self.filter(investor_type='NON_INDIVIDUAL', is_active=True)
    
    def for_resident(self):
        return self.filter(is_resident=True, is_active=True)
    
    def for_non_resident(self):
        return self.filter(is_resident=False, is_active=True)


class OccupationCodeManager(models.Manager):
    def active(self):
        return self.filter(is_active=True)
    
    def get_by_code(self, occupation_code):
        return self.get(occupation_code=occupation_code, is_active=True)


class ThresholdConfigurationManager(models.Manager):
    def active(self):
        return self.filter(is_active=True)
    
    def effective_on(self, date):
        return self.filter(
            effective_from__lte=date,
            is_active=True
        ).filter(
            Q(effective_to__isnull=True) | Q(effective_to__gte=date)
        )
    
    def global_threshold(self, date):
        return self.filter(
            threshold_type='GLOBAL',
            effective_from__lte=date,
            is_active=True
        ).filter(
            Q(effective_to__isnull=True) | Q(effective_to__gte=date)
        ).first()
    
    def member_threshold(self, member, date):
        return self.filter(
            threshold_type='MEMBER',
            member=member,
            effective_from__lte=date,
            is_active=True
        ).filter(
            Q(effective_to__isnull=True) | Q(effective_to__gte=date)
        ).first()
    
    def scheme_threshold(self, scheme, date):
        return self.filter(
            threshold_type='SCHEME',
            scheme=scheme,
            effective_from__lte=date,
            is_active=True
        ).filter(
            Q(effective_to__isnull=True) | Q(effective_to__gte=date)
        ).first()


class SystemConfigurationManager(models.Manager):
    def active(self):
        return self.filter(is_active=True)
    
    def get_config(self, key):
        try:
            config = self.get(config_key=key.upper(), is_active=True)
            return self._convert_value(config.config_value, config.config_type)
        except self.model.DoesNotExist:
            return None
    
    def _convert_value(self, value, config_type):
        import json
        
        if config_type == 'INTEGER':
            return int(value)
        elif config_type == 'DECIMAL':
            from decimal import Decimal
            return Decimal(value)
        elif config_type == 'BOOLEAN':
            return value.lower() in ('true', '1', 'yes')
        elif config_type == 'JSON':
            return json.loads(value)
        return value