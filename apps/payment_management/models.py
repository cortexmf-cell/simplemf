"""
Payment Management Models for BSE StARMF v2 API
Handles Payment Aggregator (PA) MIS, Payment Gateway, and Fund Tracking
"""
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator, RegexValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal
import uuid

from apps.ucc_management.models import Member, UCC
from apps.order_management.models import Order
from apps.systematic_txn_management.models import SxP


class PaymentModeChoices(models.TextChoices):
    """Payment receipt modes as per API spec section 7.2.6"""
    DIRECT_DEBIT = 'DIRECT_DEBIT', 'Direct Debit'
    NEFT = 'NEFT', 'NEFT'
    RTGS = 'RTGS', 'RTGS'
    NACH = 'NACH', 'NACH'
    UPI = 'UPI', 'UPI'
    CHEQUE = 'CHEQUE', 'Cheque'
    IFT = 'IFT', 'Internal Fund Transfer'
    IMPS = 'IMPS', 'IMPS'
    UPIR = 'UPIR', 'UPI Recurring'
    ENACH = 'ENACH', 'E-NACH'


class MISTypeChoices(models.TextChoices):
    """MIS types as per API spec section 7.4.57"""
    XSIP = 'XSIP', 'XSIP'
    OTM = 'OTM', 'OTM'
    DIRECT = 'DIRECT', 'Direct'
    NODAL = 'NODAL', 'Nodal'
    NEFT = 'NEFT', 'NEFT'
    UPI = 'UPI', 'UPI'
    DOWNLOAD = 'DOWNLOAD', 'Download'
    UPIR = 'UPIR', 'UPI Recurring'
    NACH = 'NACH', 'NACH'
    CHEQUE = 'CHEQUE', 'Cheque'
    ENACH = 'ENACH', 'E-NACH'
    DIRECT_DEBIT = 'DIRECT_DEBIT', 'Direct Debit'


class MISStatusChoices(models.TextChoices):
    """MIS status as per API spec section 7.4.58"""
    ACCEPTED = 'A', 'Accepted'
    REJECTED = 'R', 'Rejected'
    PENDING = 'P', 'Pending'


class PaymentGatewayStatusChoices(models.TextChoices):
    """Payment gateway status as per webhook events section 7.4.63"""
    AGENCY_PENDING = 'agency_pending', 'Agency Pending'
    AGENCY_INPROCESS = 'agency_inprocess', 'Agency In Process'
    AGENCY_APPROVED = 'agency_approved', 'Agency Approved'
    AGENCY_REJECTED = 'agency_rejected', 'Agency Rejected'
    AGENCY_CANCELLED = 'agency_cancelled', 'Agency Cancelled'


class RefundStatusChoices(models.TextChoices):
    """Refund status for order lifecycle"""
    PENDING = 'pending', 'Pending'
    INITIATED = 'initiated', 'Initiated'
    COMPLETED = 'completed', 'Completed'
    FAILED = 'failed', 'Failed'
    REVERSED = 'reversed', 'Reversed'


