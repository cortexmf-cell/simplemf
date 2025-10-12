# sxp/models.py

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator, RegexValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal
import uuid

from apps.ucc_management.models import Member, UCC, BankAccount, Depository
from apps.order_management.models import OrderHolder, Order
from .managers import SxPManager, SxPTopupManager, SxPPauseManager, SxPCancelManager, SxPHistoryManager


class SxPFrequency(models.TextChoices):
    MONTHLY = 'm', 'Monthly'
    WEEKLY = 'w', 'Weekly'
    DAILY = 'd', 'Daily'
    FORTNIGHTLY = 'f', 'Fortnightly'
    QUARTERLY = 'q', 'Quarterly'
    HALF_YEARLY = 'h', 'Half Yearly'
    YEARLY = 'y', 'Yearly'


class SxPType(models.TextChoices):
    SIP = 'SIP', 'SIP'
    SWP = 'SWP', 'SWP'
    STP = 'STP', 'STP'
    TOPUP = 'TOPUP', 'SXP Top-up'
    SPROD = 'SPROD', 'Special product'


class SxPStatus(models.TextChoices):
    REG = 'reg', 'Registered'
    ACTIVE = 'active', 'Active'
    INACTIVE = 'inactive', 'Inactive'
    PAUSED = 'paused', 'Paused'
    CANCELLED = 'cancelled', 'Cancelled'
    MANDATE_UNLINK = 'mandate_unlink', 'Mandate Unlinked'
    AUTOCANCELLED = 'autocancelled', 'Auto Cancelled'
    MATURED = 'matured', 'Matured'
    INVALIDATED = 'invalidated', 'Invalidated'


class SxPCancelReason(models.TextChoices):
    NON_AVAILABILITY_FUNDS = '1', 'Non availability of Funds'
    SCHEME_NOT_PERFORMING = '2', 'Scheme not performing'
    SERVICE_ISSUE = '3', 'Service issue'
    LOAD_REVISED = '4', 'Load Revised'
    INVEST_OTHER_SCHEMES = '5', 'Wish to invest in other schemes'
    FUND_MANAGER_CHANGE = '6', 'Change in Fund Manager'
    GOAL_ACHIEVED = '7', 'Goal Achieved'
    MARKET_VOLATILITY = '8', 'Not comfortable with market volatility'
    RESTART_LATER = '9', 'Will be restarting SIP after few months'
    MODIFICATIONS = '10', 'Modifications in bank/mandate/date etc'
    INVEST_ELSEWHERE = '11', 'I have decided to invest elsewhere'
    WRONG_TIME = '12', 'This is not the right time to invest'
    OTHERS = '13', 'Others'


class SpecialProductType(models.TextChoices):
    FREEDOM = 'FREEDOM', 'Freedom'
    GOAL = 'GOAL', 'Goal'
    INSURED = 'INSURED', 'Insured'
    SMART = 'SMART', 'Smart'


class SpecialProductGoalType(models.TextChoices):
    TAX_SAVINGS = '1', 'Tax Savings'
    RETIREMENT_PLANNING = '2', 'Retirement Planning'
    KIDS_EDUCATION = '3', 'Kids Education'
    KIDS_MARRIAGE = '4', 'Kids Marriage'
    DREAM_HOUSE = '5', 'Dream House'
    DREAM_VACATION = '6', 'Dream Vacation'
    DREAM_CAR = '7', 'Dream Car'
    OTHERS = '8', 'Others'


