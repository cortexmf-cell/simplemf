"""
Master Data Models for BSE StARMF v2 API
Handles AMC, RTA, Schemes, Banks, and Configuration masters
"""
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator, RegexValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal

from .managers import (
    AMCManager, RTAManager, SchemeCategoryManager, SchemeSubCategoryManager,
    SchemeManager, SchemeTransactionDetailManager, NAVManager,
    CountryManager, BankManager, BankBranchManager, ErrorCodeManager,
    HolidayCalendarManager, TaxCodeManager, OccupationCodeManager,
    ThresholdConfigurationManager, SystemConfigurationManager
)


class AMC(models.Model):
    """Asset Management Company Master"""

    id = models.BigAutoField(primary_key=True)

    amc_code = models.CharField(
        max_length=10,
        unique=True,
        db_index=True,
        validators=[
            RegexValidator(
                regex=r'^[A-Z0-9]+$',
                message='AMC code must contain only uppercase letters and numbers'
            )
        ]
    )

    amc_name = models.CharField(max_length=200)

    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = AMCManager()

    class Meta:
        app_label = 'masters_app'
        db_table = 'master_amc'
        verbose_name = 'AMC'
        verbose_name_plural = 'AMCs'
        ordering = ['amc_name']

    def __str__(self):
        return f"{self.amc_code} - {self.amc_name}"


class RTA(models.Model):
    """Registrar and Transfer Agent Master"""

    id = models.BigAutoField(primary_key=True)

    rta_code = models.CharField(
        max_length=10,
        unique=True,
        db_index=True,
        validators=[
            RegexValidator(
                regex=r'^[A-Z0-9]+$',
                message='RTA code must contain only uppercase letters and numbers'
            )
        ]
    )

    rta_name = models.CharField(max_length=200)

    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = RTAManager()

    class Meta:
        app_label = 'masters_app'
        db_table = 'master_rta'
        verbose_name = 'RTA'
        verbose_name_plural = 'RTAs'
        ordering = ['rta_name']

    def __str__(self):
        return f"{self.rta_code} - {self.rta_name}"


class SchemeCategory(models.Model):
    """Scheme Category Master"""

    CATEGORY_TYPE_CHOICES = [
        ('EQUITY', 'Equity'),
        ('DEBT', 'Debt'),
        ('HYBRID', 'Hybrid'),
        ('SOLUTION', 'Solution Oriented'),
        ('OTHER', 'Other')
    ]

    id = models.BigAutoField(primary_key=True)

    category_code = models.CharField(
        max_length=20,
        unique=True,
        db_index=True
    )

    category_name = models.CharField(max_length=200)
    category_type = models.CharField(max_length=20, choices=CATEGORY_TYPE_CHOICES)

    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = SchemeCategoryManager()

    class Meta:
        app_label = 'masters_app'
        db_table = 'master_scheme_category'
        verbose_name = 'Scheme Category'
        verbose_name_plural = 'Scheme Categories'
        ordering = ['category_name']

    def __str__(self):
        return f"{self.category_code} - {self.category_name}"


class SchemeSubCategory(models.Model):
    """Scheme Sub Category Master"""

    id = models.BigAutoField(primary_key=True)

    sub_category_code = models.CharField(
        max_length=20,
        unique=True,
        db_index=True
    )

    sub_category_name = models.CharField(max_length=200)

    category = models.ForeignKey(
        SchemeCategory,
        on_delete=models.PROTECT,
        related_name='sub_categories'
    )

    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = SchemeSubCategoryManager()

    class Meta:
        app_label = 'masters_app'
        db_table = 'master_scheme_sub_category'
        verbose_name = 'Scheme Sub Category'
        verbose_name_plural = 'Scheme Sub Categories'
        ordering = ['sub_category_name']

    def __str__(self):
        return f"{self.sub_category_code} - {self.sub_category_name}"


