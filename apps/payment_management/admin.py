"""Admin configuration for Payment Models"""
from django.contrib import admin
from django.utils.html import format_html
from .models import (
    PaymentAggregatorMIS,
    PaymentGatewayTransaction,
    OrderPaymentMapping,
    RefundDetail,
    RefundHistory,
    AllotmentDetail,
    RedemptionDetail,
    PaymentBankReceipt,
    OrderBankReceiptMapping,
    NAVMaster
)


@admin.register(PaymentAggregatorMIS)
class PaymentAggregatorMISAdmin(admin.ModelAdmin):
    list_display = [
        'payment_ref_id',
        'agency_code',
        'mis_type',
        'member_link',
        'ucc_link',
        'amount',
        'credit_date',
        'payment_mode',
        'status_badge',
        'uploaded_at'
    ]
    list_filter = [
        'status',
        'mis_type',
        'payment_mode',
        'agency_code',
        'credit_date',
        'uploaded_at'
    ]
    search_fields = [
        'payment_ref_id',
        'bank_txn_ref',
        'exch_order_num',
        'umrn_ref',
        'member__member_code',
        'ucc__client_code'
    ]
    readonly_fields = [
        'uploaded_at',
        'processed_at',
        'created_at',
        'updated_at'
    ]
    fieldsets = (
        ('Basic Information', {
            'fields': (
                'payment_ref_id',
                'agency_code',
                'mis_type',
                'status'
            )
        }),
        ('Member & UCC', {
            'fields': (
                'member',
                'ucc',
                'parent_client_code'
            )
        }),
        ('Amount Details', {
            'fields': (
                'amount',
                'credit_date',
                'credit_time',
                'payment_mode'
            )
        }),
        ('Bank Details', {
            'fields': (
                ('src_bank_account_no', 'src_bank_ifsc'),
                ('src_bank_name', 'src_bank_type'),
                ('dest_bank_account_no', 'dest_bank_ifsc'),
                ('dest_bank_name', 'dest_bank_type')
            )
        }),
        ('Transaction Details', {
            'fields': (
                'bank_txn_ref',
                'umrn_ref',
                'exch_order_num',
                'custom_ref_num'
            )
        }),
        ('Additional Information', {
            'fields': (
                'info',
                'remark'
            )
        }),
        ('Timestamps', {
            'fields': (
                'uploaded_at',
                'processed_at',
                'created_at',
                'updated_at'
            ),
            'classes': ('collapse',)
        })
    )
    
    def member_link(self, obj):
        if obj.member:
            return format_html(
                '<a href="/admin/ucc/member/{}/change/">{}</a>',
                obj.member.id,
                obj.member.member_code
            )
        return '-'
    member_link.short_description = 'Member'
    
    def ucc_link(self, obj):
        if obj.ucc:
            return format_html(
                '<a href="/admin/ucc/ucc/{}/change/">{}</a>',
                obj.ucc.id,
                obj.ucc.client_code
            )
        return '-'
    ucc_link.short_description = 'UCC'
    
    def status_badge(self, obj):
        colors = {
            'A': 'green',
            'R': 'red',
            'P': 'orange'
        }
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            colors.get(obj.status, 'black'),
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'