class SxP(models.Model):
    """SxP (SIP/SWP/STP) model representing systematic investment/withdrawal/transfer plans"""

    # Primary identification
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reg_no = models.CharField(max_length=50, unique=True, null=True, blank=True)

    # Basic information
    sxp_type = models.CharField(max_length=10, choices=SxPType.choices)
    mem_sxp_ref_id = models.CharField(
        max_length=32,
        validators=[RegexValidator(r'^[0-9\-]+$', "Only numbers and hyphens are allowed")]
    )

    # Relationships
    investor = models.ForeignKey(UCC, on_delete=models.PROTECT, related_name='sxps')
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name='sxps')
    parent_client_code = models.CharField(max_length=50, blank=True, null=True)

    # Scheme information
    src_scheme = models.CharField(max_length=50)
    dest_scheme = models.CharField(max_length=50, blank=True, null=True)
    amc_code = models.CharField(max_length=10, blank=True, null=True)

    # Financial information
    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    cur = models.CharField(max_length=3, default='INR')
    is_units = models.BooleanField(default=False)
    all_units = models.BooleanField(default=False)

    # Folio information
    src_folio = models.CharField(
        max_length=28,
        blank=True,
        null=True,
        validators=[RegexValidator(r'^[0-9]+(/[0-9]{2})?$')]
    )
    dest_folio = models.CharField(
        max_length=28,
        blank=True,
        null=True,
        validators=[RegexValidator(r'^[0-9]+(/[0-9]{2})?$')]
    )
    is_fresh = models.BooleanField()
    dpc = models.BooleanField(default=False)
    phys_or_demat = models.CharField(max_length=1, choices=[('p', 'Physical'), ('d', 'Demat')])

    # Schedule information
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True)
    ninstallments = models.PositiveIntegerField(blank=True, null=True)
    freq = models.CharField(max_length=1, choices=SxPFrequency.choices)
    txn_date = models.PositiveSmallIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(31)]
    )

    # Payment and mandate
    payment_ref_id = models.CharField(max_length=100, blank=True, null=True)
    exch_mandate_id = models.PositiveBigIntegerField(blank=True, null=True)

    # Account information
    depository_acct = models.ForeignKey(
        Depository,
        on_delete=models.PROTECT,
        blank=True,
        null=True,
        related_name='sxps'
    )
    bank_acct = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        blank=True,
        null=True,
        related_name='sxps'
    )

    # Contact information
    email = models.EmailField(blank=True, null=True)
    mobnum = models.CharField(
        max_length=15,
        blank=True,
        null=True,
        validators=[RegexValidator(r'^\+[1-9]\d{1,14}$')]
    )

    # Additional information
    first_order_today = models.BooleanField(default=False)
    brokerage = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    kyc_passed = models.BooleanField(default=False)

    # Nomination
    is_nomination_opted = models.BooleanField()
    nomination_auth_mode = models.CharField(
        max_length=1,
        choices=[('O', 'OTP Authentication')],
        blank=True,
        null=True
    )
    nominee_soa = models.CharField(
        max_length=1,
        choices=[('Y', 'Yes'), ('N', 'No')],
        blank=True,
        null=True
    )

    # Status
    status = models.CharField(max_length=20, choices=SxPStatus.choices, default=SxPStatus.REG)

    # Execution tracking
    next_due_date = models.DateTimeField(blank=True, null=True)
    previous_paid_date = models.DateTimeField(blank=True, null=True)
    n_installment_paid = models.PositiveIntegerField(default=0)
    total_amt_paid = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))

    # Pause information
    npauses = models.PositiveIntegerField(default=0)
    paused_from = models.DateField(blank=True, null=True)
    paused_till = models.DateField(blank=True, null=True)
    next_schedule_at = models.DateTimeField(blank=True, null=True)
    npayments_missed = models.PositiveIntegerField(default=0)

    # Invalidation
    invalidated_at = models.DateTimeField(blank=True, null=True)
    invalidate_reason = models.TextField(blank=True, null=True)

    # Remarks
    remark = models.CharField(max_length=128, blank=True, null=True)

    # Audit fields
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

        # Manager
    objects = SxPManager()

    class Meta:
        db_table = 'sxp'
        verbose_name = 'SxP'
        verbose_name_plural = 'SxPs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['reg_no']),
            models.Index(fields=['member', 'investor']),
            models.Index(fields=['sxp_type', 'status']),
            models.Index(fields=['start_date', 'next_due_date']),
            models.Index(fields=['mem_sxp_ref_id', 'member']),
            models.Index(fields=['src_scheme']),
            models.Index(fields=['exch_mandate_id']),
        ]
        unique_together = [('mem_sxp_ref_id', 'member')]

    def __str__(self):
        return f"{self.sxp_type} - {self.reg_no or self.mem_sxp_ref_id}"

    def clean(self):
        """Model level validation"""
        errors = {}

        # STP validations
        if self.sxp_type == SxPType.STP and not self.dest_scheme:
            errors['dest_scheme'] = "Destination scheme is mandatory for STP"

        # Date/installment validations
        if self.freq == SxPFrequency.DAILY:
            if not self.end_date:
                errors['end_date'] = "End date is mandatory for daily frequency"
        else:
            if not self.ninstallments and not self.end_date:
                errors['end_date'] = "Either end_date or ninstallments is required"

        # Transaction date validations
        if self.freq != SxPFrequency.DAILY and not self.txn_date:
            errors['txn_date'] = "Transaction date is mandatory for non-daily frequency"

        if self.freq == SxPFrequency.WEEKLY and self.txn_date:
            if not (1 <= self.txn_date <= 5):
                errors['txn_date'] = "For weekly frequency, txn_date should be 1-5 (Mon-Fri)"

        # Nomination validations
        if self.is_nomination_opted:
            if not self.nomination_auth_mode:
                errors['nomination_auth_mode'] = "Nomination auth mode is required when nomination is opted"
            if not self.nominee_soa:
                errors['nominee_soa'] = "Nominee SOA is required when nomination is opted"

        # Account validations
        if self.phys_or_demat == 'd' and not self.depository_acct:
            errors['depository_acct'] = "Depository account is mandatory for demat SxP"

        if self.sxp_type == SxPType.SWP and self.phys_or_demat == 'd' and not self.bank_acct:
            errors['bank_acct'] = "Bank account is mandatory for SWP with demat"

        # Brokerage validation
        if self.brokerage and self.amount:
            max_brokerage = self.amount * Decimal('0.025')
            if self.brokerage > max_brokerage:
                errors['brokerage'] = f"Brokerage cannot exceed 2.5% of amount ({max_brokerage})"

        # Date validations
        if self.start_date and self.start_date < timezone.now().date() and not self.pk:
            errors['start_date'] = "Start date cannot be in the past"

        if self.start_date and self.end_date and self.end_date <= self.start_date:
            errors['end_date'] = "End date must be after start date"

        # All units logic
        if self.all_units:
            if self.amount != 0:
                errors['amount'] = "Amount should be 0 when all_units is true"
            if not self.is_units:
                errors['is_units'] = "is_units should be true when all_units is true"

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def remaining_installments(self):
        if self.ninstallments:
            return max(0, self.ninstallments - self.n_installment_paid)
        return None

    @property
    def completion_percentage(self):
        if self.ninstallments and self.ninstallments > 0:
            return (self.n_installment_paid / self.ninstallments) * 100
        return 0


