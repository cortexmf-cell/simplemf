"""
Payment Management Signals - Fixed Version
Signal handlers for payment-related events in BSE StARMF v2 API
Handles payment lifecycle, matching, refunds, and gateway transactions
"""
from django.db.models.signals import post_save, pre_save, post_delete
from django.dispatch import receiver
from django.utils import timezone
from django.db import transaction
from django.core.exceptions import ValidationError
from decimal import Decimal
import logging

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
    NAVMaster,
    MISStatusChoices,
    PaymentGatewayStatusChoices,
    RefundStatusChoices,
)

logger = logging.getLogger(__name__)


# ============================================================================
# PAYMENT AGGREGATOR MIS SIGNALS
# ============================================================================

@receiver(post_save, sender=PaymentAggregatorMIS)
def handle_payment_mis_created(sender, instance, created, **kwargs):
    """
    Handle PaymentAggregatorMIS creation
    API Reference: Section 6.2.6.1 - upload_mis
    
    Actions:
    - Log payment receipt
    - Trigger automatic matching if applicable
    - Create audit trail entry
    """
    if created:
        logger.info(
            f"Payment MIS created: {instance.payment_ref_id} - "
            f"Agency: {instance.agency_code} - Amount: {instance.amount} - "
            f"MIS Type: {instance.get_mis_type_display()}"
        )
        
        # Auto-match for specific MIS types with order number
        if instance.exch_order_num and instance.status == MISStatusChoices.ACCEPTED:
            try:
                from .tasks import auto_match_payment_to_order
                # Trigger async task for automatic matching
                auto_match_payment_to_order.delay(instance.id)
                logger.info(f"Triggered auto-match for MIS {instance.id}")
            except ImportError:
                logger.warning("Payment auto-match task not available")
        
        # Log for XSIP/OTM types
        if instance.mis_type in ['XSIP', 'OTM']:
            logger.info(
                f"XSIP/OTM payment received: UMRN {instance.umrn_ref} - "
                f"Ref: {instance.payment_ref_id}"
            )


@receiver(pre_save, sender=PaymentAggregatorMIS)
def validate_payment_mis_status_change(sender, instance, **kwargs):
    """
    Validate status changes for PaymentAggregatorMIS
    API Reference: Section 7.4.58 - mis_status
    
    Actions:
    - Ensure status transitions are valid
    - Set processed_at timestamp
    - Validate duplicate submission
    """
    if instance.pk:
        try:
            old_instance = PaymentAggregatorMIS.objects.get(pk=instance.pk)
            
            # Set processed_at when status changes from PENDING
            if old_instance.status == MISStatusChoices.PENDING and instance.status != MISStatusChoices.PENDING:
                if not instance.processed_at:
                    instance.processed_at = timezone.now()
                    
            # Log status change
            if old_instance.status != instance.status:
                logger.info(
                    f"Payment MIS {instance.payment_ref_id} status changed: "
                    f"{old_instance.get_status_display()} → {instance.get_status_display()}"
                )
                
                # If rejected, log reason
                if instance.status == MISStatusChoices.REJECTED:
                    logger.warning(
                        f"Payment MIS {instance.payment_ref_id} rejected. "
                        f"Remark: {instance.remark}"
                    )
                    
        except PaymentAggregatorMIS.DoesNotExist:
            pass
    else:
        # New record - check for duplicate
        # API spec: "If the same request is submitted more than once for the same 
        # payment_ref_id, then subsequent requests will be ignored."
        existing = PaymentAggregatorMIS.objects.filter(
            payment_ref_id=instance.payment_ref_id,
            agency_code=instance.agency_code,
            bank_txn_ref=instance.bank_txn_ref
        ).exists()
        
        if existing:
            logger.warning(
                f"Duplicate MIS submission detected: {instance.payment_ref_id} - "
                f"Agency: {instance.agency_code}"
            )
            # Note: The API spec says to ignore duplicates, so this should be 
            # handled at the view/serializer level, not here