class PaymentAggregatorMIS(models.Model):
    """
    Payment Aggregator MIS Upload Records
    API Reference: Section 6.2.6.1 - upload_mis
    Stores payment information submitted by payment aggregators
    """
    
    id = models.BigAutoField(primary_key=True)
    
    payment_ref_id = models.CharField(
        max_length=100,
        db_index=True,
        validators=[
            RegexValidator(
                regex=r'^[a-zA-Z0-9\-_]+$',
                message='Payment reference ID must contain only alphanumeric characters, hyphens, and underscores'
            )
        ],
        help_text='PG Reference no/Mandate ID/Transaction ref ID'
    )
    
    agency_code = models.CharField(
        max_length=3,
        validators=[
            RegexValidator(
                regex=r'^[A-Z]{3}$',
                message='Agency code must be exactly 3 uppercase letters'
            )
        ],
        help_text='Agency Code (e.g., RZP, ICI, RCB, TCP)'
    )
    
    mis_type = models.CharField(
        max_length=20,
        choices=MISTypeChoices.choices
    )
    
    member = models.ForeignKey(
        Member,  # Using imported model
        on_delete=models.PROTECT,
        related_name='payment_mis_records',
        null=True,
        blank=True,
        help_text='Optional for NEFT, RTGS, IMPS, IFT modes'
    )
    
    ucc = models.ForeignKey(
        UCC,  # Using imported model
        on_delete=models.PROTECT,
        related_name='payment_mis_records',
        null=True,
        blank=True,
        db_index=True,
        help_text='Optional for NEFT, RTGS, IMPS, IFT modes'
    )
    
    parent_client_code = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        db_index=True
    )
    
    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    
    credit_date = models.DateField(
        help_text='Date on which amount credited'
    )
    
    credit_time = models.TimeField(
        null=True,
        blank=True,
        help_text='Time at which amount credited (optional)'
    )
    
    bank_txn_ref = models.CharField(
        max_length=100,
        db_index=True,
        help_text='Bank UTR no/Cheque no'
    )
    
    umrn_ref = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text='UMRN reference'
    )
    
    src_bank_account_no = models.CharField(
        max_length=20,
        validators=[
            RegexValidator(
                regex=r'^[0-9]{9,20}$',
                message='Bank account must be 9-20 digits'
            )
        ]
    )
    
    src_bank_ifsc = models.CharField(
        max_length=11,
        validators=[
            RegexValidator(
                regex=r'^[A-Z]{4}0[A-Z0-9]{6}$',
                message='Invalid IFSC code format'
            )
        ]
    )
    
    src_bank_name = models.CharField(max_length=200, null=True, blank=True)
    src_bank_type = models.CharField(max_length=10, null=True, blank=True)
    
    dest_bank_account_no = models.CharField(
        max_length=20,
        validators=[
            RegexValidator(
                regex=r'^[0-9]{9,20}$',
                message='Bank account must be 9-20 digits'
            )
        ]
    )
    
    dest_bank_ifsc = models.CharField(
        max_length=11,
        validators=[
            RegexValidator(
                regex=r'^[A-Z]{4}0[A-Z0-9]{6}$',
                message='Invalid IFSC code format'
            )
        ]
    )
    
    dest_bank_name = models.CharField(max_length=200, null=True, blank=True)
    dest_bank_type = models.CharField(max_length=10, null=True, blank=True)
    
    exch_order_num = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        db_index=True,
        help_text='Order number issued by StARMF platform (for Lumpsum Txn)'
    )
    
    payment_mode = models.CharField(
        max_length=20,
        choices=PaymentModeChoices.choices
    )
    
    custom_ref_num = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text='Additional reference number provided by investor bank'
    )
    
    info = models.JSONField(
        default=dict,
        blank=True,
        help_text='Additional information (investor_name, etc.)'
    )
    
    remark = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        validators=[
            RegexValidator(
                regex=r'^[\x20-\x7E]*$',
                message='Only printable characters allowed'
            )
        ]
    )
    
    status = models.CharField(
        max_length=1,
        choices=MISStatusChoices.choices,
        default=MISStatusChoices.PENDING
    )
    
    uploaded_at = models.DateTimeField(auto_now_add=True, db_index=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        app_label = 'payment_management'
        db_table = 'payment_aggregator_mis'
        verbose_name = 'Payment Aggregator MIS'
        verbose_name_plural = 'Payment Aggregator MIS Records'
        ordering = ['-uploaded_at']
        indexes = [
            models.Index(fields=['payment_ref_id', 'agency_code']),
            models.Index(fields=['bank_txn_ref']),
            models.Index(fields=['credit_date', 'status']),
            models.Index(fields=['member', 'status']),
            models.Index(fields=['exch_order_num']),
        ]
        unique_together = [
            ['payment_ref_id', 'agency_code', 'bank_txn_ref']
        ]
    
    def __str__(self):
        return f"MIS-{self.payment_ref_id}-{self.agency_code}"
    
    def clean(self):
        super().clean()
        
        if self.payment_mode not in ['NEFT', 'RTGS', 'IMPS', 'IFT']:
            if not self.payment_ref_id:
                raise ValidationError({
                    'payment_ref_id': 'Payment reference ID is required for this payment mode'
                })
        
        if self.payment_mode in ['NEFT', 'RTGS', 'IMPS', 'IFT']:
            if not self.member or not self.ucc:
                pass
        else:
            if not self.member:
                raise ValidationError({
                    'member': 'Member is required for this payment mode'
                })
            if not self.ucc:
                raise ValidationError({
                    'ucc': 'UCC is required for this payment mode'
                })
        
        if self.mis_type in ['XSIP', 'OTM'] and not self.umrn_ref:
            raise ValidationError({
                'umrn_ref': 'UMRN is required for XSIP and OTM MIS types'
            })
        
        if self.credit_date and self.credit_date > timezone.now().date():
            raise ValidationError({
                'credit_date': 'Credit date cannot be in the future'
            })


class PaymentGatewayTransaction(models.Model):
    """
    Payment Gateway Transactions
    API Reference: Section 6.2.13 - Payment Gateway APIs
    Tracks payment gateway interactions and status
    """
    
    id = models.BigAutoField(primary_key=True)
    transaction_id = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
        db_index=True
    )
    
    member = models.ForeignKey(
        'ucc_management.Member',
        on_delete=models.PROTECT,
        related_name='pg_transactions'
    )
    
    ucc = models.ForeignKey(
        'ucc_management.UCC',  # Fixed app label to match INSTALLED_APPS
        on_delete=models.PROTECT,
        related_name='pg_transactions',
        db_index=True
    )
    
    order_ids = models.JSONField(
        help_text='Array of order IDs for this payment'
    )
    
    requested_method = models.CharField(
        max_length=50,
        choices=[
            ('exch_pg_page', 'Exchange PG Page'),
            ('payment_info_data', 'Payment Info Data')
        ]
    )
    
    payment_modes = models.JSONField(
        help_text='Array of payment modes (upi, netbanking, mandate)'
    )
    
    redirection_url = models.URLField(
        max_length=500,
        help_text='URL for user redirection after payment'
    )
    
    exch_pg_page_link = models.URLField(
        max_length=500,
        null=True,
        blank=True,
        help_text='Generated payment gateway page link'
    )
    
    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    
    currency = models.CharField(
        max_length=3,
        default='INR'
    )
    
    payment_ref_id = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        db_index=True,
        help_text='Payment reference ID after successful payment'
    )
    
    pg_transaction_id = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        db_index=True,
        help_text='Payment gateway transaction ID'
    )
    
    status = models.CharField(
        max_length=30,
        choices=PaymentGatewayStatusChoices.choices,
        default=PaymentGatewayStatusChoices.AGENCY_PENDING
    )
    
    payment_details = models.JSONField(
        default=dict,
        blank=True,
        help_text='Bank account and payment specific details'
    )
    
    response_data = models.JSONField(
        default=dict,
        blank=True,
        help_text='Response from payment gateway'
    )
    
    error_message = models.TextField(null=True, blank=True)
    
    initiated_at = models.DateTimeField(auto_now_add=True, db_index=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        app_label = 'payment_management'
        db_table = 'payment_gateway_transaction'
        verbose_name = 'Payment Gateway Transaction'
        verbose_name_plural = 'Payment Gateway Transactions'
        ordering = ['-initiated_at']
        indexes = [
            models.Index(fields=['transaction_id']),
            models.Index(fields=['payment_ref_id']),
            models.Index(fields=['pg_transaction_id']),
            models.Index(fields=['ucc', 'status']),
            models.Index(fields=['initiated_at', 'status']),
        ]
    
    def __str__(self):
        return f"PG-{self.transaction_id}"
    
    def clean(self):
        super().clean()
        
        if not isinstance(self.order_ids, list) or not self.order_ids:
            raise ValidationError({
                'order_ids': 'At least one order ID is required'
            })
        
        if not isinstance(self.payment_modes, list) or not self.payment_modes:
            raise ValidationError({
                'payment_modes': 'At least one payment mode is required'
            })
        
        valid_modes = ['upi', 'netbanking', 'mandate']
        for mode in self.payment_modes:
            if mode not in valid_modes:
                raise ValidationError({
                    'payment_modes': f'Invalid payment mode: {mode}'
                })


class OrderPaymentMapping(models.Model):
    """
    Order to Payment Mapping
    Tracks which payments are matched to which orders
    Supports partial and full matching scenarios
    """
    
    id = models.BigAutoField(primary_key=True)
    
    order = models.ForeignKey(
        Order,  # Using imported model
        on_delete=models.PROTECT,
        related_name='payment_mappings'
    )
    
    pa_mis = models.ForeignKey(
        PaymentAggregatorMIS,
        on_delete=models.PROTECT,
        related_name='order_mappings',
        null=True,
        blank=True
    )
    
    pg_transaction = models.ForeignKey(
        PaymentGatewayTransaction,
        on_delete=models.PROTECT,
        related_name='order_mappings',
        null=True,
        blank=True
    )
    
    matched_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    
    is_full_match = models.BooleanField(default=False)
    is_partial_match = models.BooleanField(default=False)
    
    matched_at = models.DateTimeField(auto_now_add=True, db_index=True)
    
    settlement_number = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        db_index=True
    )
    
    settlement_date = models.DateField(null=True, blank=True)
    settlement_type = models.CharField(max_length=50, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        app_label = 'payment_management'
        db_table = 'order_payment_mapping'
        verbose_name = 'Order Payment Mapping'
        verbose_name_plural = 'Order Payment Mappings'
        ordering = ['-matched_at']
        indexes = [
            models.Index(fields=['order', 'matched_at']),
            models.Index(fields=['settlement_number']),
            models.Index(fields=['settlement_date']),
            models.Index(fields=['is_full_match', 'is_partial_match']),
        ]
        unique_together = [
            ['order', 'pa_mis'],
            ['order', 'pg_transaction']
        ]
    
    def __str__(self):
        return f"Mapping-Order{self.order_id}-{self.matched_amount}"
    
    def clean(self):
        super().clean()
        
        if not self.pa_mis and not self.pg_transaction:
            raise ValidationError(
                'Either PA MIS or PG Transaction must be linked'
            )
        
        if self.pa_mis and self.pg_transaction:
            raise ValidationError(
                'Cannot link both PA MIS and PG Transaction'
            )
        
        if self.is_full_match and self.is_partial_match:
            raise ValidationError(
                'Cannot be both full and partial match'
            )
        
        if not self.is_full_match and not self.is_partial_match:
            raise ValidationError(
                'Must be either full or partial match'
            )


class RefundDetail(models.Model):
    """
    Refund Details for Orders
    API Reference: Section 7.3.43 - refund_details
    Tracks refund lifecycle for orders
    """
    
    id = models.BigAutoField(primary_key=True)
    
    order = models.OneToOneField(
        'order_management.Order',  # Fixed app label to match INSTALLED_APPS
        on_delete=models.PROTECT,
        related_name='refund_detail',
        unique=True
    )
    
    refund_receipt_date = models.DateField(
        null=True,
        blank=True,
        help_text='Date when refund was acknowledged'
    )
    
    refund_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    
    interest_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    
    total_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    
    refund_due_date = models.DateField(
        null=True,
        blank=True,
        help_text='Expected refund date'
    )
    
    status = models.CharField(
        max_length=20,
        choices=RefundStatusChoices.choices,
        default=RefundStatusChoices.PENDING
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'refund_detail'
        verbose_name = 'Refund Detail'
        verbose_name_plural = 'Refund Details'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['order']),
            models.Index(fields=['status', 'refund_due_date']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"Refund-Order{self.order_id}-{self.total_amount}"
    
    def clean(self):
        super().clean()
        
        calculated_total = self.refund_amount + self.interest_amount
        if abs(calculated_total - self.total_amount) > Decimal('0.01'):
            raise ValidationError({
                'total_amount': f'Total amount must equal refund + interest ({calculated_total})'
            })
        
        if self.refund_due_date and self.refund_receipt_date:
            if self.refund_due_date < self.refund_receipt_date:
                raise ValidationError({
                    'refund_due_date': 'Refund due date cannot be before receipt date'
                })


class RefundHistory(models.Model):
    """
    Refund History/Attempts
    API Reference: Section 7.3.44 - refund_hist
    Tracks all refund attempts and their outcomes
    """
    
    id = models.BigAutoField(primary_key=True)
    
    refund_detail = models.ForeignKey(
        RefundDetail,
        on_delete=models.CASCADE,
        related_name='history'
    )
    
    refund_release_date = models.DateField(
        help_text='Date when refund was released'
    )
    
    refund_status = models.CharField(
        max_length=20,
        choices=RefundStatusChoices.choices
    )
    
    refund_utr = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text='UTR number for refund transaction'
    )
    
    reversal_date = models.DateField(
        null=True,
        blank=True,
        help_text='Date of reversal if refund failed'
    )
    
    reversal_utr = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text='UTR number for reversal transaction'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'refund_history'
        verbose_name = 'Refund History'
        verbose_name_plural = 'Refund Histories'
        ordering = ['-refund_release_date']
        indexes = [
            models.Index(fields=['refund_detail', '-refund_release_date']),
            models.Index(fields=['refund_utr']),
            models.Index(fields=['refund_status']),
        ]
    
    def __str__(self):
        return f"RefundHist-{self.refund_detail_id}-{self.refund_release_date}"
    
    def clean(self):
        super().clean()
        
        if self.refund_status == RefundStatusChoices.REVERSED:
            if not self.reversal_date or not self.reversal_utr:
                raise ValidationError({
                    'reversal_date': 'Reversal date and UTR required for reversed status'
                })


class AllotmentDetail(models.Model):
    """
    Allotment Details for Purchase Orders
    API Reference: Section 7.3.41 - allotment_details
    Stores unit allotment information
    """
    
    id = models.BigAutoField(primary_key=True)
    
    order = models.OneToOneField(
        'order_management.Order',  # Fixed app label to match INSTALLED_APPS
        on_delete=models.PROTECT,
        related_name='allotment_detail',
        unique=True
    )
    
    allotment_date = models.DateField(
        help_text='Date of unit allotment'
    )
    
    allotment_partial_full = models.CharField(
        max_length=10,
        choices=[
            ('FULL', 'Full'),
            ('PARTIAL', 'Partial')
        ]
    )
    
    allotment_units = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        validators=[MinValueValidator(Decimal('0.0001'))]
    )
    
    short_units = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        default=Decimal('0.0000'),
        validators=[MinValueValidator(Decimal('0.0000'))]
    )
    
    allotment_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    
    allotment_nav = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        validators=[MinValueValidator(Decimal('0.0001'))]
    )
    
    nav_date = models.DateField()
    
    folio = models.CharField(
        max_length=28,
        validators=[
            RegexValidator(
                regex=r'^[0-9]+(/[0-9]{2})?$',
                message='Folio must be numbers optionally followed by /XX'
            )
        ]
    )
    
    stt = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Securities Transaction Tax'
    )
    
    stamp_duty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'allotment_detail'
        verbose_name = 'Allotment Detail'
        verbose_name_plural = 'Allotment Details'
        ordering = ['-allotment_date']
        indexes = [
            models.Index(fields=['order']),
            models.Index(fields=['folio']),
            models.Index(fields=['allotment_date']),
            models.Index(fields=['allotment_partial_full']),
        ]
    
    def __str__(self):
        return f"Allotment-Order{self.order_id}-{self.allotment_units}"
    
    def clean(self):
        super().clean()
        
        if self.allotment_partial_full == 'PARTIAL':
            if self.short_units <= Decimal('0'):
                raise ValidationError({
                    'short_units': 'Short units must be positive for partial allotment'
                })
        
        calculated_amount = self.allotment_units * self.allotment_nav
        if abs(calculated_amount - self.allotment_amount) > Decimal('1.00'):
            raise ValidationError({
                'allotment_amount': 'Amount does not match units × NAV'
            })


