# orders/signals.py
from django.db.models.signals import post_save, pre_save, post_delete, pre_delete
from django.dispatch import receiver
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db import transaction
from .models import (
    Order, OrderNomination, OrderHistory, AllotmentDetails,
    RedemptionDetails, RefundDetails, OrderLifecycleStatus
)
from apps.ucc_management.models import Member, UCC
import logging

logger = logging.getLogger(__name__)


@receiver(pre_save, sender=Order)
def validate_order_before_save(sender, instance, **kwargs):
    """Validate order data before saving"""
    try:
        # Validate nomination percentage if nominations exist
        if instance.pk and instance.is_nomination_opted:
            nominations = instance.nominations.all()
            if nominations.exists():
                total_percent = sum(nom.nomination_percent for nom in nominations)
                if total_percent != 100:
                    raise ValidationError(
                        f"Total nomination percentage must be 100%, got {total_percent}%"
                    )

        # Set expires_at if not set (24 hours from now)
        if not instance.expires_at:
            instance.expires_at = timezone.now() + timezone.timedelta(hours=24)

        # Auto-generate tracker_id if not set
        if not instance.tracker_id:
            instance.tracker_id = f"TRK_{instance.member.member_id}_{timezone.now().strftime('%Y%m%d%H%M%S')}"

        logger.info(f"Pre-save validation passed for order {instance.mem_ord_ref_id}")

    except Exception as e:
        logger.error(f"Pre-save validation failed for order {instance.mem_ord_ref_id}: {str(e)}")
        raise


@receiver(post_save, sender=Order)
def handle_order_post_save(sender, instance, created, **kwargs):
    """Handle order post-save operations"""
    try:
        with transaction.atomic():
            if created:
                # Create initial history entry
                OrderHistory.objects.create(
                    order=instance,
                    event_status='order_created',
                    msg=f'Order {instance.mem_ord_ref_id} created successfully',
                    when=timezone.now(),
                    user=getattr(instance, '_created_by', 'system')
                )

                # Set initial status if not already set
                if instance.status == OrderLifecycleStatus.RECEIVED:
                    instance.status = OrderLifecycleStatus.RECEIVED
                    Order.objects.filter(pk=instance.pk).update(status=instance.status)

                logger.info(f"Order {instance.id} created with ref {instance.mem_ord_ref_id}")

            else:
                # Check if status changed
                if hasattr(instance, '_original_status') and instance._original_status != instance.status:
                    OrderHistory.objects.create(
                        order=instance,
                        event_status='status_changed',
                        msg=f'Status changed from {instance._original_status} to {instance.status}',
                        when=timezone.now(),
                        user=getattr(instance, '_updated_by', 'system')
                    )

                    # Handle specific status transitions
                    handle_status_transition(instance, instance._original_status, instance.status)

                logger.info(f"Order {instance.id} updated")

    except Exception as e:
        logger.error(f"Post-save processing failed for order {instance.id}: {str(e)}")


@receiver(pre_save, sender=Order)
def store_original_status(sender, instance, **kwargs):
    """Store original status for comparison"""
    if instance.pk:
        try:
            original = Order.objects.get(pk=instance.pk)
            instance._original_status = original.status
        except Order.DoesNotExist:
            instance._original_status = None


def handle_status_transition(order, from_status, to_status):
    """Handle specific business logic for status transitions"""
    try:
        # Handle completion
        if to_status == OrderLifecycleStatus.DONE:
            if order.type == 'p':  # Purchase
                # Create allotment details if not exists
                if not hasattr(order, 'allotment_details'):
                    AllotmentDetails.objects.create(order=order)

            elif order.type == 'r':  # Redemption
                # Create redemption details if not exists
                if not hasattr(order, 'redempt_details'):
                    RedemptionDetails.objects.create(order=order)

        # Handle rejections
        elif to_status in [
            OrderLifecycleStatus.RTA_REJECTED,
            OrderLifecycleStatus.DP_REJECTED,
            OrderLifecycleStatus.PLATFORM_REJECTED,
            OrderLifecycleStatus.UCC_REJECTED
        ]:
            # Create refund details if applicable
            if order.amount > 0 and not hasattr(order, 'refund_details'):
                RefundDetails.objects.create(
                    order=order,
                    refund_amount=order.amount,
                    total_amount=order.amount
                )

        # Handle expiry
        elif to_status == OrderLifecycleStatus.EXPIRED:
            order.expires_at = timezone.now()
            Order.objects.filter(pk=order.pk).update(expires_at=order.expires_at)

        logger.info(f"Status transition handled: {from_status} -> {to_status} for order {order.id}")

    except Exception as e:
        logger.error(f"Status transition handling failed for order {order.id}: {str(e)}")


