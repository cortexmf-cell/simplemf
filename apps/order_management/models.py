# orders/models.py
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator, RegexValidator
from django.core.exceptions import ValidationError
from decimal import Decimal
import uuid
from django.utils import timezone


class OrderType(models.TextChoices):
    PURCHASE = 'p', 'Purchase'
    REDEMPTION = 'r', 'Redemption'
    SWITCH = 's', 'Switch'


class OrderPhysOrDemat(models.TextChoices):
    PHYSICAL = 'p', 'Physical'
    DEMAT = 'd', 'Demat'


class OrderStatus(models.TextChoices):
    OPEN = 'o', 'Open Orders'
    COMPLETED = 'c', 'Completed Orders'
    ALL = 'a', 'All Orders'


class OrderSource(models.TextChoices):
    SIP = 'sip', 'SIP'
    STP = 'stp', 'STP'
    SWP = 'swp', 'SWP'
    NFO = 'nfo', 'NFO'
    LUMPSUM = 'lumpsum', 'Lumpsum'
    COMBO = 'combo', 'Combo'


class OrderListStatus(models.TextChoices):
    RECEIVED = 'received', 'Order is Received'
    THRESHOLD_APPROVAL_PENDING = 'threshold_approval_pending', 'Threshold Approval for Order is pending'
    MATCH_PENDING = 'match_pending', 'Order Match is Pending'
    EXPIRED = 'expired', 'Order is Expired'
    MATCHED = 'matched', 'Order has Matched'
    QUEUED_FOR_RTA = 'queued_for_rta', 'Order is queued for RTA'
    QUEUED_FOR_DP = 'queued_for_dp', 'Order is queued for DP'
    UCC_REJECTED = 'ucc_rejected', 'UCC rejected order'
    PLATFORM_REJECTED = 'platform_rejected', 'Platform rejected order'
    RTA_REJECTED = 'rta_rejected', 'RTA rejected order'
    OPS_REJECTED = 'ops_rejected', 'OPS team rejected order'
    RTA_ERROR = 'rta_error', 'RTA Error for the order'
    DONE = 'done', 'Order Processed successfully'


class OrderLifecycleStatus(models.TextChoices):
    SXP_ORDER_TRIGGERED = 'sxp_order_triggered', 'Order Triggered'
    OPS_REJECTED = 'ops_rejected', 'Order Rejection - by Exchange'
    RECEIVED = 'received', 'Order Received - by Exchange'
    ORDER_2FA_PENDING = 'order_2fa_pending', 'Investor authentication awaited'
    BANK_TPV_PENDING = 'bank_tpv_pending', 'Bank verification awaited'
    MATCHED = 'matched', 'Fund info matched'
    QUEUED_FOR_RTA = 'queued_for_rta', 'Order queued to RTA'
    RTA_ERROR = 'rta_error', 'Data validation error - RTA'
    RTA_RESP_RCVD = 'rta_resp_rcvd', 'Order Accepted by RTA'
    DP_UNITS_MATCHED = 'dp_units_matched', 'DP Obligation Matched'
    UNITS_RTA_SETTLED = 'units_rta_settled', 'Order settled directly by RTA'
    DONE = 'done', 'Allotment Done'
    PARTIAL_UNITS_DONE = 'partial_units_done', 'Partial Allotment Done'
    REDEMPT_RTA_SETTLED = 'redempt_rta_settled', 'Funds Credited - By RTA - Physical'
    REDEMPT_EXCH_SETTLED = 'redempt_exch_settled', 'Funds Credited - By BSE - Demat'
    RTA_REJECTED = 'rta_rejected', 'Order Rejected -by RTA'
    DP_REJECTED = 'dp_rejected', 'Order Rejected - by DP'
    REFUND_PENDING = 'refund_pending', 'Refund Awaited - from RTA/AMC'
    EXCH_REFUND_INIT = 'exch_refund_init', 'Refund initiated - from BSE'
    EXCH_REFUND_DONE = 'exch_refund_done', 'Refund Credited- by BSE'
    EXCH_REFUND_ATTEMPTED = 'exch_refund_attempted', 'Refund Attempt Failed N/5'
    EXCH_REFUND_FAILED = 'exch_refund_failed', 'Refund Failed'
    REDEMPT_PAYOUT_ATTEMPTED = 'redempt_payout_attempted', 'Redemption Fund Payout Attempt Failed N/3'
    REDEMPT_PAYOUT_FAILED = 'redempt_payout_failed', 'Redemption Fund Payout Failed'
    REDEMPT_FUND_RETURNED_AMC = 'redempt_fund_returned_amc', 'Redemption Funds returned to AMC'
    FUNDS_TO_UNCLAIMED = 'funds_to_unclaimed', 'Moved to unclaimed A/C'
    THRESHOLD_APPROVAL_PENDING = 'threshold_approval_pending', 'Threshold Approval Pending'
    MATCH_PENDING = 'match_pending', 'Match Pending'
    EXPIRED = 'expired', 'Order Expired'
    UCC_REJECTED = 'ucc_rejected', 'Order Rejection - by investor'
    PLATFORM_REJECTED = 'platform_rejected', 'Order Rejection - by platform'
    REFUND_APPROVED = 'refund_approved', 'After checker approves refund record'


class OrderManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().select_related(
            'member', 'investor', 'depository_acct', 'bank_acct'
        ).prefetch_related(
            'nominations', 'holders', 'history_entries', 'special_products'
        )

    def active(self):
        return self.filter(is_active=True)

    def by_member(self, member_code):
        return self.filter(member__member_id=member_code)

    def by_type(self, order_type):
        return self.filter(type=order_type)

    def by_status(self, status):
        return self.filter(status=status)

    def pending_orders(self):
        return self.filter(
            status__in=[
                OrderLifecycleStatus.RECEIVED,
                OrderLifecycleStatus.THRESHOLD_APPROVAL_PENDING,
                OrderLifecycleStatus.MATCH_PENDING,
                OrderLifecycleStatus.QUEUED_FOR_RTA,
                OrderLifecycleStatus.QUEUED_FOR_DP
            ]
        )

    def completed_orders(self):
        return self.filter(status=OrderLifecycleStatus.DONE)


class Order(models.Model):
    # Primary identification
    id = models.BigAutoField(primary_key=True, help_text="System generated 16-digit order ID")
    mem_ord_ref_id = models.CharField(
        max_length=32,
        validators=[RegexValidator(regex=r'^[\d-]+$', message="Only numbers and hyphens allowed")],
        help_text="Order reference provided by member"
    )
    exch_order_id = models.CharField(max_length=50, blank=True, null=True)
    tracker_id = models.CharField(max_length=100, blank=True, null=True)

    # Foreign keys
    member = models.ForeignKey(
        'ucc_management.Member',
        on_delete=models.PROTECT,
        related_name='orders'
    )
    investor = models.ForeignKey(
        'ucc_management.UCC',
        on_delete=models.PROTECT,
        related_name='orders'
    )
    parent_client_code = models.CharField(max_length=50, blank=True, null=True)

    # Order details
    type = models.CharField(max_length=1, choices=OrderType.choices)
    src = models.CharField(max_length=20, choices=OrderSource.choices, blank=True, null=True)
    reg_no = models.CharField(max_length=100, blank=True, null=True, help_text="SxP registration number")

    # Scheme and amounts
    scheme = models.CharField(max_length=50, help_text="BSE Scheme Code")
    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    cur = models.CharField(max_length=3, default='INR')
    is_units = models.BooleanField(default=False)
    all_units = models.BooleanField(default=False)

    # Folio information
    folio = models.CharField(max_length=28, blank=True, null=True)
    is_fresh = models.BooleanField(default=False)
    phys_or_demat = models.CharField(max_length=1, choices=OrderPhysOrDemat.choices)

    # Switch specific fields
    dest_folio = models.CharField(max_length=28, blank=True, null=True)
    dest_scheme = models.CharField(max_length=50, blank=True, null=True)

    # Payment and banking
    payment_ref_id = models.CharField(max_length=100, blank=True, null=True)
    bank_rcpt_id = models.CharField(max_length=100, blank=True, null=True)
    payment_aggr_code = models.CharField(max_length=20, blank=True, null=True)
    pg_ref_no = models.CharField(max_length=100, blank=True, null=True)

    # Settlement information
    settlement_no = models.CharField(max_length=50, blank=True, null=True)
    settlement_date = models.DateField(blank=True, null=True)
    settlement_type = models.CharField(max_length=20, blank=True, null=True)
    fund_receipt_date = models.DateField(blank=True, null=True)

    # RTA information
    rta_txn_no = models.CharField(max_length=50, blank=True, null=True)
    rta_remark = models.TextField(blank=True, null=True)
    rta_resp_at = models.DateTimeField(blank=True, null=True)
    rta_resp = models.JSONField(blank=True, null=True)

    # Contact information
    email = models.EmailField(blank=True, null=True)
    mobnum = models.CharField(max_length=20, blank=True, null=True)

    # Mandate and KYC
    exch_mandate_id = models.BigIntegerField(blank=True, null=True)
    kyc_passed = models.BooleanField(default=False)

    # Depository and bank accounts
    depository_acct = models.ForeignKey(
        'ucc_management.Depository',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='orders'
    )
    bank_acct = models.ForeignKey(
        'ucc_management.BankAccount',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='orders'
    )

    # Flags and options
    dpc = models.BooleanField(default=False, help_text="Direct payout to client")
    min_redeem_flag = models.BooleanField(default=False)

    # Nomination
    is_nomination_opted = models.BooleanField(default=False)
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

    # Status and lifecycle
    status = models.CharField(
        max_length=50,
        choices=OrderLifecycleStatus.choices,
        default=OrderLifecycleStatus.RECEIVED
    )

    # 2FA and member management
    mem_2fa = models.CharField(max_length=10, blank=True, null=True)
    mem_2fa_action_at = models.DateTimeField(blank=True, null=True)
    mem_paymt = models.CharField(max_length=50, blank=True, null=True)

    # Matching and processing
    matched_pa_ids = models.BigIntegerField(blank=True, null=True)
    pa_matched_at = models.DateTimeField(blank=True, null=True)
    matched_bank_rcpt = models.CharField(max_length=100, blank=True, null=True)
    bank_matched_at = models.DateTimeField(blank=True, null=True)
    full_matched_at = models.DateTimeField(blank=True, null=True)
    match_bank_rcpt_id = models.BigIntegerField(blank=True, null=True)

    # DP information
    dp_resp = models.JSONField(blank=True, null=True)

    # Threshold and approval
    threshold_isapproved = models.BooleanField(default=False)
    threshold_rejected_by = models.CharField(max_length=100, blank=True, null=True)
    threshold_rejected_at = models.DateTimeField(blank=True, null=True)

    # Manual updates
    manually_updated_at = models.DateTimeField(blank=True, null=True)
    manually_updated_by = models.CharField(max_length=100, blank=True, null=True)

    # Remarks and expiry
    remarks = models.TextField(blank=True, null=True)
    expires_at = models.DateTimeField(blank=True, null=True)

    # Timestamps
    placed_at = models.DateTimeField(auto_now_add=True)
    order_added_at = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    objects = OrderManager()

    class Meta:
        db_table = 'orders'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['mem_ord_ref_id']),
            models.Index(fields=['member', 'created_at']),
            models.Index(fields=['investor', 'created_at']),
            models.Index(fields=['type', 'status']),
            models.Index(fields=['scheme']),
            models.Index(fields=['status']),
            models.Index(fields=['payment_ref_id']),
            models.Index(fields=['settlement_no']),
            models.Index(fields=['placed_at']),
            models.Index(fields=['expires_at']),
        ]
        unique_together = [
            ('member', 'mem_ord_ref_id'),
        ]

    def __str__(self):
        return f"Order {self.id} - {self.mem_ord_ref_id}"

    def clean(self):
        super().clean()

        # Switch order validations
        if self.type == OrderType.SWITCH:
            if not self.dest_scheme:
                raise ValidationError("Destination scheme is required for switch orders")
            if self.dest_folio and self.folio and self.dest_folio != self.folio:
                raise ValidationError("Destination folio must be same as source folio if provided")

        # Amount and units validation
        if self.all_units and self.amount > 0:
            raise ValidationError("Amount should be 0 when all_units is True")

        # Folio validation for physical orders
        if self.phys_or_demat == OrderPhysOrDemat.PHYSICAL:
            if self.type in [OrderType.REDEMPTION, OrderType.SWITCH] and not self.folio:
                raise ValidationError("Folio is mandatory for physical redemption/switch orders")

        # Depository account validation for demat orders
        if self.phys_or_demat == OrderPhysOrDemat.DEMAT and not self.depository_acct:
            raise ValidationError("Depository account is mandatory for demat orders")

        # Bank account validation for redemption demat orders
        if (self.type == OrderType.REDEMPTION and
                self.phys_or_demat == OrderPhysOrDemat.DEMAT and
                not self.bank_acct):
            raise ValidationError("Bank account is mandatory for demat redemption orders")

        # Nomination validation
        if self.is_nomination_opted and not self.nomination_auth_mode:
            raise ValidationError("Nomination auth mode is required when nomination is opted")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class OrderMemberDetails(models.Model):
    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name='mem_details'
    )
    euin = models.CharField(max_length=20, blank=True, null=True)
    euin_flag = models.BooleanField(default=False)
    broker_code = models.CharField(max_length=20, blank=True, null=True)
    sub_br_code = models.CharField(max_length=15, blank=True, null=True)
    sub_br_arn = models.CharField(max_length=20, blank=True, null=True)
    partner_id = models.CharField(max_length=50, blank=True, null=True)
    mem_type = models.CharField(max_length=20, blank=True, null=True)

    class Meta:
        db_table = 'order_member_details'

    def __str__(self):
        return f"Member Details for Order {self.order.id}"


