from django.contrib import admin
from django.utils.html import format_html
from .models import (
    AMC, RTA, SchemeCategory, SchemeSubCategory, Scheme,
    SchemeTransactionDetail, NAV, Country, Bank, BankBranch,
    ErrorCode, HolidayCalendar, TaxCode, OccupationCode,
    ThresholdConfiguration, SystemConfiguration
)


@admin.register(AMC)
class AMCAdmin(admin.ModelAdmin):
    list_display = ['amc_code', 'amc_name', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['amc_code', 'amc_name']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['amc_name']


@admin.register(RTA)
class RTAAdmin(admin.ModelAdmin):
    list_display = ['rta_code', 'rta_name', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['rta_code', 'rta_name']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['rta_name']


@admin.register(SchemeCategory)
class SchemeCategoryAdmin(admin.ModelAdmin):
    list_display = ['category_code', 'category_name', 'category_type', 'is_active']
    list_filter = ['category_type', 'is_active']
    search_fields = ['category_code', 'category_name']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['category_name']


@admin.register(SchemeSubCategory)
class SchemeSubCategoryAdmin(admin.ModelAdmin):
    list_display = ['sub_category_code', 'sub_category_name', 'category', 'is_active']
    list_filter = ['category', 'is_active']
    search_fields = ['sub_category_code', 'sub_category_name']
    readonly_fields = ['created_at', 'updated_at']
    autocomplete_fields = ['category']


@admin.register(Scheme)
class SchemeAdmin(admin.ModelAdmin):
    list_display = [
        'scheme_bse_code', 'scheme_name_short', 'amc', 'scheme_plan',
        'scheme_option', 'is_active'
    ]
    list_filter = [
        'is_active', 'scheme_plan', 'scheme_option',
        'scheme_offer_status', 'amc', 'sub_category'
    ]
    search_fields = [
        'scheme_bse_code', 'scheme_name', 'scheme_isin',
        'scheme_amfi_code', 'parent_scheme_code'
    ]
    readonly_fields = ['created_at', 'updated_at']
    autocomplete_fields = ['amc', 'rta', 'sub_category']
    fieldsets = (
        ('Basic Information', {
            'fields': (
                'parent_scheme_code', 'parent_scheme_name',
                'scheme_name', 'scheme_bse_code', 'scheme_isin',
                'scheme_amfi_code', 'scheme_cpc_code'
            )
        }),
        ('Organization', {
            'fields': ('amc', 'rta', 'scheme_rta_code', 'sub_category')
        }),
        ('Scheme Type', {
            'fields': (
                'scheme_plan', 'scheme_option', 'scheme_option_frequency',
                'scheme_addon'
            )
        }),
        ('Scheme Details', {
            'fields': (
                'scheme_face_value', 'scheme_offer_status', 'scheme_offer_type',
                'scheme_investment_mode', 'scheme_redemption_settlement_days',
                'scheme_sector', 'scheme_benchmark'
            )
        }),
        ('NFO Dates', {
            'fields': (
                'nfo_open_date', 'nfo_close_date', 'nfo_allotment_date',
                'reopen_date', 'scheme_last_order_closure_date',
                'scheme_final_closure_date'
            )
        }),
        ('Load & Lock-in', {
            'fields': (
                'scheme_entry_load', 'scheme_entry_load_remarks',
                'scheme_exit_load', 'scheme_exit_load_remarks',
                'scheme_lockin_period', 'scheme_lockin_period_type'
            )
        }),
        ('Transaction Flags', {
            'fields': (
                'sip_flag', 'stp_in_flag', 'stp_out_flag',
                'switch_in_flag', 'switch_out_flag', 'swp_flag'
            )
        }),
        ('Status', {
            'fields': ('is_active', 'created_at', 'updated_at')
        }),
    )
    
    def scheme_name_short(self, obj):
        return obj.scheme_name[:75] + '...' if len(obj.scheme_name) > 75 else obj.scheme_name
    scheme_name_short.short_description = 'Scheme Name'


@admin.register(SchemeTransactionDetail)
class SchemeTransactionDetailAdmin(admin.ModelAdmin):
    list_display = [
        'scheme', 'transaction_type', 'transaction_mode_allowed',
        'min_amount', 'max_amount', 'effective_start_date', 'is_active'
    ]
    list_filter = [
        'is_active', 'transaction_type', 'transaction_mode_allowed',
        'frequency', 'effective_start_date'
    ]
    search_fields = ['scheme__scheme_bse_code', 'scheme__scheme_name']
    readonly_fields = ['created_at', 'updated_at']
    autocomplete_fields = ['scheme']
    date_hierarchy = 'effective_start_date'


@admin.register(NAV)
class NAVAdmin(admin.ModelAdmin):
    list_display = ['scheme', 'nav_date', 'nav_value', 'created_at']
    list_filter = ['nav_date', 'created_at']
    search_fields = ['scheme__scheme_bse_code', 'scheme__scheme_name']
    readonly_fields = ['created_at', 'updated_at']
    autocomplete_fields = ['scheme']
    date_hierarchy = 'nav_date'


@admin.register(Country)
class CountryAdmin(admin.ModelAdmin):
    list_display = ['country_code', 'country_name', 'calling_code', 'is_active']
    list_filter = ['is_active']
    search_fields = ['country_code', 'country_name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Bank)
class BankAdmin(admin.ModelAdmin):
    list_display = ['bank_code', 'bank_name', 'ifsc_prefix', 'is_active']
    list_filter = ['is_active']
    search_fields = ['bank_code', 'bank_name', 'ifsc_prefix']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(BankBranch)
class BankBranchAdmin(admin.ModelAdmin):
    list_display = [
        'ifsc_code', 'bank', 'branch_name', 'branch_city', 'is_active'
    ]
    list_filter = ['is_active', 'bank', 'branch_state', 'branch_city']
    search_fields = [
        'ifsc_code', 'branch_name', 'branch_city',
        'branch_address', 'micr_code'
    ]
    readonly_fields = ['created_at', 'updated_at']
    autocomplete_fields = ['bank', 'branch_country']


@admin.register(ErrorCode)
class ErrorCodeAdmin(admin.ModelAdmin):
    list_display = ['error_code', 'error_message_short', 'module', 'http_status_code', 'is_active']
    list_filter = ['is_active', 'module', 'http_status_code']
    search_fields = ['error_code', 'error_message']
    readonly_fields = ['created_at', 'updated_at']
    
    def error_message_short(self, obj):
        return obj.error_message[:100] + '...' if len(obj.error_message) > 100 else obj.error_message
    error_message_short.short_description = 'Error Message'


@admin.register(HolidayCalendar)
class HolidayCalendarAdmin(admin.ModelAdmin):
    list_display = ['holiday_date', 'holiday_name', 'holiday_type', 'is_active']
    list_filter = ['is_active', 'holiday_type', 'holiday_date']
    search_fields = ['holiday_name', 'description']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'holiday_date'


@admin.register(TaxCode)
class TaxCodeAdmin(admin.ModelAdmin):
    list_display = [
        'tax_code', 'tax_status', 'investor_type',
        'is_resident', 'is_minor', 'is_active'
    ]
    list_filter = ['is_active', 'investor_type', 'is_resident', 'is_minor']
    search_fields = ['tax_code', 'tax_status']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(OccupationCode)
class OccupationCodeAdmin(admin.ModelAdmin):
    list_display = ['occupation_code', 'occupation_name', 'is_active']
    list_filter = ['is_active']
    search_fields = ['occupation_code', 'occupation_name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(ThresholdConfiguration)
class ThresholdConfigurationAdmin(admin.ModelAdmin):
    list_display = [
        'threshold_type', 'threshold_amount', 'member',
        'scheme', 'effective_from', 'effective_to', 'is_active'
    ]
    list_filter = ['is_active', 'threshold_type', 'effective_from']
    search_fields = ['member__member_code', 'scheme__scheme_bse_code']
    readonly_fields = ['created_at', 'updated_at']
    autocomplete_fields = ['member', 'scheme']
    date_hierarchy = 'effective_from'


@admin.register(SystemConfiguration)
class SystemConfigurationAdmin(admin.ModelAdmin):
    list_display = ['config_key', 'config_value_short', 'config_type', 'is_active']
    list_filter = ['is_active', 'config_type']
    search_fields = ['config_key', 'config_value', 'description']
    readonly_fields = ['created_at', 'updated_at']
    
    def config_value_short(self, obj):
        return obj.config_value[:100] + '...' if len(obj.config_value) > 100 else obj.config_value
    config_value_short.short_description = 'Config Value'