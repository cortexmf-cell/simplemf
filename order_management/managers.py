# orders/managers.py
from django.db import models
from django.db.models import Q, Count, Sum, Avg
from django.utils import timezone
from datetime import datetime, timedelta


class OrderQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)

    def by_member(self, member_code):
        return self.filter(member__member_id=member_code)

    def by_investor(self, client_code):
        return self.filter(investor__client_code=client_code)

    def by_type(self, order_type):
        return self.filter(type=order_type)

    def by_status(self, status):
        return self.filter(status=status)

    def by_scheme(self, scheme_code):
        return self.filter(scheme=scheme_code)

    def physical_orders(self):
        return self.filter(phys_or_demat='p')

    def demat_orders(self):
        return self.filter(phys_or_demat='d')

    def pending_orders(self):
        return self.filter(
            status__in=[
                'received',
                'threshold_approval_pending',
                'match_pending',
                'queued_for_rta',
                'queued_for_dp',
                'order_2fa_pending',
                'bank_tpv_pending'
            ]
        )

    def completed_orders(self):
        return self.filter(status='done')

    def failed_orders(self):
        return self.filter(
            status__in=[
                'rta_rejected',
                'dp_rejected',
                'ucc_rejected',
                'platform_rejected',
                'ops_rejected',
                'expired'
            ]
        )

    def matched_orders(self):
        return self.filter(status='matched')

    def threshold_pending(self):
        return self.filter(status='threshold_approval_pending')

    def with_payment_ref(self, payment_ref_id):
        return self.filter(payment_ref_id=payment_ref_id)

    def with_settlement_no(self, settlement_no):
        return self.filter(settlement_no=settlement_no)

    def placed_between(self, start_date, end_date):
        return self.filter(placed_at__range=[start_date, end_date])

    def placed_today(self):
        today = timezone.now().date()
        return self.filter(placed_at__date=today)

    def placed_last_n_days(self, days):
        start_date = timezone.now() - timedelta(days=days)
        return self.filter(placed_at__gte=start_date)

    def expires_soon(self, hours=24):
        cutoff_time = timezone.now() + timedelta(hours=hours)
        return self.filter(
            expires_at__lte=cutoff_time,
            expires_at__gt=timezone.now()
        ).exclude(
            status__in=['done', 'expired', 'cancelled']
        )

    def expired(self):
        return self.filter(
            expires_at__lt=timezone.now(),
            status__in=['received', 'match_pending', 'threshold_approval_pending']
        )

    def sip_orders(self):
        return self.filter(src='sip')

    def lumpsum_orders(self):
        return self.filter(src='lumpsum')

    def switch_orders(self):
        return self.filter(type='s')

    def purchase_orders(self):
        return self.filter(type='p')

    def redemption_orders(self):
        return self.filter(type='r')

    def with_nominations(self):
        return self.filter(is_nomination_opted=True)

    def fresh_orders(self):
        return self.filter(is_fresh=True)

    def units_orders(self):
        return self.filter(is_units=True)

    def amount_orders(self):
        return self.filter(is_units=False)

    def all_units_orders(self):
        return self.filter(all_units=True)

    def with_mandate(self):
        return self.filter(exch_mandate_id__isnull=False)

    def kyc_passed(self):
        return self.filter(kyc_passed=True)

    def dpc_orders(self):
        return self.filter(dpc=True)

    def awaiting_2fa(self):
        return self.filter(status='order_2fa_pending')

    def refund_pending(self):
        return self.filter(
            status__in=[
                'refund_pending',
                'exch_refund_init'
            ]
        )

    def with_special_products(self):
        return self.filter(special_products__isnull=False).distinct()

    def summarize_by_status(self):
        return self.values('status').annotate(
            count=Count('id'),
            total_amount=Sum('amount')
        ).order_by('status')

    def summarize_by_type(self):
        return self.values('type').annotate(
            count=Count('id'),
            total_amount=Sum('amount'),
            avg_amount=Avg('amount')
        ).order_by('type')

    def summarize_by_member(self):
        return self.values('member__member_id').annotate(
            count=Count('id'),
            total_amount=Sum('amount')
        ).order_by('-total_amount')

    def summarize_by_scheme(self):
        return self.values('scheme').annotate(
            count=Count('id'),
            total_amount=Sum('amount')
        ).order_by('-count')