# ============================================================================
# PAYMENT GATEWAY TRANSACTION SIGNALS
# ============================================================================

@receiver(post_save, sender=PaymentGatewayTransaction)
def handle_payment_gateway_created(sender, instance, created, **kwargs):
    """
    Handle PaymentGatewayTransaction creation
    API Reference: Section 6.2.13 - Payment Gateway APIs
    
    Actions:
    - Log payment transaction initiation
    - Validate order IDs exist
    """
    if created:
        logger.info(
            f"Payment Gateway Transaction created: {instance.transaction_id} - "
            f"Amount: {instance.amount} - UCC: {instance.ucc.client_code} - "
            f"Orders: {instance.order_ids}"
        )
        
        # Log payment modes
        logger.info(
            f"PG {instance.transaction_id} payment modes: {instance.payment_modes}"
        )


@receiver(pre_save, sender=PaymentGatewayTransaction)
def handle_payment_gateway_status_change(sender, instance, **kwargs):
    """
    Handle PaymentGatewayTransaction status changes
    API Reference: Section 7.4.63 - wh_event (Payment Gateway events)
    
    Status transitions:
    - agency_pending → agency_inprocess → agency_approved/agency_rejected/agency_cancelled
    
    Actions:
    - Set completed_at timestamp for terminal statuses
    - Trigger webhook notifications
    - Create payment mappings on approval
    """
    if instance.pk:
        try:
            old_instance = PaymentGatewayTransaction.objects.get(pk=instance.pk)
            
            # Set completed_at for terminal statuses
            terminal_statuses = [
                PaymentGatewayStatusChoices.AGENCY_APPROVED,
                PaymentGatewayStatusChoices.AGENCY_REJECTED,
                PaymentGatewayStatusChoices.AGENCY_CANCELLED
            ]
            
            if instance.status in terminal_statuses and not instance.completed_at:
                instance.completed_at = timezone.now()
            
            # Log status change
            if old_instance.status != instance.status:
                logger.info(
                    f"PG Transaction {instance.transaction_id} status changed: "
                    f"{old_instance.get_status_display()} → {instance.get_status_display()}"
                )
                
                # Handle approved status
                if instance.status == PaymentGatewayStatusChoices.AGENCY_APPROVED:
                    logger.info(
                        f"Payment approved: {instance.transaction_id} - "
                        f"Ref: {instance.payment_ref_id}"
                    )
                    
                    # Trigger order matching in post_save to avoid transaction issues
                
                # Handle rejected/cancelled status
                elif instance.status in [PaymentGatewayStatusChoices.AGENCY_REJECTED, 
                                        PaymentGatewayStatusChoices.AGENCY_CANCELLED]:
                    logger.warning(
                        f"Payment {instance.get_status_display()}: {instance.transaction_id} - "
                        f"Error: {instance.error_message}"
                    )
                    
        except PaymentGatewayTransaction.DoesNotExist:
            pass


@receiver(post_save, sender=PaymentGatewayTransaction)
def create_payment_mappings_on_approval(sender, instance, created, **kwargs):
    """
    Create OrderPaymentMapping when payment is approved
    Only runs for approved payments
    """
    if not created and instance.status == PaymentGatewayStatusChoices.AGENCY_APPROVED:
        # Check if mappings already exist
        existing_mappings = OrderPaymentMapping.objects.filter(
            pg_transaction=instance
        ).exists()
        
        if not existing_mappings and instance.order_ids:
            try:
                # Import Order model here to avoid circular imports
                from apps.order_management.models import Order
                
                # Calculate amount per order (equal distribution)
                orders = Order.objects.filter(id__in=instance.order_ids)
                order_count = orders.count()
                
                if order_count > 0:
                    amount_per_order = instance.amount / order_count
                    
                    with transaction.atomic():
                        for order in orders:
                            OrderPaymentMapping.objects.create(
                                order=order,
                                pg_transaction=instance,
                                matched_amount=amount_per_order,
                                is_full_match=True,  # Adjust based on business logic
                                is_partial_match=False
                            )
                    
                    logger.info(
                        f"Created payment mappings for PG {instance.transaction_id} - "
                        f"{order_count} orders"
                    )
            except Exception as e:
                logger.error(
                    f"Failed to create payment mappings for PG {instance.transaction_id}: {e}"
                )