class RedemptionDetail(models.Model):
    """
    Redemption Details for Redemption Orders
    API Reference: Section 7.3.42 - redempt_details
    Stores redemption and payout information
    """
    
    id = models.BigAutoField(primary_key=True)
    
    order = models.OneToOneField(
        'order_management.Order',  # Fixed app label to match INSTALLED_APPS
        on_delete=models.PROTECT,
        related_name='redemption_detail',
        unique=True
    )
    
    redemption_date = models.DateField(
        help_text='Date of redemption processing'
    )
    
    redemption_units = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        validators=[MinValueValidator(Decimal('0.0001'))]
    )
    
    redemption_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    
    redemption_nav = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        validators=[MinValueValidator(Decimal('0.0001'))]
    )
    
    nav_date = models.DateField()
    
    folio = models.CharField(
        max_length=28,
        validators=[
            RegexValidator(
                regex=r'^[0-9]+(/[0-9]{2})?$',
                message='Folio must be numbers optionally followed by /XX'
            )
        ]
    )
    
    tds = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Tax Deducted at Source'
    )
    
    exit_load = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    
    payout_date = models.DateField(
        null=True,
        blank=True,
        help_text='Date when funds were paid out'
    )
    
    payout_utr = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text='UTR for payout transaction'
    )
    
    bank_account = models.CharField(
        max_length=20,
        help_text='Bank account where funds were credited'
    )
    
    payment_mode = models.CharField(
        max_length=20,
        choices=PaymentModeChoices.choices
    )
    
    dispatch_ref_no = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text='Dispatch reference number'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'redemption_detail'
        verbose_name = 'Redemption Detail'
        verbose_name_plural = 'Redemption Details'
        ordering = ['-redemption_date']
        indexes = [
            models.Index(fields=['order']),
            models.Index(fields=['folio']),
            models.Index(fields=['redemption_date']),
            models.Index(fields=['payout_date']),
            models.Index(fields=['payout_utr']),
        ]
    
    def __str__(self):
        return f"Redemption-Order{self.order_id}-{self.redemption_units}"
    
    def clean(self):
        super().clean()
        
        gross_amount = self.redemption_units * self.redemption_nav
        net_amount = gross_amount - self.tds - self.exit_load
        
        if abs(net_amount - self.redemption_amount) > Decimal('1.00'):
            raise ValidationError({
                'redemption_amount': 'Amount does not match (units × NAV) - TDS - Exit Load'
            })
        
        if self.payout_date and self.payout_date < self.redemption_date:
            raise ValidationError({
                'payout_date': 'Payout date cannot be before redemption date'
            })