class OrderAdvancedManager(models.Manager):
    def get_queryset(self):
        return OrderQuerySet(self.model, using=self._db).select_related(
            'member', 'investor', 'depository_acct', 'bank_acct'
        ).prefetch_related(
            'nominations', 'holders', 'history_entries', 'special_products',
            'mem_details', 'order_src_info', 'allotment_details',
            'redempt_details', 'refund_details', 'rejection_reason'
        )

    def active(self):
        return self.get_queryset().active()

    def create_order(self, **kwargs):
        """Create a new order with validation"""
        order = self.model(**kwargs)
        order.full_clean()
        order.save()
        return order

    def get_by_member_ref(self, member_code, mem_ord_ref_id):
        """Get order by member code and member order reference ID"""
        return self.get_queryset().get(
            member__member_id=member_code,
            mem_ord_ref_id=mem_ord_ref_id
        )

    def pending_threshold_approval(self):
        """Get orders pending threshold approval"""
        return self.get_queryset().threshold_pending()

    def orders_for_processing(self):
        """Get orders ready for processing"""
        return self.get_queryset().filter(
            status__in=[
                'received', 'matched', 'threshold_approval_pending'
            ]
        ).order_by('placed_at')

    def expired_orders(self):
        """Get expired orders that need cleanup"""
        return self.get_queryset().expired()

    def orders_requiring_2fa(self):
        """Get orders awaiting 2FA authentication"""
        return self.get_queryset().awaiting_2fa()

    def daily_summary(self, date=None):
        """Get daily order summary"""
        if date is None:
            date = timezone.now().date()

        queryset = self.get_queryset().filter(placed_at__date=date)

        return {
            'total_orders': queryset.count(),
            'total_amount': queryset.aggregate(Sum('amount'))['amount__sum'] or 0,
            'by_type': list(queryset.summarize_by_type()),
            'by_status': list(queryset.summarize_by_status()),
            'purchase_count': queryset.purchase_orders().count(),
            'redemption_count': queryset.redemption_orders().count(),
            'switch_count': queryset.switch_orders().count(),
            'pending_count': queryset.pending_orders().count(),
            'completed_count': queryset.completed_orders().count(),
            'failed_count': queryset.failed_orders().count()
        }

    def member_summary(self, member_code, date_from=None, date_to=None):
        """Get order summary for a specific member"""
        queryset = self.get_queryset().by_member(member_code)

        if date_from:
            queryset = queryset.filter(placed_at__gte=date_from)
        if date_to:
            queryset = queryset.filter(placed_at__lte=date_to)

        return {
            'total_orders': queryset.count(),
            'total_amount': queryset.aggregate(Sum('amount'))['amount__sum'] or 0,
            'avg_amount': queryset.aggregate(Avg('amount'))['amount__avg'] or 0,
            'by_type': list(queryset.summarize_by_type()),
            'by_status': list(queryset.summarize_by_status()),
            'by_scheme': list(queryset.summarize_by_scheme())
        }

    def cleanup_expired_orders(self):
        """Mark expired orders as expired"""
        expired_orders = self.expired_orders()
        count = expired_orders.update(status='expired')
        return count

    def get_order_with_details(self, order_id):
        """Get order with all related details"""
        return self.get_queryset().prefetch_related(
            'nominations__refund_details__refund_hist',
            'history_entries',
            'special_products'
        ).get(id=order_id)


class OrderHolderQuerySet(models.QuerySet):
    def primary_holders(self):
        return self.filter(holder_rank='1')

    def by_order(self, order_id):
        return self.filter(order_id=order_id)

    def with_email(self):
        return self.filter(email__isnull=False).exclude(email='')

    def with_mobile(self):
        return self.filter(mobnum__isnull=False).exclude(mobnum='')


class OrderHolderAdvancedManager(models.Manager):
    def get_queryset(self):
        return OrderHolderQuerySet(self.model, using=self._db)

    def primary_holders(self):
        return self.get_queryset().primary_holders()


class OrderNominationQuerySet(models.QuerySet):
    def by_order(self, order_id):
        return self.filter(order_id=order_id)

    def primary_nominees(self):
        return self.filter(nominee_rank='1')

    def minor_nominees(self):
        return self.filter(is_minor=True)

    def adult_nominees(self):
        return self.filter(is_minor=False)

    def validate_percentage_total(self, order_id):
        """Validate that total nomination percentage equals 100"""
        total = self.filter(order_id=order_id).aggregate(
            total_percent=Sum('nomination_percent')
        )['total_percent'] or 0
        return total == 100


class OrderNominationAdvancedManager(models.Manager):
    def get_queryset(self):
        return OrderNominationQuerySet(self.model, using=self._db)

    def validate_nominations(self, order_id):
        """Validate nominations for an order"""
        return self.get_queryset().validate_percentage_total(order_id)


class OrderHistoryQuerySet(models.QuerySet):
    def by_order(self, order_id):
        return self.filter(order_id=order_id)

    def recent(self, days=30):
        cutoff_date = timezone.now() - timedelta(days=days)
        return self.filter(when__gte=cutoff_date)

    def by_event(self, event_status):
        return self.filter(event_status=event_status)

    def by_user(self, user):
        return self.filter(user=user)


class OrderHistoryAdvancedManager(models.Manager):
    def get_queryset(self):
        return OrderHistoryQuerySet(self.model, using=self._db)

    def add_entry(self, order, event_status, message, user=None):
        """Add a new history entry for an order"""
        return self.create(
            order=order,
            event_status=event_status,
            msg=message,
            when=timezone.now(),
            user=user or 'system'
        )


class SpecialProductQuerySet(models.QuerySet):
    def by_type(self, product_type):
        return self.filter(special_prod_type=product_type)

    def by_goal_type(self, goal_type):
        return self.filter(goal_type=goal_type)

    def with_target_scheme(self):
        return self.filter(target_scheme__isnull=False)

    def by_order(self, order_id):
        return self.filter(order_id=order_id)


class SpecialProductAdvancedManager(models.Manager):
    def get_queryset(self):
        return SpecialProductQuerySet(self.model, using=self._db)