# ============================================================================
# ORDER PAYMENT MAPPING SIGNALS
# ============================================================================

@receiver(post_save, sender=OrderPaymentMapping)
def handle_order_payment_mapping_created(sender, instance, created, **kwargs):
    """
    Handle OrderPaymentMapping creation
    API Reference: Section 7.3.33 through 7.3.46 - Order payment tracking
    
    Actions:
    - Log mapping creation
    - Update order payment status (handled by order signals)
    - Set settlement information
    """
    if created:
        payment_source = "PA MIS" if instance.pa_mis else "PG Transaction"
        payment_id = instance.pa_mis.payment_ref_id if instance.pa_mis else instance.pg_transaction.transaction_id
        
        logger.info(
            f"Payment-Order mapping created: {payment_source} {payment_id} "
            f"→ Order {instance.order_id} - Amount: {instance.matched_amount} - "
            f"Type: {'Full' if instance.is_full_match else 'Partial'}"
        )
        
        # Log settlement info if available
        if instance.settlement_number:
            logger.info(
                f"Order {instance.order_id} settlement: {instance.settlement_number} "
                f"on {instance.settlement_date}"
            )


@receiver(post_delete, sender=OrderPaymentMapping)
def handle_order_payment_mapping_deleted(sender, instance, **kwargs):
    """
    Handle OrderPaymentMapping deletion
    
    Actions:
    - Log deletion
    - Trigger order status recalculation
    """
    logger.info(
        f"Payment-Order mapping deleted: Order {instance.order_id} - "
        f"Amount: {instance.matched_amount}"
    )
    
    # Trigger order status update (handled by order signals)
    try:
        from apps.order_management.models import Order
        order = Order.objects.get(pk=instance.order_id)
        # Order signals will handle status recalculation
        order.save(update_fields=['updated_at'])
    except Exception as e:
        logger.error(f"Failed to trigger order update: {e}")


# ============================================================================
# REFUND DETAIL SIGNALS
# ============================================================================

@receiver(post_save, sender=RefundDetail)
def handle_refund_created(sender, instance, created, **kwargs):
    """
    Handle RefundDetail creation
    API Reference: Section 7.3.43 - refund_details
    
    Actions:
    - Log refund initiation
    - Create initial refund history entry
    - Update order status to refund pending
    """
    if created:
        logger.info(
            f"Refund created for Order {instance.order_id} - "
            f"Amount: {instance.refund_amount} + Interest: {instance.interest_amount} "
            f"= Total: {instance.total_amount} - Status: {instance.get_status_display()}"
        )
        
        # Create initial history entry
        RefundHistory.objects.create(
            refund_detail=instance,
            refund_release_date=timezone.now().date(),
            refund_status=instance.status
        )
        
        # Log due date
        if instance.refund_due_date:
            logger.info(
                f"Refund for Order {instance.order_id} due by {instance.refund_due_date}"
            )


