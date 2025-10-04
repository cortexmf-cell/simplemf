# sxp/admin.py

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse

from .models import (
    SxP, SxPSpecialProduct, SxPHolder, SxPTopup,
    SxPPause, SxPCancel, SxPHistory, SxPMemberDetails
)


class SxPSpecialProductInline(admin.StackedInline):
    model = SxPSpecialProduct
    extra = 0
    fields = (
        'special_prod_type', 'special_prod_name',
        'target_scheme', 'target_amt',
        'goal_type', 'goal_amt', 'sip_tenure'
    )


class SxPHolderInline(admin.TabularInline):
    model = SxPHolder
    extra = 0
    fields = ('holder',)
    readonly_fields = ('holder',)


class SxPMemberDetailsInline(admin.StackedInline):
    model = SxPMemberDetails
    extra = 0
    fields = (
        'euin', 'euin_flag', 'mem_type', 'partner_id',
        'sub_br_arn', 'sub_br_code', 'broker_code'
    )


@admin.register(SxP)
class SxPAdmin(admin.ModelAdmin):
    list_display = (
        'reg_no', 'sxp_type', 'member_link', 'investor_link',
        'src_scheme', 'amount', 'freq', 'status_badge',
        'start_date', 'next_due_date', 'created_at'
    )

    list_filter = (
        'sxp_type', 'status', 'freq', 'phys_or_demat',
        'is_nomination_opted', 'kyc_passed', 'start_date', 'created_at'
    )

    search_fields = (
        'reg_no', 'mem_sxp_ref_id', 'src_scheme', 'dest_scheme',
        'investor__client_code', 'member__member_id', 'email', 'mobnum'
    )

    readonly_fields = (
        'id', 'reg_no', 'created_at', 'updated_at',
        'remaining_installments', 'completion_percentage'
    )

    fieldsets = (
        ('Basic Information', {
            'fields': (
                'id', 'reg_no', 'sxp_type', 'mem_sxp_ref_id',
                'investor', 'member', 'parent_client_code'
            )
        }),
        ('Scheme Information', {
            'fields': (
                'src_scheme', 'dest_scheme', 'amc_code',
                'src_folio', 'dest_folio', 'is_fresh'
            )
        }),
        ('Financial Information', {
            'fields': (
                'amount', 'cur', 'is_units', 'all_units',
                'brokerage', 'payment_ref_id'
            )
        }),
        ('Schedule Information', {
            'fields': (
                'start_date', 'end_date', 'ninstallments',
                'freq', 'txn_date', 'first_order_today'
            )
        }),
        ('Account Information', {
            'fields': (
                'phys_or_demat', 'depository_acct', 'bank_acct',
                'exch_mandate_id', 'dpc'
            )
        }),
        ('Contact Information', {
            'fields': ('email', 'mobnum')
        }),
        ('Nomination Information', {
            'fields': (
                'is_nomination_opted', 'nomination_auth_mode', 'nominee_soa'
            )
        }),
        ('Status Information', {
            'fields': ('status', 'kyc_passed')
        }),
        ('Execution Tracking', {
            'fields': (
                'next_due_date', 'previous_paid_date',
                'n_installment_paid', 'total_amt_paid',
                'remaining_installments', 'completion_percentage'
            )
        }),
        ('Pause Information', {
            'fields': (
                'npauses', 'paused_from', 'paused_till',
                'next_schedule_at', 'npayments_missed'
            )
        }),
        ('Additional Information', {
            'fields': ('remark', 'invalidated_at', 'invalidate_reason')
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at')
        }),
    )

    inlines = [SxPSpecialProductInline, SxPHolderInline, SxPMemberDetailsInline]

    def member_link(self, obj):
        if obj.member:
            url = reverse('admin:ucc_member_change', args=[obj.member.pk])
            return format_html('<a href="{}">{}</a>', url, obj.member.member_id)
        return '-'

    member_link.short_description = 'Member'

    def investor_link(self, obj):
        if obj.investor:
            url = reverse('admin:ucc_investor_change', args=[obj.investor.pk])
            return format_html('<a href="{}">{}</a>', url, obj.investor.client_code)
        return '-'

    investor_link.short_description = 'Investor'

    def status_badge(self, obj):
        colors = {
            'active': 'green',
            'inactive': 'orange',
            'paused': 'blue',
            'cancelled': 'red',
            'autocancelled': 'red',
            'matured': 'purple',
            'invalidated': 'gray'
        }
        color = colors.get(obj.status, 'black')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color, obj.get_status_display()
        )

    status_badge.short_description = 'Status'

    def remaining_installments(self, obj):
        return obj.remaining_installments

    remaining_installments.short_description = 'Remaining'

    def completion_percentage(self, obj):
        percentage = obj.completion_percentage
        return f"{percentage:.1f}%" if percentage else "N/A"

    completion_percentage.short_description = 'Completion %'

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'member', 'investor', 'depository_acct', 'bank_acct'
        ).prefetch_related('holders', 'special_product')


