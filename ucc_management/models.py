"""
UCC Module Models for BSE StARMF v2 API
Following atomic design principles with one business entity per model
Migration-ready Django models
"""

from django.db import models
from django.core.validators import RegexValidator, MinValueValidator, MaxValueValidator, EmailValidator
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
import uuid
from datetime import date

# Import custom managers
from .managers import (
    MemberManager, UCCManager, PersonManager, HolderManager,
    BankAccountManager, DepositoryManager, NominationManager,
    IdentifierManager, ContactManager, AddressManager
)


# Choice definitions based on API documentation
class HoldingNatureChoices(models.TextChoices):
    SINGLE = 'SI', _('Single')
    JOINT = 'JO', _('Joint')
    ANYONE_OR_SURVIVOR = 'AS', _('Anyone or Survivor')


class TaxStatusChoices(models.TextChoices):
    INDIVIDUAL = '01', _('Individual')
    ON_BEHALF_OF_MINOR = '02', _('On behalf of minor')
    HUF = '03', _('HUF')
    COMPANY = '04', _('Company')
    AOP = '05', _('AOP')
    PARTNERSHIP_FIRM = '06', _('Partnership Firm')
    BODY_CORPORATE = '07', _('Body Corporate')
    TRUST = '08', _('Trust')
    SOCIETY = '09', _('Society')
    OTHERS = '10', _('Others')
    NRI_OTHERS = '11', _('NRI-Others')
    DFI = '12', _('DFI')
    SOLE_PROPRIETORSHIP = '13', _('Sole Proprietorship')
    NRE = '21', _('NRE')
    OCB = '22', _('OCB')
    FII = '23', _('FII')
    NRO = '24', _('NRO')
    OVERSEAS_CORP_BODY_OTHERS = '25', _('Overseas Corp. Body - Others')
    NRI_CHILD = '26', _('NRI Child')
    NRI_HUF_NRO = '27', _('NRI - HUF (NRO)')
    NRI_MINOR_NRO = '28', _('NRI - Minor (NRO)')
    NRI_HUF_NRE = '29', _('NRI - HUF (NRE)')
    PROVIDENT_FUND = '31', _('Provident Fund')
    SUPER_ANNUATION_FUND = '32', _('Super Annuation Fund')
    GRATUITY_FUND = '33', _('Gratuity Fund')
    PENSION_FUND = '34', _('Pension Fund')
    MUTUAL_FUNDS_FOF_SCHEMES = '36', _('Mutual Funds FOF Schemes')
    NPS_TRUST = '37', _('NPS Trust')
    GLOBAL_DEVELOPMENT_NETWORK = '38', _('Global Development Network')
    FCRA = '39', _('FCRA')
    QFI_INDIVIDUAL = '41', _('QFI - Individual')
    QFI_MINORS = '42', _('QFI - Minors')
    QFI_CORPORATE = '43', _('QFI - Corporate')
    QFI_PENSION_FUNDS = '44', _('QFI - Pension Funds')
    QFI_HEDGE_FUNDS = '45', _('QFI - Hedge Funds')
    QFI_MUTUAL_FUNDS = '46', _('QFI - Mutual Funds')
    LLP = '47', _('LLP')
    NON_PROFIT_ORGANIZATION = '48', _('Non-Profit organization [NPO]')
    PUBLIC_LIMITED_COMPANY = '51', _('Public Limited Company')
    PRIVATE_LIMITED_COMPANY = '52', _('Private Limited Company')
    UNLISTED_COMPANY = '53', _('Unlisted Company')
    MUTUAL_FUNDS = '54', _('Mutual Funds')
    FPI_CATEGORY_I = '55', _('FPI - Category I')
    FPI_CATEGORY_II = '56', _('FPI - Category II')
    FPI_CATEGORY_III = '57', _('FPI - Category III')
    FINANCIAL_INSTITUTIONS = '58', _('Financial Institutions')
    BODY_OF_INDIVIDUALS = '59', _('Body of Individuals')
    INSURANCE_COMPANY = '60', _('Insurance Company')
    OCI_REPATRIATION = '61', _('OCI - Repatriation')
    OCI_NON_REPATRIATION = '62', _('OCI - Non Repatriation')
    PERSON_OF_INDIAN_ORIGIN = '70', _('Person of Indian Origin')
    GOVERNMENT_BODY = '72', _('Government Body')
    DEFENSE_ESTABLISHMENT = '73', _('Defense Establishment')
    NON_GOVERNMENT_ORGANISATION = '74', _('Non - Government Organisation')
    BANK_COOPERATIVE_BANK = '75', _('Bank/Co-Operative Bank')
    ARTIFICIAL_JURIDICAL_PERSON = '76', _('Artificial Juridical person')
    SEAFARER_NRE = '77', _('Seafarer NRE')
    SEAFARER_NRO = '78', _('Seafarer NRO')


class PaymentModeChoices(models.TextChoices):
    CHEQUE = '01', _('Cheque')
    DIRECT_CREDIT = '02', _('Direct Credit')
    ELECTRONIC_CLEARING_SERVICE = '03', _('Electronic Clearing Service')
    NATIONAL_ELECTRONIC_FUND_TRANSFER = '04', _('National Electronic Fund Transfer')
    REAL_TIME_GROSS_SETTLEMENT = '05', _('Real-Time Gross Settlement')


