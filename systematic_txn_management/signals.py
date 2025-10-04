# sxp/signals.py

from django.db.models.signals import pre_save, post_save, post_delete
from django.dispatch import receiver, Signal
from django.utils import timezone
from django.core.exceptions import ValidationError
from decimal import Decimal
import logging

from .models import SxP, SxPCancel, SxPPause, SxPTopup, SxPHistory

logger = logging.getLogger(__name__)

# Custom signals
sxp_status_changed = Signal()
sxp_execution_completed = Signal()
sxp_payment_failed = Signal()


@receiver(pre_save, sender=SxP)
def sxp_pre_save(sender, instance, **kwargs):
    """Pre-save signal for SxP model"""

    # Generate registration number if not exists
    if not instance.reg_no and instance.pk is None:
        timestamp = timezone.now().strftime('%Y%m%d%H%M%S')
        import random
        suffix = str(random.randint(100000, 999999))
        instance.reg_no = f"{timestamp}{suffix}"

    # Set next due date if not set and SxP is active
    if instance.status == 'active' and not instance.next_due_date:
        instance.next_due_date = timezone.datetime.combine(
            instance.start_date,
            timezone.datetime.min.time()
        ).replace(tzinfo=timezone.get_current_timezone())

    # Validate business rules
    if instance.sxp_type == 'STP' and not instance.dest_scheme:
        raise ValidationError("Destination scheme is mandatory for STP")

    if instance.sxp_type == 'STP' and instance.src_scheme == instance.dest_scheme:
        raise ValidationError("Source and destination schemes cannot be the same for STP")

    # Validate brokerage limits
    if instance.brokerage and instance.amount:
        max_brokerage_percentage = Decimal('0.025')  # 2.5%
        max_allowed_brokerage = instance.amount * max_brokerage_percentage
        if instance.brokerage > max_allowed_brokerage:
            raise ValidationError(
                f"Brokerage cannot exceed 2.5% of amount (₹{max_allowed_brokerage:.2f})"
            )


@receiver(post_save, sender=SxP)
def sxp_post_save(sender, instance, created, **kwargs):
    """Post-save signal for SxP model"""

    if created:
        logger.info(f"New SxP created: {instance.reg_no} for investor {instance.investor.client_code}")

        # Create initial history record
        SxPHistory.objects.create(
            sxp=instance,
            txn_type='REGISTRATION',
            amount=instance.amount,
            cur=instance.cur,
            is_units=instance.is_units,
            all_units=instance.all_units,
            src_scheme=instance.src_scheme,
            dest_scheme=instance.dest_scheme or '',
            folio=instance.src_folio or '',
            dest_folio=instance.dest_folio or '',
            date=instance.start_date,
            phys_or_demat=instance.phys_or_demat,
            status='REGISTERED',
            member=instance.member.member_id,
            ucc=instance.investor.client_code,
            regst_no=instance.reg_no or ''
        )
    else:
        logger.info(f"SxP {instance.reg_no} updated - Status: {instance.status}")


@receiver(post_save, sender=SxPCancel)
def sxp_cancel_post_save(sender, instance, created, **kwargs):
    """Post-save signal for SxP Cancel model"""

    if created:
        # Update parent SxP status
        instance.sxp.status = 'cancelled'
        instance.sxp.save(update_fields=['status'])

        # Create history record
        SxPHistory.objects.create(
            sxp=instance.sxp,
            txn_type='CANCELLATION',
            amount=instance.sxp.amount,
            cur=instance.sxp.cur,
            is_units=instance.sxp.is_units,
            all_units=instance.sxp.all_units,
            src_scheme=instance.sxp.src_scheme,
            dest_scheme=instance.sxp.dest_scheme or '',
            folio=instance.sxp.src_folio or '',
            dest_folio=instance.sxp.dest_folio or '',
            date=timezone.now().date(),
            phys_or_demat=instance.sxp.phys_or_demat,
            status='CANCELLED',
            member=instance.sxp.member.member_id,
            ucc=instance.sxp.investor.client_code,
            regst_no=instance.sxp.reg_no or ''
        )

        logger.info(f"SxP {instance.sxp.reg_no} cancelled - Reason: {instance.get_reason_cd_display()}")