@receiver(pre_save, sender=RefundDetail)
def handle_refund_status_change(sender, instance, **kwargs):
    """
    Handle RefundDetail status changes
    
    Status flow:
    PENDING → INITIATED → COMPLETED/FAILED/REVERSED
    """
    if instance.pk:
        try:
            old_instance = RefundDetail.objects.get(pk=instance.pk)
            
            # Log status change
            if old_instance.status != instance.status:
                logger.info(
                    f"Refund {instance.id} (Order {instance.order_id}) status changed: "
                    f"{old_instance.get_status_display()} → {instance.get_status_display()}"
                )
                
                # Log completion
                if instance.status == RefundStatusChoices.COMPLETED:
                    logger.info(
                        f"Refund completed for Order {instance.order_id} - "
                        f"Total: {instance.total_amount}"
                    )
                
                # Log failure
                elif instance.status == RefundStatusChoices.FAILED:
                    logger.error(
                        f"Refund failed for Order {instance.order_id}"
                    )
                
                # Will create history entry in post_save
                
        except RefundDetail.DoesNotExist:
            pass


@receiver(post_save, sender=RefundDetail)
def create_refund_history_on_status_change(sender, instance, created, **kwargs):
    """
    Create RefundHistory entry when refund status changes
    """
    if not created and instance.pk:
        try:
            old_instance = RefundDetail.objects.get(pk=instance.pk)
            if old_instance.status != instance.status:
                RefundHistory.objects.create(
                    refund_detail=instance,
                    refund_release_date=timezone.now().date(),
                    refund_status=instance.status
                )
                logger.info(
                    f"Refund history entry created for status change: "
                    f"{old_instance.get_status_display()} → {instance.get_status_display()}"
                )
        except RefundDetail.DoesNotExist:
            pass


# ============================================================================
# REFUND HISTORY SIGNALS
# ============================================================================

@receiver(post_save, sender=RefundHistory)
def handle_refund_history_created(sender, instance, created, **kwargs):
    """
    Handle RefundHistory creation
    API Reference: Section 7.3.44 - refund_hist
    
    Actions:
    - Log refund attempt/event
    - Sync parent refund detail status
    """
    if created:
        logger.info(
            f"Refund history entry created for Refund {instance.refund_detail_id} - "
            f"Status: {instance.get_refund_status_display()} - "
            f"Date: {instance.refund_release_date}"
        )
        
        # Log UTR if available
        if instance.refund_utr:
            logger.info(
                f"Refund UTR: {instance.refund_utr} for Refund {instance.refund_detail_id}"
            )
        
        # Log reversal if applicable
        if instance.reversal_date and instance.reversal_utr:
            logger.warning(
                f"Refund reversed: {instance.refund_utr} → {instance.reversal_utr} "
                f"on {instance.reversal_date}"
            )


# ============================================================================
# ALLOTMENT DETAIL SIGNALS
# ============================================================================

@receiver(post_save, sender=AllotmentDetail)
def handle_allotment_created(sender, instance, created, **kwargs):
    """
    Handle AllotmentDetail creation
    API Reference: Section 7.3.41 - allotment_details
    
    Actions:
    - Log allotment
    - Calculate and validate NAV-based values
    - Update order status (via order model signals)
    """
    if created:
        logger.info(
            f"Allotment created for Order {instance.order_id} - "
            f"Type: {instance.allotment_partial_full} - "
            f"Units: {instance.allotment_units} - "
            f"Amount: {instance.allotment_amount} - "
            f"NAV: {instance.allotment_nav} - "
            f"Folio: {instance.folio}"
        )
        
        # Log charges
        if instance.stt or instance.stamp_duty:
            logger.info(
                f"Allotment charges for Order {instance.order_id} - "
                f"STT: {instance.stt}, Stamp Duty: {instance.stamp_duty}"
            )
        
        # Log partial allotment
        if instance.allotment_partial_full == 'PARTIAL':
            logger.warning(
                f"Partial allotment for Order {instance.order_id} - "
                f"Allotted: {instance.allotment_units}, "
                f"Short: {instance.short_units} units"
            )