class Scheme(models.Model):
    """Mutual Fund Scheme Master"""

    PLAN_CHOICES = [
        ('DIRECT', 'Direct'),
        ('REGULAR', 'Regular')
    ]

    OPTION_CHOICES = [
        ('GROWTH', 'Growth'),
        ('IDCW', 'IDCW'),
        ('BONUS', 'Bonus')
    ]

    OPTION_FREQUENCY_CHOICES = [
        ('DAILY', 'Daily'),
        ('WEEKLY', 'Weekly'),
        ('MONTHLY', 'Monthly'),
        ('QUARTERLY', 'Quarterly'),
        ('HALF_YEARLY', 'Half Yearly'),
        ('YEARLY', 'Yearly')
    ]

    OFFER_STATUS_CHOICES = [
        ('NFO', 'NFO'),
        ('OPEN', 'Open'),
        ('CLOSE', 'Close')
    ]

    id = models.BigAutoField(primary_key=True)

    # Basic Information
    parent_scheme_code = models.CharField(max_length=50, null=True, blank=True)
    parent_scheme_name = models.CharField(max_length=500, null=True, blank=True)
    scheme_name = models.CharField(max_length=500, db_index=True)
    scheme_bse_code = models.CharField(max_length=50, unique=True, db_index=True)
    scheme_isin = models.CharField(max_length=12, db_index=True, null=True, blank=True)
    scheme_amfi_code = models.CharField(max_length=50, null=True, blank=True)
    scheme_cpc_code = models.CharField(max_length=50, null=True, blank=True)

    # Organization
    amc = models.ForeignKey(AMC, on_delete=models.PROTECT, related_name='schemes')
    rta = models.ForeignKey(RTA, on_delete=models.PROTECT, related_name='schemes')
    scheme_rta_code = models.CharField(max_length=50, null=True, blank=True)
    sub_category = models.ForeignKey(
        SchemeSubCategory,
        on_delete=models.PROTECT,
        related_name='schemes'
    )

    # Scheme Type
    scheme_plan = models.CharField(max_length=20, choices=PLAN_CHOICES)
    scheme_option = models.CharField(max_length=20, choices=OPTION_CHOICES)
    scheme_option_frequency = models.CharField(
        max_length=20,
        choices=OPTION_FREQUENCY_CHOICES,
        null=True,
        blank=True
    )
    scheme_addon = models.CharField(max_length=100, null=True, blank=True)

    # Scheme Details
    scheme_face_value = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.0001'))]
    )
    scheme_offer_status = models.CharField(max_length=10, choices=OFFER_STATUS_CHOICES)
    scheme_offer_type = models.CharField(max_length=50, null=True, blank=True)
    scheme_investment_mode = models.CharField(max_length=50, null=True, blank=True)
    scheme_redemption_settlement_days = models.IntegerField(null=True, blank=True)
    scheme_sector = models.CharField(max_length=100, null=True, blank=True)
    scheme_benchmark = models.CharField(max_length=200, null=True, blank=True)

    # NFO Dates
    nfo_open_date = models.DateField(null=True, blank=True)
    nfo_close_date = models.DateField(null=True, blank=True)
    nfo_allotment_date = models.DateField(null=True, blank=True)
    reopen_date = models.DateField(null=True, blank=True)
    scheme_last_order_closure_date = models.DateField(null=True, blank=True)
    scheme_final_closure_date = models.DateField(null=True, blank=True)

    # Load & Lock-in
    scheme_entry_load = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    scheme_entry_load_remarks = models.TextField(null=True, blank=True)
    scheme_exit_load = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    scheme_exit_load_remarks = models.TextField(null=True, blank=True)
    scheme_lockin_period = models.IntegerField(null=True, blank=True)
    scheme_lockin_period_type = models.CharField(max_length=20, null=True, blank=True)

    # Transaction Flags
    sip_flag = models.BooleanField(default=False)
    stp_in_flag = models.BooleanField(default=False)
    stp_out_flag = models.BooleanField(default=False)
    switch_in_flag = models.BooleanField(default=False)
    switch_out_flag = models.BooleanField(default=False)
    swp_flag = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = SchemeManager()

    class Meta:
        app_label = 'masters_app'
        db_table = 'master_scheme'
        verbose_name = 'Scheme'
        verbose_name_plural = 'Schemes'
        ordering = ['scheme_name']
        indexes = [
            models.Index(fields=['scheme_bse_code']),
            models.Index(fields=['scheme_isin']),
            models.Index(fields=['amc', 'is_active']),
            models.Index(fields=['scheme_plan', 'scheme_option']),
        ]

    def __str__(self):
        return f"{self.scheme_bse_code} - {self.scheme_name[:50]}"


