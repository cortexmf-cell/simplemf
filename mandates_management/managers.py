from django.db import models
from django.db.models import Q, Count, Sum, Avg, F, Prefetch
from django.utils import timezone
from datetime import datetime, timedelta


class MandateQuerySet(models.QuerySet):
    """Custom QuerySet for Mandate model"""

    def active(self):
        """Get active mandates"""
        return self.filter(status='A', is_active=True)

    def pending_authentication(self):
        """Get mandates pending authentication"""
        return self.filter(status='P')

    def verified(self):
        """Get verified mandates"""
        return self.filter(is_verified=True)

    def by_type(self, mandate_type):
        """Filter by mandate type"""
        return self.filter(mandate_type=mandate_type)

    def by_member(self, member):
        """Filter by member"""
        return self.filter(member=member)

    def by_ucc(self, ucc):
        """Filter by UCC"""
        return self.filter(ucc=ucc)

    def expiring_soon(self, days=30):
        """Get mandates expiring within specified days"""
        expiry_date = timezone.now().date() + timedelta(days=days)
        return self.filter(
            valid_till__lte=expiry_date,
            status='A'
        )

    def with_details(self):
        """Prefetch related details"""
        return self.select_related(
            'member',
            'ucc',
            'investor_bank_account',
            'member_mandate_info',
            'details'
        ).prefetch_related(
            'audit_trail',
            'identifiers',
            'sxp_links'
        )

    def linked_to_sxp(self):
        """Get mandates linked to SxP"""
        return self.filter(sxp_links__is_active=True).distinct()

    def unlinked(self):
        """Get mandates not linked to any SxP"""
        return self.exclude(sxp_links__is_active=True)


class MandateManager(models.Manager):
    """Custom manager for Mandate model"""

    def get_queryset(self):
        return MandateQuerySet(self.model, using=self._db)

    def active(self):
        return self.get_queryset().active()

    def pending_authentication(self):
        return self.get_queryset().pending_authentication()

    def verified(self):
        return self.get_queryset().verified()

    def by_type(self, mandate_type):
        return self.get_queryset().by_type(mandate_type)

    def by_member(self, member):
        return self.get_queryset().by_member(member)

    def by_ucc(self, ucc):
        return self.get_queryset().by_ucc(ucc)

    def expiring_soon(self, days=30):
        return self.get_queryset().expiring_soon(days)

    def with_details(self):
        return self.get_queryset().with_details()

    def get_mandate_summary(self, member=None, ucc=None):
        """Get summary statistics for mandates"""
        qs = self.get_queryset()

        if member:
            qs = qs.filter(member=member)
        if ucc:
            qs = qs.filter(ucc=ucc)

        return qs.aggregate(
            total_count=Count('id'),
            active_count=Count('id', filter=Q(status='A')),
            pending_count=Count('id', filter=Q(status='P')),
            verified_count=Count('id', filter=Q(is_verified=True)),
            total_amount=Sum('amount'),
            avg_amount=Avg('amount')
        )

    def create_mandate(self, **kwargs):
        """Create a new mandate with audit trail"""
        mandate = self.create(**kwargs)

        # Create initial audit trail
        mandate.audit_trail.create(
            event_status='mandate_registered',
            message='Mandate registered successfully',
            user=kwargs.get('created_by', 'system')
        )

        return mandate


class MandateSxPLinkManager(models.Manager):
    """Custom manager for MandateSxPLink"""

    def active_links(self):
        """Get active links"""
        return self.get_queryset().filter(is_active=True)

    def link_mandate_to_sxp(self, mandate, sxp_registration, user='system'):
        """Create a link between mandate and SxP"""
        # Check if link already exists
        existing_link = self.filter(
            mandate=mandate,
            sxp_registration=sxp_registration
        ).first()

        if existing_link:
            if not existing_link.is_active:
                # Reactivate existing link
                existing_link.is_active = True
                existing_link.delinked_at = None
                existing_link.delink_reason = ''
                existing_link.save()

                # Add audit trail
                mandate.audit_trail.create(
                    event_status='mandate_relinked',
                    message=f'Mandate relinked to SxP {sxp_registration.registration_number}',
                    user=user
                )
            return existing_link

        # Create new link
        link = self.create(
            mandate=mandate,
            sxp_registration=sxp_registration
        )

        # Add audit trail
        mandate.audit_trail.create(
            event_status='mandate_linked',
            message=f'Mandate linked to SxP {sxp_registration.registration_number}',
            user=user
        )

        return link

    def delink_mandate_from_sxp(self, mandate, sxp_registration, reason='', user='system'):
        """Delink mandate from SxP"""
        link = self.filter(
            mandate=mandate,
            sxp_registration=sxp_registration,
            is_active=True
        ).first()

        if link:
            link.is_active = False
            link.delinked_at = timezone.now()
            link.delink_reason = reason
            link.save()

            # Add audit trail
            mandate.audit_trail.create(
                event_status='mandate_delinked',
                message=f'Mandate delinked from SxP {sxp_registration.registration_number}: {reason}',
                user=user
            )

            return True
        return False


class MandateAuditTrailManager(models.Manager):
    """Custom manager for MandateAuditTrail"""

    def log_event(self, mandate, event_status, message, user='system'):
        """Log an event in audit trail"""
        return self.create(
            mandate=mandate,
            event_status=event_status,
            message=message,
            user=user
        )

    def get_timeline(self, mandate):
        """Get chronological timeline of events"""
        return self.filter(mandate=mandate).order_by('-when')