@receiver(pre_save, sender=AllotmentDetail)
def validate_allotment_calculations(sender, instance, **kwargs):
    """
    Validate allotment calculations before save
    """
    # Validate NAV calculation
    calculated_amount = instance.allotment_units * instance.allotment_nav
    if abs(calculated_amount - instance.allotment_amount) > Decimal('1.00'):
        logger.warning(
            f"Allotment amount mismatch for Order {instance.order_id}: "
            f"Expected ~{calculated_amount}, Got {instance.allotment_amount}"
        )


# ============================================================================
# REDEMPTION DETAIL SIGNALS
# ============================================================================

@receiver(post_save, sender=RedemptionDetail)
def handle_redemption_created(sender, instance, created, **kwargs):
    """
    Handle RedemptionDetail creation
    API Reference: Section 7.3.42 - redempt_details
    
    Actions:
    - Log redemption
    - Track payout status
    - Update order status (via order model signals)
    """
    if created:
        logger.info(
            f"Redemption created for Order {instance.order_id} - "
            f"Units: {instance.redemption_units} - "
            f"Amount: {instance.redemption_amount} - "
            f"NAV: {instance.redemption_nav} - "
            f"Folio: {instance.folio}"
        )
        
        # Log deductions
        if instance.tds or instance.exit_load:
            logger.info(
                f"Redemption deductions for Order {instance.order_id} - "
                f"TDS: {instance.tds}, Exit Load: {instance.exit_load}"
            )
        
        # Log payout info
        if instance.payout_date and instance.payout_utr:
            logger.info(
                f"Redemption payout for Order {instance.order_id} - "
                f"Date: {instance.payout_date}, UTR: {instance.payout_utr}, "
                f"Account: {instance.bank_account}"
            )


@receiver(pre_save, sender=RedemptionDetail)
def handle_redemption_payout_tracking(sender, instance, **kwargs):
    """
    Track redemption payout status changes
    """
    if instance.pk:
        try:
            old_instance = RedemptionDetail.objects.get(pk=instance.pk)
            
            # Log payout completion
            if not old_instance.payout_date and instance.payout_date:
                logger.info(
                    f"Redemption payout completed for Order {instance.order_id} - "
                    f"UTR: {instance.payout_utr} - Date: {instance.payout_date} - "
                    f"Mode: {instance.get_payment_mode_display()}"
                )
                
        except RedemptionDetail.DoesNotExist:
            pass
    
    # Validate redemption calculations
    gross_amount = instance.redemption_units * instance.redemption_nav
    net_amount = gross_amount - instance.tds - instance.exit_load
    
    if abs(net_amount - instance.redemption_amount) > Decimal('1.00'):
        logger.warning(
            f"Redemption amount mismatch for Order {instance.order_id}: "
            f"Expected ~{net_amount}, Got {instance.redemption_amount}"
        )


# ============================================================================
# BANK RECEIPT SIGNALS
# ============================================================================

@receiver(post_save, sender=PaymentBankReceipt)
def handle_bank_receipt_created(sender, instance, created, **kwargs):
    """
    Handle PaymentBankReceipt creation
    
    Actions:
    - Log bank statement entry
    - Trigger automatic matching
    """
    if created:
        logger.info(
            f"Bank receipt created: {instance.receipt_id} - "
            f"UTR: {instance.bank_txn_ref} - Amount: {instance.amount} - "
            f"Date: {instance.transaction_date} - Bank: {instance.bank_name}"
        )
        
        # Trigger auto-matching
        try:
            from .tasks import auto_match_bank_receipt
            auto_match_bank_receipt.delay(instance.id)
            logger.info(f"Triggered auto-match for bank receipt {instance.receipt_id}")
        except ImportError:
            logger.warning("Bank receipt auto-match task not available")