@receiver(post_save, sender=SxPPause)
def sxp_pause_post_save(sender, instance, created, **kwargs):
    """Post-save signal for SxP Pause model"""

    if created:
        # Update parent SxP status and pause information
        instance.sxp.status = 'paused'
        instance.sxp.paused_from = instance.paused_from
        instance.sxp.paused_till = instance.paused_till
        instance.sxp.npauses += 1
        instance.sxp.save(update_fields=['status', 'paused_from', 'paused_till', 'npauses'])

        # Create history record
        SxPHistory.objects.create(
            sxp=instance.sxp,
            txn_type='PAUSE',
            amount=instance.sxp.amount,
            cur=instance.sxp.cur,
            is_units=instance.sxp.is_units,
            all_units=instance.sxp.all_units,
            src_scheme=instance.sxp.src_scheme,
            dest_scheme=instance.sxp.dest_scheme or '',
            folio=instance.sxp.src_folio or '',
            dest_folio=instance.sxp.dest_folio or '',
            date=instance.paused_from,
            phys_or_demat=instance.sxp.phys_or_demat,
            status='PAUSED',
            member=instance.sxp.member.member_id,
            ucc=instance.sxp.investor.client_code,
            regst_no=instance.sxp.reg_no or ''
        )

        logger.info(f"SxP {instance.sxp.reg_no} paused for {instance.ninstallments} installments")


@receiver(post_save, sender=SxPTopup)
def sxp_topup_post_save(sender, instance, created, **kwargs):
    """Post-save signal for SxP Topup model"""

    if created:
        # Create history record
        SxPHistory.objects.create(
            sxp=instance.sxp,
            txn_type='TOPUP',
            amount=instance.amount,
            cur=instance.cur,
            is_units=False,
            all_units=False,
            src_scheme=instance.sxp.src_scheme,
            dest_scheme=instance.sxp.dest_scheme or '',
            folio=instance.sxp.src_folio or '',
            dest_folio=instance.sxp.dest_folio or '',
            date=instance.start_date,
            payment_ref_id=instance.payment_ref_id,
            phys_or_demat=instance.sxp.phys_or_demat,
            status='TOPUP_REGISTERED',
            member=instance.sxp.member.member_id,
            ucc=instance.sxp.investor.client_code,
            regst_no=instance.sxp.reg_no or ''
        )

        logger.info(f"Topup created for SxP {instance.sxp.reg_no} - Amount: {instance.amount}")


@receiver(pre_save, sender=SxPPause)
def sxp_pause_pre_save(sender, instance, **kwargs):
    """Pre-save signal for SxP Pause model"""

    # Calculate pause end date if not provided
    if not instance.paused_till and instance.paused_from and instance.ninstallments:
        from dateutil.relativedelta import relativedelta

        freq_delta_map = {
            'm': relativedelta(months=1),
            'w': relativedelta(weeks=1),
            'f': relativedelta(weeks=2),
            'q': relativedelta(months=3),
            'h': relativedelta(months=6),
            'y': relativedelta(years=1),
            'd': relativedelta(days=1)
        }

        delta = freq_delta_map.get(instance.sxp.freq, relativedelta(months=1))

        # Calculate end date
        end_date = instance.paused_from
        for _ in range(instance.ninstallments):
            end_date += delta

        instance.paused_till = end_date


@receiver(sxp_execution_completed)
def handle_sxp_execution_completed(sender, instance, order_id, amount, **kwargs):
    """Handle successful SxP execution"""
    logger.info(f"SxP {instance.reg_no} execution completed - Order: {order_id}, Amount: {amount}")

    # Update SxP statistics
    instance.n_installment_paid += 1
    instance.total_amt_paid += amount
    instance.previous_paid_date = timezone.now()

    # Calculate next due date
    from dateutil.relativedelta import relativedelta

    freq_delta_map = {
        'm': relativedelta(months=1),
        'w': relativedelta(weeks=1),
        'f': relativedelta(weeks=2),
        'q': relativedelta(months=3),
        'h': relativedelta(months=6),
        'y': relativedelta(years=1),
        'd': relativedelta(days=1)
    }

    delta = freq_delta_map.get(instance.freq, relativedelta(months=1))

    if instance.next_due_date:
        instance.next_due_date += delta

    # Check if SxP should be matured
    if instance.ninstallments and instance.n_installment_paid >= instance.ninstallments:
        instance.status = 'matured'
        logger.info(f"SxP {instance.reg_no} has completed all installments and is now matured")

    instance.save(update_fields=[
        'n_installment_paid', 'total_amt_paid', 'previous_paid_date',
        'next_due_date', 'status'
    ])

    # Create history record
    SxPHistory.objects.create(
        sxp=instance,
        order_id=order_id,
        txn_type='EXECUTION',
        amount=amount,
        cur=instance.cur,
        is_units=instance.is_units,
        all_units=instance.all_units,
        src_scheme=instance.src_scheme,
        dest_scheme=instance.dest_scheme or '',
        folio=instance.src_folio or '',
        dest_folio=instance.dest_folio or '',
        date=timezone.now().date(),
        phys_or_demat=instance.phys_or_demat,
        status='EXECUTED',
        member=instance.member.member_id,
        ucc=instance.investor.client_code,
        regst_no=instance.reg_no or ''
    )


