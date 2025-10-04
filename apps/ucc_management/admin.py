"""
Django Admin configuration for UCC Module
Provides comprehensive admin interface for UCC management
"""

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import (
    Member, UCC, Person, Address, Contact, Identifier, Holder, HolderIdentifier,
    BankAccount, BankAccountIdentifier, Depository, DepositoryIdentifier,
    Nomination, NominationIdentifier, Guardian, GuardianIdentifier,
    UCCAddress, FATCA, UCCIdentifier, AOF, AOFRIA
)


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ('member_id', 'broker_code', 'subbr_code', 'euin_flag', 'created_at')
    list_filter = ('euin_flag', 'created_at')
    search_fields = ('member_id', 'broker_code', 'subbr_code', 'subbr_arn')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Basic Information', {
            'fields': ('member_id', 'broker_code')
        }),
        ('Sub Broker Details', {
            'fields': ('subbr_code', 'subbr_arn'),
            'classes': ('collapse',)
        }),
        ('EUIN Details', {
            'fields': ('euin', 'euin_flag'),
            'classes': ('collapse',)
        }),
        ('Partner Information', {
            'fields': ('partner_id',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


class HolderInline(admin.StackedInline):
    model = Holder
    extra = 0
    max_num = 3
    fields = ('holder_rank', 'person', 'contact', 'occ_code', 'auth_mode',
              'is_pan_exempt', 'pan_exempt_category', 'kyc_type', 'ckyc_number')


class BankAccountInline(admin.TabularInline):
    model = BankAccount
    extra = 0
    max_num = 5
    fields = ('ifsc_code', 'bank_acc_num', 'bank_acc_type', 'account_owner', 'bank_name')


class DepositoryInline(admin.TabularInline):
    model = Depository
    extra = 0
    max_num = 5
    fields = ('depository_code', 'dp_id', 'client_id', 'cmbp_id', 'bank_account', 'is_default')


class UCCAddressInline(admin.TabularInline):
    model = UCCAddress
    extra = 0
    max_num = 2
    fields = ('address_type', 'address')


@admin.register(UCC)
class UCCAdmin(admin.ModelAdmin):
    list_display = ('client_code', 'member', 'holding_nature', 'tax_status', 'status',
                    'is_client_physical', 'is_client_demat', 'created_at')
    list_filter = ('status', 'holding_nature', 'tax_status', 'is_client_physical',
                   'is_client_demat', 'is_nomination_opted', 'created_at')
    search_fields = ('client_code', 'member__member_id', 'parent_client_code')
    readonly_fields = ('uuid', 'created_at', 'updated_at')
    inlines = [HolderInline, BankAccountInline, DepositoryInline, UCCAddressInline]

    fieldsets = (
        ('Basic Information', {
            'fields': ('uuid', 'member', 'client_code', 'parent_client_code', 'is_multi_ucc')
        }),
        ('UCC Configuration', {
            'fields': ('holding_nature', 'tax_status', 'tax_code', 'rdmp_idcw_pay_mode')
        }),
        ('Client Preferences', {
            'fields': ('is_client_physical', 'is_client_demat', 'comm_mode', 'onboarding')
        }),
        ('Nomination Details', {
            'fields': ('is_nomination_opted', 'nomination_auth_mode', 'nominee_soa'),
            'classes': ('collapse',)
        }),
        ('PMS Details', {
            'fields': ('pms_client', 'pms_code'),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('status',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('member')


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'dob', 'gender', 'created_at')
    list_filter = ('gender', 'created_at')
    search_fields = ('first_name', 'last_name', 'middle_name')
    readonly_fields = ('created_at', 'updated_at', 'full_name')

    fieldsets = (
        ('Name Details', {
            'fields': ('first_name', 'middle_name', 'last_name', 'full_name')
        }),
        ('Personal Information', {
            'fields': ('dob', 'gender')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ('address_line_1', 'city', 'state', 'country', 'postalcode')
    list_filter = ('state', 'country', 'created_at')
    search_fields = ('address_line_1', 'city', 'state', 'postalcode')
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('Address Details', {
            'fields': ('address_line_1', 'address_line_2', 'address_line_3')
        }),
        ('Location', {
            'fields': ('city', 'state', 'country', 'postalcode')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ('email_address', 'contact_number', 'contact_type', 'created_at')
    list_filter = ('contact_type', 'whose_contact_number', 'whose_email_address', 'created_at')
    search_fields = ('email_address', 'contact_number')
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('Contact Information', {
            'fields': ('email_address', 'whose_email_address')
        }),
        ('Phone Details', {
            'fields': ('contact_number', 'country_code', 'extension', 'whose_contact_number')
        }),
        ('Additional Information', {
            'fields': ('contact_type', 'fax_no'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(Identifier)
class IdentifierAdmin(admin.ModelAdmin):
    list_display = ('identifier_type', 'identifier_number', 'issue_date', 'expiry_date', 'file_name')
    list_filter = ('identifier_type', 'issue_date', 'expiry_date', 'created_at')
    search_fields = ('identifier_number', 'file_name')
    readonly_fields = ('created_at', 'updated_at', 'file_preview')

    fieldsets = (
        ('Identifier Details', {
            'fields': ('identifier_type', 'identifier_number')
        }),
        ('Validity', {
            'fields': ('issue_date', 'expiry_date')
        }),
        ('File Information', {
            'fields': ('file_name', 'file_size', 'file_preview'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def file_preview(self, obj):
        if obj.file_blob:
            return format_html(
                '<div style="max-width: 200px; overflow: hidden;">File uploaded (Base64 encoded)</div>'
            )
        return 'No file'

    file_preview.short_description = 'File Preview'


class HolderIdentifierInline(admin.TabularInline):
    model = HolderIdentifier
    extra = 0
    fields = ('identifier',)


@admin.register(Holder)
class HolderAdmin(admin.ModelAdmin):
    list_display = ('ucc', 'holder_rank', 'person', 'occ_code', 'kyc_type', 'is_pan_exempt')
    list_filter = ('holder_rank', 'occ_code', 'kyc_type', 'is_pan_exempt', 'auth_mode', 'created_at')
    search_fields = ('ucc__client_code', 'person__first_name', 'person__last_name', 'ckyc_number')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [HolderIdentifierInline]

    fieldsets = (
        ('Basic Information', {
            'fields': ('ucc', 'holder_rank', 'person', 'contact')
        }),
        ('Professional Details', {
            'fields': ('occ_code', 'auth_mode')
        }),
        ('PAN Information', {
            'fields': ('is_pan_exempt', 'pan_exempt_category')
        }),
        ('KYC Details', {
            'fields': ('kyc_type', 'ckyc_number')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('ucc', 'person', 'contact')


class BankAccountIdentifierInline(admin.TabularInline):
    model = BankAccountIdentifier
    extra = 0
    fields = ('identifier',)


@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    list_display = ('ucc', 'bank_acc_num', 'ifsc_code', 'bank_acc_type', 'account_owner', 'bank_name')
    list_filter = ('bank_acc_type', 'account_owner', 'created_at')
    search_fields = ('bank_acc_num', 'ifsc_code', 'bank_name', 'ucc__client_code')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [BankAccountIdentifierInline]

    fieldsets = (
        ('Account Information', {
            'fields': ('ucc', 'bank_acc_num', 'ifsc_code', 'bank_acc_type')
        }),
        ('Ownership', {
            'fields': ('account_owner', 'bank_name')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('ucc')


class DepositoryIdentifierInline(admin.TabularInline):
    model = DepositoryIdentifier
    extra = 0
    fields = ('identifier',)


@admin.register(Depository)
class DepositoryAdmin(admin.ModelAdmin):
    list_display = ('ucc', 'depository_code', 'dp_id', 'client_id', 'bank_account', 'is_default')
    list_filter = ('depository_code', 'is_default', 'account_owner', 'created_at')
    search_fields = ('dp_id', 'client_id', 'cmbp_id', 'ucc__client_code')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [DepositoryIdentifierInline]

    fieldsets = (
        ('Depository Information', {
            'fields': ('ucc', 'depository_code', 'dp_id', 'client_id', 'cmbp_id')
        }),
        ('Linked Details', {
            'fields': ('bank_account', 'account_owner', 'is_default')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('ucc', 'bank_account')


class NominationIdentifierInline(admin.TabularInline):
    model = NominationIdentifier
    extra = 0
    fields = ('identifier',)


class GuardianInline(admin.StackedInline):
    model = Guardian
    extra = 0
    fields = ('person', 'is_pan_exempt', 'pan_exempt_category')


@admin.register(Nomination)
class NominationAdmin(admin.ModelAdmin):
    list_display = ('holder', 'person', 'nomination_percent', 'nomination_relation', 'is_minor')
    list_filter = ('nomination_relation', 'is_minor', 'is_pan_exempt', 'created_at')
    search_fields = ('holder__ucc__client_code', 'person__first_name', 'person__last_name')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [NominationIdentifierInline, GuardianInline]

    fieldsets = (
        ('Basic Information', {
            'fields': ('holder', 'person', 'address', 'contact')
        }),
        ('Nomination Details', {
            'fields': ('nomination_percent', 'nomination_relation')
        }),
        ('Status', {
            'fields': ('is_pan_exempt', 'is_minor')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'holder__ucc', 'person', 'address', 'contact'
        )


class GuardianIdentifierInline(admin.TabularInline):
    model = GuardianIdentifier
    extra = 0
    fields = ('identifier',)


@admin.register(Guardian)
class GuardianAdmin(admin.ModelAdmin):
    list_display = ('nomination', 'person', 'is_pan_exempt', 'pan_exempt_category')
    list_filter = ('is_pan_exempt', 'pan_exempt_category', 'created_at')
    search_fields = ('nomination__holder__ucc__client_code', 'person__first_name', 'person__last_name')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [GuardianIdentifierInline]

    fieldsets = (
        ('Basic Information', {
            'fields': ('nomination', 'person')
        }),
        ('PAN Information', {
            'fields': ('is_pan_exempt', 'pan_exempt_category')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'nomination__holder__ucc', 'person'
        )


@admin.register(UCCAddress)
class UCCAddressAdmin(admin.ModelAdmin):
    list_display = ('ucc', 'address_type', 'address')
    list_filter = ('address_type', 'created_at')
    search_fields = ('ucc__client_code', 'address__city', 'address__state')
    readonly_fields = ('created_at',)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('ucc', 'address')


@admin.register(FATCA)
class FATCAAdmin(admin.ModelAdmin):
    list_display = ('holder', 'client_name', 'investor_type', 'tax_status', 'country_of_birth')
    list_filter = ('investor_type', 'tax_status', 'country_of_birth', 'is_self_declared', 'created_at')
    search_fields = ('client_name', 'holder__ucc__client_code', 'place_of_birth')
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('Basic Information', {
            'fields': ('holder', 'client_name', 'investor_type')
        }),
        ('Birth Details', {
            'fields': ('place_of_birth', 'country_of_birth', 'dob')
        }),
        ('Family Information', {
            'fields': ('father_name', 'spouse_name'),
            'classes': ('collapse',)
        }),
        ('Professional Details', {
            'fields': ('address_type', 'occ_code', 'occ_type')
        }),
        ('Tax Information', {
            'fields': ('tax_status', 'exemption_code')
        }),
        ('Declaration', {
            'fields': ('is_self_declared', 'log_name'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('holder__ucc')


@admin.register(UCCIdentifier)
class UCCIdentifierAdmin(admin.ModelAdmin):
    list_display = ('ucc', 'identifier')
    list_filter = ('identifier__identifier_type', 'created_at')
    search_fields = ('ucc__client_code', 'identifier__identifier_number')
    readonly_fields = ('created_at',)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('ucc', 'identifier')


@admin.register(AOF)
class AOFAdmin(admin.ModelAdmin):
    list_display = ('ucc', 'is_aof_submitted', 'created_at')
    list_filter = ('is_aof_submitted', 'created_at')
    search_fields = ('ucc__client_code',)
    readonly_fields = ('created_at', 'updated_at')

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('ucc')


@admin.register(AOFRIA)
class AOFRIAAdmin(admin.ModelAdmin):
    list_display = ('ucc', 'is_aof_ria_submitted', 'created_at')
    list_filter = ('is_aof_ria_submitted', 'created_at')
    search_fields = ('ucc__client_code',)
    readonly_fields = ('created_at', 'updated_at')

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('ucc')


# Register remaining identifier linking models for reference
admin.site.register(HolderIdentifier)
admin.site.register(BankAccountIdentifier)
admin.site.register(DepositoryIdentifier)
admin.site.register(NominationIdentifier)
admin.site.register(GuardianIdentifier)