class OrderHolderManager(models.Manager):
    def primary_holders(self):
        return self.filter(holder_rank='1')


class OrderHolder(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='holders'
    )
    holder_rank = models.CharField(
        max_length=2,
        choices=[('1', 'Primary'), ('2', 'Second'), ('3', 'Third')]
    )
    email = models.EmailField(blank=True, null=True)
    mobnum = models.CharField(max_length=20, blank=True, null=True)

    objects = OrderHolderManager()

    class Meta:
        db_table = 'order_holders'
        unique_together = [('order', 'holder_rank')]

    def __str__(self):
        return f"Holder {self.holder_rank} for Order {self.order.id}"


class OrderNominationManager(models.Manager):
    def validate_percentage_total(self, order_id):
        """Validate that total nomination percentage equals 100"""
        from django.db.models import Sum
        total = self.filter(order_id=order_id).aggregate(
            total_percent=Sum('nomination_percent')
        )['total_percent'] or 0
        return total == 100


class OrderNomination(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='nominations'
    )
    nominee_rank = models.CharField(
        max_length=1,
        choices=[('1', 'First'), ('2', 'Second'), ('3', 'Third')]
    )

    # Person details
    first_name = models.CharField(max_length=50)
    middle_name = models.CharField(max_length=50, blank=True, null=True)
    last_name = models.CharField(max_length=50, blank=True, null=True)
    dob = models.DateField()

    # Nomination details
    nomination_percent = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(100)]
    )
    nomination_relation = models.CharField(max_length=2)

    # Contact details
    email_address = models.EmailField()
    contact_number = models.CharField(max_length=20)

    # Address
    address_line_1 = models.CharField(max_length=120)
    address_line_2 = models.CharField(max_length=120, blank=True, null=True)
    address_line_3 = models.CharField(max_length=120, blank=True, null=True)
    city = models.CharField(max_length=50)
    state = models.CharField(max_length=50)
    country = models.CharField(max_length=3)
    postalcode = models.CharField(max_length=10)

    # Guardian details (for minor nominees)
    is_minor = models.BooleanField(default=False)
    guardian_first_name = models.CharField(max_length=50, blank=True, null=True)
    guardian_middle_name = models.CharField(max_length=50, blank=True, null=True)
    guardian_last_name = models.CharField(max_length=50, blank=True, null=True)
    guardian_dob = models.DateField(blank=True, null=True)

    objects = OrderNominationManager()

    class Meta:
        db_table = 'order_nominations'
        unique_together = [('order', 'nominee_rank')]

    def __str__(self):
        return f"Nominee {self.nominee_rank} for Order {self.order.id}"

    def clean(self):
        super().clean()
        if self.is_minor:
            if not self.guardian_first_name or not self.guardian_dob:
                raise ValidationError("Guardian details are required for minor nominees")