@admin.register(PaymentGatewayTransaction)
class PaymentGatewayTransactionAdmin(admin.ModelAdmin):
    list_display = [
        'transaction_id',
        'member_link',
        'ucc_link',
        'amount',
        'requested_method',
        'status_badge',
        'initiated_at',
        'completed_at'
    ]
    list_filter = [
        'status',
        'requested_method',
        'initiated_at'
    ]
    search_fields = [
        'transaction_id',
        'payment_ref_id',
        'pg_transaction_id',
        'member__member_code',
        'ucc__client_code'
    ]
    readonly_fields = [
        'transaction_id',
        'initiated_at',
        'completed_at',
        'created_at',
        'updated_at'
    ]
    fieldsets = (
        ('Transaction Information', {
            'fields': (
                'transaction_id',
                'member',
                'ucc',
                'status'
            )
        }),
        ('Payment Details', {
            'fields': (
                'amount',
                'currency',
                'order_ids',
                'requested_method',
                'payment_modes'
            )
        }),
        ('Gateway Information', {
            'fields': (
                'payment_ref_id',
                'pg_transaction_id',
                'exch_pg_page_link',
                'redirection_url'
            )
        }),
        ('Response Data', {
            'fields': (
                'payment_details',
                'response_data',
                'error_message'
            ),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': (
                'initiated_at',
                'completed_at',
                'created_at',
                'updated_at'
            ),
            'classes': ('collapse',)
        })
    )
    
    def member_link(self, obj):
        return format_html(
            '<a href="/admin/ucc/member/{}/change/">{}</a>',
            obj.member.id,
            obj.member.member_code
        )
    member_link.short_description = 'Member'
    
    def ucc_link(self, obj):
        return format_html(
            '<a href="/admin/ucc/ucc/{}/change/">{}</a>',
            obj.ucc.id,
            obj.ucc.client_code
        )
    ucc_link.short_description = 'UCC'
    
    def status_badge(self, obj):
        colors = {
            'agency_pending': 'orange',
            'agency_inprocess': 'blue',
            'agency_approved': 'green',
            'agency_rejected': 'red',
            'agency_cancelled': 'gray'
        }
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            colors.get(obj.status, 'black'),
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'


@admin.register(OrderPaymentMapping)
class OrderPaymentMappingAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'order_link',
        'matched_amount',
        'match_type',
        'settlement_number',
        'matched_at'
    ]
    list_filter = [
        'is_full_match',
        'is_partial_match',
        'matched_at',
        'settlement_date'
    ]
    search_fields = [
        'order__id',
        'settlement_number',
        'pa_mis__payment_ref_id',
        'pg_transaction__transaction_id'
    ]
    readonly_fields = ['matched_at', 'created_at', 'updated_at']
    
    def order_link(self, obj):
        return format_html(
            '<a href="/admin/orders/order/{}/change/">Order #{}</a>',
            obj.order.id,
            obj.order.id
        )
    order_link.short_description = 'Order'
    
    def match_type(self, obj):
        if obj.is_full_match:
            return format_html('<span style="color: green;">Full Match</span>')
        return format_html('<span style="color: orange;">Partial Match</span>')
    match_type.short_description = 'Match Type'


class RefundHistoryInline(admin.TabularInline):
    model = RefundHistory
    extra = 0
    readonly_fields = ['created_at']
    fields = [
        'refund_release_date',
        'refund_status',
        'refund_utr',
        'reversal_date',
        'reversal_utr',
        'created_at'
    ]


@admin.register(RefundDetail)
class RefundDetailAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'order_link',
        'refund_amount',
        'interest_amount',
        'total_amount',
        'status_badge',
        'refund_due_date'
    ]
    list_filter = ['status', 'refund_due_date', 'created_at']
    search_fields = ['order__id']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [RefundHistoryInline]
    
    def order_link(self, obj):
        return format_html(
            '<a href="/admin/orders/order/{}/change/">Order #{}</a>',
            obj.order.id,
            obj.order.id
        )
    order_link.short_description = 'Order'
    
    def status_badge(self, obj):
        colors = {
            'pending': 'orange',
            'initiated': 'blue',
            'completed': 'green',
            'failed': 'red',
            'reversed': 'gray'
        }
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            colors.get(obj.status, 'black'),
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'


@admin.register(RefundHistory)
class RefundHistoryAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'refund_detail_link',
        'refund_release_date',
        'refund_status',
        'refund_utr',
        'reversal_date'
    ]
    list_filter = ['refund_status', 'refund_release_date']
    search_fields = ['refund_utr', 'reversal_utr']
    readonly_fields = ['created_at']
    
    def refund_detail_link(self, obj):
        return format_html(
            '<a href="/admin/payments/refunddetail/{}/change/">Refund #{}</a>',
            obj.refund_detail.id,
            obj.refund_detail.id
        )
    refund_detail_link.short_description = 'Refund'