class SxPSpecialProduct(models.Model):
    """Special product information for SxP"""

    sxp = models.OneToOneField(SxP, on_delete=models.CASCADE, primary_key=True, related_name='special_product')
    special_prod_type = models.CharField(max_length=20, choices=SpecialProductType.choices)
    special_prod_name = models.CharField(max_length=100)
    target_scheme = models.CharField(max_length=50, blank=True, null=True)
    target_amt = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    goal_type = models.CharField(max_length=2, choices=SpecialProductGoalType.choices, blank=True, null=True)
    goal_amt = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    sip_tenure = models.PositiveIntegerField(blank=True, null=True)

    class Meta:
        db_table = 'sxp_special_product'
        verbose_name = 'SxP Special Product'
        verbose_name_plural = 'SxP Special Products'

    def __str__(self):
        return f"{self.special_prod_name} - {self.sxp}"

    def clean(self):
        errors = {}
        if self.target_scheme and not self.target_amt:
            errors['target_amt'] = "Target amount is mandatory when target scheme is provided"
        if self.target_amt and not self.target_scheme:
            errors['target_scheme'] = "Target scheme is mandatory when target amount is provided"
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class SxPHolder(models.Model):
    """Holder information for SxP"""

    sxp = models.ForeignKey(SxP, on_delete=models.CASCADE, related_name='holders')
    holder = models.ForeignKey(OrderHolder, on_delete=models.PROTECT, related_name='sxps')

    class Meta:
        db_table = 'sxp_holder'
        verbose_name = 'SxP Holder'
        verbose_name_plural = 'SxP Holders'
        unique_together = [('sxp', 'holder')]
        indexes = [
            models.Index(fields=['sxp']),
            models.Index(fields=['holder']),
        ]

    def __str__(self):
        return f"{self.sxp} - Holder {self.holder.holder_rank}"