class PaymentBankReceipt(models.Model):
    """
    Bank Receipt Records for Internal Tracking
    Matches bank statements with orders
    """
    
    id = models.BigAutoField(primary_key=True)
    receipt_id = models.CharField(
        max_length=100,
        unique=True,
        db_index=True
    )
    
    bank_txn_ref = models.CharField(
        max_length=100,
        db_index=True,
        help_text='Bank UTR/Reference number'
    )
    
    bank_name = models.CharField(max_length=200)
    bank_account_no = models.CharField(max_length=20)
    bank_ifsc = models.CharField(max_length=11)
    
    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    
    transaction_date = models.DateField(db_index=True)
    value_date = models.DateField(null=True, blank=True)
    
    sender_name = models.CharField(max_length=200, null=True, blank=True)
    sender_account = models.CharField(max_length=20, null=True, blank=True)
    sender_ifsc = models.CharField(max_length=11, null=True, blank=True)
    
    payment_mode = models.CharField(
        max_length=20,
        choices=PaymentModeChoices.choices
    )
    
    is_matched = models.BooleanField(default=False, db_index=True)
    matched_at = models.DateTimeField(null=True, blank=True)
    
    remarks = models.TextField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'payment_bank_receipt'
        verbose_name = 'Payment Bank Receipt'
        verbose_name_plural = 'Payment Bank Receipts'
        ordering = ['-transaction_date', '-created_at']
        indexes = [
            models.Index(fields=['receipt_id']),
            models.Index(fields=['bank_txn_ref']),
            models.Index(fields=['transaction_date', 'is_matched']),
            models.Index(fields=['bank_account_no', 'transaction_date']),
            models.Index(fields=['is_matched', 'matched_at']),
        ]
        unique_together = [
            ['bank_txn_ref', 'bank_account_no', 'transaction_date']
        ]
    
    def __str__(self):
        return f"Receipt-{self.receipt_id}"
    
    def clean(self):
        super().clean()
        
        if self.transaction_date and self.transaction_date > timezone.now().date():
            raise ValidationError({
                'transaction_date': 'Transaction date cannot be in the future'
            })