@admin.register(SxPSpecialProduct)
class SxPSpecialProductAdmin(admin.ModelAdmin):
    list_display = (
        'sxp', 'special_prod_type', 'special_prod_name',
        'target_scheme', 'target_amt', 'goal_type'
    )
    list_filter = ('special_prod_type', 'goal_type')
    search_fields = ('special_prod_name', 'target_scheme', 'sxp__reg_no')
    readonly_fields = ('sxp',)


@admin.register(SxPTopup)
class SxPTopupAdmin(admin.ModelAdmin):
    list_display = ('id', 'sxp_link', 'amount', 'freq', 'start_date', 'status', 'created_at')
    list_filter = ('freq', 'status', 'created_at')
    search_fields = ('sxp__reg_no', 'mem_sxp_ref_id', 'payment_ref_id')
    readonly_fields = ('id', 'created_at', 'updated_at')

    def sxp_link(self, obj):
        if obj.sxp:
            url = reverse('admin:sxp_sxp_change', args=[obj.sxp.pk])
            return format_html('<a href="{}">{}</a>', url, obj.sxp.reg_no)
        return '-'

    sxp_link.short_description = 'SxP'


@admin.register(SxPPause)
class SxPPauseAdmin(admin.ModelAdmin):
    list_display = ('id', 'sxp_link', 'ninstallments', 'paused_from', 'paused_till', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('sxp__reg_no', 'reason')
    readonly_fields = ('id', 'created_at', 'completed_at')

    def sxp_link(self, obj):
        if obj.sxp:
            url = reverse('admin:sxp_sxp_change', args=[obj.sxp.pk])
            return format_html('<a href="{}">{}</a>', url, obj.sxp.reg_no)
        return '-'

    sxp_link.short_description = 'SxP'


@admin.register(SxPCancel)
class SxPCancelAdmin(admin.ModelAdmin):
    list_display = ('id', 'sxp_link', 'reason_display', 'cancelled_by', 'cancelled_at')
    list_filter = ('reason_cd', 'cancelled_at')
    search_fields = ('sxp__reg_no', 'cancelled_by', 'reason_cd_msg')
    readonly_fields = ('id', 'cancelled_at')

    def sxp_link(self, obj):
        if obj.sxp:
            url = reverse('admin:sxp_sxp_change', args=[obj.sxp.pk])
            return format_html('<a href="{}">{}</a>', url, obj.sxp.reg_no)
        return '-'

    sxp_link.short_description = 'SxP'

    def reason_display(self, obj):
        reason = obj.get_reason_cd_display()
        if obj.reason_cd_msg:
            return f"{reason}: {obj.reason_cd_msg[:50]}..."
        return reason

    reason_display.short_description = 'Reason'


@admin.register(SxPHistory)
class SxPHistoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'sxp_link', 'txn_type', 'amount', 'status', 'date', 'order_id', 'created_at')
    list_filter = ('txn_type', 'status', 'date', 'created_at')
    search_fields = ('sxp__reg_no', 'order_id', 'mem_ord_ref_id', 'src_scheme', 'ucc', 'regst_no')
    readonly_fields = ('id', 'created_at')

    def sxp_link(self, obj):
        if obj.sxp:
            url = reverse('admin:sxp_sxp_change', args=[obj.sxp.pk])
            return format_html('<a href="{}">{}</a>', url, obj.sxp.reg_no)
        return '-'

    sxp_link.short_description = 'SxP'

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('sxp')


@admin.register(SxPHolder)
class SxPHolderAdmin(admin.ModelAdmin):
    list_display = ('sxp_link', 'holder_rank', 'holder_email', 'holder_mobile')
    list_filter = ('holder__holder_rank',)
    search_fields = ('sxp__reg_no', 'holder__email', 'holder__mobnum')

    def sxp_link(self, obj):
        if obj.sxp:
            url = reverse('admin:sxp_sxp_change', args=[obj.sxp.pk])
            return format_html('<a href="{}">{}</a>', url, obj.sxp.reg_no)
        return '-'

    sxp_link.short_description = 'SxP'

    def holder_rank(self, obj):
        return obj.holder.holder_rank if obj.holder else '-'

    holder_rank.short_description = 'Rank'

    def holder_email(self, obj):
        return obj.holder.email if obj.holder else '-'

    holder_email.short_description = 'Email'

    def holder_mobile(self, obj):
        return obj.holder.mobnum if obj.holder else '-'

    holder_mobile.short_description = 'Mobile'


@admin.register(SxPMemberDetails)
class SxPMemberDetailsAdmin(admin.ModelAdmin):
    list_display = ('sxp_link', 'euin', 'euin_flag', 'mem_type', 'partner_id', 'sub_br_code')
    list_filter = ('euin_flag', 'mem_type')
    search_fields = ('sxp__reg_no', 'euin', 'partner_id', 'sub_br_arn', 'sub_br_code', 'broker_code')

    def sxp_link(self, obj):
        if obj.sxp:
            url = reverse('admin:sxp_sxp_change', args=[obj.sxp.pk])
            return format_html('<a href="{}">{}</a>', url, obj.sxp.reg_no)
        return '-'

    sxp_link.short_description = 'SxP'
