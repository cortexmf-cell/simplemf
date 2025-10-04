"""
Django signals for UCC Module
Handles business logic, validation, and audit logging
"""

from django.db.models.signals import post_save, pre_save, post_delete, m2m_changed
from django.dispatch import receiver
from django.core.exceptions import ValidationError
from django.db.models import Sum
from django.utils import timezone
import logging

from .models import (
    UCC, Holder, BankAccount, Depository, Nomination, Guardian,
    FATCA, AOF, AOFRIA, UCCIdentifier, HolderIdentifier
)

logger = logging.getLogger(__name__)


@receiver(pre_save, sender=UCC)
def validate_ucc_before_save(sender, instance, **kwargs):
    """
    Validate UCC constraints before saving
    """
    # Validate that at least one mode (physical or demat) is selected
    if not instance.is_client_physical and not instance.is_client_demat:
        raise ValidationError("At least one of physical or demat mode must be selected")

    # Validate nomination auth mode when nomination is opted
    if instance.is_nomination_opted and not instance.nomination_auth_mode:
        raise ValidationError("Nomination auth mode is required when nomination is opted")

    # Validate parent client code for multi UCC
    if instance.is_multi_ucc and not instance.parent_client_code:
        raise ValidationError("Parent client code is required for multi UCC")

    # Log status changes
    if instance.pk:
        try:
            old_instance = UCC.objects.get(pk=instance.pk)
            if old_instance.status != instance.status:
                logger.info(
                    f"UCC {instance.client_code} status changed from "
                    f"{old_instance.status} to {instance.status}"
                )
        except UCC.DoesNotExist:
            pass


@receiver(post_save, sender=UCC)
def handle_ucc_post_save(sender, instance, created, **kwargs):
    """
    Handle UCC post save operations
    """
    if created:
        logger.info(f"New UCC created: {instance.client_code} for member {instance.member.member_id}")

        # Create AOF record if physical mode is enabled
        if instance.is_client_physical:
            AOF.objects.get_or_create(ucc=instance)
            AOFRIA.objects.get_or_create(ucc=instance)

    # Update related records based on status
    if instance.status == 'ACTIVE':
        logger.info(f"UCC {instance.client_code} is now active")
    elif instance.status == 'INACTIVE':
        logger.info(f"UCC {instance.client_code} is now inactive")


@receiver(pre_save, sender=Holder)
def validate_holder_before_save(sender, instance, **kwargs):
    """
    Validate holder constraints before saving
    """
    # Validate PAN exempt category
    if not instance.is_pan_exempt and instance.pan_exempt_category:
        raise ValidationError("PAN exempt category should not be provided when PAN is not exempt")

    if instance.is_pan_exempt and not instance.pan_exempt_category:
        raise ValidationError("PAN exempt category is required when PAN is exempt")

    # Validate CKYC number for CKYC type
    if instance.kyc_type == 'C' and not instance.ckyc_number:
        raise ValidationError("CKYC number is required when KYC type is CKYC")


@receiver(post_save, sender=Holder)
def handle_holder_post_save(sender, instance, created, **kwargs):
    """
    Handle holder post save operations
    """
    if created:
        logger.info(
            f"New holder created: Rank {instance.holder_rank} for UCC {instance.ucc.client_code}"
        )

        # Create FATCA record for physical UCCs
        if instance.ucc.is_client_physical and instance.holder_rank == '1':
            try:
                FATCA.objects.get_or_create(
                    holder=instance,
                    defaults={
                        'place_of_birth': '',
                        'country_of_birth': 'IND',
                        'client_name': instance.person.full_name,
                        'investor_type': 'Individual',
                        'dob': instance.person.dob or timezone.now().date(),
                        'address_type': '1',
                        'occ_code': instance.occ_code,
                        'occ_type': 'S',
                        'tax_status': instance.ucc.tax_status,
                    }
                )
            except Exception as e:
                logger.error(f"Error creating FATCA for holder {instance.id}: {str(e)}")


@receiver(pre_save, sender=BankAccount)
def validate_bank_account_before_save(sender, instance, **kwargs):
    """
    Validate bank account before saving
    """
    # Additional IFSC validation
    if not instance.ifsc_code.startswith(tuple('ABCDEFGHIJKLMNOPQRSTUVWXYZ')):
        raise ValidationError("IFSC code must start with alphabetic characters")


