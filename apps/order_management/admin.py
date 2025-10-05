# orders/admin.py
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.db.models import Sum, Count
from django.utils import timezone
from .models import (
    Order, OrderMemberDetails, OrderHolder, OrderNomination,
    OrderSourceInfo, AllotmentDetails, RedemptionDetails,
    RefundDetails, RefundHistory, OrderHistory, RejectionReason,
    SpecialProduct, OrderType, OrderPhysOrDemat, OrderStatus, OrderSource,
    OrderListStatus, OrderLifecycleStatus
)


class OrderMemberDetailsInline(admin.StackedInline):
    model = OrderMemberDetails
    can_delete = False
    verbose_name_plural = 'Member Details'


class OrderHolderInline(admin.TabularInline):
    model = OrderHolder
    extra = 1


class OrderNominationInline(admin.TabularInline):
    model = OrderNomination
    extra = 1


class OrderSourceInfoInline(admin.StackedInline):
    model = OrderSourceInfo
    can_delete = False
    verbose_name_plural = 'Source Info'


class AllotmentDetailsInline(admin.StackedInline):
    model = AllotmentDetails
    can_delete = False
    verbose_name_plural = 'Allotment Details'


class RedemptionDetailsInline(admin.StackedInline):
    model = RedemptionDetails
    can_delete = False
    verbose_name_plural = 'Redemption Details'


class RefundDetailsInline(admin.StackedInline):
    model = RefundDetails
    can_delete = False
    verbose_name_plural = 'Refund Details'


class OrderHistoryInline(admin.TabularInline):
    model = OrderHistory
    extra = 0
    readonly_fields = ('event_status', 'msg', 'when', 'user')


class RefundHistoryInline(admin.TabularInline):
    model = RefundHistory
    extra = 0
    readonly_fields = ('refund_release_date', 'refund_status', 'refund_utr', 'reversal_date', 'reversal_utr')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('mem_ord_ref_id', 'member', 'investor', 'scheme', 'amount', 'get_type_display', 'get_status_display', 
                   'created_at', 'is_active', 'get_phys_or_demat_display')
    list_filter = ('status', 'type', 'created_at', 'member', 'is_active', 'phys_or_demat', 'src')
    search_fields = ('mem_ord_ref_id', 'investor__name', 'scheme', 'exch_order_id', 'payment_ref_id')
    readonly_fields = ('exch_order_id', 'tracker_id', 'created_at', 'updated_at', 'order_added_at', 'placed_at')
    
    inlines = [
        OrderMemberDetailsInline,
        OrderHolderInline,
        OrderNominationInline,
        OrderSourceInfoInline,
        AllotmentDetailsInline,
        RedemptionDetailsInline,
        RefundDetailsInline,
        OrderHistoryInline,
    ]

    def get_readonly_fields(self, request, obj=None):
        if obj:  # Editing an existing object
            return self.readonly_fields + ('member', 'investor', 'type', 'src')
        return self.readonly_fields
    
    fieldsets = (
        ('Order Information', {
            'fields': (
                'mem_ord_ref_id', 'exch_order_id', 'tracker_id', 'member', 'investor',
                'parent_client_code', 'type', 'src', 'reg_no'
            )
        }),
        ('Scheme Details', {
            'fields': (
                'scheme', 'amount', 'cur', 'is_units', 'all_units', 'folio',
                'is_fresh', 'phys_or_demat'
            )
        }),
        ('Switch Order Details', {
            'fields': ('dest_folio', 'dest_scheme'),
            'classes': ('collapse',)
        }),
        ('Payment Information', {
            'fields': (
                'payment_ref_id', 'bank_rcpt_id', 'payment_aggr_code',
                'pg_ref_no', 'bank_acct', 'depository_acct'
            )
        }),
        ('Settlement Details', {
            'fields': (
                'settlement_no', 'settlement_date', 'settlement_type',
                'fund_receipt_date'
            ),
            'classes': ('collapse',)
        }),
        ('RTA Information', {
            'fields': (
                'rta_txn_no', 'rta_remark', 'rta_resp_at', 'rta_resp'
            ),
            'classes': ('collapse',)
        }),
        ('Contact Details', {
            'fields': ('email', 'mobnum')
        }),
        ('Mandate and KYC', {
            'fields': ('exch_mandate_id', 'kyc_passed')
        }),
        ('Nomination Details', {
            'fields': (
                'is_nomination_opted', 'nomination_auth_mode', 'nominee_soa'
            )
        }),
        ('Status and Lifecycle', {
            'fields': (
                'status', 'expires_at', 'is_active', 'threshold_isapproved',
                'threshold_rejected_by', 'threshold_rejected_at'
            )
        }),
        ('Timestamps', {
            'fields': (
                'created_at', 'updated_at', 'order_added_at', 'placed_at',
                'manually_updated_at', 'manually_updated_by'
            ),
            'classes': ('collapse',)
        }),
    )

    def get_type_display(self, obj):
        return dict(OrderType.choices)[obj.type]
    get_type_display.short_description = 'Type'
    
    def get_status_display(self, obj):
        return dict(OrderLifecycleStatus.choices)[obj.status]
    get_status_display.short_description = 'Status'
    
    def get_phys_or_demat_display(self, obj):
        return dict(OrderPhysOrDemat.choices)[obj.phys_or_demat]
    get_phys_or_demat_display.short_description = 'Mode'
    fieldsets = (
        (None, {
            'fields': ('mem_ord_ref_id', 'member', 'investor', 'parent_client_code')
        }),
        ('Order Details', {
            'fields': ('type', 'src', 'scheme', 'amount', 'is_units', 'all_units', 'folio', 'is_fresh', 'phys_or_demat')
        }),
        ('Switch Details', {
            'fields': ('dest_folio', 'dest_scheme'),
            'classes': ('collapse',)
        }),
        ('Payment & Accounts', {
            'fields': ('payment_ref_id', 'bank_acct', 'depository_acct')
        }),
        ('Status & Lifecycle', {
            'fields': ('status', 'expires_at')
        }),
    )