class NominationAuthModeChoices(models.TextChoices):
    WET_SIGNATURE = 'W', _('Wet Signature')
    AADHAAR_ESIGN = 'E', _('Aadhaar ESign')
    OTP_AUTHENTICATION = 'O', _('OTP Authentication')


class CommModeChoices(models.TextChoices):
    PHYSICAL = 'P', _('Physical')
    MOBILE = 'M', _('Mobile')
    EMAIL = 'E', _('Email')


class OnboardingChoices(models.TextChoices):
    PAPERLESS = 'Z', _('Paperless')
    PAPER_PHYSICAL = 'P', _('Paper(physical)')


class HolderRankChoices(models.TextChoices):
    FIRST_PRIMARY = '1', _('First/Primary Holder')
    SECOND = '2', _('Second Holder')
    THIRD = '3', _('Third Holder')
    GUARDIAN = '-1', _('Guardian')


class OccupationCodeChoices(models.TextChoices):
    BUSINESS = '01', _('Business')
    SERVICE = '02', _('Service')
    PROFESSIONAL = '03', _('Professional')
    AGRICULTURIST = '04', _('Agriculturist')
    RETIRED = '05', _('Retired')
    HOUSEWIFE = '06', _('Housewife')
    STUDENT = '07', _('Student')
    OTHERS = '08', _('Others')
    DOCTOR = '09', _('Doctor')
    PRIVATE_SECTOR_SERVICE = '41', _('Private Sector Service')
    PUBLIC_SECTOR_SERVICE = '42', _('Public Sector Service')
    FOREX_DEALER = '43', _('Forex Dealer')
    GOVERNMENT_SERVICE = '44', _('Government Service')
    UNKNOWN_NOT_APPLICABLE = '99', _('Unknown / Not Applicable')


class AuthModeChoices(models.TextChoices):
    MOBILE = 'M', _('Mobile')
    EMAIL = 'E', _('Email')
    BOTH = 'B', _('Both')


class PANExemptCategoryChoices(models.TextChoices):
    SIKKIM_RESIDENT = '01', _('Sikkim Resident')
    STATE_GOVT_TRANSACTIONS = '02', _('Transactions carried out on behalf of STATE GOVT')
    CENTRAL_GOVT_TRANSACTIONS = '03', _('Transactions carried out on behalf of CENTRAL GOVT')
    COURT_APPOINTED_OFFICIALS = '04', _('COURT APPOINTED OFFICIALS')
    UN_ENTITY_MULTILATERAL_AGENCY = '05', _('UN Entity/Multilateral agency exempt from paying tax in India')
    OFFICIAL_LIQUIDATOR = '06', _('Official Liquidator')
    COURT_RECEIVER = '07', _('Court Receiver')
    INVESTMENT_MUTUAL_FUNDS = '08', _('Investment in Mutual Funds Up to Rs. 50,000/- p.a. including SIP')


class KYCTypeChoices(models.TextChoices):
    KRA_COMPLIANT = 'K', _('KRA Compliant')
    CKYC_COMPLIANT = 'C', _('CKYC Compliant')
    BIOMETRIC_KYC = 'B', _('BIOMETRIC KYC')
    AADHAAR_EKYC_PAN = 'E', _('Aadhaar EKYC PAN')


class BankAccountTypeChoices(models.TextChoices):
    SAVINGS_ACCOUNT = 'SB', _('Savings account')
    CURRENT_ACCOUNT = 'CB', _('Current account')
    NRE_ACCOUNT = 'NE', _('NRE account')
    NRO_ACCOUNT = 'NO', _('NRO account')


class AccountOwnerChoices(models.TextChoices):
    SELF = 'SELF', _('Self')
    GUARDIAN = 'GUARDIAN', _('Guardian')


class DepositoryCodeChoices(models.TextChoices):
    NSDL = 'NSDL', _('NSDL')
    CDSL = 'CDSL', _('CDSL')


class ContactTypeChoices(models.TextChoices):
    RESIDENTIAL = 'RE', _('Residential')
    OFFICE = 'OF', _('Office')
    PRIMARY = 'PR', _('Primary')
    OTHER = 'OT', _('Other')


class WhoseContactChoices(models.TextChoices):
    SELF = 'SE', _('Self')
    SPOUSE = 'SP', _('Spouse')
    DEPENDENT_CHILDREN = 'DC', _('Dependent Children')
    DEPENDENT_SIBLINGS = 'DS', _('Dependent Siblings')
    DEPENDENT_PARENTS = 'DP', _('Dependent Parents')
    GUARDIAN = 'GD', _('Guardian')
    PMS = 'PM', _('PMS')
    CUSTODIAN = 'CD', _('Custodian')
    POA = 'PO', _('POA')
    NOT_APPLICABLE = 'NA', _('Not Applicable')