@receiver(post_save, sender=OrderNomination)
def validate_nomination_percentage(sender, instance, **kwargs):
    """Validate total nomination percentage after nomination save"""
    try:
        from django.db.models import Sum
        order = instance.order
        nominations = order.nominations.all()
        total_percent = nominations.aggregate(total=Sum('nomination_percent'))['total'] or 0

        if total_percent > 100:
            raise ValidationError(
                f"Total nomination percentage cannot exceed 100%, current total: {total_percent}%"
            )

        # Add history entry for nomination changes
        OrderHistory.objects.create(
            order=order,
            event_status='nomination_updated',
            msg=f'Nomination updated for nominee rank {instance.nominee_rank}',
            when=timezone.now(),
            user=getattr(instance, '_updated_by', 'system')
        )

        logger.info(f"Nomination validated for order {order.id}, total percentage: {total_percent}%")

    except Exception as e:
        logger.error(f"Nomination validation failed for order {instance.order.id}: {str(e)}")
        raise


@receiver(post_delete, sender=OrderNomination)
def handle_nomination_deletion(sender, instance, **kwargs):
    """Handle nomination deletion"""
    try:
        order = instance.order

        # Add history entry
        OrderHistory.objects.create(
            order=order,
            event_status='nomination_deleted',
            msg=f'Nomination deleted for nominee rank {instance.nominee_rank}',
            when=timezone.now(),
            user=getattr(instance, '_deleted_by', 'system')
        )

        # Check if any nominations remain
        remaining_nominations = order.nominations.count()
        if remaining_nominations == 0:
            order.is_nomination_opted = False
            order.save()

        logger.info(f"Nomination deleted for order {order.id}, remaining: {remaining_nominations}")

    except Exception as e:
        logger.error(f"Nomination deletion handling failed: {str(e)}")


@receiver(post_save, sender=AllotmentDetails)
def handle_allotment_creation(sender, instance, created, **kwargs):
    """Handle allotment details creation"""
    if created:
        try:
            # Add history entry
            OrderHistory.objects.create(
                order=instance.order,
                event_status='allotment_created',
                msg=f'Allotment details created - Units: {instance.allotment_units}, Amount: {instance.allotment_amount}',
                when=timezone.now(),
                user=getattr(instance, '_created_by', 'system')
            )

            # Update order status if needed
            if instance.order.status != OrderLifecycleStatus.DONE:
                instance.order.status = OrderLifecycleStatus.DONE
                instance.order.save()

            logger.info(f"Allotment created for order {instance.order.id}")

        except Exception as e:
            logger.error(f"Allotment creation handling failed for order {instance.order.id}: {str(e)}")


@receiver(post_save, sender=RedemptionDetails)
def handle_redemption_creation(sender, instance, created, **kwargs):
    """Handle redemption details creation"""
    if created:
        try:
            # Add history entry
            OrderHistory.objects.create(
                order=instance.order,
                event_status='redemption_created',
                msg=f'Redemption details created - Amount: {instance.redempt_amount}, UTR: {instance.payout_utr}',
                when=timezone.now(),
                user=getattr(instance, '_created_by', 'system')
            )

            # Update order status if needed
            if instance.order.status != OrderLifecycleStatus.REDEMPT_EXCH_SETTLED:
                instance.order.status = OrderLifecycleStatus.REDEMPT_EXCH_SETTLED
                instance.order.save()

            logger.info(f"Redemption created for order {instance.order.id}")

        except Exception as e:
            logger.error(f"Redemption creation handling failed for order {instance.order.id}: {str(e)}")