@receiver(post_save, sender=BankAccount)
def handle_bank_account_post_save(sender, instance, created, **kwargs):
    """
    Handle bank account post save operations
    """
    if created:
        logger.info(
            f"New bank account added: {instance.bank_acc_num} for UCC {instance.ucc.client_code}"
        )


@receiver(pre_save, sender=Depository)
def validate_depository_before_save(sender, instance, **kwargs):
    """
    Validate depository constraints before saving
    """
    # Validate CMBP ID for NSDL
    if instance.depository_code == 'NSDL' and not instance.cmbp_id:
        raise ValidationError("CMBP ID is mandatory for NSDL")


@receiver(post_save, sender=Depository)
def handle_depository_post_save(sender, instance, created, **kwargs):
    """
    Handle depository post save operations
    """
    if created:
        logger.info(
            f"New depository account added: {instance.depository_code} "
            f"{instance.dp_id}/{instance.client_id} for UCC {instance.ucc.client_code}"
        )


@receiver(pre_save, sender=Nomination)
def validate_nomination_before_save(sender, instance, **kwargs):
    """
    Validate nomination constraints before saving
    """
    # Validate PAN exemption (should always be False for nominees)
    if instance.is_pan_exempt:
        raise ValidationError("PAN exemption is not allowed for nominees")

    # Validate nomination percentage total
    if hasattr(instance, 'holder_id') and instance.holder_id:
        existing_total = Nomination.objects.filter(
            holder_id=instance.holder_id
        ).exclude(id=instance.id).aggregate(
            total=Sum('nomination_percent')
        )['total'] or 0

        if existing_total + instance.nomination_percent > 100:
            raise ValidationError(
                f"Total nomination percentage cannot exceed 100%. "
                f"Current total: {existing_total}%, Adding: {instance.nomination_percent}%"
            )


@receiver(post_save, sender=Nomination)
def handle_nomination_post_save(sender, instance, created, **kwargs):
    """
    Handle nomination post save operations
    """
    if created:
        logger.info(
            f"New nomination created: {instance.person.full_name} "
            f"({instance.nomination_percent}%) for holder {instance.holder}"
        )

        # Create guardian record if nominee is minor
        if instance.is_minor and not hasattr(instance, 'guardian'):
            logger.warning(
                f"Minor nominee {instance.person.full_name} created without guardian. "
                f"Guardian record should be created."
            )


@receiver(pre_save, sender=Guardian)
def validate_guardian_before_save(sender, instance, **kwargs):
    """
    Validate guardian constraints before saving
    """
    # Validate PAN exemption (should always be False for guardians)
    if instance.is_pan_exempt:
        raise ValidationError("PAN exemption is not allowed for guardians")

    # Validate that guardian is only for minor nominees
    if not instance.nomination.is_minor:
        raise ValidationError("Guardian can only be assigned to minor nominees")


@receiver(post_save, sender=Guardian)
def handle_guardian_post_save(sender, instance, created, **kwargs):
    """
    Handle guardian post save operations
    """
    if created:
        logger.info(
            f"Guardian created: {instance.person.full_name} "
            f"for minor nominee {instance.nomination.person.full_name}"
        )


@receiver(post_delete, sender=Nomination)
def handle_nomination_deletion(sender, instance, **kwargs):
    """
    Handle nomination deletion
    """
    logger.info(
        f"Nomination deleted: {instance.person.full_name} "
        f"({instance.nomination_percent}%) for holder {instance.holder}"
    )

    # Check if total nomination percentage is still valid for the holder
    remaining_total = Nomination.objects.filter(
        holder=instance.holder
    ).aggregate(total=Sum('nomination_percent'))['total'] or 0

    if remaining_total > 0 and remaining_total != 100:
        logger.warning(
            f"Holder {instance.holder} nomination percentage total is now {remaining_total}%. "
            f"Should be 100% for complete nomination."
        )


@receiver(post_save, sender=FATCA)
def handle_fatca_post_save(sender, instance, created, **kwargs):
    """
    Handle FATCA post save operations
    """
    if created:
        logger.info(f"FATCA declaration created for holder {instance.holder}")


@receiver(post_save, sender=AOF)
def handle_aof_post_save(sender, instance, created, **kwargs):
    """
    Handle AOF post save operations
    """
    if created:
        logger.info(f"AOF record created for UCC {instance.ucc.client_code}")


@receiver(post_save, sender=AOFRIA)
def handle_aof_ria_post_save(sender, instance, created, **kwargs):
    """
    Handle AOF RIA post save operations
    """
    if created:
        logger.info(f"AOF RIA record created for UCC {instance.ucc.client_code}")