class NominationRelationChoices(models.TextChoices):
    AUNT = '1', _('Aunt')
    BROTHER = '2', _('Brother')
    DAUGHTER = '3', _('Daughter')
    DAUGHTER_IN_LAW = '4', _('Daughter In Law')
    FATHER = '5', _('Father')
    FATHER_IN_LAW = '6', _('Father In Law')
    GRAND_DAUGHTER = '7', _('Grand Daughter')
    GRAND_SON = '8', _('Grand Son')
    GRAND_FATHER = '9', _('Grand Father')
    GRAND_MOTHER = '10', _('Grand Mother')
    HUSBAND = '11', _('Husband')
    MOTHER = '12', _('Mother')
    MOTHER_IN_LAW = '13', _('Mother In Law')
    NEPHEW = '14', _('Nephew')
    NIECE = '15', _('Niece')
    FRIEND = '16', _('Friend')
    SISTER = '17', _('Sister')
    SON = '18', _('Son')
    SON_IN_LAW = '19', _('Son In Law')
    UNCLE = '20', _('Uncle')
    WIFE = '21', _('Wife')
    OTHERS = '22', _('Others')


class GenderChoices(models.TextChoices):
    MALE = 'M', _('Male')
    FEMALE = 'F', _('Female')
    OTHER = 'O', _('Other')


class IdentifierTypeChoices(models.TextChoices):
    LEI = 'lei', _('Legal Entity Identifier')
    PAN = 'pan', _('PAN')
    CANCEL_CHEQUE = 'cancel_cheque', _('Cancel Cheque')
    BANK_STATEMENT = 'bank_statement', _('Bank Statement')
    CML_COPY = 'cml_copy', _('CML Copy')
    AMC_MAIL_COPY = 'amc_mail_copy', _('AMC Mail Copy')
    GST = 'gst', _('GST')
    AADHAR_CARD = 'aadhar_card', _('Aadhar Card')
    RTA_EMAIL_DOC = 'rta_email_doc', _('RTA Email Document')
    REGISTRATION_DOC = 'registration_doc', _('Registration Document')
    DRIVING_LICENSE = 'driving_license', _('Driving License')
    PASSPORT = 'passport', _('Passport')
    PAN_EXEMPT_REF_NO = 'pan_exempt_ref_no', _('PAN Exempt Ref No')
    ARN_CERTIFICATE = 'arn_certificate', _('AMFI Registration Number')
    SEBI_REG_CERTIFICATE = 'sebi_reg_certificate', _('SEBI Registration Number')
    EUIN = 'euin', _('EUIN')
    UNDERTAKING_CERTIFICATE = 'undertaking_certificate', _('Undertaking Certificate')
    LETTER_OF_APPLICATION = 'letter_of_application', _('Letter of Application')
    GST_DECLARATION = 'gst_declaration', _('GST Declaration')
    WET_SIGNATURE = 'wet_signature', _('Wet Signature')
    ADDRESS_PROOF = 'address_proof', _('Address Proof')
    NISM_CERTIFICATE = 'nism_cerificate', _('NISM passing certificate')
    TAN_DECLARATION = 'tan_declaration', _('TAN allotment/declaration')
    LLP_DEED = 'llp_deed', _('LLP Deed')
    PARTNERSHIP_DEED = 'patnership_deed', _('Partnership Deed')
    CERTIFICATION_OF_INCORPORATION = 'certification_of_incorporation', _('Certification of Incorporation')
    SELF_CERTIFIED_PAN = 'self_certified_pan', _('Self-Certified PAN card')
    PARTNERSHIP_RESOLUTION = 'partnership_resolution', _('Partnership resolution')
    BANK_RESOLUTION = 'bank_resolution', _('Bank resolution')
    CERTIFICATE_OF_REGISTRATION = 'certificate_of_registration', _('Certificate of Registration')
    AUTHORISED_SIGNATORY = 'authorised_signatory', _('List of Authorised Signatory')
    BOARD_RESOLUTION = 'board_resolution', _('Board Resolution')
    TRUST_DEED = 'trust_deed', _('Trust Deed')
    TAN = 'tan', _('TAN')
    SUSPENSION_DOCUMENT = 'suspension_document', _('Suspension Supporting Document')
    SUPPORTING_DOCUMENT = 'supporting_document', _('Supporting Document')
    SCHEME_INFORMATION_DOCUMENT = 'scheme_information_document', _('Scheme information document')
    KEY_INFORMATION_MEMORANDUM = 'key_information_memorandum_and_application_form', _(
        'Key Info Memorandum and App Form')
    AADHAAR_ESIGN = 'aadhaar_esign', _('Aadhaar Esign')
    AOF = 'aof', _('Account Opening Form')
    NOMINATION_FORM = 'nomination_form', _('Nomination Form')
    FATCA_FORM = 'fatca_form', _('Fatca Form')
    ELOG = 'elog', _('Electronic Log')
    AOF_RIA = 'aof_ria', _('Account Opening Form RAI')
    CIN = 'cin', _('Corporate Identification Number')
    BANK_LOG = 'bank_log', _('Bank Log')
    FUND_MOVEMENT_DOC = 'fund_movement_doc', _('Fund Movement Supporting Document')
    NOT_APPLICABLE = 'not_applicable', _('Not applicable')


class UCCStatusChoices(models.TextChoices):
    ACTIVE = 'ACTIVE', _('Active')
    INACTIVE = 'INACTIVE', _('Inactive')
    SUSPENDED = 'SUSPENDED', _('Suspended')
    PENDING_AUTH = 'PENDING_AUTH', _('Pending Authentication')
    PENDING_VERIFICATION = 'PENDING_VERIFICATION', _('Pending Verification')
    PUSH_BACK = 'PUSH_BACK', _('Push Back')
    REJECTED = 'REJECTED', _('Rejected')
    DRAFT = 'DRAFT', _('Draft')
    PENDING_APPROVAL = 'PENDING_APPROVAL', _('Pending Approval')