class SchemeTransactionDetail(models.Model):
    """Scheme Transaction Details - Min/Max amounts, frequencies, etc."""

    TRANSACTION_TYPE_CHOICES = [
        ('PURCHASE', 'Purchase'),
        ('REDEMPTION', 'Redemption'),
        ('SIP', 'SIP'),
        ('SWP', 'SWP'),
        ('STP', 'STP'),
        ('SWITCH', 'Switch')
    ]

    MODE_CHOICES = [
        ('LUMPSUM', 'Lumpsum'),
        ('SYSTEMATIC', 'Systematic')
    ]

    FREQUENCY_CHOICES = [
        ('DAILY', 'Daily'),
        ('WEEKLY', 'Weekly'),
        ('MONTHLY', 'Monthly'),
        ('QUARTERLY', 'Quarterly')
    ]

    id = models.BigAutoField(primary_key=True)

    scheme = models.ForeignKey(
        Scheme,
        on_delete=models.PROTECT,
        related_name='transaction_details'
    )

    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPE_CHOICES)
    transaction_mode_allowed = models.CharField(max_length=20, choices=MODE_CHOICES)

    min_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )

    max_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.01'))]
    )

    frequency = models.CharField(
        max_length=20,
        choices=FREQUENCY_CHOICES,
        null=True,
        blank=True
    )

    effective_start_date = models.DateField()
    effective_end_date = models.DateField(null=True, blank=True)

    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = SchemeTransactionDetailManager()

    class Meta:
        app_label = 'masters_app'
        db_table = 'master_scheme_transaction_detail'
        verbose_name = 'Scheme Transaction Detail'
        verbose_name_plural = 'Scheme Transaction Details'
        ordering = ['-effective_start_date']

    def __str__(self):
        return f"{self.scheme.scheme_bse_code} - {self.transaction_type}"


class NAV(models.Model):
    """Net Asset Value Master"""

    id = models.BigAutoField(primary_key=True)

    scheme = models.ForeignKey(
        Scheme,
        on_delete=models.PROTECT,
        related_name='navs'
    )

    nav_date = models.DateField(db_index=True)

    nav_value = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        validators=[MinValueValidator(Decimal('0.0001'))]
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = NAVManager()

    class Meta:
        app_label = 'masters_app'
        db_table = 'master_nav'
        verbose_name = 'NAV'
        verbose_name_plural = 'NAVs'
        ordering = ['-nav_date']
        unique_together = [['scheme', 'nav_date']]
        indexes = [
            models.Index(fields=['scheme', '-nav_date']),
            models.Index(fields=['nav_date']),
        ]

    def __str__(self):
        return f"{self.scheme.scheme_bse_code} - {self.nav_date} - {self.nav_value}"


class Country(models.Model):
    """Country Master"""

    id = models.BigAutoField(primary_key=True)

    country_code = models.CharField(
        max_length=3,
        unique=True,
        db_index=True,
        validators=[
            RegexValidator(
                regex=r'^[A-Z]{2,3}$',
                message='Country code must be 2-3 uppercase letters'
            )
        ]
    )

    country_name = models.CharField(max_length=100)
    calling_code = models.CharField(max_length=10, null=True, blank=True)

    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = CountryManager()

    class Meta:
        app_label = 'masters_app'
        db_table = 'master_country'
        verbose_name = 'Country'
        verbose_name_plural = 'Countries'
        ordering = ['country_name']

    def __str__(self):
        return f"{self.country_code} - {self.country_name}"