@admin.register(RejectionReason)
class RejectionReasonAdmin(admin.ModelAdmin):
    list_display = ('order', 'by', 'reason')
    search_fields = ('order__mem_ord_ref_id', 'by', 'reason')
    list_filter = ('by',)


@admin.register(OrderHistory)
class OrderHistoryAdmin(admin.ModelAdmin):
    list_display = ('order', 'event_status', 'msg', 'when', 'user')
    list_filter = ('event_status', 'when', 'user')
    search_fields = ('order__mem_ord_ref_id', 'msg', 'user')
    readonly_fields = ('order', 'event_status', 'msg', 'when', 'user')
    ordering = ('-when',)

@admin.register(SpecialProduct)
class SpecialProductAdmin(admin.ModelAdmin):
    list_display = ('order', 'special_prod_type', 'special_prod_name', 'target_scheme', 'target_amt', 'goal_type', 'goal_amt')
    list_filter = ('special_prod_type', 'goal_type')
    search_fields = ('order__mem_ord_ref_id', 'special_prod_name', 'target_scheme')
    fieldsets = (
        (None, {
            'fields': ('order', 'special_prod_type', 'special_prod_name')
        }),
        ('Target Details', {
            'fields': ('target_scheme', 'target_amt')
        }),
        ('Goal Information', {
            'fields': ('goal_type', 'goal_amt')
        })
    )


# Register remaining models
@admin.register(OrderMemberDetails)
class OrderMemberDetailsAdmin(admin.ModelAdmin):
    list_display = ('order', 'euin', 'euin_flag', 'broker_code', 'sub_br_code', 'sub_br_arn', 'partner_id', 'mem_type')
    list_filter = ('euin_flag', 'mem_type')
    search_fields = ('order__mem_ord_ref_id', 'euin', 'broker_code', 'partner_id')


@admin.register(OrderHolder)
class OrderHolderAdmin(admin.ModelAdmin):
    list_display = ('order', 'holder_rank', 'email', 'mobnum')
    list_filter = ('holder_rank',)
    search_fields = ('order__mem_ord_ref_id', 'email', 'mobnum')


@admin.register(OrderNomination)
class OrderNominationAdmin(admin.ModelAdmin):
    list_display = ('order', 'nominee_rank', 'first_name', 'last_name', 'nomination_percent', 'is_minor')
    list_filter = ('nominee_rank', 'is_minor')
    search_fields = ('order__mem_ord_ref_id', 'first_name', 'last_name', 'email_address')
    fieldsets = (
        ('Basic Information', {
            'fields': ('order', 'nominee_rank', 'nomination_percent', 'nomination_relation')
        }),
        ('Personal Details', {
            'fields': ('first_name', 'middle_name', 'last_name', 'dob', 'email_address', 'contact_number')
        }),
        ('Address', {
            'fields': ('address_line_1', 'address_line_2', 'address_line_3', 'city', 'state', 'country', 'postalcode')
        }),
        ('Guardian Details', {
            'fields': ('is_minor', 'guardian_first_name', 'guardian_middle_name', 'guardian_last_name', 'guardian_dob'),
            'classes': ('collapse',)
        }),
    )


@admin.register(OrderSourceInfo)
class OrderSourceInfoAdmin(admin.ModelAdmin):
    list_display = ('order', 'src_isin', 'src_sch_rta_code', 'sip_fq')
    search_fields = ('order__mem_ord_ref_id', 'src_isin', 'src_sch_rta_code')


@admin.register(AllotmentDetails)
class AllotmentDetailsAdmin(admin.ModelAdmin):
    list_display = ('order', 'allotment_date', 'allotment_units', 'allotment_amount', 'allotment_nav', 'folio')
    list_filter = ('allotment_date', 'allotment_partial_full')
    search_fields = ('order__mem_ord_ref_id', 'folio')


@admin.register(RedemptionDetails)
class RedemptionDetailsAdmin(admin.ModelAdmin):
    list_display = ('order', 'redempt_date', 'redempt_units', 'redempt_amount', 'payout_date', 'payout_utr')
    list_filter = ('redempt_date', 'payout_date')
    search_fields = ('order__mem_ord_ref_id', 'payout_utr', 'bank_acct')


@admin.register(RefundDetails)
class RefundDetailsAdmin(admin.ModelAdmin):
    list_display = ('order', 'refund_receipt_date', 'refund_amount', 'refund_due_date')
    list_filter = ('refund_receipt_date', 'refund_due_date')
    search_fields = ('order__mem_ord_ref_id',)
    inlines = [RefundHistoryInline]


@admin.register(RefundHistory)
class RefundHistoryAdmin(admin.ModelAdmin):
    list_display = ('refund_details', 'refund_release_date', 'refund_status', 'refund_utr')
    list_filter = ('refund_status', 'refund_release_date')
    search_fields = ('refund_details__order__mem_ord_ref_id', 'refund_utr', 'reversal_utr')

# Custom admin site configuration
admin.site.site_header = 'StARMF v2 Orders Administration'
admin.site.site_title = 'Orders Admin'
admin.site.index_title = 'Orders Management'