# Validators
pan_validator = RegexValidator(
    regex=r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$',
    message='PAN must be in format AAAAA9999A'
)

mobile_validator = RegexValidator(
    regex=r'^\+91[6-9]\d{9}$',
    message='Mobile number must be in format +91XXXXXXXXXX'
)

pincode_validator = RegexValidator(
    regex=r'^\d{6}$',
    message='Pincode must be 6 digits'
)

ifsc_validator = RegexValidator(
    regex=r'^[A-Z]{4}0[A-Z0-9]{6}$',
    message='IFSC code must be in format AAAA0XXXXXX'
)

dp_id_validator = RegexValidator(
    regex=r'^\d{8}$',
    message='DP ID must be 8 digits'
)

client_id_validator = RegexValidator(
    regex=r'^[A-Z0-9]{8}$',
    message='Client ID must be 8 alphanumeric characters'
)


class Member(models.Model):
    """
    BSE Member entity
    """
    id = models.AutoField(primary_key=True)
    member_id = models.CharField(
        max_length=20,
        unique=True,
        db_index=True,
        help_text='Member Code assigned by BSE StARMF platform'
    )
    broker_code = models.CharField(max_length=15, blank=True)
    subbr_code = models.CharField(max_length=15, blank=True)
    subbr_arn = models.CharField(max_length=20, blank=True)
    euin = models.CharField(max_length=20, blank=True)
    euin_flag = models.BooleanField(default=False)
    partner_id = models.CharField(max_length=50, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Custom manager
    objects = MemberManager()

    class Meta:
        db_table = 'member'
        ordering = ['member_id']
        indexes = [
            models.Index(fields=['member_id']),
            models.Index(fields=['broker_code']),
        ]

    def __str__(self):
        return self.member_id


class UCC(models.Model):
    """
    Unified Client Code (UCC) - Main UCC entity
    """
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    member = models.ForeignKey(
        Member,
        on_delete=models.PROTECT,
        related_name='uccs'
    )
    client_code = models.CharField(
        max_length=20,
        db_index=True,
        help_text='Client code generated by BSE StARMF'
    )
    parent_client_code = models.CharField(max_length=20, blank=True)
    is_multi_ucc = models.BooleanField(default=False)

    holding_nature = models.CharField(
        max_length=2,
        choices=HoldingNatureChoices.choices
    )
    tax_status = models.CharField(
        max_length=2,
        choices=TaxStatusChoices.choices
    )
    tax_code = models.CharField(
        max_length=2,
        choices=TaxStatusChoices.choices
    )

    rdmp_idcw_pay_mode = models.CharField(
        max_length=2,
        choices=PaymentModeChoices.choices,
        help_text='Payment mode for redemptions & IDCW'
    )

    is_client_physical = models.BooleanField(default=False)
    is_client_demat = models.BooleanField(default=False)
    is_nomination_opted = models.BooleanField(default=False)
    nomination_auth_mode = models.CharField(
        max_length=1,
        choices=NominationAuthModeChoices.choices,
        blank=True
    )
    nominee_soa = models.CharField(
        max_length=1,
        choices=[('Y', 'Yes'), ('N', 'No')],
        blank=True,
        help_text='Statement of account for nomination'
    )

    comm_mode = models.CharField(
        max_length=1,
        choices=CommModeChoices.choices
    )
    onboarding = models.CharField(
        max_length=1,
        choices=OnboardingChoices.choices
    )

    pms_client = models.BooleanField(default=False)
    pms_code = models.CharField(max_length=20, blank=True)

    status = models.CharField(
        max_length=20,
        choices=UCCStatusChoices.choices,
        default=UCCStatusChoices.DRAFT
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Custom manager
    objects = UCCManager()

    class Meta:
        db_table = 'ucc'
        ordering = ['-created_at']
        unique_together = [
            ('member', 'client_code'),
        ]
        indexes = [
            models.Index(fields=['client_code']),
            models.Index(fields=['member', 'client_code']),
            models.Index(fields=['status']),
            models.Index(fields=['parent_client_code']),
            models.Index(fields=['-created_at']),
        ]

    def clean(self):
        super().clean()
        if self.is_nomination_opted and not self.nomination_auth_mode:
            raise ValidationError('Nomination auth mode is required when nomination is opted')

        if self.is_multi_ucc and not self.parent_client_code:
            raise ValidationError('Parent client code is required for multi UCC')

        if not self.is_client_physical and not self.is_client_demat:
            raise ValidationError('At least one of physical or demat must be selected')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.member.member_id} - {self.client_code}'


class Person(models.Model):
    """
    Person entity for holders, nominees, and guardians
    """
    id = models.AutoField(primary_key=True)
    first_name = models.CharField(max_length=70)
    middle_name = models.CharField(max_length=70, blank=True)
    last_name = models.CharField(max_length=70, blank=True)
    dob = models.DateField(null=True, blank=True)
    gender = models.CharField(
        max_length=1,
        choices=GenderChoices.choices,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Custom manager
    objects = PersonManager()

    class Meta:
        db_table = 'person'
        ordering = ['first_name', 'last_name']
        indexes = [
            models.Index(fields=['first_name', 'last_name']),
        ]

    def clean(self):
        super().clean()
        full_name = f"{self.first_name} {self.middle_name} {self.last_name}".strip()
        if len(full_name) < 2:
            raise ValidationError('Full name must be at least 2 characters')
        if len(full_name) > 70:
            raise ValidationError('Full name cannot exceed 70 characters')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def full_name(self):
        names = [self.first_name, self.middle_name, self.last_name]
        return ' '.join(name for name in names if name)

    def __str__(self):
        return self.full_name


class Address(models.Model):
    """
    Address entity for communication and foreign addresses
    """
    id = models.AutoField(primary_key=True)
    address_line_1 = models.CharField(max_length=120)
    address_line_2 = models.CharField(max_length=120, blank=True)
    address_line_3 = models.CharField(max_length=120, blank=True)
    city = models.CharField(max_length=50)
    state = models.CharField(max_length=50)
    country = models.CharField(max_length=3, default='IND')  # ISO3166_1_ALPHA3
    postalcode = models.CharField(
        max_length=10,
        validators=[pincode_validator]
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Custom manager
    objects = AddressManager()

    class Meta:
        db_table = 'address'
        ordering = ['city', 'state']
        indexes = [
            models.Index(fields=['city', 'state']),
            models.Index(fields=['postalcode']),
        ]

    def clean(self):
        super().clean()
        if len(self.address_line_1.strip()) < 10:
            raise ValidationError('Address line 1 must be at least 10 characters')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.address_line_1}, {self.city}, {self.state}'


class Contact(models.Model):
    """
    Contact information entity
    """
    id = models.AutoField(primary_key=True)
    contact_number = models.CharField(
        max_length=15,
        validators=[mobile_validator],
        blank=True
    )
    extension = models.CharField(max_length=10, blank=True)
    country_code = models.CharField(max_length=5, default='+91')
    whose_contact_number = models.CharField(
        max_length=2,
        choices=WhoseContactChoices.choices,
        blank=True
    )

    email_address = models.EmailField(
        max_length=200,
        validators=[EmailValidator()]
    )
    whose_email_address = models.CharField(
        max_length=2,
        choices=WhoseContactChoices.choices,
        blank=True
    )

    contact_type = models.CharField(
        max_length=2,
        choices=ContactTypeChoices.choices
    )
    fax_no = models.CharField(max_length=15, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Custom manager
    objects = ContactManager()

    class Meta:
        db_table = 'contact'
        ordering = ['email_address']
        indexes = [
            models.Index(fields=['email_address']),
            models.Index(fields=['contact_number']),
        ]

    def clean(self):
        super().clean()
        if self.contact_type in ['RE', 'OF'] and not self.extension:
            raise ValidationError('Extension is required for residential or office contact type')

        if self.contact_type in ['RE', 'OF'] and not self.fax_no:
            raise ValidationError('Fax number is required for residential or office contact type')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.email_address


class Identifier(models.Model):
    """
    Generic identifier entity for documents and proofs
    """
    id = models.AutoField(primary_key=True)
    identifier_type = models.CharField(
        max_length=50,
        choices=IdentifierTypeChoices.choices
    )
    identifier_number = models.CharField(max_length=50)
    issue_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    file_name = models.CharField(max_length=255, blank=True)
    file_size = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MaxValueValidator(10240)]  # 10MB limit
    )
    file_blob = models.TextField(blank=True)  # Base64 encoded file

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Custom manager
    objects = IdentifierManager()

    class Meta:
        db_table = 'identifier'
        ordering = ['identifier_type']
        indexes = [
            models.Index(fields=['identifier_type']),
            models.Index(fields=['identifier_number']),
        ]

    def clean(self):
        super().clean()
        if self.identifier_type == 'pan':
            pan_validator(self.identifier_number)

        if self.expiry_date and self.issue_date:
            if self.expiry_date <= self.issue_date:
                raise ValidationError('Expiry date must be after issue date')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.get_identifier_type_display()}: {self.identifier_number}'