class OrderSourceInfo(models.Model):
    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name='order_src_info'
    )
    src_isin = models.CharField(max_length=12, blank=True, null=True)
    src_sch_rta_code = models.CharField(max_length=50, blank=True, null=True)
    src_sch_opt = models.CharField(max_length=50, blank=True, null=True)
    sip_rgdt = models.CharField(max_length=50, blank=True, null=True)
    sip_fq = models.CharField(max_length=20, blank=True, null=True)
    sip_st_dt = models.CharField(max_length=50, blank=True, null=True)
    sip_end_dt = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        db_table = 'order_source_info'

    def __str__(self):
        return f"Source Info for Order {self.order.id}"


class AllotmentDetails(models.Model):
    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name='allotment_details'
    )
    allotment_date = models.DateField(blank=True, null=True)
    allotment_partial_full = models.CharField(max_length=10, blank=True, null=True)
    allotment_units = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)
    short_units = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)
    allotment_amount = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    allotment_nav = models.DecimalField(max_digits=10, decimal_places=4, blank=True, null=True)
    nav_date = models.DateField(blank=True, null=True)
    folio = models.CharField(max_length=28, blank=True, null=True)
    stt = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    stamp_duty = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)

    class Meta:
        db_table = 'order_allotment_details'

    def __str__(self):
        return f"Allotment Details for Order {self.order.id}"


