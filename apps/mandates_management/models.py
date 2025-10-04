from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator, RegexValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal
import uuid


class Mandate(models.Model):
    """Core mandate model for E-Mandate/NACH registrations"""

    MANDATE_TYPE_CHOICES = [
        ('X', 'NACH'),
        ('N', 'E-NACH/E-Mandate'),
        ('U', 'UPI Autopay'),
    ]

    MANDATE_MODE_CHOICES = [
        ('ACH', 'ACH'),
        ('DD', 'Direct Debit'),
    ]

    MANDATE_STATUS_CHOICES = [
        ('I', 'Initiated'),
        ('A', 'Active'),
        ('C', 'Cancelled'),
        ('S', 'Suspended'),
        ('E', 'Expired'),
        ('R', 'Rejected'),
        ('P', 'Pending Authentication'),
        ('V', 'Verified'),
        ('U', 'Unverified'),
        ('RC', 'Cancelled by Member'),
        ('RP', 'Rejected at Processing'),
        ('RA', 'Rejected by Agency'),
    ]

    REQUEST_TYPE_CHOICES = [
        ('REGISTRATION', 'Registration'),
        ('ENTRY', 'Entry'),
    ]

    FREQUENCY_CHOICES = [
        ('AS AND WHEN PRESENTED', 'As and When Presented'),
        ('DAILY', 'Daily'),
        ('WEEKLY', 'Weekly'),
        ('FORTNIGHTLY', 'Fortnightly'),
        ('MONTHLY', 'Monthly'),
        ('QUARTERLY', 'Quarterly'),
        ('HALF YEARLY', 'Half Yearly'),
        ('ANNUALLY', 'Annually'),
    ]

    DEBIT_TYPE_CHOICES = [
        ('Maximum', 'Maximum'),
        ('Fixed', 'Fixed'),
    ]

    # System fields
    id = models.BigAutoField(primary_key=True)
    exch_mandate_id = models.BigIntegerField(
        unique=True,
        null=True,
        blank=True,
        db_index=True
    )

    # Member and UCC references (from existing modules)
    member = models.ForeignKey(
        'starmf.Member',  # Reference to Member model from main module
        on_delete=models.PROTECT,
        related_name='mandates'
    )
    ucc = models.ForeignKey(
        'starmf.UCC',  # Reference to UCC model from main module
        on_delete=models.PROTECT,
        related_name='mandates'
    )
    parent_client_code = models.CharField(
        max_length=50,
        blank=True,
        db_index=True
    )

    # Mandate details
    mandate_type = models.CharField(
        max_length=1,
        choices=MANDATE_TYPE_CHOICES,
        db_index=True
    )
    mandate_mode = models.CharField(
        max_length=3,
        choices=MANDATE_MODE_CHOICES
    )
    request_type = models.CharField(
        max_length=12,
        choices=REQUEST_TYPE_CHOICES
    )
    frequency = models.CharField(
        max_length=30,
        choices=FREQUENCY_CHOICES
    )
    debit_type = models.CharField(
        max_length=10,
        choices=DEBIT_TYPE_CHOICES,
        default='Maximum'
    )

    # Amount details
    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    currency = models.CharField(
        max_length=3,
        default='INR',
        validators=[
            RegexValidator(
                regex=r'^[A-Z]{3}$',
                message='Currency must be 3 uppercase letters'
            )
        ]
    )

    # Date fields
    registration_date = models.DateField()
    start_date = models.DateField(db_index=True)
    valid_till = models.DateField(db_index=True)

    # Bank account reference
    investor_bank_account = models.ForeignKey(
        'MandateBankAccount',
        on_delete=models.PROTECT,
        related_name='mandates'
    )

    # Member mandate info
    member_mandate_info = models.OneToOneField(
        'MemberMandateInfo',
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    # Member details (similar to order and sxp modules)
    mem_details = models.JSONField(default=dict, blank=True)

    # Status fields
    status = models.CharField(
        max_length=2,
        choices=MANDATE_STATUS_CHOICES,
        default='I',
        db_index=True
    )
    is_verified = models.BooleanField(default=False, db_index=True)
    is_active = models.BooleanField(default=False, db_index=True)

    # 2FA fields
    man_2fa = models.CharField(
        max_length=1,
        choices=[('y', 'Yes'), ('n', 'No')],
        default='n'
    )
    man_2fa_action_at = models.DateTimeField(null=True, blank=True)

    # Tracking fields
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.CharField(max_length=100, blank=True)
    verified_on = models.DateTimeField(null=True, blank=True)
    verified_by_org = models.CharField(max_length=100, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'mandate'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['member', 'ucc']),
            models.Index(fields=['status', 'mandate_type']),
            models.Index(fields=['start_date', 'valid_till']),
            models.Index(fields=['is_active', 'is_verified']),
            models.Index(fields=['exch_mandate_id', 'status']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['member', 'ucc', 'member_mandate_info'],
                condition=models.Q(member_mandate_info__isnull=False),
                name='unique_member_ucc_mandate_info'
            ),
        ]

    def clean(self):
        """Validate mandate data"""
        errors = {}

        # Date validations
        if self.start_date and self.valid_till:
            if self.start_date > self.valid_till:
                errors['valid_till'] = 'Valid till date must be after start date'

        if self.registration_date and self.start_date:
            if self.registration_date > self.start_date:
                errors['start_date'] = 'Start date cannot be before registration date'

        # Validate frequency for request type
        if self.request_type == 'REGISTRATION' and self.frequency != 'AS AND WHEN PRESENTED':
            errors['frequency'] = 'For Registration, frequency must be "As and When Presented"'

        # Amount validation
        if self.amount and self.amount <= 0:
            errors['amount'] = 'Amount must be greater than 0'

        # Validate mandate type specific requirements
        if self.mandate_type == 'U' and not self.investor_bank_account_id:
            errors['investor_bank_account'] = 'Bank account with VPA required for UPI mandate'

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def can_be_linked_to_sxp(self):
        """Check if mandate can be linked to SxP"""
        return (
                self.status == 'A' and
                self.is_active and
                self.is_verified and
                self.valid_till >= timezone.now().date()
        )

    def __str__(self):
        return f"Mandate {self.exch_mandate_id or self.id} - {self.ucc.client_code if self.ucc else 'No UCC'}"