class Holder(models.Model):
    """
    UCC Holder entity
    """
    id = models.AutoField(primary_key=True)
    ucc = models.ForeignKey(
        UCC,
        on_delete=models.CASCADE,
        related_name='holders'
    )
    holder_rank = models.CharField(
        max_length=2,
        choices=HolderRankChoices.choices
    )
    person = models.ForeignKey(
        Person,
        on_delete=models.PROTECT,
        related_name='holder_records'
    )
    contact = models.ForeignKey(
        Contact,
        on_delete=models.PROTECT,
        related_name='holder_records'
    )

    occ_code = models.CharField(
        max_length=2,
        choices=OccupationCodeChoices.choices
    )
    auth_mode = models.CharField(
        max_length=1,
        choices=AuthModeChoices.choices
    )

    is_pan_exempt = models.BooleanField(default=False)
    pan_exempt_category = models.CharField(
        max_length=2,
        choices=PANExemptCategoryChoices.choices,
        blank=True
    )

    kyc_type = models.CharField(
        max_length=1,
        choices=KYCTypeChoices.choices
    )
    ckyc_number = models.CharField(
        max_length=14,
        blank=True,
        validators=[RegexValidator(regex=r'^\d+', message='CKYC number must be numeric')]
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Custom manager
    objects = HolderManager()

    class Meta:
        db_table = 'holder'
        ordering = ['holder_rank']
        unique_together = [
            ('ucc', 'holder_rank'),
        ]
        indexes = [
            models.Index(fields=['ucc', 'holder_rank']),
            models.Index(fields=['holder_rank']),
        ]

    def clean(self):
        super().clean()
        if not self.is_pan_exempt and self.pan_exempt_category:
            raise ValidationError('PAN exempt category should not be provided when PAN is not exempt')

        if self.is_pan_exempt and not self.pan_exempt_category:
            raise ValidationError('PAN exempt category is required when PAN is exempt')

        if self.kyc_type == 'C' and not self.ckyc_number:
            raise ValidationError('CKYC number is required when KYC type is CKYC')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.ucc.client_code} - Holder {self.holder_rank}: {self.person.full_name}'