class OrderBankReceiptMapping(models.Model):
    """
    Mapping between Orders and Bank Receipts
    Tracks bank statement matching to orders
    """
    
    id = models.BigAutoField(primary_key=True)
    
    order = models.ForeignKey(
        'order_management.Order',  # Fixed app label to match INSTALLED_APPS
        on_delete=models.PROTECT,
        related_name='bank_receipt_mappings'
    )
    
    bank_receipt = models.ForeignKey(
        PaymentBankReceipt,
        on_delete=models.PROTECT,
        related_name='order_mappings'
    )
    
    matched_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    
    matched_at = models.DateTimeField(auto_now_add=True)
    matched_by = models.CharField(max_length=100, null=True, blank=True)
    
    is_auto_matched = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'order_bank_receipt_mapping'
        verbose_name = 'Order Bank Receipt Mapping'
        verbose_name_plural = 'Order Bank Receipt Mappings'
        ordering = ['-matched_at']
        indexes = [
            models.Index(fields=['order', 'matched_at']),
            models.Index(fields=['bank_receipt', 'matched_at']),
            models.Index(fields=['is_auto_matched']),
        ]
        unique_together = [
            ['order', 'bank_receipt']
        ]
    
    def __str__(self):
        return f"BankMapping-Order{self.order_id}-Receipt{self.bank_receipt_id}"