class SxPTopup(models.Model):
    """SxP Top-up records"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sxp = models.ForeignKey(SxP, on_delete=models.CASCADE, related_name='topups')
    mem_sxp_ref_id = models.CharField(max_length=32, blank=True, null=True)
    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    cur = models.CharField(max_length=3, default='INR')
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True)
    ninstallments = models.PositiveIntegerField(blank=True, null=True)
    freq = models.CharField(max_length=1, choices=[('h', 'Half Yearly'), ('y', 'Yearly')])
    txn_date = models.PositiveSmallIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(28)]
    )
    payment_ref_id = models.CharField(max_length=100, blank=True, null=True)
    remark = models.TextField(blank=True, null=True)
    first_order_today = models.BooleanField(default=False)
    email = models.EmailField(blank=True, null=True)
    mobnum = models.CharField(
        max_length=15,
        blank=True,
        null=True,
        validators=[RegexValidator(r'^\+[1-9]\d{1,14}$')]
    )
    status = models.CharField(max_length=20, choices=SxPStatus.choices, default=SxPStatus.REG)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'sxp_topup'
        verbose_name = 'SxP Top-up'
        verbose_name_plural = 'SxP Top-ups'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['sxp']),
            models.Index(fields=['start_date']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"Topup for {self.sxp} - {self.amount}"

    def clean(self):
        errors = {}
        if self.start_date and self.start_date < timezone.now().date() and not self.pk:
            errors['start_date'] = "Start date cannot be in the past"
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            errors['end_date'] = "End date must be after start date"
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class SxPPause(models.Model):
    """SxP Pause records"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sxp = models.ForeignKey(SxP, on_delete=models.CASCADE, related_name='pause_records')
    ninstallments = models.PositiveIntegerField()
    paused_from = models.DateField()
    paused_till = models.DateField(blank=True, null=True)
    reason = models.TextField(blank=True, null=True)
    status = models.CharField(
        max_length=20,
        choices=[('ACTIVE', 'Active'), ('COMPLETED', 'Completed'), ('CANCELLED', 'Cancelled')],
        default='ACTIVE'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(blank=True, null=True)

    # Manager
    objects = SxPPauseManager()

    class Meta:
        db_table = 'sxp_pause'
        verbose_name = 'SxP Pause'
        verbose_name_plural = 'SxP Pauses'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['sxp']),
            models.Index(fields=['paused_from', 'paused_till']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"Pause for {self.sxp} - {self.ninstallments} installments"

    def clean(self):
        errors = {}
        if self.paused_from and self.paused_from < timezone.now().date() and not self.pk:
            errors['paused_from'] = "Pause start date cannot be in the past"
        if self.paused_from and self.paused_till and self.paused_till <= self.paused_from:
            errors['paused_till'] = "Pause end date must be after pause start date"
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class SxPCancel(models.Model):
    """Cancellation information for SxP"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sxp = models.OneToOneField(SxP, on_delete=models.CASCADE, related_name='cancel')
    reason = models.CharField(max_length=2, choices=SxPCancelReason.choices)
    remarks = models.TextField(blank=True, null=True)
    cancelled_at = models.DateTimeField(auto_now_add=True)

    # Manager
    objects = SxPCancelManager()

    class Meta:
        db_table = 'sxp_cancel'
        verbose_name = 'SxP Cancellation'
        verbose_name_plural = 'SxP Cancellations'
        indexes = [
            models.Index(fields=['sxp']),
            models.Index(fields=['reason']),
        ]

    def __str__(self):
        return f"Cancellation for {self.sxp} - {self.get_reason_display()}"

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class SxPHistory(models.Model):
    """History entries for SxP"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sxp = models.ForeignKey(
        SxP,
        on_delete=models.CASCADE,
        related_name='history_entries'
    )
    event_type = models.CharField(max_length=50)
    details = models.JSONField()
    user = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    # Manager
    objects = SxPHistoryManager()

    class Meta:
        db_table = 'sxp_history'
        verbose_name = 'SxP History'
        verbose_name_plural = 'SxP History'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['sxp']),
            models.Index(fields=['event_type']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f"History entry for {self.sxp} - {self.event_type}"

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class SxPCancel(models.Model):
    """SxP Cancellation records"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sxp = models.ForeignKey(SxP, on_delete=models.CASCADE, related_name='cancel_records')
    reason_cd = models.CharField(max_length=2, choices=SxPCancelReason.choices)
    reason_cd_msg = models.TextField(blank=True, null=True)
    cancelled_by = models.CharField(max_length=50)
    cancelled_at = models.DateTimeField(auto_now_add=True)

    # Manager
    objects = SxPCancelManager()

    class Meta:
        db_table = 'sxp_cancel'
        verbose_name = 'SxP Cancellation'
        verbose_name_plural = 'SxP Cancellations'
        ordering = ['-cancelled_at']
        indexes = [
            models.Index(fields=['sxp']),
            models.Index(fields=['reason_cd']),
            models.Index(fields=['cancelled_at']),
        ]

    def __str__(self):
        return f"Cancel {self.sxp} - {self.get_reason_cd_display()}"

    def clean(self):
        errors = {}
        if self.reason_cd == SxPCancelReason.OTHERS and not self.reason_cd_msg:
            errors['reason_cd_msg'] = "Reason message is mandatory when reason code is 'Others'"
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class SxPHistory(models.Model):
    """SxP execution history"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sxp = models.ForeignKey(SxP, on_delete=models.CASCADE, related_name='history')
    order_id = models.PositiveBigIntegerField(blank=True, null=True)
    mem_ord_ref_id = models.CharField(max_length=32, blank=True, null=True)
    txn_type = models.CharField(max_length=20)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    cur = models.CharField(max_length=3, default='INR')
    is_units = models.BooleanField(default=False)
    all_units = models.BooleanField(default=False)
    src_scheme = models.CharField(max_length=50)
    dest_scheme = models.CharField(max_length=50, blank=True, null=True)
    folio = models.CharField(max_length=28, blank=True, null=True)
    dest_folio = models.CharField(max_length=28, blank=True, null=True)
    date = models.DateField()
    payment_ref_id = models.CharField(max_length=100, blank=True, null=True)
    phys_or_demat = models.CharField(max_length=1, choices=[('p', 'Physical'), ('d', 'Demat')])
    status = models.CharField(max_length=50)
    member = models.CharField(max_length=20)
    ucc = models.CharField(max_length=50)
    regst_no = models.CharField(max_length=50)
    created_at = models.DateTimeField(auto_now_add=True)

    # Manager
    objects = SxPHistoryManager()

    class Meta:
        db_table = 'sxp_history'
        verbose_name = 'SxP History'
        verbose_name_plural = 'SxP History'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['sxp']),
            models.Index(fields=['date']),
            models.Index(fields=['status']),
            models.Index(fields=['order_id']),
            models.Index(fields=['regst_no']),
        ]

    def __str__(self):
        return f"History for {self.sxp} - {self.date}"


class SxPMemberDetails(models.Model):
    """Member details for SxP"""

    sxp = models.OneToOneField(SxP, on_delete=models.CASCADE, primary_key=True, related_name='mem_details')
    euin = models.CharField(max_length=20, blank=True, null=True)
    euin_flag = models.BooleanField()
    mem_type = models.CharField(max_length=50, blank=True, null=True)
    partner_id = models.CharField(max_length=50, blank=True, null=True)
    sub_br_arn = models.CharField(max_length=20, blank=True, null=True)
    sub_br_code = models.CharField(max_length=15, blank=True, null=True)
    broker_code = models.CharField(max_length=20, blank=True, null=True)

    class Meta:
        db_table = 'sxp_member_details'
        verbose_name = 'SxP Member Details'
        verbose_name_plural = 'SxP Member Details'

    def __str__(self):
        return f"Member details for {self.sxp}"

    def clean(self):
        errors = {}
        if self.euin_flag and not self.euin:
            errors['euin'] = "EUIN is required when EUIN flag is true"
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
