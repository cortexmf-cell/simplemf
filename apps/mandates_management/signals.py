from django.db.models.signals import pre_save, post_save, pre_delete
from django.dispatch import receiver
from django.utils import timezone
from .models import (
    Mandate, MandateSxPLink, MandateAuditTrail
)


@receiver(pre_save, sender=Mandate)
def mandate_pre_save(sender, instance, **kwargs):
    """Pre-save signal for Mandate"""
    if instance.pk:
        # Get the old instance
        try:
            old_instance = Mandate.objects.get(pk=instance.pk)

            # Track status changes
            if old_instance.status != instance.status:
                # Log status change
                if instance.status == 'A':
                    instance.is_active = True
                elif instance.status == 'C':
                    instance.is_active = False
                    if not instance.cancelled_at:
                        instance.cancelled_at = timezone.now()
                elif instance.status == 'V':
                    instance.is_verified = True
                    if not instance.verified_on:
                        instance.verified_on = timezone.now()

            # Track verification changes
            if not old_instance.is_verified and instance.is_verified:
                if not instance.verified_on:
                    instance.verified_on = timezone.now()

        except Mandate.DoesNotExist:
            pass
    else:
        # New mandate
        if not instance.status:
            instance.status = 'I'


@receiver(post_save, sender=Mandate)
def mandate_post_save(sender, instance, created, **kwargs):
    """Post-save signal for Mandate"""
    if created:
        # Create audit trail for new mandate
        MandateAuditTrail.objects.create(
            mandate=instance,
            event_status='mandate_created',
            message=f'Mandate created with type {instance.get_mandate_type_display()}',
            user='system'
        )

        # Create mandate details if not exists
        if not hasattr(instance, 'details'):
            from .models import MandateDetails
            MandateDetails.objects.create(mandate=instance)
    else:
        # Check for status changes and log them
        if instance.pk:
            try:
                old_instance = Mandate.objects.get(pk=instance.pk)
                if old_instance.status != instance.status:
                    status_messages = {
                        'A': 'Mandate activated',
                        'C': 'Mandate cancelled',
                        'V': 'Mandate verified',
                        'R': 'Mandate rejected',
                        'S': 'Mandate suspended',
                        'E': 'Mandate expired',
                        'P': 'Mandate pending authentication'
                    }
                    message = status_messages.get(
                        instance.status,
                        f'Mandate status changed to {instance.get_status_display()}'
                    )

                    MandateAuditTrail.objects.create(
                        mandate=instance,
                        event_status=f'status_changed_to_{instance.status}',
                        message=message,
                        user='system'
                    )
            except:
                pass


@receiver(pre_save, sender=MandateSxPLink)
def mandate_sxp_link_pre_save(sender, instance, **kwargs):
    """Pre-save signal for MandateSxPLink"""
    if instance.pk:
        # Get the old instance
        try:
            old_instance = MandateSxPLink.objects.get(pk=instance.pk)

            # Track deactivation
            if old_instance.is_active and not instance.is_active:
                if not instance.delinked_at:
                    instance.delinked_at = timezone.now()
                if not instance.delink_reason:
                    instance.delink_reason = 'Link deactivated'

            # Track reactivation
            if not old_instance.is_active and instance.is_active:
                instance.delinked_at = None
                instance.delink_reason = ''

        except MandateSxPLink.DoesNotExist:
            pass


@receiver(post_save, sender=MandateSxPLink)
def mandate_sxp_link_post_save(sender, instance, created, **kwargs):
    """Post-save signal for MandateSxPLink"""
    if created:
        # Log link creation
        MandateAuditTrail.objects.create(
            mandate=instance.mandate,
            event_status='sxp_linked',
            message=f'Linked to SxP {instance.sxp_registration.registration_number}',
            user='system'
        )
    else:
        # Check for status changes
        if instance.pk:
            try:
                old_instance = MandateSxPLink.objects.get(pk=instance.pk)

                if old_instance.is_active != instance.is_active:
                    if instance.is_active:
                        event_status = 'sxp_relinked'
                        message = f'Relinked to SxP {instance.sxp_registration.registration_number}'
                    else:
                        event_status = 'sxp_delinked'
                        message = f'Delinked from SxP {instance.sxp_registration.registration_number}'
                        if instance.delink_reason:
                            message += f': {instance.delink_reason}'

                    MandateAuditTrail.objects.create(
                        mandate=instance.mandate,
                        event_status=event_status,
                        message=message,
                        user='system'
                    )
            except:
                pass


@receiver(pre_delete, sender=Mandate)
def mandate_pre_delete(sender, instance, **kwargs):
    """Pre-delete signal for Mandate"""
    # Log deletion
    MandateAuditTrail.objects.create(
        mandate=instance,
        event_status='mandate_deleted',
        message='Mandate marked for deletion',
        user='system'
    )


# Auto-expiry check signal (can be called by a periodic task)
def check_mandate_expiry():
    """Check and expire mandates past their validity date"""
    from datetime import date

    expired_mandates = Mandate.objects.filter(
        valid_till__lt=date.today(),
        status__in=['A', 'V', 'I']
    )

    for mandate in expired_mandates:
        mandate.status = 'E'
        mandate.is_active = False
        mandate.save()

        # Delink any active SxP links
        active_links = mandate.sxp_links.filter(is_active=True)
        for link in active_links:
            link.is_active = False
            link.delinked_at = timezone.now()
            link.delink_reason = 'Mandate expired'
            link.save()

        # Log expiry
        MandateAuditTrail.objects.create(
            mandate=mandate,
            event_status='mandate_expired',
            message=f'Mandate expired on {mandate.valid_till}',
            user='system'
        )