class HolderIdentifier(models.Model):
    """
    Identifiers linked to holders
    """
    id = models.AutoField(primary_key=True)
    holder = models.ForeignKey(
        Holder,
        on_delete=models.CASCADE,
        related_name='identifiers'
    )
    identifier = models.ForeignKey(
        Identifier,
        on_delete=models.CASCADE,
        related_name='holder_links'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'holder_identifier'
        unique_together = [
            ('holder', 'identifier'),
        ]
        indexes = [
            models.Index(fields=['holder']),
            models.Index(fields=['identifier']),
        ]

    def __str__(self):
        return f'{self.holder} - {self.identifier.identifier_type}'


class BankAccount(models.Model):
    """
    Bank Account entity
    """
    id = models.AutoField(primary_key=True)
    ucc = models.ForeignKey(
        UCC,
        on_delete=models.CASCADE,
        related_name='bank_accounts'
    )

    ifsc_code = models.CharField(
        max_length=11,
        validators=[ifsc_validator]
    )
    bank_acc_num = models.CharField(
        max_length=20,
        validators=[RegexValidator(regex=r'^\d{9,20}', message='Bank account number must be digits')]
    )
    bank_acc_type = models.CharField(
        max_length=2,
        choices=BankAccountTypeChoices.choices
    )
    account_owner = models.CharField(
        max_length=8,
        choices=AccountOwnerChoices.choices,
        blank=True
    )
    bank_name = models.CharField(max_length=100, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Custom manager
    objects = BankAccountManager()

    class Meta:
        db_table = 'bank_account'
        ordering = ['bank_acc_num']
        unique_together = [
            ('ucc', 'bank_acc_num', 'ifsc_code'),
        ]
        indexes = [
            models.Index(fields=['ucc']),
            models.Index(fields=['ifsc_code']),
            models.Index(fields=['bank_acc_num']),
        ]

    def clean(self):
        super().clean()
        # Validate IFSC format more thoroughly if needed
        if not self.ifsc_code.startswith((
                                         'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P',
                                         'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z')):
            raise ValidationError('IFSC code must start with alphabetic characters')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.bank_acc_num} - {self.ifsc_code}'


class BankAccountIdentifier(models.Model):
    """
    Identifiers linked to bank accounts
    """
    id = models.AutoField(primary_key=True)
    bank_account = models.ForeignKey(
        BankAccount,
        on_delete=models.CASCADE,
        related_name='identifiers'
    )
    identifier = models.ForeignKey(
        Identifier,
        on_delete=models.CASCADE,
        related_name='bank_account_links'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'bank_account_identifier'
        unique_together = [
            ('bank_account', 'identifier'),
        ]
        indexes = [
            models.Index(fields=['bank_account']),
            models.Index(fields=['identifier']),
        ]

    def __str__(self):
        return f'{self.bank_account} - {self.identifier.identifier_type}'


class Depository(models.Model):
    """
    Depository Account entity
    """
    id = models.AutoField(primary_key=True)
    ucc = models.ForeignKey(
        UCC,
        on_delete=models.CASCADE,
        related_name='depositories'
    )

    depository_code = models.CharField(
        max_length=4,
        choices=DepositoryCodeChoices.choices
    )
    dp_id = models.CharField(
        max_length=8,
        validators=[dp_id_validator]
    )
    client_id = models.CharField(
        max_length=8,
        validators=[client_id_validator]
    )
    cmbp_id = models.CharField(
        max_length=8,
        blank=True,
        help_text='Mandatory for NSDL, optional for CDSL'
    )

    bank_account = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        related_name='depositories',
        help_text='Bank account linked to this depository account'
    )
    account_owner = models.CharField(
        max_length=8,
        choices=AccountOwnerChoices.choices
    )
    is_default = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Custom manager
    objects = DepositoryManager()

    class Meta:
        db_table = 'depository'
        ordering = ['depository_code', 'dp_id']
        unique_together = [
            ('ucc', 'dp_id', 'client_id'),
        ]
        indexes = [
            models.Index(fields=['ucc']),
            models.Index(fields=['depository_code']),
            models.Index(fields=['dp_id', 'client_id']),
        ]

    def clean(self):
        super().clean()
        if self.depository_code == 'NSDL' and not self.cmbp_id:
            raise ValidationError('CMBP ID is mandatory for NSDL')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.depository_code} - {self.dp_id}/{self.client_id}'


