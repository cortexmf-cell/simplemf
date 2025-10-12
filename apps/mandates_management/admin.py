from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.db.models import Count, Q
from django.utils import timezone
from .models import (
    Mandate, MandateBankAccount, MemberMandateInfo,
    MandateDetails, MandateAuditTrail, MandateSxPLink,
    MandateIdentifier
)


class MandateAuditTrailInline(admin.TabularInline):
    """Inline for mandate audit trail"""
    model = MandateAuditTrail
    extra = 0
    readonly_fields = ('event_status', 'message', 'user', 'when')
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


class MandateIdentifierInline(admin.TabularInline):
    """Inline for mandate identifiers"""
    model = MandateIdentifier
    extra = 0
    fields = ('identifier_type', 'file_name', 'file_size', 'created_at')
    readonly_fields = ('created_at',)


class MandateSxPLinkInline(admin.TabularInline):
    """Inline for mandate-SxP links"""
    model = MandateSxPLink
    extra = 0
    fields = ('sxp_registration', 'is_active', 'linked_at', 'delinked_at', 'delink_reason')
    readonly_fields = ('linked_at',)
    raw_id_fields = ('sxp_registration',)


@admin.register(Mandate)
class MandateAdmin(admin.ModelAdmin):
    """Admin for Mandate model"""

    list_display = (
        'id', 'exch_mandate_id', 'get_ucc_code', 'get_member_code',
        'mandate_type', 'status', 'amount', 'frequency',
        'is_verified', 'is_active', 'created_at'
    )

    list_filter = (
        'status', 'mandate_type', 'mandate_mode', 'frequency',
        'is_verified', 'is_active', 'request_type',
        'created_at', 'start_date', 'valid_till'
    )

    search_fields = (
        'exch_mandate_id', 'ucc__client_code', 'member__member_code',
        'member_mandate_info__member_mandate_id',
        'member_mandate_info__umrn_number'
    )

    readonly_fields = (
        'id', 'exch_mandate_id', 'created_at', 'updated_at',
        'get_mandate_status', 'get_linked_sxp_count'
    )

    raw_id_fields = ('member', 'ucc', 'investor_bank_account', 'member_mandate_info')

    fieldsets = (
        ('Identification', {
            'fields': ('id', 'exch_mandate_id', 'member', 'ucc', 'parent_client_code')
        }),
        ('Mandate Details', {
            'fields': (
                'mandate_type', 'mandate_mode', 'request_type',
                'frequency', 'debit_type'
            )
        }),
        ('Amount Information', {
            'fields': ('amount', 'currency')
        }),
        ('Date Information', {
            'fields': ('registration_date', 'start_date', 'valid_till')
        }),
        ('Bank Account', {
            'fields': ('investor_bank_account',)
        }),
        ('Member Info', {
            'fields': ('member_mandate_info',)
        }),
        ('Status', {
            'fields': (
                'status', 'is_verified', 'is_active',
                'man_2fa', 'man_2fa_action_at', 'get_mandate_status'
            )
        }),
        ('Cancellation Info', {
            'fields': ('cancelled_at', 'cancelled_by'),
            'classes': ('collapse',)
        }),
        ('Verification Info', {
            'fields': ('verified_on', 'verified_by_org'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    inlines = [MandateSxPLinkInline, MandateIdentifierInline, MandateAuditTrailInline]

    date_hierarchy = 'created_at'

    def get_ucc_code(self, obj):
        if obj.ucc:
            return format_html(
                '<a href="{}">{}</a>',
                reverse('admin:ucc_management_ucc_change', args=[obj.ucc.pk]),
                obj.ucc.client_code
            )
        return '-'

    get_ucc_code.short_description = 'UCC Code'
    get_ucc_code.admin_order_field = 'ucc__client_code'

    def get_member_code(self, obj):
        if obj.member:
            return obj.member.member_code
        return '-'

    get_member_code.short_description = 'Member Code'
    get_member_code.admin_order_field = 'member__member_code'

    def get_mandate_status(self, obj):
        status_colors = {
            'A': 'green',
            'C': 'red',
            'P': 'orange',
            'V': 'blue',
            'R': 'darkred',
            'I': 'gray'
        }
        color = status_colors.get(obj.status, 'black')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )

    get_mandate_status.short_description = 'Status Display'

    def get_linked_sxp_count(self, obj):
        count = obj.sxp_links.filter(is_active=True).count()
        if count > 0:
            return format_html(
                '<span style="color: green;">{} linked</span>',
                count
            )
        return format_html('<span style="color: gray;">No links</span>')

    get_linked_sxp_count.short_description = 'SxP Links'

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related(
            'member', 'ucc', 'investor_bank_account', 'member_mandate_info'
        ).annotate(
            sxp_link_count=Count('sxp_links', filter=Q(sxp_links__is_active=True))
        )

    actions = ['mark_as_verified', 'mark_as_active', 'cancel_mandates']

    def mark_as_verified(self, request, queryset):
        updated = queryset.update(is_verified=True, verified_on=timezone.now())
        self.message_user(request, f'{updated} mandate(s) marked as verified.')

    mark_as_verified.short_description = 'Mark selected mandates as verified'

    def mark_as_active(self, request, queryset):
        updated = queryset.filter(is_verified=True).update(
            status='A',
            is_active=True
        )
        self.message_user(request, f'{updated} mandate(s) marked as active.')

    mark_as_active.short_description = 'Mark selected mandates as active'

    def cancel_mandates(self, request, queryset):
        updated = queryset.update(
            status='C',
            is_active=False,
            cancelled_at=timezone.now(),
            cancelled_by=request.user.username
        )
        self.message_user(request, f'{updated} mandate(s) cancelled.')

    cancel_mandates.short_description = 'Cancel selected mandates'


@admin.register(MandateBankAccount)
class MandateBankAccountAdmin(admin.ModelAdmin):
    """Admin for MandateBankAccount model"""

    list_display = (
        'id', 'account_holder_name', 'account_number_masked',
        'ifsc_code', 'account_type', 'branch_name',
        'has_vpa', 'created_at'
    )

    list_filter = ('account_type', 'created_at')

    search_fields = (
        'account_holder_name', 'account_number',
        'ifsc_code', 'branch_name'
    )

    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('Account Information', {
            'fields': (
                'account_holder_name', 'ifsc_code',
                'account_number', 'account_type'
            )
        }),
        ('Branch Details', {
            'fields': ('branch_name', 'micr_code')
        }),
        ('UPI Details', {
            'fields': ('vpa',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def account_number_masked(self, obj):
        if obj.account_number:
            return f"****{obj.account_number[-4:]}"
        return '-'

    account_number_masked.short_description = 'Account Number'

    def has_vpa(self, obj):
        if obj.vpa and len(obj.vpa) > 0:
            return format_html('<span style="color: green;">✓</span>')
        return format_html('<span style="color: gray;">✗</span>')

    has_vpa.short_description = 'Has VPA'
    has_vpa.boolean = True


@admin.register(MemberMandateInfo)
class MemberMandateInfoAdmin(admin.ModelAdmin):
    """Admin for MemberMandateInfo model"""

    list_display = (
        'id', 'member_mandate_id', 'umrn_number',
        'utility_code', 'sponsor_code',
        'mandate_status_date', 'created_at'
    )

    list_filter = ('mandate_status_date', 'created_at')

    search_fields = (
        'member_mandate_id', 'umrn_number',
        'utility_code', 'sponsor_code'
    )

    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('Mandate Information', {
            'fields': ('member_mandate_id', 'umrn_number')
        }),
        ('Codes', {
            'fields': ('utility_code', 'sponsor_code')
        }),
        ('Status', {
            'fields': ('mandate_status_date',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(MandateDetails)
class MandateDetailsAdmin(admin.ModelAdmin):
    """Admin for MandateDetails model"""

    list_display = (
        'id', 'get_mandate_id', 'client_name',
        'field1', 'blod_id', 'created_at'
    )

    list_filter = ('created_at',)

    search_fields = ('client_name', 'field1', 'blod_id')

    readonly_fields = ('created_at', 'updated_at')

    raw_id_fields = ('mandate',)

    fieldsets = (
        ('Mandate Link', {
            'fields': ('mandate',)
        }),
        ('Details', {
            'fields': ('client_name', 'field1', 'blod_id')
        }),
        ('Member Details', {
            'fields': ('mem_details',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_mandate_id(self, obj):
        if obj.mandate:
            return format_html(
                '<a href="{}">{}</a>',
                reverse('admin:starmf_mandate_change', args=[obj.mandate.pk]),
                obj.mandate.exch_mandate_id or obj.mandate.id
            )
        return '-'

    get_mandate_id.short_description = 'Mandate'


@admin.register(MandateAuditTrail)
class MandateAuditTrailAdmin(admin.ModelAdmin):
    """Admin for MandateAuditTrail model"""

    list_display = (
        'id', 'get_mandate_id', 'event_status',
        'message_truncated', 'user', 'when'
    )

    list_filter = ('event_status', 'when')

    search_fields = (
        'mandate__exch_mandate_id', 'event_status',
        'message', 'user'
    )

    readonly_fields = ('mandate', 'event_status', 'message', 'user', 'when')

    raw_id_fields = ('mandate',)

    date_hierarchy = 'when'

    def get_mandate_id(self, obj):
        if obj.mandate:
            return format_html(
                '<a href="{}">{}</a>',
                reverse('admin:starmf_mandate_change', args=[obj.mandate.pk]),
                obj.mandate.exch_mandate_id or obj.mandate.id
            )
        return '-'

    get_mandate_id.short_description = 'Mandate'
    get_mandate_id.admin_order_field = 'mandate__exch_mandate_id'

    def message_truncated(self, obj):
        if len(obj.message) > 50:
            return f"{obj.message[:50]}..."
        return obj.message

    message_truncated.short_description = 'Message'

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(MandateSxPLink)
class MandateSxPLinkAdmin(admin.ModelAdmin):
    """Admin for MandateSxPLink model"""

    list_display = (
        'id', 'get_mandate_id', 'get_sxp_reg_number',
        'is_active', 'linked_at', 'delinked_at',
        'delink_reason_truncated'
    )

    list_filter = ('is_active', 'linked_at', 'delinked_at')

    search_fields = (
        'mandate__exch_mandate_id',
        'sxp_registration__registration_number',
        'delink_reason'
    )

    readonly_fields = ('linked_at', 'created_at', 'updated_at')

    raw_id_fields = ('mandate', 'sxp_registration')

    fieldsets = (
        ('Link Information', {
            'fields': ('mandate', 'sxp_registration')
        }),
        ('Status', {
            'fields': ('is_active', 'linked_at', 'delinked_at', 'delink_reason')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    date_hierarchy = 'linked_at'

    def get_mandate_id(self, obj):
        if obj.mandate:
            return format_html(
                '<a href="{}">{}</a>',
                reverse('admin:starmf_mandate_change', args=[obj.mandate.pk]),
                obj.mandate.exch_mandate_id or obj.mandate.id
            )
        return '-'

    get_mandate_id.short_description = 'Mandate'

    def get_sxp_reg_number(self, obj):
        if obj.sxp_registration:
            return format_html(
                '<a href="{}">{}</a>',
                reverse('admin:starmf_sxpregistration_change', args=[obj.sxp_registration.pk]),
                obj.sxp_registration.registration_number
            )
        return '-'

    get_sxp_reg_number.short_description = 'SxP Registration'

    def delink_reason_truncated(self, obj):
        if obj.delink_reason and len(obj.delink_reason) > 30:
            return f"{obj.delink_reason[:30]}..."
        return obj.delink_reason or '-'

    delink_reason_truncated.short_description = 'Delink Reason'

    actions = ['activate_links', 'deactivate_links']

    def activate_links(self, request, queryset):
        updated = queryset.filter(is_active=False).update(
            is_active=True,
            delinked_at=None,
            delink_reason=''
        )
        self.message_user(request, f'{updated} link(s) activated.')

    activate_links.short_description = 'Activate selected links'

    def deactivate_links(self, request, queryset):
        from django.utils import timezone
        updated = queryset.filter(is_active=True).update(
            is_active=False,
            delinked_at=timezone.now(),
            delink_reason='Deactivated by admin'
        )
        self.message_user(request, f'{updated} link(s) deactivated.')

    deactivate_links.short_description = 'Deactivate selected links'


@admin.register(MandateIdentifier)
class MandateIdentifierAdmin(admin.ModelAdmin):
    """Admin for MandateIdentifier model"""

    list_display = (
        'id', 'get_mandate_id', 'identifier_type',
        'file_name', 'file_size_formatted', 'created_at'
    )

    list_filter = ('identifier_type', 'created_at')

    search_fields = (
        'mandate__exch_mandate_id', 'file_name'
    )

    readonly_fields = ('created_at', 'updated_at')

    raw_id_fields = ('mandate',)

    fieldsets = (
        ('Mandate Link', {
            'fields': ('mandate',)
        }),
        ('Identifier Information', {
            'fields': ('identifier_type', 'file_name', 'file_size')
        }),
        ('File Content', {
            'fields': ('file_blob',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_mandate_id(self, obj):
        if obj.mandate:
            return format_html(
                '<a href="{}">{}</a>',
                reverse('admin:starmf_mandate_change', args=[obj.mandate.pk]),
                obj.mandate.exch_mandate_id or obj.mandate.id
            )
        return '-'

    get_mandate_id.short_description = 'Mandate'

    def file_size_formatted(self, obj):
        if obj.file_size:
            if obj.file_size < 1024:
                return f"{obj.file_size} B"
            elif obj.file_size < 1024 * 1024:
                return f"{obj.file_size / 1024:.1f} KB"
            else:
                return f"{obj.file_size / (1024 * 1024):.1f} MB"
        return '-'

    file_size_formatted.short_description = 'File Size'