@admin.register(AllotmentDetail)
class AllotmentDetailAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'order_link',
        'allotment_date',
        'allotment_partial_full',
        'allotment_units',
        'allotment_amount',
        'allotment_nav',
        'folio'
    ]
    list_filter = ['allotment_partial_full', 'allotment_date']
    search_fields = ['order__id', 'folio']
    readonly_fields = ['created_at', 'updated_at']
    
    def order_link(self, obj):
        return format_html(
            '<a href="/admin/orders/order/{}/change/">Order #{}</a>',
            obj.order.id,
            obj.order.id
        )
    order_link.short_description = 'Order'


@admin.register(RedemptionDetail)
class RedemptionDetailAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'order_link',
        'redemption_date',
        'redemption_units',
        'redemption_amount',
        'payout_date',
        'payout_utr',
        'folio'
    ]
    list_filter = ['redemption_date', 'payout_date', 'payment_mode']
    search_fields = ['order__id', 'folio', 'payout_utr']
    readonly_fields = ['created_at', 'updated_at']
    
    def order_link(self, obj):
        return format_html(
            '<a href="/admin/orders/order/{}/change/">Order #{}</a>',
            obj.order.id,
            obj.order.id
        )
    order_link.short_description = 'Order'


@admin.register(PaymentBankReceipt)
class PaymentBankReceiptAdmin(admin.ModelAdmin):
    list_display = [
        'receipt_id',
        'bank_txn_ref',
        'amount',
        'transaction_date',
        'payment_mode',
        'match_status',
        'matched_at'
    ]
    list_filter = [
        'is_matched',
        'payment_mode',
        'transaction_date',
        'bank_name'
    ]
    search_fields = [
        'receipt_id',
        'bank_txn_ref',
        'bank_account_no',
        'sender_account'
    ]
    readonly_fields = ['matched_at', 'created_at', 'updated_at']
    
    def match_status(self, obj):
        if obj.is_matched:
            return format_html(
                '<span style="color: green;">✓ Matched</span>'
            )
        return format_html(
            '<span style="color: orange;">○ Unmatched</span>'
        )
    match_status.short_description = 'Status'


@admin.register(OrderBankReceiptMapping)
class OrderBankReceiptMappingAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'order_link',
        'receipt_link',
        'matched_amount',
        'match_type',
        'matched_at'
    ]
    list_filter = ['is_auto_matched', 'matched_at']
    search_fields = [
        'order__id',
        'bank_receipt__receipt_id',
        'matched_by'
    ]
    readonly_fields = ['matched_at', 'created_at']
    
    def order_link(self, obj):
        return format_html(
            '<a href="/admin/orders/order/{}/change/">Order #{}</a>',
            obj.order.id,
            obj.order.id
        )
    order_link.short_description = 'Order'
    
    def receipt_link(self, obj):
        return format_html(
            '<a href="/admin/payments/paymentbankreceipt/{}/change/">{}</a>',
            obj.bank_receipt.id,
            obj.bank_receipt.receipt_id
        )
    receipt_link.short_description = 'Bank Receipt'
    
    def match_type(self, obj):
        if obj.is_auto_matched:
            return format_html('<span style="color: blue;">Auto</span>')
        return format_html('<span style="color: green;">Manual</span>')
    match_type.short_description = 'Match Type'


@admin.register(NAVMaster)
class NAVMasterAdmin(admin.ModelAdmin):
    list_display = [
        'bse_scheme_code',
        'isin',
        'nav_date',
        'nav',
        'scheme_name_short',
        'rta_scheme_code'
    ]
    list_filter = ['nav_date']
    search_fields = [
        'bse_scheme_code',
        'isin',
        'scheme_name',
        'rta_scheme_code'
    ]
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'nav_date'
    
    def scheme_name_short(self, obj):
        if len(obj.scheme_name) > 60:
            return f"{obj.scheme_name[:60]}..."
        return obj.scheme_name
    scheme_name_short.short_description = 'Scheme Name'