class DepositoryIdentifier(models.Model):
    """
    Identifiers linked to depository accounts
    """
    id = models.AutoField(primary_key=True)
    depository = models.ForeignKey(
        Depository,
        on_delete=models.CASCADE,
        related_name='identifiers'
    )
    identifier = models.ForeignKey(
        Identifier,
        on_delete=models.CASCADE,
        related_name='depository_links'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'depository_identifier'
        unique_together = [
            ('depository', 'identifier'),
        ]
        indexes = [
            models.Index(fields=['depository']),
            models.Index(fields=['identifier']),
        ]

    def __str__(self):
        return f'{self.depository} - {self.identifier.identifier_type}'


class Nomination(models.Model):
    """
    Nomination entity
    """
    id = models.AutoField(primary_key=True)
    holder = models.ForeignKey(
        Holder,
        on_delete=models.CASCADE,
        related_name='nominations',
        help_text='Nominations are linked to primary holder only'
    )
    person = models.ForeignKey(
        Person,
        on_delete=models.PROTECT,
        related_name='nominations'
    )
    address = models.ForeignKey(
        Address,
        on_delete=models.PROTECT,
        related_name='nominations'
    )
    contact = models.ForeignKey(
        Contact,
        on_delete=models.PROTECT,
        related_name='nominations'
    )

    nomination_percent = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        help_text='Nomination percentage between 1-100'
    )
    nomination_relation = models.CharField(
        max_length=2,
        choices=NominationRelationChoices.choices
    )

    is_pan_exempt = models.BooleanField(default=False)
    is_minor = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Custom manager
    objects = NominationManager()

    class Meta:
        db_table = 'nomination'
        ordering = ['nomination_percent']
        indexes = [
            models.Index(fields=['holder']),
            models.Index(fields=['person']),
        ]

    def clean(self):
        super().clean()
        if self.is_pan_exempt:
            raise ValidationError('PAN exemption is not allowed for nominees')

        # Check if total nomination percentage for this holder is 100%
        if hasattr(self, 'holder_id'):
            total_percent = Nomination.objects.filter(
                holder_id=self.holder_id
            ).exclude(id=self.id).aggregate(
                total=models.Sum('nomination_percent')
            )['total'] or 0

            if total_percent + self.nomination_percent > 100:
                raise ValidationError('Total nomination percentage cannot exceed 100%')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.holder} - Nominee: {self.person.full_name} ({self.nomination_percent}%)'