class RedemptionDetails(models.Model):
    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name='redempt_details'
    )
    redempt_date = models.DateField(blank=True, null=True)
    redempt_units = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)
    redempt_amount = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    redempt_nav = models.DecimalField(max_digits=10, decimal_places=4, blank=True, null=True)
    nav_date = models.DateField(blank=True, null=True)
    folio = models.CharField(max_length=28, blank=True, null=True)
    tds = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    exit_load = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    payout_date = models.DateField(blank=True, null=True)
    payout_utr = models.CharField(max_length=50, blank=True, null=True)
    bank_acct = models.CharField(max_length=100, blank=True, null=True)
    paymt_mode = models.CharField(max_length=20, blank=True, null=True)
    dispatch_ref_no = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        db_table = 'order_redemption_details'

    def __str__(self):
        return f"Redemption Details for Order {self.order.id}"


class RefundDetails(models.Model):
    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name='refund_details'
    )
    refund_receipt_date = models.DateField(blank=True, null=True)
    refund_amount = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    interest_amount = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    total_amount = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    refund_due_date = models.DateField(blank=True, null=True)

    class Meta:
        db_table = 'order_refund_details'

    def __str__(self):
        return f"Refund Details for Order {self.order.id}"


class RefundHistory(models.Model):
    refund_details = models.ForeignKey(
        RefundDetails,
        on_delete=models.CASCADE,
        related_name='refund_hist'
    )
    refund_release_date = models.DateField(blank=True, null=True)
    refund_status = models.CharField(max_length=20, blank=True, null=True)
    refund_utr = models.CharField(max_length=50, blank=True, null=True)
    reversal_date = models.DateField(blank=True, null=True)
    reversal_utr = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        db_table = 'order_refund_history'

    def __str__(self):
        return f"Refund History for Order {self.refund_details.order.id}"


class OrderHistoryManager(models.Manager):
    def add_entry(self, order, event_status, message, user=None):
        """Add a new history entry for an order"""
        return self.create(
            order=order,
            event_status=event_status,
            msg=message,
            when=timezone.now(),
            user=user or 'system'
        )


class OrderHistory(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='history_entries'
    )
    event_status = models.CharField(max_length=50)
    msg = models.TextField()
    when = models.DateTimeField()
    user = models.CharField(max_length=100)

    objects = OrderHistoryManager()

    class Meta:
        db_table = 'order_history'
        ordering = ['-when']

    def __str__(self):
        return f"History entry for Order {self.order.id} - {self.event_status}"


class RejectionReason(models.Model):
    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name='rejection_reason'
    )
    by = models.CharField(max_length=100, blank=True, null=True)
    reason = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'order_rejection_reasons'

    def __str__(self):
        return f"Rejection Reason for Order {self.order.id}"


class SpecialProductManager(models.Manager):
    def by_type(self, product_type):
        return self.filter(special_prod_type=product_type)


class SpecialProduct(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='special_products'
    )
    special_prod_type = models.CharField(max_length=20)
    special_prod_name = models.CharField(max_length=100)
    target_scheme = models.CharField(max_length=50, blank=True, null=True)
    target_amt = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    goal_type = models.CharField(max_length=20, blank=True, null=True)
    goal_amt = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)

    objects = SpecialProductManager()

    class Meta:
        db_table = 'order_special_products'

    def __str__(self):
        return f"Special Product for Order {self.order.id}"

    def clean(self):
        super().clean()
        if self.target_scheme and not self.target_amt:
            raise ValidationError("Target amount is required when target scheme is provided")


from django.db import models

# Create your models here.
