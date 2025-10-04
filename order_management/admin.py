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
    SpecialProduct
)


class OrderMemberDetailsInline(admin.StackedInline):
    model = OrderMemberDetails
    extra = 0
    fields = (
        'euin', 'euin_flag', 'broker_code', 'sub_br_code',
        'sub_br_arn', 'partner_id', 'mem_type'
    )


class OrderHolderInline(admin.TabularInline):
    model = OrderHolder
    extra = 0
    fields = ('holder_rank', 'email', 'mobnum')
    ordering = ('holder_rank',)


class OrderNominationInline(admin.TabularInline):
    model = OrderNomination
    extra = 0
    fields = (
        'nominee_rank', 'first_name', 'last_name', 'nomination_percent',
        'nomination_relation', 'email_address', 'is_minor'
    )
    ordering = ('nominee_rank',)


class OrderSourceInfoInline(admin.StackedInline):
    model = OrderSourceInfo
    extra = 0
    fields = (
        'src_isin', 'src_sch_rta_code', 'src_sch_opt',
        'sip_rgdt', 'sip_fq', 'sip_st_dt', 'sip_end_dt'
    )


class AllotmentDetailsInline(admin.StackedInline):
    model = AllotmentDetails
    extra = 0
    fields = (
        ('allotment_date', 'allotment_partial_full'),
        ('allotment_units', 'short_units'),
        ('allotment_amount', 'allotment_nav'),
        ('nav_date', 'folio'),
        ('stt', 'stamp_duty')
    )


class RedemptionDetailsInline(admin.StackedInline):
    model = RedemptionDetails
    extra = 0
    fields = (
        ('redempt_date', 'redempt_units'),
        ('redempt_amount', 'redempt_nav'),
        ('nav_date', 'folio'),
        ('tds', 'exit_load'),
        ('payout_date', 'payout_utr'),
        ('bank_acct', 'paymt_mode'),
        'dispatch_ref_no'
    )


class RefundHistoryInline(admin.TabularInline):
    model = RefundHistory
    extra = 0
    fields = (
        'refund_release_date', 'refund_status', 'refund_utr',
        'reversal_date', 'reversal_utr'
    )


class RefundDetailsInline(admin.StackedInline):
    model = RefundDetails
    extra = 0
    fields = (
        ('refund_receipt_date', 'refund_due_date'),
        ('refund_amount', 'interest_amount', 'total_amount')
    )


class OrderHistoryInline(admin.TabularInline):
    model = OrderHistory
    extra = 0
    fields = ('when', 'event_status', 'msg', 'user')
    readonly_fields = ('when',)
    ordering = ('-when',)

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class RejectionReasonInline(admin.StackedInline):
    model = RejectionReason
    extra = 0
    fields = ('by', 'reason')