class NominationIdentifier(models.Model):
    """
    Identifiers linked to nominations
    """
    id = models.AutoField(primary_key=True)
    nomination = models.ForeignKey(
        Nomination,
        on_delete=models.CASCADE,
        related_name='identifiers'
    )
    identifier = models.ForeignKey(
        Identifier,
        on_delete=models.CASCADE,
        related_name='nomination_links'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'nomination_identifier'
        unique_together = [
            ('nomination', 'identifier'),
        ]
        indexes = [
            models.Index(fields=['nomination']),
            models.Index(fields=['identifier']),
        ]

    def __str__(self):
        return f'{self.nomination} - {self.identifier.identifier_type}'


class Guardian(models.Model):
    """
    Guardian entity for minor nominees
    """
    id = models.AutoField(primary_key=True)
    nomination = models.OneToOneField(
        Nomination,
        on_delete=models.CASCADE,
        related_name='guardian'
    )
    person = models.ForeignKey(
        Person,
        on_delete=models.PROTECT,
        related_name='guardian_records'
    )

    is_pan_exempt = models.BooleanField(default=False)
    pan_exempt_category = models.CharField(
        max_length=2,
        choices=PANExemptCategoryChoices.choices,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'guardian'
        indexes = [
            models.Index(fields=['nomination']),
            models.Index(fields=['person']),
        ]

    def clean(self):
        super().clean()
        if self.is_pan_exempt:
            raise ValidationError('PAN exemption is not allowed for guardians')

        if not self.nomination.is_minor:
            raise ValidationError('Guardian can only be assigned to minor nominees')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'Guardian for {self.nomination}: {self.person.full_name}'


class GuardianIdentifier(models.Model):
    """
    Identifiers linked to guardians
    """
    id = models.AutoField(primary_key=True)
    guardian = models.ForeignKey(
        Guardian,
        on_delete=models.CASCADE,
        related_name='identifiers'
    )
    identifier = models.ForeignKey(
        Identifier,
        on_delete=models.CASCADE,
        related_name='guardian_links'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'guardian_identifier'
        unique_together = [
            ('guardian', 'identifier'),
        ]
        indexes = [
            models.Index(fields=['guardian']),
            models.Index(fields=['identifier']),
        ]

    def __str__(self):
        return f'{self.guardian} - {self.identifier.identifier_type}'


class UCCAddress(models.Model):
    """
    Addresses linked to UCC (Communication and Foreign)
    """
    ADDRESS_TYPE_CHOICES = [
        ('COMM', 'Communication Address'),
        ('FOREIGN', 'Foreign Address'),
    ]

    id = models.AutoField(primary_key=True)
    ucc = models.ForeignKey(
        UCC,
        on_delete=models.CASCADE,
        related_name='addresses'
    )
    address = models.ForeignKey(
        Address,
        on_delete=models.PROTECT,
        related_name='ucc_links'
    )
    address_type = models.CharField(
        max_length=7,
        choices=ADDRESS_TYPE_CHOICES
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ucc_address'
        unique_together = [
            ('ucc', 'address_type'),
        ]
        indexes = [
            models.Index(fields=['ucc', 'address_type']),
        ]

    def __str__(self):
        return f'{self.ucc.client_code} - {self.get_address_type_display()}'


class FATCA(models.Model):
    """
    FATCA Declaration entity
    """
    INVESTOR_TYPE_CHOICES = [
        ('Individual', 'Individual'),
        ('Non-Individual', 'Non-Individual'),
    ]

    ADDRESS_TYPE_CHOICES = [
        ('1', 'Residential or Business'),
        ('2', 'Residential'),
        ('3', 'Business'),
        ('4', 'Registered Office'),
        ('5', 'Unspecified'),
        ('6', 'Resident Or Business Foreign'),
        ('7', 'Residential Foreign'),
        ('8', 'Business Foreign'),
        ('9', 'Registered Office Foreign'),
        ('10', 'Unspecified Foreign'),
    ]

    OCCUPATION_TYPE_CHOICES = [
        ('B', 'Business'),
        ('S', 'Service'),
        ('O', 'Others'),
    ]

    EXEMPTION_CODE_CHOICES = [
        ('A', 'An organization exempt from tax under section 501(a)'),
        ('B', 'The United States or any of its agencies or instrumentalities'),
        ('C', 'A state, the District of Columbia, a possession of the United States'),
        ('D', 'A corporation the stock of which is regularly traded'),
        ('E', 'A corporation that is a member of the same expanded affiliated group'),
        ('F', 'A dealer in securities, commodities, or derivative financial instruments'),
        ('G', 'A real estate investment trust'),
        ('H', 'A regulated investment company as defined in section 851'),
        ('I', 'A common trust fund as defined in section 584(a)'),
        ('J', 'A bank as defined in section 581'),
        ('K', 'A broker'),
        ('L', 'A trust exempt from tax under section 664'),
        ('M', 'A tax exempt trust under a section 403(b) plan'),
        ('N', 'Not Applicable'),
    ]

    id = models.AutoField(primary_key=True)
    holder = models.OneToOneField(
        Holder,
        on_delete=models.CASCADE,
        related_name='fatca'
    )

    place_of_birth = models.CharField(max_length=60)
    country_of_birth = models.CharField(max_length=3)  # ISO3166_1_ALPHA3
    client_name = models.CharField(max_length=70)
    investor_type = models.CharField(
        max_length=14,
        choices=INVESTOR_TYPE_CHOICES
    )
    dob = models.DateField()
    father_name = models.CharField(max_length=70, blank=True)
    spouse_name = models.CharField(max_length=70, blank=True)

    address_type = models.CharField(
        max_length=2,
        choices=ADDRESS_TYPE_CHOICES
    )
    occ_code = models.CharField(
        max_length=2,
        choices=OccupationCodeChoices.choices
    )
    occ_type = models.CharField(
        max_length=1,
        choices=OCCUPATION_TYPE_CHOICES
    )
    tax_status = models.CharField(
        max_length=2,
        choices=TaxStatusChoices.choices
    )
    exemption_code = models.CharField(
        max_length=1,
        choices=EXEMPTION_CODE_CHOICES,
        blank=True
    )

    # Additional FATCA fields continue...
    is_self_declared = models.BooleanField(default=True)
    log_name = models.CharField(max_length=100, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'fatca'
        indexes = [
            models.Index(fields=['holder']),
            models.Index(fields=['tax_status']),
        ]

    def clean(self):
        super().clean()
        if self.investor_type == 'Non-Individual' and not self.exemption_code:
            raise ValidationError('Exemption code is mandatory for non-individual investors')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'FATCA for {self.holder}: {self.client_name}'


class UCCIdentifier(models.Model):
    """
    Identifiers linked to UCC
    """
    id = models.AutoField(primary_key=True)
    ucc = models.ForeignKey(
        UCC,
        on_delete=models.CASCADE,
        related_name='identifiers'
    )
    identifier = models.ForeignKey(
        Identifier,
        on_delete=models.CASCADE,
        related_name='ucc_links'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ucc_identifier'
        unique_together = [
            ('ucc', 'identifier'),
        ]
        indexes = [
            models.Index(fields=['ucc']),
            models.Index(fields=['identifier']),
        ]

    def __str__(self):
        return f'{self.ucc.client_code} - {self.identifier.identifier_type}'


class AOF(models.Model):
    """
    Account Opening Form entity
    """
    id = models.AutoField(primary_key=True)
    ucc = models.OneToOneField(
        UCC,
        on_delete=models.CASCADE,
        related_name='aof'
    )
    is_aof_submitted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'aof'
        indexes = [
            models.Index(fields=['ucc']),
        ]

    def __str__(self):
        return f'AOF for {self.ucc.client_code}'


class AOFRIA(models.Model):
    """
    Account Opening Form RIA entity
    """
    id = models.AutoField(primary_key=True)
    ucc = models.OneToOneField(
        UCC,
        on_delete=models.CASCADE,
        related_name='aof_ria'
    )
    is_aof_ria_submitted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'aof_ria'
        indexes = [
            models.Index(fields=['ucc']),
        ]

    def __str__(self):
        return f'AOF RIA for {self.ucc.client_code}'

