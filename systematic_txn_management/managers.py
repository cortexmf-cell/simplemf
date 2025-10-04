# sxp/managers.py

from django.db import models
from django.db.models import Q, Count, Sum, Avg
from django.utils import timezone
from datetime import timedelta


class SxPQuerySet(models.QuerySet):
    """Custom QuerySet for SxP model"""

    def active(self):
        return self.filter(status='active')

    def inactive(self):
        return self.filter(status='inactive')

    def paused(self):
        return self.filter(status='paused')

    def cancelled(self):
        return self.filter(status__in=['cancelled', 'autocancelled'])

    def matured(self):
        return self.filter(status='matured')

    def by_type(self, sxp_type):
        return self.filter(sxp_type=sxp_type)

    def by_frequency(self, frequency):
        return self.filter(freq=frequency)

    def by_member(self, member_code):
        return self.filter(member__member_id=member_code)

    def by_investor(self, investor):
        return self.filter(investor=investor)

    def by_scheme(self, scheme_code):
        return self.filter(src_scheme=scheme_code)

    def due_today(self):
        today = timezone.now().date()
        return self.filter(next_due_date__date=today, status='active')

    def due_this_week(self):
        today = timezone.now().date()
        week_end = today + timedelta(days=7)
        return self.filter(
            next_due_date__date__range=[today, week_end],
            status='active'
        )

    def overdue(self):
        today = timezone.now().date()
        return self.filter(next_due_date__date__lt=today, status='active')

    def with_mandate(self):
        return self.filter(exch_mandate_id__isnull=False)

    def without_mandate(self):
        return self.filter(exch_mandate_id__isnull=True)

    def physical(self):
        return self.filter(phys_or_demat='p')

    def demat(self):
        return self.filter(phys_or_demat='d')

    def with_nomination(self):
        return self.filter(is_nomination_opted=True)

    def created_between(self, start_date, end_date):
        return self.filter(created_at__date__range=[start_date, end_date])

    def started_between(self, start_date, end_date):
        return self.filter(start_date__range=[start_date, end_date])

    def by_amount_range(self, min_amount, max_amount):
        return self.filter(amount__range=[min_amount, max_amount])

    def high_value(self, threshold=50000):
        return self.filter(amount__gte=threshold)

    def with_special_product(self):
        return self.filter(special_product__isnull=False)


class SxPManager(models.Manager):
    """Enhanced manager for SxP model"""

    def get_queryset(self):
        return SxPQuerySet(self.model, using=self._db)

    def active(self):
        return self.get_queryset().active()

    def inactive(self):
        return self.get_queryset().inactive()

    def paused(self):
        return self.get_queryset().paused()

    def cancelled(self):
        return self.get_queryset().cancelled()

    def matured(self):
        return self.get_queryset().matured()

    def by_type(self, sxp_type):
        return self.get_queryset().by_type(sxp_type)

    def by_frequency(self, frequency):
        return self.get_queryset().by_frequency(frequency)

    def by_member(self, member_code):
        return self.get_queryset().by_member(member_code)

    def by_investor(self, investor):
        return self.get_queryset().by_investor(investor)

    def by_scheme(self, scheme_code):
        return self.get_queryset().by_scheme(scheme_code)

    def due_today(self):
        return self.get_queryset().due_today()

    def due_this_week(self):
        return self.get_queryset().due_this_week()

    def overdue(self):
        return self.get_queryset().overdue()

    def with_mandate(self):
        return self.get_queryset().with_mandate()

    def without_mandate(self):
        return self.get_queryset().without_mandate()

    def physical(self):
        return self.get_queryset().physical()

    def demat(self):
        return self.get_queryset().demat()

    def with_nomination(self):
        return self.get_queryset().with_nomination()

    def statistics(self):
        """Get SxP statistics"""
        return {
            'total': self.count(),
            'active': self.active().count(),
            'inactive': self.inactive().count(),
            'paused': self.paused().count(),
            'cancelled': self.cancelled().count(),
            'matured': self.matured().count(),
            'sip_count': self.by_type('SIP').count(),
            'swp_count': self.by_type('SWP').count(),
            'stp_count': self.by_type('STP').count(),
            'with_mandate': self.with_mandate().count(),
            'physical': self.physical().count(),
            'demat': self.demat().count(),
            'total_amount': self.active().aggregate(
                total=Sum('amount')
            )['total'] or 0,
            'avg_amount': self.active().aggregate(
                avg=Avg('amount')
            )['avg'] or 0,
        }

    def member_statistics(self, member_code):
        """Get statistics for a specific member"""
        member_sxps = self.by_member(member_code)
        return {
            'total': member_sxps.count(),
            'active': member_sxps.active().count(),
            'paused': member_sxps.paused().count(),
            'cancelled': member_sxps.cancelled().count(),
            'total_amount': member_sxps.active().aggregate(
                total=Sum('amount')
            )['total'] or 0,
            'sip_count': member_sxps.by_type('SIP').count(),
            'swp_count': member_sxps.by_type('SWP').count(),
            'stp_count': member_sxps.by_type('STP').count(),
        }

    def create_with_validation(self, **kwargs):
        """Create SxP with full validation"""
        sxp = self.model(**kwargs)
        sxp.full_clean()
        sxp.save()
        return sxp


class SxPTopupManager(models.Manager):
    """Manager for SxP Topup model"""

    def active(self):
        return self.filter(status='active')

    def by_sxp(self, sxp):
        return self.filter(sxp=sxp)

    def recent(self, days=30):
        cutoff_date = timezone.now() - timedelta(days=days)
        return self.filter(created_at__gte=cutoff_date)


class SxPPauseManager(models.Manager):
    """Manager for SxP Pause model"""

    def active(self):
        return self.filter(status='ACTIVE')

    def completed(self):
        return self.filter(status='COMPLETED')

    def by_sxp(self, sxp):
        return self.filter(sxp=sxp)

    def current_pauses(self):
        today = timezone.now().date()
        return self.filter(
            status='ACTIVE',
            paused_from__lte=today,
            paused_till__gte=today
        )


class SxPCancelManager(models.Manager):
    """Manager for SxP Cancel model"""

    def by_sxp(self, sxp):
        return self.filter(sxp=sxp)

    def by_reason(self, reason_code):
        return self.filter(reason_cd=reason_code)

    def recent(self, days=30):
        cutoff_date = timezone.now() - timedelta(days=days)
        return self.filter(cancelled_at__gte=cutoff_date)


class SxPHistoryManager(models.Manager):
    """Manager for SxP History model"""

    def by_sxp(self, sxp):
        return self.filter(sxp=sxp)

    def by_status(self, status):
        return self.filter(status=status)

    def successful(self):
        return self.filter(status__in=['done', 'completed', 'success'])

    def failed(self):
        return self.filter(status__in=['failed', 'rejected', 'error'])

    def recent(self, days=30):
        cutoff_date = timezone.now() - timedelta(days=days)
        return self.filter(created_at__gte=cutoff_date)

    def by_date_range(self, start_date, end_date):
        return self.filter(date__range=[start_date, end_date])

    def by_order(self, order_id):
        return self.filter(order_id=order_id)