class SpecialProductInline(admin.TabularInline):
    model = SpecialProduct
    extra = 0
    fields = (
        'special_prod_type', 'special_prod_name',
        'target_scheme', 'target_amt',
        'goal_type', 'goal_amt'
    )


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'mem_ord_ref_id', 'member_link', 'investor_link',
        'type', 'scheme', 'amount_display', 'status_badge',
        'placed_at', 'is_active'
    )
    list_filter = (
        'type', 'status', 'phys_or_demat', 'is_fresh',
        'is_units', 'all_units', 'dpc', 'kyc_passed',
        'is_nomination_opted', 'placed_at', 'is_active'
    )
    search_fields = (
        'id', 'mem_ord_ref_id', 'exch_order_id', 'scheme',
        'member__member_id', 'investor__client_code',
        'payment_ref_id', 'settlement_no', 'folio'
    )
    readonly_fields = (
        'id', 'placed_at', 'order_added_at', 'created_at',
        'updated_at', 'order_summary', 'status_history'
    )

    fieldsets = (
        ('Basic Information', {
            'fields': (
                ('id', 'mem_ord_ref_id', 'exch_order_id'),
                ('member', 'investor', 'parent_client_code'),
                ('type', 'src', 'reg_no'),
                'order_summary'
            )
        }),
        ('Scheme & Amount', {
            'fields': (
                ('scheme', 'amount', 'cur'),
                ('is_units', 'all_units', 'is_fresh'),
                ('folio', 'phys_or_demat'),
                ('dest_scheme', 'dest_folio')
            )
        }),
        ('Payment & Settlement', {
            'fields': (
                ('payment_ref_id', 'bank_rcpt_id'),
                ('settlement_no', 'settlement_date'),
                ('payment_aggr_code', 'pg_ref_no'),
                'fund_receipt_date'
            )
        }),
        ('Accounts', {
            'fields': (
                'depository_acct', 'bank_acct'
            )
        }),
        ('Contact & Authentication', {
            'fields': (
                ('email', 'mobnum'),
                ('exch_mandate_id', 'kyc_passed'),
                ('mem_2fa', 'mem_2fa_action_at')
            )
        }),
        ('Nomination', {
            'fields': (
                ('is_nomination_opted', 'nomination_auth_mode'),
                'nominee_soa'
            )
        }),
        ('Status & Processing', {
            'fields': (
                ('status', 'dpc', 'min_redeem_flag'),
                ('threshold_isapproved', 'threshold_rejected_by'),
                'status_history'
            )
        }),
        ('RTA Information', {
            'fields': (
                ('rta_txn_no', 'rta_resp_at'),
                'rta_remark'
            )
        }),
        ('Matching & Timing', {
            'fields': (
                ('matched_pa_ids', 'pa_matched_at'),
                ('matched_bank_rcpt', 'bank_matched_at'),
                ('full_matched_at', 'expires_at')
            )
        }),
        ('Audit', {
            'fields': (
                ('placed_at', 'order_added_at'),
                ('created_at', 'updated_at'),
                ('manually_updated_at', 'manually_updated_by'),
                'is_active'
            )
        }),
        ('Additional Information', {
            'fields': ('remarks',),
            'classes': ('collapse',)
        })
    )

    inlines = [
        OrderMemberDetailsInline,
        OrderHolderInline,
        OrderNominationInline,
        OrderSourceInfoInline,
        AllotmentDetailsInline,
        RedemptionDetailsInline,
        RefundDetailsInline,
        RejectionReasonInline,
        SpecialProductInline,
        OrderHistoryInline
    ]

    date_hierarchy = 'placed_at'
    ordering = ('-placed_at',)

    actions = ['mark_as_inactive', 'export_selected_orders']

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'member', 'investor', 'depository_acct', 'bank_acct'
        ).prefetch_related('history_entries')

    def member_link(self, obj):
        if obj.member:
            url = reverse('admin:ucc_member_change', args=[obj.member.pk])
            return format_html('<a href="{}">{}</a>', url, obj.member.member_id)
        return '-'

    member_link.short_description = 'Member'

    def investor_link(self, obj):
        if obj.investor:
            url = reverse('admin:ucc_investorucc_change', args=[obj.investor.pk])
            return format_html('<a href="{}">{}</a>', url, obj.investor.client_code)
        return '-'

    investor_link.short_description = 'Investor'

    def amount_display(self, obj):
        symbol = '₹' if obj.cur == 'INR' else obj.cur
        if obj.is_units:
            return f"{obj.amount} units"
        elif obj.all_units:
            return "All units"
        else:
            return f"{symbol} {obj.amount:,.2f}"

    amount_display.short_description = 'Amount'

    def status_badge(self, obj):
        color_map = {
            'done': 'green',
            'received': 'blue',
            'matched': 'orange',
            'expired': 'red',
            'rta_rejected': 'red',
            'platform_rejected': 'red',
            'threshold_approval_pending': 'yellow'
        }
        color = color_map.get(obj.status, 'gray')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color, obj.get_status_display()
        )

    status_badge.short_description = 'Status'

    def order_summary(self, obj):
        if not obj.pk:
            return '-'

        summary = []
        summary.append(f"<strong>Order #{obj.id}</strong>")
        summary.append(f"Type: {obj.get_type_display()}")
        summary.append(f"Scheme: {obj.scheme}")

        if obj.is_units:
            summary.append(f"Amount: {obj.amount} units")
        else:
            summary.append(f"Amount: ₹{obj.amount:,.2f}")

        summary.append(f"Mode: {obj.get_phys_or_demat_display()}")

        if obj.folio:
            summary.append(f"Folio: {obj.folio}")

        return mark_safe('<br>'.join(summary))

    order_summary.short_description = 'Order Summary'

    def status_history(self, obj):
        if not obj.pk:
            return '-'

        history = obj.history_entries.all()[:5]  # Last 5 entries
        if not history:
            return 'No history available'

        entries = []
        for entry in history:
            entries.append(
                f"<div style='margin-bottom: 5px;'>"
                f"<strong>{entry.event_status}</strong> - {entry.when.strftime('%Y-%m-%d %H:%M')}<br>"
                f"<small>{entry.msg}</small>"
                f"</div>"
            )

        return mark_safe(''.join(entries))

    status_history.short_description = 'Recent Status History'

    def mark_as_inactive(self, request, queryset):
        count = queryset.update(is_active=False)
        self.message_user(request, f'{count} orders marked as inactive.')

    mark_as_inactive.short_description = 'Mark selected orders as inactive'

    def export_selected_orders(self, request, queryset):
        # Implementation for export functionality
        pass

    export_selected_orders.short_description = 'Export selected orders'

    def changelist_view(self, request, extra_context=None):
        # Add summary statistics to changelist
        response = super().changelist_view(request, extra_context)

        try:
            qs = response.context_data['cl'].queryset

            summary = {
                'total_orders': qs.count(),
                'total_amount': qs.aggregate(Sum('amount'))['amount__sum'] or 0,
                'status_breakdown': qs.values('status').annotate(
                    count=Count('id')
                ).order_by('-count')[:5],
                'today_orders': qs.filter(
                    placed_at__date=timezone.now().date()
                ).count()
            }

            response.context_data['summary'] = summary
        except (AttributeError, KeyError):
            pass

        return response