class Bank(models.Model):
    """Bank Master"""

    id = models.BigAutoField(primary_key=True)

    bank_code = models.CharField(
        max_length=10,
        unique=True,
        db_index=True
    )

    bank_name = models.CharField(max_length=200)

    ifsc_prefix = models.CharField(
        max_length=4,
        unique=True,
        validators=[
            RegexValidator(
                regex=r'^[A-Z]{4}$',
                message='IFSC prefix must be 4 uppercase letters'
            )
        ]
    )

    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = BankManager()

    class Meta:
        app_label = 'masters_app'
        db_table = 'master_bank'
        verbose_name = 'Bank'
        verbose_name_plural = 'Banks'
        ordering = ['bank_name']

    def __str__(self):
        return f"{self.bank_code} - {self.bank_name}"


class BankBranch(models.Model):
    """Bank Branch Master"""

    id = models.BigAutoField(primary_key=True)

    bank = models.ForeignKey(
        Bank,
        on_delete=models.PROTECT,
        related_name='branches'
    )

    ifsc_code = models.CharField(
        max_length=11,
        unique=True,
        db_index=True,
        validators=[
            RegexValidator(
                regex=r'^[A-Z]{4}0[A-Z0-9]{6}$',
                message='Invalid IFSC code format'
            )
        ]
    )

    branch_name = models.CharField(max_length=200)
    branch_address = models.TextField(null=True, blank=True)
    branch_city = models.CharField(max_length=100)
    branch_state = models.CharField(max_length=100)
    branch_country = models.ForeignKey(
        Country,
        on_delete=models.PROTECT,
        related_name='bank_branches',
        null=True,
        blank=True
    )

    micr_code = models.CharField(max_length=9, null=True, blank=True)

    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = BankBranchManager()

    class Meta:
        app_label = 'masters_app'
        db_table = 'master_bank_branch'
        verbose_name = 'Bank Branch'
        verbose_name_plural = 'Bank Branches'
        ordering = ['bank', 'branch_name']

    def __str__(self):
        return f"{self.ifsc_code} - {self.branch_name}"


class ErrorCode(models.Model):
    """Error Code Master"""

    MODULE_CHOICES = [
        ('ORDER', 'Order Management'),
        ('PAYMENT', 'Payment Management'),
        ('UCC', 'UCC Management'),
        ('MANDATE', 'Mandate Management'),
        ('SYSTEMATIC', 'Systematic Transaction'),
        ('GENERAL', 'General')
    ]

    id = models.BigAutoField(primary_key=True)

    error_code = models.CharField(
        max_length=20,
        unique=True,
        db_index=True
    )

    error_message = models.TextField()
    module = models.CharField(max_length=50, choices=MODULE_CHOICES)
    http_status_code = models.IntegerField(default=400)

    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ErrorCodeManager()

    class Meta:
        app_label = 'masters_app'
        db_table = 'master_error_code'
        verbose_name = 'Error Code'
        verbose_name_plural = 'Error Codes'
        ordering = ['error_code']

    def __str__(self):
        return f"{self.error_code} - {self.error_message[:50]}"


class HolidayCalendar(models.Model):
    """Holiday Calendar Master"""

    HOLIDAY_TYPE_CHOICES = [
        ('TRADING', 'Trading Holiday'),
        ('BANK', 'Bank Holiday'),
        ('NATIONAL', 'National Holiday')
    ]

    id = models.BigAutoField(primary_key=True)

    holiday_date = models.DateField(db_index=True)
    holiday_name = models.CharField(max_length=200)
    holiday_type = models.CharField(max_length=20, choices=HOLIDAY_TYPE_CHOICES)
    description = models.TextField(null=True, blank=True)

    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = HolidayCalendarManager()

    class Meta:
        app_label = 'masters_app'
        db_table = 'master_holiday_calendar'
        verbose_name = 'Holiday Calendar'
        verbose_name_plural = 'Holiday Calendars'
        ordering = ['-holiday_date']
        unique_together = [['holiday_date', 'holiday_type']]

    def __str__(self):
        return f"{self.holiday_date} - {self.holiday_name}"