# Signal to validate unique constraints
@receiver(pre_save, sender=UCC)
def validate_ucc_unique_constraints(sender, instance, **kwargs):
    """
    Validate UCC unique constraints
    """
    # Check for duplicate client_code within same member
    existing_ucc = UCC.objects.filter(
        member=instance.member,
        client_code=instance.client_code
    ).exclude(id=instance.id)

    if existing_ucc.exists():
        raise ValidationError(
            f"UCC with client code {instance.client_code} already exists for member {instance.member.member_id}"
        )


# Signal to handle many-to-many changes for identifiers
@receiver(m2m_changed, sender=UCCIdentifier)
def handle_ucc_identifier_changes(sender, instance, action, pk_set, **kwargs):
    """
    Handle UCC identifier changes
    """
    if action == 'post_add':
        logger.info(f"Identifiers added to UCC {instance.client_code}")
    elif action == 'post_remove':
        logger.info(f"Identifiers removed from UCC {instance.client_code}")


@receiver(m2m_changed, sender=HolderIdentifier)
def handle_holder_identifier_changes(sender, instance, action, pk_set, **kwargs):
    """
    Handle holder identifier changes
    """
    if action == 'post_add':
        logger.info(f"Identifiers added to holder {instance}")
    elif action == 'post_remove':
        logger.info(f"Identifiers removed from holder {instance}")


# Signal to update UCC status based on verification completion
@receiver(post_save, sender=HolderIdentifier)
@receiver(post_save, sender=BankAccount)
@receiver(post_save, sender=Depository)
def check_ucc_completion_status(sender, instance, created, **kwargs):
    """
    Check if UCC has all required details and update status accordingly
    """
    if created:
        ucc = None
        if hasattr(instance, 'ucc'):
            ucc = instance.ucc
        elif hasattr(instance, 'holder'):
            ucc = instance.holder.ucc

        if ucc and ucc.status == 'DRAFT':
            # Check if UCC has all required components
            has_holders = ucc.holders.exists()
            has_bank_accounts = ucc.bank_accounts.exists()
            has_addresses = ucc.addresses.exists()

            # For demat UCCs, check depositories
            has_depositories = True
            if ucc.is_client_demat:
                has_depositories = ucc.depositories.exists()

            if has_holders and has_bank_accounts and has_addresses and has_depositories:
                ucc.status = 'PENDING_VERIFICATION'
                ucc.save(update_fields=['status'])
                logger.info(f"UCC {ucc.client_code} status updated to PENDING_VERIFICATION")


# Custom signal for audit logging
from django.dispatch import Signal

ucc_status_changed = Signal()
holder_added = Signal()
bank_account_added = Signal()
depository_added = Signal()
nomination_added = Signal()


# Connect custom signals
@receiver(ucc_status_changed)
def log_ucc_status_change(sender, ucc, old_status, new_status, **kwargs):
    """
    Log UCC status changes for audit trail
    """
    logger.info(
        f"UCC Status Change - Client Code: {ucc.client_code}, "
        f"Member: {ucc.member.member_id}, "
        f"Old Status: {old_status}, New Status: {new_status}"
    )


@receiver(holder_added)
def log_holder_addition(sender, holder, **kwargs):
    """
    Log holder addition for audit trail
    """
    logger.info(
        f"Holder Added - UCC: {holder.ucc.client_code}, "
        f"Rank: {holder.holder_rank}, Name: {holder.person.full_name}"
    )


@receiver(bank_account_added)
def log_bank_account_addition(sender, bank_account, **kwargs):
    """
    Log bank account addition for audit trail
    """
    logger.info(
        f"Bank Account Added - UCC: {bank_account.ucc.client_code}, "
        f"Account: {bank_account.bank_acc_num}, IFSC: {bank_account.ifsc_code}"
    )


@receiver(depository_added)
def log_depository_addition(sender, depository, **kwargs):
    """
    Log depository addition for audit trail
    """
    logger.info(
        f"Depository Added - UCC: {depository.ucc.client_code}, "
        f"Depository: {depository.depository_code}, "
        f"DP ID: {depository.dp_id}, Client ID: {depository.client_id}"
    )


@receiver(nomination_added)
def log_nomination_addition(sender, nomination, **kwargs):
    """
    Log nomination addition for audit trail
    """
    logger.info(
        f"Nomination Added - Holder: {nomination.holder}, "
        f"Nominee: {nomination.person.full_name}, "
        f"Percentage: {nomination.nomination_percent}%"
    )