@admin.register(OrderHolder)
class OrderHolderAdmin(admin.ModelAdmin):
    list_display = ('order', 'holder_rank', 'email', 'mobnum')
    list_filter = ('holder_rank',)
    search_fields = ('order__id', 'order__mem_ord_ref_id', 'email', 'mobnum')
    ordering = ('order', 'holder_rank')


@admin.register(OrderNomination)
class OrderNominationAdmin(admin.ModelAdmin):
    list_display = (
        'order', 'nominee_rank', 'nominee_name', 'nomination_percent',
        'is_minor', 'email_address'
    )
    list_filter = ('nominee_rank', 'is_minor', 'nomination_relation')
    search_fields = (
        'order__id', 'first_name', 'last_name', 'email_address'
    )
    ordering = ('order', 'nominee_rank')

    def nominee_name(self, obj):
        parts = [obj.first_name]
        if obj.middle_name:
            parts.append(obj.middle_name)
        if obj.last_name:
            parts.append(obj.last_name)
        return ' '.join(parts)

    nominee_name.short_description = 'Nominee Name'


@admin.register(OrderHistory)
class OrderHistoryAdmin(admin.ModelAdmin):
    list_display = ('order', 'event_status', 'when', 'user', 'msg_preview')
    list_filter = ('event_status', 'when', 'user')
    search_fields = ('order__id', 'order__mem_ord_ref_id', 'event_status', 'msg')
    ordering = ('-when',)
    date_hierarchy = 'when'

    def msg_preview(self, obj):
        return obj.msg[:50] + '...' if len(obj.msg) > 50 else obj.msg

    msg_preview.short_description = 'Message Preview'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(AllotmentDetails)