class TaxCode(models.Model):
    """Tax Code Master"""

    INVESTOR_TYPE_CHOICES = [
        ('INDIVIDUAL', 'Individual'),
        ('NON_INDIVIDUAL', 'Non-Individual')
    ]

    id = models.BigAutoField(primary_key=True)

    tax_code = models.CharField(
        max_length=20,
        unique=True,
        db_index=True
    )

    tax_status = models.CharField(max_length=100)
    investor_type = models.CharField(max_length=20, choices=INVESTOR_TYPE_CHOICES)
    is_resident = models.BooleanField(default=True)
    is_minor = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = TaxCodeManager()

    class Meta:
        app_label = 'masters_app'
        db_table = 'master_tax_code'
        verbose_name = 'Tax Code'
        verbose_name_plural = 'Tax Codes'
        ordering = ['tax_code']

    def __str__(self):
        return f"{self.tax_code} - {self.tax_status}"


class OccupationCode(models.Model):
    """Occupation Code Master"""

    id = models.BigAutoField(primary_key=True)

    occupation_code = models.CharField(
        max_length=20,
        unique=True,
        db_index=True
    )

    occupation_name = models.CharField(max_length=200)

    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OccupationCodeManager()

    class Meta:
        app_label = 'masters_app'
        db_table = 'master_occupation_code'
        verbose_name = 'Occupation Code'
        verbose_name_plural = 'Occupation Codes'
        ordering = ['occupation_name']

    def __str__(self):
        return f"{self.occupation_code} - {self.occupation_name}"


class ThresholdConfiguration(models.Model):
    """Threshold Configuration Master"""

    THRESHOLD_TYPE_CHOICES = [
        ('GLOBAL', 'Global'),
        ('MEMBER', 'Member Specific'),
        ('SCHEME', 'Scheme Specific')
    ]

    id = models.BigAutoField(primary_key=True)

    threshold_type = models.CharField(max_length=20, choices=THRESHOLD_TYPE_CHOICES)
    threshold_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )

    member = models.ForeignKey(
        'ucc_management.Member',
        on_delete=models.PROTECT,
        related_name='threshold_configs',
        null=True,
        blank=True
    )

    scheme = models.ForeignKey(
        Scheme,
        on_delete=models.PROTECT,
        related_name='threshold_configs',
        null=True,
        blank=True
    )

    effective_from = models.DateField(db_index=True)
    effective_to = models.DateField(null=True, blank=True)

    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ThresholdConfigurationManager()

    class Meta:
        app_label = 'masters_app'
        db_table = 'master_threshold_configuration'
        verbose_name = 'Threshold Configuration'
        verbose_name_plural = 'Threshold Configurations'
        ordering = ['-effective_from']

    def __str__(self):
        return f"{self.threshold_type} - {self.threshold_amount}"

    def clean(self):
        super().clean()

        if self.threshold_type == 'MEMBER' and not self.member:
            raise ValidationError({'member': 'Member is required for MEMBER threshold type'})

        if self.threshold_type == 'SCHEME' and not self.scheme:
            raise ValidationError({'scheme': 'Scheme is required for SCHEME threshold type'})

        if self.threshold_type == 'GLOBAL' and (self.member or self.scheme):
            raise ValidationError('GLOBAL threshold should not have member or scheme')


class SystemConfiguration(models.Model):
    """System Configuration Master"""

    CONFIG_TYPE_CHOICES = [
        ('STRING', 'String'),
        ('INTEGER', 'Integer'),
        ('DECIMAL', 'Decimal'),
        ('BOOLEAN', 'Boolean'),
        ('JSON', 'JSON')
    ]

    id = models.BigAutoField(primary_key=True)

    config_key = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        validators=[
            RegexValidator(
                regex=r'^[A-Z_]+$',
                message='Config key must contain only uppercase letters and underscores'
            )
        ]
    )

    config_value = models.TextField()
    config_type = models.CharField(max_length=20, choices=CONFIG_TYPE_CHOICES)
    description = models.TextField(null=True, blank=True)

    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = SystemConfigurationManager()

    class Meta:
        app_label = 'masters_app'
        db_table = 'master_system_configuration'
        verbose_name = 'System Configuration'
        verbose_name_plural = 'System Configurations'
        ordering = ['config_key']

    def __str__(self):
        return f"{self.config_key} = {self.config_value[:50]}"