@receiver(pre_save, sender=PaymentBankReceipt)
def handle_bank_receipt_matching(sender, instance, **kwargs):
    """
    Handle bank receipt matching status changes
    """
    if instance.pk:
        try:
            old_instance = PaymentBankReceipt.objects.get(pk=instance.pk)
            
            # Set matched_at when is_matched changes to True
            if not old_instance.is_matched and instance.is_matched:
                if not instance.matched_at:
                    instance.matched_at = timezone.now()
                logger.info(
                    f"Bank receipt {instance.receipt_id} marked as matched"
                )
            
            # Clear matched_at if is_matched changes to False
            elif old_instance.is_matched and not instance.is_matched:
                instance.matched_at = None
                logger.info(
                    f"Bank receipt {instance.receipt_id} marked as unmatched"
                )
                
        except PaymentBankReceipt.DoesNotExist:
            pass


# ============================================================================
# BANK RECEIPT ORDER MAPPING SIGNALS
# ============================================================================

@receiver(post_save, sender=OrderBankReceiptMapping)
def handle_bank_receipt_mapping_created(sender, instance, created, **kwargs):
    """
    Handle OrderBankReceiptMapping creation
    
    Actions:
    - Log mapping
    - Update bank receipt matching status
    - Update order payment tracking
    """
    if created:
        logger.info(
            f"Bank Receipt-Order mapping created: Receipt {instance.bank_receipt.receipt_id} "
            f"→ Order {instance.order_id} - Amount: {instance.matched_amount} - "
            f"Auto-matched: {instance.is_auto_matched}"
        )
        
        # Update bank receipt as matched if not already
        if not instance.bank_receipt.is_matched:
            PaymentBankReceipt.objects.filter(pk=instance.bank_receipt_id).update(
                is_matched=True,
                matched_at=timezone.now()
            )


@receiver(post_delete, sender=OrderBankReceiptMapping)
def handle_bank_receipt_mapping_deleted(sender, instance, **kwargs):
    """
    Handle OrderBankReceiptMapping deletion
    
    Actions:
    - Log deletion
    - Check if bank receipt still has active mappings
    - Update matching status accordingly
    """
    logger.info(
        f"Bank Receipt-Order mapping deleted: Receipt {instance.bank_receipt.receipt_id} "
        f"→ Order {instance.order_id}"
    )
    
    # Check if bank receipt still has other active mappings
    remaining_mappings = OrderBankReceiptMapping.objects.filter(
        bank_receipt=instance.bank_receipt
    ).exclude(pk=instance.pk).exists()
    
    if not remaining_mappings:
        PaymentBankReceipt.objects.filter(pk=instance.bank_receipt_id).update(
            is_matched=False,
            matched_at=None
        )
        logger.info(
            f"Bank receipt {instance.bank_receipt.receipt_id} marked as unmatched "
            f"(no remaining mappings)"
        )


# ============================================================================
# NAV MASTER SIGNALS
# ============================================================================

@receiver(post_save, sender=NAVMaster)
def handle_nav_master_created(sender, instance, created, **kwargs):
    """
    Handle NAVMaster creation
    API Reference: Section 6.2.8 - nav_master_list
    
    Actions:
    - Log NAV update
    - Validate NAV date
    """
    if created:
        logger.info(
            f"NAV created: {instance.bse_scheme_code} - "
            f"Date: {instance.nav_date} - NAV: {instance.nav} - "
            f"ISIN: {instance.isin}"
        )


@receiver(pre_save, sender=NAVMaster)
def validate_nav_update(sender, instance, **kwargs):
    """
    Validate NAV updates
    - Check for significant NAV changes
    - Validate NAV date
    """
    if instance.pk:
        try:
            old_instance = NAVMaster.objects.get(pk=instance.pk)
            
            # Check for significant NAV change (>10%)
            if old_instance.nav > 0:
                change_pct = abs((instance.nav - old_instance.nav) / old_instance.nav) * 100
                if change_pct > 10:
                    logger.warning(
                        f"Significant NAV change for {instance.bse_scheme_code}: "
                        f"{old_instance.nav} → {instance.nav} ({change_pct:.2f}%)"
                    )
                    
        except NAVMaster.DoesNotExist:
            pass