class AllotmentDetailsAdmin(admin.ModelAdmin):
    list_display = (
        'order', 'allotment_date', 'allotment_units',
        'allotment_amount', 'allotment_nav', 'folio'
    )
    list_filter = ('allotment_date', 'allotment_partial_full')
    search_fields = ('order__id', 'order__mem_ord_ref_id', 'folio')
    ordering = ('-allotment_date',)
    date_hierarchy = 'allotment_date'


@admin.register(RedemptionDetails)
class RedemptionDetailsAdmin(admin.ModelAdmin):
    list_display = (
        'order', 'redempt_date', 'redempt_units',
        'redempt_amount', 'payout_date', 'payout_utr'
    )
    list_filter = ('redempt_date', 'payout_date', 'paymt_mode')
    search_fields = (
        'order__id', 'order__mem_ord_ref_id', 'folio',
        'payout_utr', 'dispatch_ref_no'
    )
    ordering = ('-redempt_date',)
    date_hierarchy = 'redempt_date'


@admin.register(RefundDetails)
class RefundDetailsAdmin(admin.ModelAdmin):
    list_display = (
        'order', 'refund_receipt_date', 'refund_amount',
        'interest_amount', 'total_amount', 'refund_due_date'
    )
    list_filter = ('refund_receipt_date', 'refund_due_date')
    search_fields = ('order__id', 'order__mem_ord_ref_id')
    ordering = ('-refund_receipt_date',)
    date_hierarchy = 'refund_receipt_date'
    inlines = [RefundHistoryInline]


@admin.register(RefundHistory)
class RefundHistoryAdmin(admin.ModelAdmin):
    list_display = (
        'refund_details', 'refund_release_date', 'refund_status',
        'refund_utr', 'reversal_date'
    )
    list_filter = ('refund_status', 'refund_release_date', 'reversal_date')
    search_fields = ('refund_utr', 'reversal_utr')
    ordering = ('-refund_release_date',)


@admin.register(RejectionReason)
class RejectionReasonAdmin(admin.ModelAdmin):
    list_display = ('order', 'by', 'reason_preview')
    list_filter = ('by',)
    search_fields = ('order__id', 'order__mem_ord_ref_id', 'by', 'reason')
    ordering = ('-order__placed_at',)

    def reason_preview(self, obj):
        if obj.reason:
            return obj.reason[:100] + '...' if len(obj.reason) > 100 else obj.reason
        return '-'

    reason_preview.short_description = 'Reason Preview'


@admin.register(SpecialProduct)
class SpecialProductAdmin(admin.ModelAdmin):
    list_display = (
        'order', 'special_prod_type', 'special_prod_name',
        'target_scheme', 'target_amt', 'goal_type'
    )
    list_filter = ('special_prod_type', 'goal_type')
    search_fields = (
        'order__id', 'order__mem_ord_ref_id',
        'special_prod_name', 'target_scheme'
    )
    ordering = ('-order__placed_at',)


@admin.register(OrderMemberDetails)
class OrderMemberDetailsAdmin(admin.ModelAdmin):
    list_display = (
        'order', 'euin', 'euin_flag', 'broker_code',
        'sub_br_code', 'partner_id', 'mem_type'
    )
    list_filter = ('euin_flag', 'mem_type')
    search_fields = (
        'order__id', 'order__mem_ord_ref_id',
        'euin', 'broker_code', 'sub_br_code', 'partner_id'
    )
    ordering = ('-order__placed_at',)


@admin.register(OrderSourceInfo)
class OrderSourceInfoAdmin(admin.ModelAdmin):
    list_display = (
        'order', 'src_isin', 'src_sch_rta_code',
        'sip_fq', 'sip_st_dt', 'sip_end_dt'
    )
    search_fields = (
        'order__id', 'order__mem_ord_ref_id',
        'src_isin', 'src_sch_rta_code'
    )
    ordering = ('-order__placed_at',)


# Custom admin site configuration
admin.site.site_header = 'StARMF v2 Orders Administration'
admin.site.site_title = 'Orders Admin'
admin.site.index_title = 'Orders Management'