class NAVMaster(models.Model):
    """
    NAV Master List
    API Reference: Section 6.2.8 - nav_master_list
    Stores daily NAV values for schemes
    """
    
    id = models.BigAutoField(primary_key=True)
    
    nav_date = models.DateField(db_index=True)
    
    bse_scheme_code = models.CharField(
        max_length=50,
        db_index=True,
        help_text='BSE Scheme Code'
    )
    
    isin = models.CharField(
        max_length=12,
        db_index=True,
        validators=[
            RegexValidator(
                regex=r'^[A-Z]{2}[A-Z0-9]{9}[0-9]$',
                message='Invalid ISIN format'
            )
        ]
    )
    
    scheme_name = models.CharField(max_length=500)
    
    nav = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        validators=[MinValueValidator(Decimal('0.0001'))]
    )
    
    rta_scheme_code = models.CharField(
        max_length=50,
        null=True,
        blank=True
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'nav_master'
        verbose_name = 'NAV Master'
        verbose_name_plural = 'NAV Masters'
        ordering = ['-nav_date', 'bse_scheme_code']
        indexes = [
            models.Index(fields=['nav_date', 'bse_scheme_code']),
            models.Index(fields=['isin', 'nav_date']),
            models.Index(fields=['bse_scheme_code', '-nav_date']),
        ]
        unique_together = [
            ['nav_date', 'bse_scheme_code']
        ]
    
    def __str__(self):
        return f"NAV-{self.bse_scheme_code}-{self.nav_date}"
    
    def clean(self):
        super().clean()
        
        if self.nav_date > timezone.now().date():
            raise ValidationError({
                'nav_date': 'NAV date cannot be in the future'
            })