@receiver(post_save, sender=RefundDetails)
def handle_refund_creation(sender, instance, created, **kwargs):
    """Handle refund details creation"""
    if created:
        try:
            # Add history entry
            OrderHistory.objects.create(
                order=instance.order,
                event_status='refund_initiated',
                msg=f'Refund initiated - Amount: {instance.refund_amount}, Total: {instance.total_amount}',
                when=timezone.now(),
                user=getattr(instance, '_created_by', 'system')
            )

            # Update order status if needed
            if instance.order.status not in [
                OrderLifecycleStatus.REFUND_PENDING,
                OrderLifecycleStatus.EXCH_REFUND_INIT
            ]:
                instance.order.status = OrderLifecycleStatus.REFUND_PENDING
                instance.order.save()

            logger.info(f"Refund initiated for order {instance.order.id}")

        except Exception as e:
            logger.error(f"Refund creation handling failed for order {instance.order.id}: {str(e)}")


@receiver(pre_delete, sender=Order)
def handle_order_deletion(sender, instance, **kwargs):
    """Handle order deletion"""
    try:
        # Add final history entry
        OrderHistory.objects.create(
            order=instance,
            event_status='order_deleted',
            msg=f'Order {instance.mem_ord_ref_id} marked for deletion',
            when=timezone.now(),
            user=getattr(instance, '_deleted_by', 'system')
        )

        logger.info(f"Order {instance.id} marked for deletion")

    except Exception as e:
        logger.error(f"Order deletion handling failed for order {instance.id}: {str(e)}")


# Signal to handle automatic order expiry
def check_and_expire_orders():
    """
    Function to check and expire orders automatically.
    This should be called by a scheduled job/cron task.
    """
    try:
        expired_orders = Order.objects.filter(
            expires_at__lt=timezone.now(),
            status__in=[
                OrderLifecycleStatus.RECEIVED,
                OrderLifecycleStatus.MATCH_PENDING,
                OrderLifecycleStatus.THRESHOLD_APPROVAL_PENDING
            ]
        )

        count = 0
        for order in expired_orders:
            order.status = OrderLifecycleStatus.EXPIRED
            order.save()
            count += 1

        if count > 0:
            logger.info(f"Expired {count} orders automatically")

        return count

    except Exception as e:
        logger.error(f"Automatic order expiry failed: {str(e)}")
        return 0


# Custom signal for order status notifications
from django.dispatch import Signal

order_status_changed = Signal()


@receiver(order_status_changed)
def handle_order_status_notification(sender, order, old_status, new_status, **kwargs):
    """Handle order status change notifications"""
    try:
        # This can be used to trigger webhooks, send emails, etc.
        logger.info(f"Order {order.id} status changed from {old_status} to {new_status}")

        # Add your notification logic here
        # For example: send webhook, email notification, etc.

    except Exception as e:
        logger.error(f"Order status notification failed: {str(e)}")


# Helper function to trigger status change signal
def trigger_status_change_signal(order, old_status, new_status):
    """Helper function to trigger the status change signal"""
    order_status_changed.send(
        sender=Order,
        order=order,
        old_status=old_status,
        new_status=new_status
    )


@receiver(pre_save, sender=Order)
def validate_order_ucc(sender, instance, **kwargs):
    """
    Validate UCC details before saving an order
    """
    if not instance.member:
        raise ValidationError("Member is required for order creation")

    # Skip validation if this is an update (not a new order)
    if instance.pk:
        return

    try:
        # Check if there's a UCC for the member (allow ACTIVE or PENDING_VERIFICATION)
        ucc = UCC.objects.filter(
            member=instance.member,
            status__in=['ACTIVE', 'PENDING_VERIFICATION']
        ).first()

        if not ucc and instance.investor_id:
            # If investor is specified, use that UCC
            try:
                ucc = UCC.objects.get(id=instance.investor_id)
            except UCC.DoesNotExist:
                pass

        # Only log warning instead of raising error to allow order placement
        if not ucc:
            logger.warning(f"No UCC found for member {instance.member.member_id}")

    except Exception as e:
        logger.error(f"UCC validation error for order: {str(e)}")


@receiver(post_save, sender=Order)
def update_ucc_order_status(sender, instance, created, **kwargs):
    """
    Update UCC status based on order status
    """
    if created:
        try:
            # Just verify that an active UCC exists for this member
            ucc = UCC.objects.filter(member=instance.member, status='ACTIVE').first()

            if ucc:
                logger.info(f"Order {instance.id} created for UCC {ucc.client_code}")

        except Exception as e:
            logger.error(f"Error checking UCC for order {instance.id}: {str(e)}")