class MandateBankAccount(models.Model):
    """Bank account details for mandate"""

    ACCOUNT_TYPE_CHOICES = [
        ('SA', 'Savings Account'),
        ('CA', 'Current Account'),
        ('CC', 'Cash Credit'),
        ('OD', 'Overdraft'),
        ('NE', 'NRE Account'),
        ('NO', 'NRO Account'),
    ]

    id = models.BigAutoField(primary_key=True)

    # Account details
    ifsc_code = models.CharField(
        max_length=11,
        validators=[
            RegexValidator(
                regex=r'^[A-Z]{4}0[A-Z0-9]{6}$',
                message='Invalid IFSC code format'
            )
        ],
        db_index=True
    )
    account_number = models.CharField(
        max_length=20,
        validators=[
            RegexValidator(
                regex=r'^[0-9]{9,20}$',
                message='Account number must be 9-20 digits'
            )
        ]
    )
    account_type = models.CharField(
        max_length=2,
        choices=ACCOUNT_TYPE_CHOICES
    )
    account_holder_name = models.CharField(
        max_length=100,
        validators=[
            RegexValidator(
                regex=r'^[a-zA-Z\s\.]+$',
                message='Name can only contain letters, spaces and dots'
            )
        ]
    )
    branch_name = models.CharField(max_length=100)
    bank_name = models.CharField(max_length=100, blank=True)
    micr_code = models.CharField(
        max_length=9,
        blank=True,
        validators=[
            RegexValidator(
                regex=r'^[0-9]{9}$',
                message='MICR code must be 9 digits'
            )
        ]
    )

    # VPA for UPI
    vpa = models.JSONField(default=list, blank=True)

    # Verification status
    is_verified = models.BooleanField(default=False)
    verified_at = models.DateTimeField(null=True, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'mandate_bank_account'
        indexes = [
            models.Index(fields=['ifsc_code', 'account_number']),
            models.Index(fields=['is_verified']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['ifsc_code', 'account_number'],
                name='unique_mandate_bank_account'
            ),
        ]

    def clean(self):
        """Validate bank account"""
        if self.vpa and not isinstance(self.vpa, list):
            raise ValidationError({'vpa': 'VPA must be a list'})

        # Validate VPA format
        if self.vpa:
            for vpa_address in self.vpa:
                if not isinstance(vpa_address, str) or '@' not in vpa_address:
                    raise ValidationError({'vpa': f'Invalid VPA format: {vpa_address}'})
                if len(vpa_address) > 50:
                    raise ValidationError({'vpa': 'VPA address too long (max 50 chars)'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def mask_account_number(self):
        """Return masked account number"""
        if self.account_number and len(self.account_number) > 4:
            return f"****{self.account_number[-4:]}"
        return self.account_number

    def __str__(self):
        return f"{self.account_holder_name} - {self.mask_account_number()}"


class MemberMandateInfo(models.Model):
    """Member specific mandate information"""

    id = models.BigAutoField(primary_key=True)

    member_mandate_id = models.CharField(
        max_length=50,
        unique=True,
        db_index=True
    )
    mandate_status_date = models.DateTimeField(null=True, blank=True)
    umrn_number = models.CharField(
        max_length=50,
        blank=True,
        db_index=True
    )
    utility_code = models.CharField(max_length=50, blank=True)
    sponsor_code = models.CharField(max_length=50, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'member_mandate_info'
        indexes = [
            models.Index(fields=['umrn_number']),
            models.Index(fields=['member_mandate_id', 'umrn_number']),
        ]

    def __str__(self):
        return f"MandateInfo {self.member_mandate_id}"


class MandateDetails(models.Model):
    """Additional mandate details"""

    id = models.BigAutoField(primary_key=True)
    mandate = models.OneToOneField(
        Mandate,
        on_delete=models.CASCADE,
        related_name='details'
    )

    field1 = models.CharField(max_length=255, blank=True)
    blod_id = models.CharField(max_length=100, blank=True)
    client_name = models.CharField(max_length=100, blank=True)

    # Status tracking
    scan_upload_pending = models.BooleanField(default=False)
    in_process_agency = models.BooleanField(default=False)
    agency_pending = models.BooleanField(default=False)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'mandate_details'

    def __str__(self):
        return f"Details for Mandate {self.mandate.id}"


class MandateAuditTrail(models.Model):
    """Audit trail for mandate operations"""

    EVENT_STATUS_CHOICES = [
        ('mandate_created', 'Mandate Created'),
        ('mandate_registered', 'Mandate Registered'),
        ('mandate_verified', 'Mandate Verified'),
        ('mandate_activated', 'Mandate Activated'),
        ('mandate_cancelled', 'Mandate Cancelled'),
        ('mandate_suspended', 'Mandate Suspended'),
        ('mandate_expired', 'Mandate Expired'),
        ('mandate_rejected', 'Mandate Rejected'),
        ('sxp_linked', 'SxP Linked'),
        ('sxp_delinked', 'SxP Delinked'),
        ('sxp_relinked', 'SxP Relinked'),
        ('status_changed', 'Status Changed'),
        ('2fa_initiated', '2FA Initiated'),
        ('2fa_completed', '2FA Completed'),
        ('2fa_failed', '2FA Failed'),
    ]

    id = models.BigAutoField(primary_key=True)
    mandate = models.ForeignKey(
        Mandate,
        on_delete=models.CASCADE,
        related_name='audit_trail'
    )

    event_status = models.CharField(
        max_length=50,
        choices=EVENT_STATUS_CHOICES,
        db_index=True
    )
    message = models.TextField()
    user = models.CharField(max_length=100, db_index=True)
    when = models.DateTimeField(auto_now_add=True, db_index=True)

    # Additional context
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'mandate_audit_trail'
        ordering = ['-when']
        indexes = [
            models.Index(fields=['mandate', '-when']),
            models.Index(fields=['event_status', '-when']),
        ]

    def __str__(self):
        return f"{self.event_status} - {self.mandate.id} at {self.when}"


class MandateSxPLink(models.Model):
    """Link between mandate and SxP registrations"""

    id = models.BigAutoField(primary_key=True)
    mandate = models.ForeignKey(
        Mandate,
        on_delete=models.PROTECT,
        related_name='sxp_links'
    )
    sxp_registration = models.ForeignKey(
        'starmf.SxPRegistration',  # Reference to SxP model from main module
        on_delete=models.PROTECT,
        related_name='mandate_links'
    )

    # Link status
    is_active = models.BooleanField(default=True, db_index=True)
    linked_at = models.DateTimeField(auto_now_add=True)
    delinked_at = models.DateTimeField(null=True, blank=True)
    delink_reason = models.CharField(max_length=255, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'mandate_sxp_link'
        indexes = [
            models.Index(fields=['mandate', 'sxp_registration']),
            models.Index(fields=['is_active', 'linked_at']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['mandate', 'sxp_registration'],
                name='unique_mandate_sxp_link'
            ),
        ]

    def clean(self):
        """Validate link"""
        if self.mandate and self.sxp_registration:
            # Check if mandate type is compatible with SxP type
            if hasattr(self.sxp_registration, 'sxp_type'):
                if self.sxp_registration.sxp_type not in ['SIP', 'XSIP', 'ISIP']:
                    raise ValidationError('Mandate can only be linked to SIP/XSIP/ISIP')

            # Check if UCC matches
            if self.mandate.ucc != self.sxp_registration.ucc:
                raise ValidationError('Mandate and SxP must belong to same UCC')

            # Check if mandate is active
            if not self.mandate.can_be_linked_to_sxp():
                raise ValidationError('Mandate is not in linkable state')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Link: Mandate {self.mandate.exch_mandate_id or self.mandate.id} - SxP {self.sxp_registration.registration_number if hasattr(self.sxp_registration, 'registration_number') else self.sxp_registration.id}"


class MandateIdentifier(models.Model):
    """Identifiers/documents for mandate"""

    IDENTIFIER_TYPE_CHOICES = [
        ('nach_scan_img', 'NACH Scan Image'),
        ('mandate_form', 'Mandate Form'),
        ('supporting_document', 'Supporting Document'),
        ('cancelled_cheque', 'Cancelled Cheque'),
        ('bank_proof', 'Bank Proof'),
    ]

    FILE_EXTENSION_CHOICES = [
        ('pdf', 'PDF'),
        ('jpg', 'JPEG'),
        ('jpeg', 'JPEG'),
        ('png', 'PNG'),
        ('tif', 'TIFF'),
        ('tiff', 'TIFF'),
    ]

    id = models.BigAutoField(primary_key=True)
    mandate = models.ForeignKey(
        Mandate,
        on_delete=models.CASCADE,
        related_name='identifiers'
    )

    identifier_type = models.CharField(
        max_length=50,
        choices=IDENTIFIER_TYPE_CHOICES,
        db_index=True
    )
    file_name = models.CharField(max_length=255)
    file_extension = models.CharField(
        max_length=10,
        choices=FILE_EXTENSION_CHOICES
    )
    file_size = models.IntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(10485760)  # 10MB
        ]
    )
    file_blob = models.TextField()  # Base64 encoded

    # Verification
    is_verified = models.BooleanField(default=False)
    verified_at = models.DateTimeField(null=True, blank=True)
    verification_remarks = models.CharField(max_length=255, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'mandate_identifier'
        indexes = [
            models.Index(fields=['mandate', 'identifier_type']),
            models.Index(fields=['is_verified']),
        ]

    def clean(self):
        """Validate identifier"""
        # Extract file extension from file_name
        if self.file_name and '.' in self.file_name:
            ext = self.file_name.split('.')[-1].lower()
            if ext not in dict(self.FILE_EXTENSION_CHOICES).keys():
                raise ValidationError({'file_name': f'Invalid file extension: {ext}'})
            self.file_extension = ext

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.identifier_type} - {self.file_name}"


# Add managers to models
Mandate.add_to_class('objects', models.Manager())
MandateBankAccount.add_to_class('objects', models.Manager())
MemberMandateInfo.add_to_class('objects', models.Manager())
MandateDetails.add_to_class('objects', models.Manager())
MandateAuditTrail.add_to_class('objects', models.Manager())
MandateSxPLink.add_to_class('objects', models.Manager())
MandateIdentifier.add_to_class('objects', models.Manager())