@receiver(sxp_payment_failed)
def handle_sxp_payment_failed(sender, instance, order_id, reason, **kwargs):
    """Handle failed SxP payment"""
    logger.warning(f"SxP {instance.reg_no} payment failed - Order: {order_id}, Reason: {reason}")

    # Update missed payments count
    instance.npayments_missed += 1

    # Check for auto-cancellation threshold (configurable)
    MAX_CONSECUTIVE_FAILURES = 3  # This should be configurable

    if instance.npayments_missed >= MAX_CONSECUTIVE_FAILURES:
        instance.status = 'autocancelled'
        logger.error(f"SxP {instance.reg_no} auto-cancelled due to {instance.npayments_missed} consecutive failures")

    instance.save(update_fields=['npayments_missed', 'status'])

    # Create history record
    SxPHistory.objects.create(
        sxp=instance,
        order_id=order_id,
        txn_type='PAYMENT_FAILURE',
        amount=instance.amount,
        cur=instance.cur,
        is_units=instance.is_units,
        all_units=instance.all_units,
        src_scheme=instance.src_scheme,
        dest_scheme=instance.dest_scheme or '',
        folio=instance.src_folio or '',
        dest_folio=instance.dest_folio or '',
        date=timezone.now().date(),
        phys_or_demat=instance.phys_or_demat,
        status='PAYMENT_FAILED',
        member=instance.member.member_id,
        ucc=instance.investor.client_code,
        regst_no=instance.reg_no or ''
    )


@receiver(post_save, sender=SxPPause)
def handle_sxp_resume(sender, instance, **kwargs):
    """Handle SxP resume when pause is completed"""

    if instance.status == 'COMPLETED':
        # Resume the SxP
        instance.sxp.status = 'active'
        instance.sxp.paused_from = None
        instance.sxp.paused_till = None
        instance.sxp.save(update_fields=['status', 'paused_from', 'paused_till'])

        # Create history record
        SxPHistory.objects.create(
            sxp=instance.sxp,
            txn_type='RESUME',
            amount=instance.sxp.amount,
            cur=instance.sxp.cur,
            is_units=instance.sxp.is_units,
            all_units=instance.sxp.all_units,
            src_scheme=instance.sxp.src_scheme,
            dest_scheme=instance.sxp.dest_scheme or '',
            folio=instance.sxp.src_folio or '',
            dest_folio=instance.sxp.dest_folio or '',
            date=timezone.now().date(),
            phys_or_demat=instance.sxp.phys_or_demat,
            status='RESUMED',
            member=instance.sxp.member.member_id,
            ucc=instance.sxp.investor.client_code,
            regst_no=instance.sxp.reg_no or ''
        )

        logger.info(f"SxP {instance.sxp.reg_no} resumed after pause completion")


@receiver(post_delete, sender=SxP)
def sxp_post_delete(sender, instance, **kwargs):
    """Post-delete signal for SxP model"""
    logger.warning(f"SxP deleted: {instance.reg_no} for investor {instance.investor.client_code}")


# Cache management
@receiver(post_save, sender=SxP)
def update_sxp_cache(sender, instance, **kwargs):
    """Update cache after SxP changes"""
    from django.core.cache import cache

    cache_keys = [
        f"sxp_{instance.id}",
        f"investor_sxps_{instance.investor.id}",
        f"member_sxps_{instance.member.id}",
        f"scheme_sxps_{instance.src_scheme}",
    ]

    cache.delete_many(cache_keys)
    logger.debug(f"Cache cleared for SxP {instance.reg_no}")
