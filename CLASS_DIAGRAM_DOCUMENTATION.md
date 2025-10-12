# SimpleMF - Class Diagram & Relationship Documentation

**Project:** SimpleMF - Mutual Fund Transaction Management System
**API Standard:** BSE StARMF v2 API
**Version:** 1.0
**Date:** 2025-10-13

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Architecture Overview](#architecture-overview)
3. [Application Modules](#application-modules)
4. [Core Domain Models](#core-domain-models)
5. [Relationship Patterns](#relationship-patterns)
6. [Data Flow Diagrams](#data-flow-diagrams)
7. [Model Reference Guide](#model-reference-guide)
8. [Database Schema Guidelines](#database-schema-guidelines)
9. [Best Practices](#best-practices)
10. [Common Use Cases](#common-use-cases)

---

## 1. System Overview

SimpleMF is a comprehensive mutual fund transaction management system built on Django, implementing the BSE StARMF v2 API specification. The system handles the complete lifecycle of mutual fund transactions including:

- **Investor Onboarding** (UCC Management)
- **Order Processing** (Purchase, Redemption, Switch)
- **Payment Management** (Payment Gateway, PA MIS, Bank Reconciliation)
- **Systematic Transactions** (SIP, STP, SWP)
- **E-Mandate Management** (NACH, E-NACH, UPI Autopay)
- **Master Data Management** (Schemes, AMCs, Banks, etc.)

### Key Features:
- ✅ Multi-member support (broker/distributor model)
- ✅ Physical & Demat transaction support
- ✅ Complete audit trail
- ✅ Payment gateway integration
- ✅ Automated payment matching
- ✅ Compliance with BSE StARMF standards

---

## 2. Architecture Overview

### 2.1 Application Structure

```
simplemf/
├── apps/
│   ├── user_management/          # User authentication & authorization
│   ├── ucc_management/            # UCC (Investor) management - CORE MODULE
│   ├── members_app/               # Member-specific features (empty placeholder)
│   ├── order_management/          # Order lifecycle management
│   ├── payment_management/        # Payment tracking & reconciliation
│   ├── mandates_management/       # E-Mandate/NACH management
│   ├── systematic_txn_management/ # SIP/STP/SWP management
│   ├── masters_app/               # Master data (schemes, banks, etc.)
│   ├── landing/                   # Landing page (empty)
│   └── main/                      # Main app (empty)
└── ...
```

### 2.2 Layered Architecture

```
┌─────────────────────────────────────────────────────┐
│              Presentation Layer                     │
│         (Django Views, REST APIs, Templates)        │
└─────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────┐
│              Business Logic Layer                   │
│    (Services, Validators, Business Rules)           │
└─────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────┐
│              Data Access Layer                      │
│         (Django Models, Custom Managers)            │
└─────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────┐
│              Database Layer                         │
│              (PostgreSQL/MySQL)                     │
└─────────────────────────────────────────────────────┘
```

---

## 3. Application Modules

### 3.1 User Management App

**Purpose:** Handle user authentication and authorization.

#### Models:

##### `CustomUser` (extends AbstractUser)
```python
# Location: apps/user_management/models.py

Fields:
- email: EmailField (unique, used as USERNAME_FIELD)
- mobile: CharField (unique, max_length=15)
- username: CharField (from AbstractUser)
- password: CharField (hashed, from AbstractUser)

Key Features:
- Email-based authentication
- Mobile number tracking
- Django's built-in permission system
```

**Relationships:**
- None (standalone authentication)

---

### 3.2 UCC Management App (CORE MODULE)

**Purpose:** Central module for managing Unified Client Codes (investor accounts).

This is the **most critical module** as it serves as the foundation for all transactions.

#### Core Models:

##### 3.2.1 `Member`
```python
# Location: apps/ucc_management/models.py

Description: Represents BSE StARMF platform members (brokers/distributors)

Fields:
- id: AutoField (PK)
- member_id: CharField (unique, BSE-assigned member code)
- broker_code: CharField
- subbr_code: CharField (sub-broker code)
- subbr_arn: CharField (AMFI Registration Number)
- euin: CharField (Employee Unique Identification Number)
- euin_flag: BooleanField
- partner_id: CharField
- created_at: DateTimeField
- updated_at: DateTimeField

Relationships:
→ UCC (One-to-Many): One member can have multiple UCCs
→ Mandate (One-to-Many): One member can have multiple mandates
→ Order (One-to-Many): One member can place multiple orders
→ SxP (One-to-Many): One member can register multiple SxPs
```

**Usage Example:**
```python
# Create a new member
member = Member.objects.create(
    member_id="MEM001",
    broker_code="BRK123",
    subbr_arn="ARN-12345",
    euin_flag=True,
    euin="E123456"
)

# Get all UCCs for a member
uccs = member.uccs.all()

# Get all orders for a member
orders = member.orders.filter(status='received')
```

---

##### 3.2.2 `UCC` (Unified Client Code)
```python
# Location: apps/ucc_management/models.py

Description: Investor account - Central entity for all transactions

Fields:
- id: AutoField (PK)
- uuid: UUIDField (unique identifier)
- member: ForeignKey → Member
- client_code: CharField (BSE-generated client code)
- parent_client_code: CharField (for multi-UCC scenarios)
- is_multi_ucc: BooleanField
- holding_nature: CharField (SI=Single, JO=Joint, AS=Anyone or Survivor)
- tax_status: CharField (Individual, HUF, Company, etc.)
- tax_code: CharField
- rdmp_idcw_pay_mode: CharField (redemption/IDCW payment mode)
- is_client_physical: BooleanField
- is_client_demat: BooleanField
- is_nomination_opted: BooleanField
- nomination_auth_mode: CharField (W=Wet, E=Esign, O=OTP)
- comm_mode: CharField (P=Physical, M=Mobile, E=Email)
- onboarding: CharField (Z=Paperless, P=Paper)
- pms_client: BooleanField
- pms_code: CharField
- status: CharField (ACTIVE, INACTIVE, SUSPENDED, etc.)
- created_at: DateTimeField
- updated_at: DateTimeField

Relationships:
→ Member (Many-to-One): Each UCC belongs to one member
→ Holder (One-to-Many): UCC can have 1-3 holders
→ BankAccount (One-to-Many): UCC can have multiple bank accounts
→ Depository (One-to-Many): UCC can have multiple demat accounts
→ UCCAddress (One-to-Many): Communication and foreign addresses
→ Order (One-to-Many): All orders linked to UCC
→ Mandate (One-to-Many): All mandates linked to UCC
→ SxP (One-to-Many): All systematic plans linked to UCC

Business Rules:
- At least one of is_client_physical or is_client_demat must be True
- If is_nomination_opted is True, nomination_auth_mode is required
- If is_multi_ucc is True, parent_client_code is required
```

**Usage Example:**
```python
# Create a new UCC
ucc = UCC.objects.create(
    member=member,
    client_code="CLI123456",
    holding_nature='SI',
    tax_status='01',  # Individual
    tax_code='01',
    rdmp_idcw_pay_mode='02',  # Direct Credit
    is_client_physical=True,
    is_client_demat=True,
    comm_mode='E',
    onboarding='Z',
    status='ACTIVE'
)

# Get all holders for a UCC
holders = ucc.holders.all()

# Get primary holder
primary_holder = ucc.holders.get(holder_rank='1')

# Get all orders for this UCC
orders = ucc.orders.filter(status='done')
```

---

##### 3.2.3 `Person`
```python
# Location: apps/ucc_management/models.py

Description: Reusable person entity for holders, nominees, guardians

Fields:
- id: AutoField (PK)
- first_name: CharField (max_length=70)
- middle_name: CharField (max_length=70, optional)
- last_name: CharField (max_length=70, optional)
- dob: DateField (optional)
- gender: CharField (M=Male, F=Female, O=Other)
- created_at: DateTimeField
- updated_at: DateTimeField

Properties:
- full_name: Returns concatenated name

Relationships:
→ Holder (One-to-Many): Person can be holder in multiple UCCs
→ Nomination (One-to-Many): Person can be nominee for multiple holders
→ Guardian (One-to-Many): Person can be guardian for multiple nominations

Business Rules:
- Full name must be 2-70 characters
- Reusable across different contexts
```

---

##### 3.2.4 `Holder`
```python
# Location: apps/ucc_management/models.py

Description: Links person to UCC with holder-specific details

Fields:
- id: AutoField (PK)
- ucc: ForeignKey → UCC
- holder_rank: CharField (1=Primary, 2=Second, 3=Third, -1=Guardian)
- person: ForeignKey → Person
- contact: ForeignKey → Contact
- occ_code: CharField (occupation code)
- auth_mode: CharField (M=Mobile, E=Email, B=Both)
- is_pan_exempt: BooleanField
- pan_exempt_category: CharField
- kyc_type: CharField (K=KRA, C=CKYC, B=Biometric, E=Aadhaar)
- ckyc_number: CharField (14 digits)
- created_at: DateTimeField
- updated_at: DateTimeField

Relationships:
→ UCC (Many-to-One): Each holder belongs to one UCC
→ Person (Many-to-One): Links to person details
→ Contact (Many-to-One): Links to contact details
→ HolderIdentifier (One-to-Many): Documents (PAN, Aadhaar, etc.)
→ Nomination (One-to-Many): Holder can nominate multiple people
→ FATCA (One-to-One): FATCA declaration for holder

Unique Constraint:
- (ucc, holder_rank) must be unique

Business Rules:
- If is_pan_exempt is True, pan_exempt_category is required
- If kyc_type is 'C' (CKYC), ckyc_number is required
- PAN identifier must be attached via HolderIdentifier (unless exempt)
```

**Usage Example:**
```python
# Create person
person = Person.objects.create(
    first_name="John",
    middle_name="Kumar",
    last_name="Sharma",
    dob=date(1990, 1, 15),
    gender='M'
)

# Create contact
contact = Contact.objects.create(
    contact_number="+919876543210",
    email_address="john@example.com",
    contact_type='PR'
)

# Create holder
holder = Holder.objects.create(
    ucc=ucc,
    holder_rank='1',  # Primary holder
    person=person,
    contact=contact,
    occ_code='02',  # Service
    auth_mode='B',  # Both mobile and email
    kyc_type='K',
    is_pan_exempt=False
)

# Attach PAN identifier
pan_identifier = Identifier.objects.create(
    identifier_type='pan',
    identifier_number='ABCDE1234F'
)
HolderIdentifier.objects.create(
    holder=holder,
    identifier=pan_identifier
)
```

---

##### 3.2.5 `Address`
```python
# Location: apps/ucc_management/models.py

Description: Reusable address entity

Fields:
- id: AutoField (PK)
- address_line_1: CharField (max_length=120)
- address_line_2: CharField (optional)
- address_line_3: CharField (optional)
- city: CharField (max_length=50)
- state: CharField (max_length=50)
- country: CharField (default='IND', ISO3166_1_ALPHA3)
- postalcode: CharField (6 digits)
- created_at: DateTimeField
- updated_at: DateTimeField

Relationships:
→ UCCAddress (One-to-Many): Links to UCC
→ Nomination (One-to-Many): Nominee addresses

Business Rules:
- address_line_1 must be at least 10 characters
- Reusable across contexts
```

---

##### 3.2.6 `Contact`
```python
# Location: apps/ucc_management/models.py

Description: Contact information entity

Fields:
- id: AutoField (PK)
- contact_number: CharField (format: +91XXXXXXXXXX)
- extension: CharField (optional)
- country_code: CharField (default='+91')
- whose_contact_number: CharField (SE=Self, SP=Spouse, etc.)
- email_address: EmailField
- whose_email_address: CharField
- contact_type: CharField (RE=Residential, OF=Office, PR=Primary)
- fax_no: CharField (optional)
- created_at: DateTimeField
- updated_at: DateTimeField

Relationships:
→ Holder (One-to-Many): Holder contact details
→ Nomination (One-to-Many): Nominee contact details

Business Rules:
- For RE/OF types, extension and fax_no are required
```

---

##### 3.2.7 `Identifier`
```python
# Location: apps/ucc_management/models.py

Description: Generic document/identifier storage

Fields:
- id: AutoField (PK)
- identifier_type: CharField (pan, aadhaar, passport, etc.)
- identifier_number: CharField
- issue_date: DateField (optional)
- expiry_date: DateField (optional)
- file_name: CharField (optional)
- file_size: PositiveIntegerField (max 10MB)
- file_blob: TextField (Base64 encoded)
- created_at: DateTimeField
- updated_at: DateTimeField

Supported Types:
- lei, pan, cancel_cheque, bank_statement, cml_copy
- gst, aadhar_card, driving_license, passport
- arn_certificate, sebi_reg_certificate, euin
- aof, nomination_form, fatca_form, etc.

Relationships:
→ HolderIdentifier (One-to-Many): Holder documents
→ BankAccountIdentifier (One-to-Many): Bank proofs
→ DepositoryIdentifier (One-to-Many): Demat proofs
→ NominationIdentifier (One-to-Many): Nominee documents
→ GuardianIdentifier (One-to-Many): Guardian documents
→ UCCIdentifier (One-to-Many): UCC-level documents

Business Rules:
- For PAN type, identifier_number must match PAN format
- expiry_date must be after issue_date
- Max file size: 10MB
```

---

##### 3.2.8 `BankAccount`
```python
# Location: apps/ucc_management/models.py

Description: Investor bank account details

Fields:
- id: AutoField (PK)
- ucc: ForeignKey → UCC
- ifsc_code: CharField (format: AAAA0XXXXXX)
- bank_acc_num: CharField (9-20 digits)
- bank_acc_type: CharField (SB=Savings, CB=Current, NE=NRE, NO=NRO)
- account_owner: CharField (SELF, GUARDIAN)
- bank_name: CharField (optional)
- created_at: DateTimeField
- updated_at: DateTimeField

Relationships:
→ UCC (Many-to-One): Bank account belongs to UCC
→ BankAccountIdentifier (One-to-Many): Proof documents
→ Depository (One-to-Many): Linked to demat accounts
→ Order (One-to-Many): Used for redemption payouts
→ SxP (One-to-Many): Used for SWP payouts

Unique Constraint:
- (ucc, bank_acc_num, ifsc_code) must be unique

Business Rules:
- IFSC code must be valid format
- Bank account number must be 9-20 digits
- Proof document (cancel_cheque/bank_statement) should be attached
```

---

##### 3.2.9 `Depository`
```python
# Location: apps/ucc_management/models.py

Description: Demat account (DP) details

Fields:
- id: AutoField (PK)
- ucc: ForeignKey → UCC
- depository_code: CharField (NSDL, CDSL)
- dp_id: CharField (8 digits)
- client_id: CharField (8 alphanumeric)
- cmbp_id: CharField (mandatory for NSDL)
- bank_account: ForeignKey → BankAccount
- account_owner: CharField (SELF, GUARDIAN)
- is_default: BooleanField
- created_at: DateTimeField
- updated_at: DateTimeField

Relationships:
→ UCC (Many-to-One): Demat account belongs to UCC
→ BankAccount (Many-to-One): Linked bank account
→ DepositoryIdentifier (One-to-Many): CML copy, demat statements
→ Order (One-to-Many): Demat orders

Unique Constraint:
- (ucc, dp_id, client_id) must be unique

Business Rules:
- For NSDL, cmbp_id is mandatory
- Bank account must belong to same UCC
- Demat account proof (CML copy) should be attached
```

---

##### 3.2.10 `Nomination`
```python
# Location: apps/ucc_management/models.py

Description: Nomination details for holders

Fields:
- id: AutoField (PK)
- holder: ForeignKey → Holder
- person: ForeignKey → Person (nominee details)
- address: ForeignKey → Address (nominee address)
- contact: ForeignKey → Contact (nominee contact)
- nomination_percent: PositiveIntegerField (1-100)
- nomination_relation: CharField (Father, Mother, Spouse, etc.)
- is_pan_exempt: BooleanField
- is_minor: BooleanField
- created_at: DateTimeField
- updated_at: DateTimeField

Relationships:
→ Holder (Many-to-One): Nomination belongs to holder
→ Person (Many-to-One): Nominee person details
→ Address (Many-to-One): Nominee address
→ Contact (Many-to-One): Nominee contact
→ NominationIdentifier (One-to-Many): Nominee documents
→ Guardian (One-to-One): Guardian if nominee is minor

Business Rules:
- Total nomination_percent for a holder must equal 100%
- PAN exemption not allowed for nominees
- If is_minor is True, Guardian record is required
```

---

##### 3.2.11 `Guardian`
```python
# Location: apps/ucc_management/models.py

Description: Guardian for minor nominees

Fields:
- id: AutoField (PK)
- nomination: OneToOneField → Nomination
- person: ForeignKey → Person (guardian details)
- is_pan_exempt: BooleanField
- pan_exempt_category: CharField
- created_at: DateTimeField
- updated_at: DateTimeField

Relationships:
→ Nomination (One-to-One): One guardian per minor nomination
→ Person (Many-to-One): Guardian person details
→ GuardianIdentifier (One-to-Many): Guardian documents

Business Rules:
- Only for minor nominees
- PAN exemption not allowed
- Guardian PAN must be attached
```

---

##### 3.2.12 `FATCA`
```python
# Location: apps/ucc_management/models.py

Description: FATCA declaration for holders

Fields:
- id: AutoField (PK)
- holder: OneToOneField → Holder
- place_of_birth: CharField
- country_of_birth: CharField (ISO3166_1_ALPHA3)
- client_name: CharField
- investor_type: CharField (Individual, Non-Individual)
- dob: DateField
- father_name: CharField (optional)
- spouse_name: CharField (optional)
- address_type: CharField
- occ_code: CharField
- occ_type: CharField (B=Business, S=Service, O=Others)
- tax_status: CharField
- exemption_code: CharField (for non-individuals)
- is_self_declared: BooleanField
- log_name: CharField (optional)
- created_at: DateTimeField
- updated_at: DateTimeField

Relationships:
→ Holder (One-to-One): One FATCA per holder

Business Rules:
- For Non-Individual investors, exemption_code is mandatory
```

---

##### 3.2.13 `AOF` and `AOFRIA`
```python
# Location: apps/ucc_management/models.py

Description: Account Opening Form tracking

Fields:
- id: AutoField (PK)
- ucc: OneToOneField → UCC
- is_aof_submitted: BooleanField
- created_at: DateTimeField
- updated_at: DateTimeField

Purpose:
- Track AOF submission status
- AOFRIA is for RIA-specific AOF
```

---

### 3.3 Order Management App

**Purpose:** Handle the complete order lifecycle for mutual fund transactions.

#### Core Models:

##### 3.3.1 `Order`
```python
# Location: apps/order_management/models.py

Description: Main order entity for Purchase/Redemption/Switch transactions

Fields:
- id: BigAutoField (PK, 16-digit system-generated)
- mem_ord_ref_id: CharField (member's order reference)
- exch_order_id: CharField (BSE-assigned order ID)
- tracker_id: CharField
- member: ForeignKey → Member
- investor: ForeignKey → UCC
- parent_client_code: CharField
- type: CharField (p=Purchase, r=Redemption, s=Switch)
- src: CharField (sip, stp, swp, nfo, lumpsum, combo)
- reg_no: CharField (SxP registration number if applicable)
- scheme: CharField (BSE scheme code)
- amount: DecimalField
- cur: CharField (default='INR')
- is_units: BooleanField
- all_units: BooleanField
- folio: CharField (28 chars, format: numbers/XX)
- is_fresh: BooleanField
- phys_or_demat: CharField (p=Physical, d=Demat)
- dest_folio: CharField (for switch orders)
- dest_scheme: CharField (for switch orders)
- payment_ref_id: CharField
- bank_rcpt_id: CharField
- settlement_no: CharField
- settlement_date: DateField
- rta_txn_no: CharField
- rta_remark: TextField
- rta_resp_at: DateTimeField
- rta_resp: JSONField
- email: EmailField
- mobnum: CharField
- exch_mandate_id: BigIntegerField
- kyc_passed: BooleanField
- depository_acct: ForeignKey → Depository
- bank_acct: ForeignKey → BankAccount
- dpc: BooleanField (direct payout to client)
- is_nomination_opted: BooleanField
- nomination_auth_mode: CharField
- nominee_soa: CharField
- status: CharField (received, matched, queued_for_rta, done, etc.)
- mem_2fa: CharField
- matched_pa_ids: BigIntegerField
- threshold_isapproved: BooleanField
- remarks: TextField
- expires_at: DateTimeField
- placed_at: DateTimeField
- created_at: DateTimeField
- updated_at: DateTimeField
- is_active: BooleanField

Relationships:
→ Member (Many-to-One): Order placed by member
→ UCC (Many-to-One): Order for investor
→ Depository (Many-to-One): For demat orders
→ BankAccount (Many-to-One): For redemption payouts
→ OrderMemberDetails (One-to-One): Member-specific details
→ OrderHolder (One-to-Many): Holder contact info
→ OrderNomination (One-to-Many): Nomination details
→ OrderSourceInfo (One-to-One): SIP/STP/SWP source info
→ AllotmentDetails (One-to-One): Purchase allotment info
→ RedemptionDetails (One-to-One): Redemption details
→ RefundDetails (One-to-One): Refund information
→ OrderHistory (One-to-Many): Audit trail
→ RejectionReason (One-to-One): If rejected
→ SpecialProduct (One-to-Many): Special products

Unique Constraint:
- (member, mem_ord_ref_id) must be unique

Order Statuses (Lifecycle):
1. received → Order received by exchange
2. order_2fa_pending → Awaiting investor authentication
3. bank_tpv_pending → Bank verification pending
4. match_pending → Payment matching pending
5. matched → Payment matched
6. queued_for_rta → Sent to RTA
7. rta_resp_rcvd → RTA accepted
8. done → Allotment/Redemption completed
9. rta_rejected → Rejected by RTA
10. platform_rejected → Rejected by platform

Business Rules:
- For switch orders, dest_scheme is mandatory
- all_units orders must have amount = 0
- Physical redemption/switch orders require folio
- Demat orders require depository_acct
- Demat redemption orders require bank_acct
```

**Usage Example:**
```python
# Create a purchase order
order = Order.objects.create(
    mem_ord_ref_id=f"{member.member_id}-{int(time.time())}",
    member=member,
    investor=ucc,
    type='p',  # Purchase
    src='lumpsum',
    scheme='BSE_SCHEME_CODE_123',
    amount=Decimal('10000.00'),
    is_fresh=True,
    phys_or_demat='p',  # Physical
    is_nomination_opted=False,
    status='received'
)

# Track order through lifecycle
OrderHistory.objects.create(
    order=order,
    event_status='received',
    msg='Order received successfully',
    when=timezone.now(),
    user='system'
)
```

---

##### 3.3.2 `OrderMemberDetails`
```python
# Location: apps/order_management/models.py

Description: Member-specific details for order

Fields:
- order: OneToOneField → Order
- euin: CharField
- euin_flag: BooleanField
- broker_code: CharField
- sub_br_code: CharField
- sub_br_arn: CharField
- partner_id: CharField
- mem_type: CharField
```

---

##### 3.3.3 `OrderHolder`
```python
# Location: apps/order_management/models.py

Description: Holder contact information for order

Fields:
- order: ForeignKey → Order
- holder_rank: CharField (1, 2, 3)
- email: EmailField
- mobnum: CharField

Unique Constraint:
- (order, holder_rank) must be unique
```

---

##### 3.3.4 `OrderNomination`
```python
# Location: apps/order_management/models.py

Description: Nomination details captured at order time

Fields:
- order: ForeignKey → Order
- nominee_rank: CharField (1, 2, 3)
- first_name: CharField
- middle_name: CharField
- last_name: CharField
- dob: DateField
- nomination_percent: PositiveIntegerField (1-100)
- nomination_relation: CharField
- email_address: EmailField
- contact_number: CharField
- address_line_1: CharField
- city: CharField
- state: CharField
- country: CharField
- postalcode: CharField
- is_minor: BooleanField
- guardian_first_name: CharField (if minor)
- guardian_dob: DateField (if minor)

Business Rules:
- For minor nominees, guardian details are mandatory
- Total nomination_percent must equal 100%
```

---

##### 3.3.5 `AllotmentDetails`
```python
# Location: apps/order_management/models.py

Description: Unit allotment details for purchase orders

Fields:
- order: OneToOneField → Order
- allotment_date: DateField
- allotment_partial_full: CharField (FULL, PARTIAL)
- allotment_units: DecimalField (18,4)
- short_units: DecimalField (18,4)
- allotment_amount: DecimalField (15,2)
- allotment_nav: DecimalField (10,4)
- nav_date: DateField
- folio: CharField
- stt: DecimalField (Securities Transaction Tax)
- stamp_duty: DecimalField
```

---

##### 3.3.6 `RedemptionDetails`
```python
# Location: apps/order_management/models.py

Description: Redemption and payout details

Fields:
- order: OneToOneField → Order
- redempt_date: DateField
- redempt_units: DecimalField (18,4)
- redempt_amount: DecimalField (15,2)
- redempt_nav: DecimalField (10,4)
- nav_date: DateField
- folio: CharField
- tds: DecimalField (Tax Deducted at Source)
- exit_load: DecimalField
- payout_date: DateField
- payout_utr: CharField (UTR number)
- bank_acct: CharField
- paymt_mode: CharField
- dispatch_ref_no: CharField
```

---

##### 3.3.7 `RefundDetails` and `RefundHistory`
```python
# Location: apps/order_management/models.py

Description: Refund tracking for failed/rejected orders

RefundDetails Fields:
- order: OneToOneField → Order
- refund_receipt_date: DateField
- refund_amount: DecimalField
- interest_amount: DecimalField
- total_amount: DecimalField
- refund_due_date: DateField

RefundHistory Fields:
- refund_details: ForeignKey → RefundDetails
- refund_release_date: DateField
- refund_status: CharField
- refund_utr: CharField
- reversal_date: DateField
- reversal_utr: CharField
```

---

##### 3.3.8 `OrderHistory`
```python
# Location: apps/order_management/models.py

Description: Complete audit trail for orders

Fields:
- order: ForeignKey → Order
- event_status: CharField
- msg: TextField
- when: DateTimeField
- user: CharField

Purpose:
- Track every status change
- Maintain compliance audit trail
```

---

### 3.4 Payment Management App

**Purpose:** Handle payment tracking, reconciliation, and settlement.

#### Core Models:

##### 3.4.1 `PaymentAggregatorMIS`
```python
# Location: apps/payment_management/models.py

Description: Payment Aggregator MIS (Management Information System) uploads

Fields:
- id: BigAutoField (PK)
- payment_ref_id: CharField (PG ref/mandate ID/txn ref)
- agency_code: CharField (3-letter code: RZP, ICI, RCB, TCP)
- mis_type: CharField (XSIP, OTM, DIRECT, NODAL, NEFT, UPI, etc.)
- member: ForeignKey → Member (optional for NEFT/RTGS)
- ucc: ForeignKey → UCC (optional for NEFT/RTGS)
- parent_client_code: CharField
- amount: DecimalField
- credit_date: DateField
- credit_time: TimeField (optional)
- bank_txn_ref: CharField (UTR/cheque number)
- umrn_ref: CharField (for mandate-based payments)
- src_bank_account_no: CharField (investor bank)
- src_bank_ifsc: CharField
- src_bank_name: CharField
- dest_bank_account_no: CharField (AMC/RTA bank)
- dest_bank_ifsc: CharField
- dest_bank_name: CharField
- exch_order_num: CharField (for lumpsum orders)
- payment_mode: CharField (DIRECT_DEBIT, NEFT, RTGS, UPI, etc.)
- custom_ref_num: CharField
- info: JSONField (additional info)
- remark: CharField
- status: CharField (A=Accepted, R=Rejected, P=Pending)
- uploaded_at: DateTimeField
- processed_at: DateTimeField
- created_at: DateTimeField
- updated_at: DateTimeField

Relationships:
→ Member (Many-to-One): Optional
→ UCC (Many-to-One): Optional
→ OrderPaymentMapping (One-to-Many): Matched orders

Unique Constraint:
- (payment_ref_id, agency_code, bank_txn_ref) must be unique

Business Rules:
- For non-NEFT/RTGS modes, member and ucc are required
- For XSIP/OTM types, umrn_ref is mandatory
- credit_date cannot be in future
```

**Usage Example:**
```python
# Create PA MIS record
pa_mis = PaymentAggregatorMIS.objects.create(
    payment_ref_id='RZP_123456',
    agency_code='RZP',
    mis_type='UPI',
    member=member,
    ucc=ucc,
    amount=Decimal('10000.00'),
    credit_date=date.today(),
    bank_txn_ref='UTR123456789',
    src_bank_account_no='1234567890',
    src_bank_ifsc='SBIN0001234',
    dest_bank_account_no='9876543210',
    dest_bank_ifsc='HDFC0001234',
    payment_mode='UPI',
    status='A'
)

# Match to order
OrderPaymentMapping.objects.create(
    order=order,
    pa_mis=pa_mis,
    matched_amount=Decimal('10000.00'),
    is_full_match=True,
    is_partial_match=False
)
```

---

##### 3.4.2 `PaymentGatewayTransaction`
```python
# Location: apps/payment_management/models.py

Description: Payment Gateway transactions

Fields:
- id: BigAutoField (PK)
- transaction_id: UUIDField (unique)
- member: ForeignKey → Member
- ucc: ForeignKey → UCC
- order_ids: JSONField (array of order IDs)
- requested_method: CharField (exch_pg_page, payment_info_data)
- payment_modes: JSONField (upi, netbanking, mandate)
- redirection_url: URLField
- exch_pg_page_link: URLField (generated PG link)
- amount: DecimalField
- currency: CharField (default='INR')
- payment_ref_id: CharField (after payment)
- pg_transaction_id: CharField (gateway txn ID)
- status: CharField (agency_pending, agency_approved, etc.)
- payment_details: JSONField
- response_data: JSONField
- error_message: TextField
- initiated_at: DateTimeField
- completed_at: DateTimeField
- created_at: DateTimeField
- updated_at: DateTimeField

Relationships:
→ Member (Many-to-One)
→ UCC (Many-to-One)
→ OrderPaymentMapping (One-to-Many): Matched orders

Business Rules:
- At least one order ID required
- At least one payment mode required
- Valid payment modes: upi, netbanking, mandate
```

---

##### 3.4.3 `OrderPaymentMapping`
```python
# Location: apps/payment_management/models.py

Description: Maps payments to orders (supports partial matching)

Fields:
- id: BigAutoField (PK)
- order: ForeignKey → Order
- pa_mis: ForeignKey → PaymentAggregatorMIS (optional)
- pg_transaction: ForeignKey → PaymentGatewayTransaction (optional)
- matched_amount: DecimalField
- is_full_match: BooleanField
- is_partial_match: BooleanField
- matched_at: DateTimeField
- settlement_number: CharField
- settlement_date: DateField
- settlement_type: CharField
- created_at: DateTimeField
- updated_at: DateTimeField

Unique Constraints:
- (order, pa_mis) must be unique
- (order, pg_transaction) must be unique

Business Rules:
- Either pa_mis or pg_transaction must be linked (not both)
- Must be either full_match or partial_match (not both)
```

---

##### 3.4.4 `PaymentBankReceipt`
```python
# Location: apps/payment_management/models.py

Description: Bank statement entries for manual reconciliation

Fields:
- id: BigAutoField (PK)
- receipt_id: CharField (unique)
- bank_txn_ref: CharField (UTR/reference)
- bank_name: CharField
- bank_account_no: CharField
- bank_ifsc: CharField
- amount: DecimalField
- transaction_date: DateField
- value_date: DateField
- sender_name: CharField
- sender_account: CharField
- sender_ifsc: CharField
- payment_mode: CharField
- is_matched: BooleanField
- matched_at: DateTimeField
- remarks: TextField
- created_at: DateTimeField
- updated_at: DateTimeField

Relationships:
→ OrderBankReceiptMapping (One-to-Many): Matched orders

Unique Constraint:
- (bank_txn_ref, bank_account_no, transaction_date) must be unique
```

---

### 3.5 Mandates Management App

**Purpose:** E-Mandate and NACH management for systematic payments.

#### Core Models:

##### 3.5.1 `Mandate`
```python
# Location: apps/mandates_management/models.py

Description: E-Mandate/NACH registration

Fields:
- id: BigAutoField (PK)
- exch_mandate_id: BigIntegerField (unique, BSE-assigned)
- member: ForeignKey → Member
- ucc: ForeignKey → UCC
- parent_client_code: CharField
- mandate_type: CharField (X=NACH, N=E-NACH, U=UPI Autopay)
- mandate_mode: CharField (ACH, DD)
- request_type: CharField (REGISTRATION, ENTRY)
- frequency: CharField (AS AND WHEN PRESENTED, DAILY, etc.)
- debit_type: CharField (Maximum, Fixed)
- amount: DecimalField (mandate limit)
- currency: CharField (default='INR')
- registration_date: DateField
- start_date: DateField
- valid_till: DateField
- investor_bank_account: ForeignKey → MandateBankAccount
- member_mandate_info: OneToOneField → MemberMandateInfo
- mem_details: JSONField
- status: CharField (I=Initiated, A=Active, C=Cancelled, etc.)
- is_verified: BooleanField
- is_active: BooleanField
- man_2fa: CharField (y/n)
- man_2fa_action_at: DateTimeField
- cancelled_at: DateTimeField
- cancelled_by: CharField
- verified_on: DateTimeField
- verified_by_org: CharField
- created_at: DateTimeField
- updated_at: DateTimeField

Relationships:
→ Member (Many-to-One)
→ UCC (Many-to-One)
→ MandateBankAccount (Many-to-One): Bank details
→ MemberMandateInfo (One-to-One): Member mandate info
→ MandateDetails (One-to-One): Additional details
→ MandateAuditTrail (One-to-Many): Audit trail
→ MandateSxPLink (One-to-Many): Linked SxPs
→ MandateIdentifier (One-to-Many): Documents

Unique Constraint:
- (member, ucc, member_mandate_info) must be unique

Mandate Statuses:
- I: Initiated
- A: Active (can be linked to SxP)
- C: Cancelled
- S: Suspended
- E: Expired
- R: Rejected
- P: Pending Authentication

Business Rules:
- start_date must be after or equal to registration_date
- valid_till must be after start_date
- For REGISTRATION type, frequency must be "AS AND WHEN PRESENTED"
- For UPI mandates, VPA is required in bank account
```

**Usage Example:**
```python
# Create mandate bank account
mandate_bank = MandateBankAccount.objects.create(
    ifsc_code='SBIN0001234',
    account_number='1234567890',
    account_type='SA',
    account_holder_name='John Sharma',
    branch_name='Mumbai Main Branch',
    vpa=['john@paytm', 'john@okicici']  # For UPI
)

# Create mandate
mandate = Mandate.objects.create(
    member=member,
    ucc=ucc,
    mandate_type='U',  # UPI Autopay
    mandate_mode='ACH',
    request_type='REGISTRATION',
    frequency='AS AND WHEN PRESENTED',
    debit_type='Maximum',
    amount=Decimal('25000.00'),
    registration_date=date.today(),
    start_date=date.today(),
    valid_till=date(2030, 12, 31),
    investor_bank_account=mandate_bank,
    status='I'
)

# Track mandate verification
MandateAuditTrail.objects.create(
    mandate=mandate,
    event_status='mandate_created',
    message='Mandate created successfully',
    user='system'
)
```

---

##### 3.5.2 `MandateBankAccount`
```python
# Location: apps/mandates_management/models.py

Description: Bank account for mandate

Fields:
- id: BigAutoField (PK)
- ifsc_code: CharField (format: AAAA0XXXXXX)
- account_number: CharField (9-20 digits)
- account_type: CharField (SA, CA, CC, OD, NE, NO)
- account_holder_name: CharField (letters/spaces/dots only)
- branch_name: CharField
- bank_name: CharField
- micr_code: CharField (9 digits)
- vpa: JSONField (list of VPA addresses for UPI)
- is_verified: BooleanField
- verified_at: DateTimeField
- created_at: DateTimeField
- updated_at: DateTimeField

Relationships:
→ Mandate (One-to-Many): Used by mandates

Unique Constraint:
- (ifsc_code, account_number) must be unique

Methods:
- mask_account_number(): Returns masked account (****1234)
```

---

##### 3.5.3 `MemberMandateInfo`
```python
# Location: apps/mandates_management/models.py

Description: Member-specific mandate information

Fields:
- id: BigAutoField (PK)
- member_mandate_id: CharField (unique)
- mandate_status_date: DateTimeField
- umrn_number: CharField (Unique Mandate Reference Number)
- utility_code: CharField
- sponsor_code: CharField
- created_at: DateTimeField
- updated_at: DateTimeField
```

---

##### 3.5.4 `MandateSxPLink`
```python
# Location: apps/mandates_management/models.py

Description: Links mandate to SxP registrations

Fields:
- id: BigAutoField (PK)
- mandate: ForeignKey → Mandate
- sxp_registration: ForeignKey → SxP
- is_active: BooleanField
- linked_at: DateTimeField
- delinked_at: DateTimeField
- delink_reason: CharField
- created_at: DateTimeField
- updated_at: DateTimeField

Unique Constraint:
- (mandate, sxp_registration) must be unique

Business Rules:
- Mandate must be in Active status
- Mandate must not be expired
- UCC must match between mandate and SxP
- Only SIP/XSIP/ISIP can be linked
```

---

##### 3.5.5 `MandateAuditTrail`
```python
# Location: apps/mandates_management/models.py

Description: Complete audit trail for mandates

Fields:
- id: BigAutoField (PK)
- mandate: ForeignKey → Mandate
- event_status: CharField (mandate_created, mandate_verified, etc.)
- message: TextField
- user: CharField
- when: DateTimeField
- metadata: JSONField

Events:
- mandate_created, mandate_registered, mandate_verified
- mandate_activated, mandate_cancelled, mandate_suspended
- sxp_linked, sxp_delinked, status_changed
- 2fa_initiated, 2fa_completed, 2fa_failed
```

---

### 3.6 Systematic Transaction Management App

**Purpose:** SIP, STP, SWP registration and execution management.

#### Core Models:

##### 3.6.1 `SxP`
```python
# Location: apps/systematic_txn_management/models.py

Description: Systematic Plan (SIP/STP/SWP) registration

Fields:
- id: UUIDField (PK)
- reg_no: CharField (unique, BSE-assigned)
- sxp_type: CharField (SIP, SWP, STP, TOPUP, SPROD)
- mem_sxp_ref_id: CharField (member reference)
- investor: ForeignKey → UCC
- member: ForeignKey → Member
- parent_client_code: CharField
- src_scheme: CharField (BSE scheme code)
- dest_scheme: CharField (for STP)
- amc_code: CharField
- amount: DecimalField
- cur: CharField (default='INR')
- is_units: BooleanField
- all_units: BooleanField
- src_folio: CharField
- dest_folio: CharField (for STP)
- is_fresh: BooleanField
- dpc: BooleanField
- phys_or_demat: CharField (p/d)
- start_date: DateField
- end_date: DateField (optional)
- ninstallments: PositiveIntegerField (optional)
- freq: CharField (m=Monthly, w=Weekly, d=Daily, etc.)
- txn_date: PositiveSmallIntegerField (1-31 or 1-5 for weekly)
- payment_ref_id: CharField
- exch_mandate_id: PositiveBigIntegerField
- depository_acct: ForeignKey → Depository
- bank_acct: ForeignKey → BankAccount
- email: EmailField
- mobnum: CharField
- first_order_today: BooleanField
- brokerage: DecimalField
- kyc_passed: BooleanField
- is_nomination_opted: BooleanField
- nomination_auth_mode: CharField
- nominee_soa: CharField
- status: CharField (reg, active, paused, cancelled, etc.)
- next_due_date: DateTimeField
- previous_paid_date: DateTimeField
- n_installment_paid: PositiveIntegerField
- total_amt_paid: DecimalField
- npauses: PositiveIntegerField
- paused_from: DateField
- paused_till: DateField
- next_schedule_at: DateTimeField
- npayments_missed: PositiveIntegerField
- invalidated_at: DateTimeField
- invalidate_reason: TextField
- remark: CharField
- created_at: DateTimeField
- updated_at: DateTimeField

Relationships:
→ Member (Many-to-One)
→ UCC (Many-to-One)
→ Depository (Many-to-One): For demat SxP
→ BankAccount (Many-to-One): For SWP payouts
→ SxPSpecialProduct (One-to-One): Special product info
→ SxPHolder (One-to-Many): Holder details
→ SxPTopup (One-to-Many): Top-up records
→ SxPPause (One-to-Many): Pause records
→ SxPCancel (One-to-One): Cancellation info
→ SxPHistory (One-to-Many): Execution history
→ SxPMemberDetails (One-to-One): Member details
→ MandateSxPLink (One-to-Many): Linked mandates

Unique Constraint:
- (mem_sxp_ref_id, member) must be unique

SxP Statuses:
- reg: Registered
- active: Active (orders being generated)
- paused: Temporarily paused
- cancelled: Cancelled by investor
- mandate_unlink: Mandate unlinked
- autocancelled: Auto-cancelled (failed payments)
- matured: Completed all installments
- invalidated: Invalidated by platform

Frequencies:
- m: Monthly
- w: Weekly (txn_date = 1-5 for Mon-Fri)
- d: Daily
- f: Fortnightly
- q: Quarterly
- h: Half Yearly
- y: Yearly

Business Rules:
- For STP, dest_scheme is mandatory
- For daily frequency, end_date is mandatory
- For non-daily, either end_date or ninstallments required
- For non-daily, txn_date is mandatory
- For weekly, txn_date must be 1-5 (weekday)
- Demat SxP requires depository_acct
- SWP with demat requires bank_acct
- Brokerage cannot exceed 2.5% of amount
- start_date cannot be in past (for new registrations)
```

**Usage Example:**
```python
# Create SIP registration
sxp = SxP.objects.create(
    mem_sxp_ref_id=f"SIP-{int(time.time())}",
    sxp_type='SIP',
    member=member,
    investor=ucc,
    src_scheme='BSE_SCHEME_CODE',
    amount=Decimal('5000.00'),
    is_fresh=True,
    phys_or_demat='p',
    start_date=date(2025, 11, 1),
    ninstallments=12,
    freq='m',  # Monthly
    txn_date=5,  # 5th of every month
    exch_mandate_id=mandate.exch_mandate_id,
    is_nomination_opted=False,
    status='reg'
)

# Link mandate
MandateSxPLink.objects.create(
    mandate=mandate,
    sxp_registration=sxp,
    is_active=True
)

# Track execution
SxPHistory.objects.create(
    sxp=sxp,
    order_id=order.id,
    mem_ord_ref_id=order.mem_ord_ref_id,
    txn_type='SIP',
    amount=Decimal('5000.00'),
    src_scheme='BSE_SCHEME_CODE',
    date=date.today(),
    status='completed',
    member=member.member_id,
    ucc=ucc.client_code,
    regst_no=sxp.reg_no
)
```

---

##### 3.6.2 `SxPSpecialProduct`
```python
# Location: apps/systematic_txn_management/models.py

Description: Special product information (Goal-based SIPs, etc.)

Fields:
- sxp: OneToOneField → SxP (PK)
- special_prod_type: CharField (FREEDOM, GOAL, INSURED, SMART)
- special_prod_name: CharField
- target_scheme: CharField
- target_amt: DecimalField
- goal_type: CharField (Tax Savings, Retirement, etc.)
- goal_amt: DecimalField
- sip_tenure: PositiveIntegerField

Business Rules:
- If target_scheme provided, target_amt is required
```

---

##### 3.6.3 `SxPTopup`
```python
# Location: apps/systematic_txn_management/models.py

Description: SxP top-up registrations

Fields:
- id: UUIDField (PK)
- sxp: ForeignKey → SxP
- mem_sxp_ref_id: CharField
- amount: DecimalField (top-up amount)
- cur: CharField
- start_date: DateField
- end_date: DateField
- ninstallments: PositiveIntegerField
- freq: CharField (h=Half Yearly, y=Yearly)
- txn_date: PositiveSmallIntegerField (1-28)
- payment_ref_id: CharField
- remark: TextField
- first_order_today: BooleanField
- email: EmailField
- mobnum: CharField
- status: CharField
- created_at: DateTimeField
- updated_at: DateTimeField

Purpose:
- Increase SIP amount periodically
- Separate registration from base SIP
```

---

##### 3.6.4 `SxPPause`
```python
# Location: apps/systematic_txn_management/models.py

Description: SxP pause records

Fields:
- id: UUIDField (PK)
- sxp: ForeignKey → SxP
- ninstallments: PositiveIntegerField (installments to skip)
- paused_from: DateField
- paused_till: DateField
- reason: TextField
- status: CharField (ACTIVE, COMPLETED, CANCELLED)
- created_at: DateTimeField
- completed_at: DateTimeField

Purpose:
- Temporarily pause SIP without cancelling
```

---

##### 3.6.5 `SxPCancel`
```python
# Location: apps/systematic_txn_management/models.py

Description: SxP cancellation records

Fields:
- id: UUIDField (PK)
- sxp: ForeignKey → SxP
- reason_cd: CharField (1-13 reason codes)
- reason_cd_msg: TextField (if reason is "Others")
- cancelled_by: CharField
- cancelled_at: DateTimeField

Cancellation Reasons:
1. Non availability of Funds
2. Scheme not performing
3. Service issue
4. Load Revised
5. Wish to invest in other schemes
6. Change in Fund Manager
7. Goal Achieved
8. Not comfortable with market volatility
9. Will be restarting SIP after few months
10. Modifications in bank/mandate/date
11. I have decided to invest elsewhere
12. This is not the right time to invest
13. Others (requires reason_cd_msg)
```

---

##### 3.6.6 `SxPHistory`
```python
# Location: apps/systematic_txn_management/models.py

Description: SxP execution history (orders generated)

Fields:
- id: UUIDField (PK)
- sxp: ForeignKey → SxP
- order_id: PositiveBigIntegerField
- mem_ord_ref_id: CharField
- txn_type: CharField
- amount: DecimalField
- cur: CharField
- is_units: BooleanField
- all_units: BooleanField
- src_scheme: CharField
- dest_scheme: CharField
- folio: CharField
- dest_folio: CharField
- date: DateField
- payment_ref_id: CharField
- phys_or_demat: CharField
- status: CharField
- member: CharField
- ucc: CharField
- regst_no: CharField (registration number)
- created_at: DateTimeField

Purpose:
- Track all orders generated from SxP
- Audit trail for execution
```

---

### 3.7 Masters App

**Purpose:** Master data management for schemes, banks, AMCs, etc.

#### Key Models:

##### 3.7.1 `AMC` (Asset Management Company)
```python
Fields:
- amc_code: CharField (unique, e.g., "HDFC", "ICICI")
- amc_name: CharField
- is_active: BooleanField

Relationships:
→ Scheme (One-to-Many): AMC manages schemes
```

##### 3.7.2 `RTA` (Registrar & Transfer Agent)
```python
Fields:
- rta_code: CharField (unique, e.g., "CAMS", "KARVY")
- rta_name: CharField
- is_active: BooleanField

Relationships:
→ Scheme (One-to-Many): RTA handles schemes
```

##### 3.7.3 `Scheme`
```python
Fields:
- scheme_bse_code: CharField (unique, BSE scheme code)
- scheme_isin: CharField (ISIN code)
- scheme_name: CharField
- amc: ForeignKey → AMC
- rta: ForeignKey → RTA
- sub_category: ForeignKey → SchemeSubCategory
- scheme_plan: CharField (DIRECT, REGULAR)
- scheme_option: CharField (GROWTH, IDCW, BONUS)
- scheme_face_value: DecimalField
- scheme_offer_status: CharField (NFO, OPEN, CLOSE)
- sip_flag: BooleanField
- stp_in_flag: BooleanField
- stp_out_flag: BooleanField
- switch_in_flag: BooleanField
- switch_out_flag: BooleanField
- swp_flag: BooleanField
- scheme_entry_load: DecimalField
- scheme_exit_load: DecimalField
- is_active: BooleanField

Relationships:
→ SchemeTransactionDetail (One-to-Many): Transaction limits
→ NAV (One-to-Many): Daily NAV values
```

##### 3.7.4 `SchemeTransactionDetail`
```python
Fields:
- scheme: ForeignKey → Scheme
- transaction_type: CharField (PURCHASE, REDEMPTION, SIP, etc.)
- transaction_mode_allowed: CharField (LUMPSUM, SYSTEMATIC)
- min_amount: DecimalField
- max_amount: DecimalField
- frequency: CharField
- effective_start_date: DateField
- effective_end_date: DateField
- is_active: BooleanField

Purpose:
- Define transaction limits per scheme
- Validate order amounts
```

##### 3.7.5 `NAV`
```python
Fields:
- scheme: ForeignKey → Scheme
- nav_date: DateField
- nav_value: DecimalField
- created_at: DateTimeField
- updated_at: DateTimeField

Unique Constraint:
- (scheme, nav_date) must be unique

Purpose:
- Store daily NAV values
- Used for unit calculations
```

##### 3.7.6 `Bank` and `BankBranch`
```python
Bank Fields:
- bank_code: CharField (unique)
- bank_name: CharField
- ifsc_prefix: CharField (4 letters)
- is_active: BooleanField

BankBranch Fields:
- bank: ForeignKey → Bank
- ifsc_code: CharField (unique, AAAA0XXXXXX format)
- branch_name: CharField
- branch_city: CharField
- branch_state: CharField
- micr_code: CharField (9 digits)
- is_active: BooleanField

Purpose:
- Validate IFSC codes
- Bank verification
```

##### 3.7.7 `HolidayCalendar`
```python
Fields:
- holiday_date: DateField
- holiday_name: CharField
- holiday_type: CharField (TRADING, BANK, NATIONAL)
- is_active: BooleanField

Unique Constraint:
- (holiday_date, holiday_type) must be unique

Purpose:
- Check trading holidays
- Skip SIP execution on holidays
```

##### 3.7.8 `SystemConfiguration`
```python
Fields:
- config_key: CharField (unique, uppercase with underscores)
- config_value: TextField
- config_type: CharField (STRING, INTEGER, DECIMAL, BOOLEAN, JSON)
- description: TextField
- is_active: BooleanField

Purpose:
- Global system settings
- Feature flags
- Threshold values
```

---

## 4. Core Domain Models

### 4.1 Entity Hierarchy

```
Member (Broker/Distributor)
    └── UCC (Investor Account)
        ├── Holder (1-3 holders)
        │   ├── Person
        │   ├── Contact
        │   ├── Identifiers (PAN, Aadhaar, etc.)
        │   ├── FATCA
        │   └── Nomination
        │       ├── Person (Nominee)
        │       ├── Contact (Nominee)
        │       ├── Address (Nominee)
        │       ├── Identifiers (Nominee docs)
        │       └── Guardian (if minor)
        │           ├── Person (Guardian)
        │           └── Identifiers (Guardian docs)
        ├── BankAccount (1-n accounts)
        │   └── Identifiers (Cancel cheque, statements)
        ├── Depository (0-n demat accounts)
        │   ├── BankAccount (linked)
        │   └── Identifiers (CML, statements)
        ├── UCCAddress (Communication, Foreign)
        ├── Orders (Purchase/Redemption/Switch)
        │   ├── OrderMemberDetails
        │   ├── OrderHolders
        │   ├── OrderNominations
        │   ├── AllotmentDetails / RedemptionDetails
        │   ├── RefundDetails
        │   └── OrderHistory
        ├── Mandates (E-Mandate/NACH)
        │   ├── MandateBankAccount
        │   ├── MemberMandateInfo
        │   ├── MandateAuditTrail
        │   └── MandateSxPLink
        └── SxP (SIP/STP/SWP)
            ├── SxPSpecialProduct
            ├── SxPTopup
            ├── SxPPause
            ├── SxPCancel
            └── SxPHistory
```

---

## 5. Relationship Patterns

### 5.1 One-to-Many Relationships

**Pattern:** Parent can have multiple children

Examples:
```python
# Member → UCC
member.uccs.all()  # Get all UCCs for a member

# UCC → Holder
ucc.holders.all()  # Get all holders for a UCC

# UCC → Order
ucc.orders.filter(status='done')  # Get completed orders

# Order → OrderHistory
order.history_entries.all()  # Get complete history
```

### 5.2 Many-to-One Relationships

**Pattern:** Multiple children belong to one parent

Examples:
```python
# Holder → UCC
holder.ucc  # Get UCC for this holder

# Order → Member
order.member  # Get member who placed order

# Mandate → UCC
mandate.ucc  # Get UCC for this mandate
```

### 5.3 One-to-One Relationships

**Pattern:** Exactly one-to-one mapping

Examples:
```python
# UCC → AOF
ucc.aof  # Get AOF record

# Order → AllotmentDetails
order.allotment_details  # Get allotment info

# Holder → FATCA
holder.fatca  # Get FATCA declaration

# Mandate → MandateDetails
mandate.details  # Get additional details
```

### 5.4 Many-to-Many Relationships

**Pattern:** Multiple-to-multiple (through intermediary table)

Examples:
```python
# Mandate ↔ SxP (through MandateSxPLink)
mandate.sxp_links.filter(is_active=True)

# Order ↔ PaymentAggregatorMIS (through OrderPaymentMapping)
order.payment_mappings.all()
```

---

## 6. Data Flow Diagrams

### 6.1 UCC Creation Flow

```
┌─────────┐
│ Member  │
└────┬────┘
     │ creates
     ▼
┌─────────┐
│   UCC   │
└────┬────┘
     │ has
     ▼
┌──────────────┐     ┌──────────┐
│   Holder     │────▶│  Person  │
│ (Primary)    │     └──────────┘
└──────┬───────┘
       │ links to
       ├─────────▶ Contact
       │
       ├─────────▶ Identifier (PAN)
       │
       ├─────────▶ FATCA
       │
       └─────────▶ Nomination
                      │
                      ├─▶ Person (Nominee)
                      ├─▶ Contact (Nominee)
                      ├─▶ Address (Nominee)
                      └─▶ Guardian (if minor)
```

### 6.2 Order Placement Flow

```
┌────────┐
│ Member │
└───┬────┘
    │ places
    ▼
┌────────────────┐
│     Order      │
│  (type=p/r/s)  │
└───┬────────────┘
    │
    ├─▶ validates UCC
    ├─▶ validates Scheme
    ├─▶ validates Bank/Demat Account
    │
    ▼
┌──────────────────┐
│ OrderHistory     │
│ (status=received)│
└──────────────────┘
    │
    ▼
┌──────────────────────┐
│ Payment Matching     │
│ (PA MIS / PG)        │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ OrderPaymentMapping  │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ OrderHistory         │
│ (status=matched)     │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ RTA Processing       │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ AllotmentDetails/    │
│ RedemptionDetails    │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ OrderHistory         │
│ (status=done)        │
└──────────────────────┘
```

### 6.3 SIP Execution Flow

```
┌────────────────┐
│      SxP       │
│ (status=active)│
└───────┬────────┘
        │
        │ checks
        ▼
┌────────────────┐         YES
│  Is Due Date?  │─────────────┐
└────────┬───────┘             │
         │ NO                  │
         │ (wait)              ▼
         │              ┌────────────┐
         │              │ Generate   │
         │              │ Order      │
         │              └─────┬──────┘
         │                    │
         │                    ▼
         │              ┌────────────────┐
         │              │ Order created  │
         │              │ (src=sip)      │
         │              └─────┬──────────┘
         │                    │
         │                    ▼
         │              ┌────────────────┐
         │              │ Payment via    │
         │              │ Linked Mandate │
         │              └─────┬──────────┘
         │                    │
         │                    ▼
         │              ┌────────────────┐
         │              │ Order Execution│
         │              └─────┬──────────┘
         │                    │
         │                    ▼
         │              ┌────────────────┐
         │              │  SxPHistory    │
         │              │  Record        │
         │              └─────┬──────────┘
         │                    │
         │                    ▼
         │              ┌────────────────┐
         │              │ Update SxP     │
         │              │ - n_installment│
         │              │ - total_amt    │
         │              │ - next_due_date│
         │              └────────────────┘
         │
         └──────────────────┘ (loop continues)
```

### 6.4 Payment Reconciliation Flow

```
┌──────────────────────┐
│ PaymentAggregatorMIS │
│ (uploaded)           │
└──────────┬───────────┘
           │
           ├──▶ Extract: payment_ref_id, amount, bank_txn_ref
           │
           ▼
┌──────────────────────┐
│ Find Matching Orders │
│ - By payment_ref_id  │
│ - By amount          │
│ - By UCC             │
└──────────┬───────────┘
           │
    ┌──────┴──────┐
    │             │
    ▼             ▼
┌────────┐   ┌─────────┐
│ Found  │   │Not Found│
└───┬────┘   └─────────┘
    │             │
    │             └──▶ Mark as Pending
    ▼
┌──────────────────────┐
│ OrderPaymentMapping  │
│ - matched_amount     │
│ - is_full_match      │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ Update Order Status  │
│ (matched)            │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ Trigger RTA Push     │
└──────────────────────┘
```

---

## 7. Model Reference Guide

### 7.1 Field Type Reference

| Django Field Type | Database Type | Python Type | Usage |
|------------------|---------------|-------------|--------|
| AutoField | INT AUTO_INCREMENT | int | Primary keys (small tables) |
| BigAutoField | BIGINT AUTO_INCREMENT | int | Primary keys (large tables) |
| UUIDField | CHAR(32) / UUID | uuid.UUID | Unique identifiers |
| CharField | VARCHAR | str | Short text (max 255 chars) |
| TextField | TEXT | str | Long text |
| EmailField | VARCHAR | str | Email addresses |
| URLField | VARCHAR | str | URLs |
| IntegerField | INT | int | Integer numbers |
| PositiveIntegerField | INT UNSIGNED | int | Positive integers |
| BigIntegerField | BIGINT | int | Large integers |
| DecimalField | DECIMAL | Decimal | Precise decimals (amounts) |
| BooleanField | TINYINT(1) | bool | True/False |
| DateField | DATE | date | Dates only |
| DateTimeField | DATETIME | datetime | Date + Time |
| TimeField | TIME | time | Time only |
| JSONField | JSON/JSONB | dict/list | JSON data |
| ForeignKey | INT/BIGINT | Model | Many-to-One |
| OneToOneField | INT/BIGINT | Model | One-to-One |
| ManyToManyField | (Junction Table) | QuerySet | Many-to-Many |

### 7.2 Relationship Reference

#### ForeignKey (Many-to-One)
```python
class Order(models.Model):
    member = models.ForeignKey(
        Member,
        on_delete=models.PROTECT,  # Options: CASCADE, PROTECT, SET_NULL, SET_DEFAULT
        related_name='orders'  # Access from Member: member.orders.all()
    )

# Usage
order.member  # Get member (reverse: single object)
member.orders.all()  # Get all orders (forward: queryset)
```

#### OneToOneField (One-to-One)
```python
class FATCA(models.Model):
    holder = models.OneToOneField(
        Holder,
        on_delete=models.CASCADE,
        related_name='fatca'
    )

# Usage
fatca.holder  # Get holder (reverse: single object)
holder.fatca  # Get FATCA (forward: single object or DoesNotExist)
```

#### ManyToManyField (Many-to-Many)
```python
# Implicit through table
class Tag(models.Model):
    name = models.CharField(max_length=50)

class Article(models.Model):
    tags = models.ManyToManyField(Tag, related_name='articles')

# Explicit through table (like MandateSxPLink)
class Mandate(models.Model):
    linked_sxps = models.ManyToManyField(
        'SxP',
        through='MandateSxPLink',
        related_name='linked_mandates'
    )

class MandateSxPLink(models.Model):
    mandate = models.ForeignKey(Mandate, on_delete=models.PROTECT)
    sxp_registration = models.ForeignKey('SxP', on_delete=models.PROTECT)
    is_active = models.BooleanField(default=True)
    linked_at = models.DateTimeField(auto_now_add=True)

# Usage
mandate.linked_sxps.all()  # Get all SxPs
mandate.sxp_links.filter(is_active=True)  # Access through table
```

### 7.3 on_delete Options

| Option | Behavior | When to Use |
|--------|----------|-------------|
| CASCADE | Delete related objects | Parent-child (Order → OrderHolder) |
| PROTECT | Prevent deletion | Critical refs (Order → Member) |
| SET_NULL | Set to NULL | Optional refs (null=True required) |
| SET_DEFAULT | Set to default | Rarely used |
| SET() | Set to specific value | Custom logic |
| DO_NOTHING | No action (use with caution) | Manual handling required |

**Best Practices:**
- Use `PROTECT` for critical business entities (Member, UCC, Scheme)
- Use `CASCADE` for dependent entities (OrderHolder, OrderHistory)
- Use `SET_NULL` for optional references with `null=True, blank=True`

---

## 8. Database Schema Guidelines

### 8.1 Naming Conventions

#### Table Names
```python
class Meta:
    db_table = 'order'  # Singular, lowercase
    # or
    db_table = 'payment_aggregator_mis'  # Snake_case for multi-word
```

#### Field Names
- Use snake_case: `client_code`, `bank_acc_num`, `created_at`
- Boolean fields: prefix with `is_`, `has_`, `can_`
  - Examples: `is_active`, `has_nomination`, `can_trade`
- Foreign keys: singular name of related model
  - Good: `member`, `investor`, `scheme`
  - Bad: `member_id`, `investor_obj`

#### Relationship Names (related_name)
- Plural for One-to-Many: `related_name='orders'`
- Singular for One-to-One: `related_name='fatca'`
- Descriptive: `related_name='holder_records'` (when Person has multiple roles)

### 8.2 Indexing Strategy

```python
class Meta:
    indexes = [
        # Single column indexes
        models.Index(fields=['member_id']),
        models.Index(fields=['status']),
        models.Index(fields=['created_at']),

        # Composite indexes (order matters!)
        models.Index(fields=['member', 'created_at']),
        models.Index(fields=['status', 'type']),

        # Descending order
        models.Index(fields=['-created_at']),

        # Composite with desc
        models.Index(fields=['member', '-created_at']),
    ]
```

**When to Add Indexes:**
- Foreign keys (automatic in most databases)
- Fields in `WHERE` clauses
- Fields in `ORDER BY` clauses
- Composite indexes for common query patterns
- Unique fields (automatic)

**When NOT to Add Indexes:**
- Low-cardinality fields (few distinct values)
- Tables with heavy write operations
- Fields rarely queried

### 8.3 Unique Constraints

```python
class Meta:
    # Single field unique
    # (use unique=True on field definition)

    # Composite unique constraints
    unique_together = [
        ('member', 'mem_ord_ref_id'),  # Tuple
        ('ucc', 'holder_rank'),
    ]

    # Or using constraints (Django 2.2+)
    constraints = [
        models.UniqueConstraint(
            fields=['member', 'ucc', 'member_mandate_info'],
            condition=models.Q(member_mandate_info__isnull=False),
            name='unique_member_ucc_mandate_info'
        ),
    ]
```

### 8.4 Timestamps Pattern

**Standard Pattern:**
```python
class MyModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
```

- `auto_now_add=True`: Set once on creation
- `auto_now=True`: Update on every save
- Always index `created_at` for time-based queries

### 8.5 Soft Delete Pattern

```python
class MyModel(models.Model):
    is_active = models.BooleanField(default=True, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def delete(self, *args, **kwargs):
        """Soft delete"""
        self.is_active = False
        self.deleted_at = timezone.now()
        self.save()

    def hard_delete(self):
        """Actual delete"""
        super().delete()
```

---

## 9. Best Practices

### 9.1 Model Design

#### 1. Single Responsibility Principle
Each model should represent ONE business entity.

**Good:**
```python
class Person(models.Model):
    first_name = models.CharField(max_length=70)
    last_name = models.CharField(max_length=70)
    dob = models.DateField()

class Contact(models.Model):
    email_address = models.EmailField()
    contact_number = models.CharField(max_length=15)

class Holder(models.Model):
    person = models.ForeignKey(Person, on_delete=models.PROTECT)
    contact = models.ForeignKey(Contact, on_delete=models.PROTECT)
    occ_code = models.CharField(max_length=2)
```

**Bad:**
```python
class Holder(models.Model):
    first_name = models.CharField(max_length=70)
    last_name = models.CharField(max_length=70)
    dob = models.DateField()
    email_address = models.EmailField()
    contact_number = models.CharField(max_length=15)
    occ_code = models.CharField(max_length=2)
    # All in one - hard to reuse
```

#### 2. Reusability
Create reusable entities that can be used across contexts.

**Example:** Person model is reused for:
- Holders
- Nominees
- Guardians

#### 3. Validation at Model Level
```python
def clean(self):
    """Model-level validation"""
    super().clean()
    errors = {}

    if self.start_date and self.end_date:
        if self.end_date <= self.start_date:
            errors['end_date'] = 'End date must be after start date'

    if self.is_nomination_opted and not self.nomination_auth_mode:
        errors['nomination_auth_mode'] = 'Required when nomination is opted'

    if errors:
        raise ValidationError(errors)

def save(self, *args, **kwargs):
    """Always call full_clean before save"""
    self.full_clean()
    super().save(*args, **kwargs)
```

#### 4. Use Properties for Computed Fields
```python
@property
def full_name(self):
    """Computed property"""
    names = [self.first_name, self.middle_name, self.last_name]
    return ' '.join(name for name in names if name)

@property
def remaining_installments(self):
    if self.ninstallments:
        return max(0, self.ninstallments - self.n_installment_paid)
    return None
```

#### 5. Use Managers for Common Queries
```python
class OrderManager(models.Manager):
    def get_queryset(self):
        """Override to add select_related/prefetch_related"""
        return super().get_queryset().select_related(
            'member', 'investor'
        )

    def active(self):
        """Get active orders"""
        return self.filter(is_active=True)

    def pending_orders(self):
        """Get pending orders"""
        return self.filter(
            status__in=[
                OrderLifecycleStatus.RECEIVED,
                OrderLifecycleStatus.MATCH_PENDING,
                OrderLifecycleStatus.QUEUED_FOR_RTA
            ]
        )

class Order(models.Model):
    # fields...
    objects = OrderManager()

# Usage
Order.objects.active()  # All active orders
Order.objects.pending_orders()  # Pending orders
```

### 9.2 Query Optimization

#### 1. Use select_related for ForeignKey
```python
# Bad (N+1 queries)
orders = Order.objects.all()
for order in orders:
    print(order.member.member_id)  # Query per iteration

# Good (2 queries total)
orders = Order.objects.select_related('member', 'investor')
for order in orders:
    print(order.member.member_id)  # No additional queries
```

#### 2. Use prefetch_related for Reverse ForeignKey and Many-to-Many
```python
# Bad (N+1 queries)
uccs = UCC.objects.all()
for ucc in uccs:
    for holder in ucc.holders.all():  # Query per UCC
        print(holder.person.full_name)

# Good (3 queries total)
uccs = UCC.objects.prefetch_related(
    'holders',
    'holders__person'
)
for ucc in uccs:
    for holder in ucc.holders.all():  # No additional queries
        print(holder.person.full_name)
```

#### 3. Use only() and defer()
```python
# Get only specific fields
orders = Order.objects.only('id', 'mem_ord_ref_id', 'status')

# Exclude large fields
orders = Order.objects.defer('rta_resp', 'dp_resp')
```

#### 4. Use values() and values_list() for Simple Data
```python
# Get dictionaries
order_data = Order.objects.values('id', 'mem_ord_ref_id', 'status')

# Get tuples
order_ids = Order.objects.values_list('id', flat=True)
```

#### 5. Use aggregate() and annotate()
```python
from django.db.models import Sum, Count, Avg

# Aggregate
total_amount = Order.objects.aggregate(
    total=Sum('amount'),
    avg=Avg('amount'),
    count=Count('id')
)

# Annotate
members_with_order_counts = Member.objects.annotate(
    order_count=Count('orders'),
    total_amount=Sum('orders__amount')
)
```

### 9.3 Transaction Management

```python
from django.db import transaction

# Atomic transaction
@transaction.atomic
def create_order_with_history(order_data):
    """Create order and history in single transaction"""
    order = Order.objects.create(**order_data)

    OrderHistory.objects.create(
        order=order,
        event_status='received',
        msg='Order received',
        when=timezone.now(),
        user='system'
    )

    return order

# Manual transaction
def process_payment():
    try:
        with transaction.atomic():
            # All or nothing
            pa_mis = PaymentAggregatorMIS.objects.create(...)

            mapping = OrderPaymentMapping.objects.create(
                order=order,
                pa_mis=pa_mis,
                ...
            )

            order.status = 'matched'
            order.save()

            OrderHistory.objects.create(...)

    except Exception as e:
        # Transaction rolled back automatically
        logger.error(f"Payment processing failed: {e}")
        raise
```

### 9.4 Error Handling

```python
from django.core.exceptions import ValidationError, ObjectDoesNotExist
from django.db import IntegrityError

def create_ucc_safely(member_id, client_code, **kwargs):
    """Safe UCC creation with error handling"""
    try:
        member = Member.objects.get(member_id=member_id)
    except Member.DoesNotExist:
        raise ValueError(f"Member {member_id} not found")

    try:
        ucc = UCC.objects.create(
            member=member,
            client_code=client_code,
            **kwargs
        )
        return ucc

    except ValidationError as e:
        # Model validation failed
        logger.error(f"UCC validation failed: {e}")
        raise

    except IntegrityError as e:
        # Database constraint violation (unique, foreign key)
        logger.error(f"UCC creation failed - integrity error: {e}")
        raise ValueError(f"UCC with client code {client_code} already exists")
```

### 9.5 Security Best Practices

#### 1. Never Store Sensitive Data in Plain Text
```python
# Bad
class BankAccount(models.Model):
    account_number = models.CharField(max_length=20)  # Plain text

# Good
class BankAccount(models.Model):
    account_number = models.CharField(max_length=20)

    def mask_account_number(self):
        """Return masked account number"""
        if len(self.account_number) > 4:
            return f"****{self.account_number[-4:]}"
        return self.account_number
```

#### 2. Input Validation
```python
from django.core.validators import RegexValidator

class Holder(models.Model):
    ckyc_number = models.CharField(
        max_length=14,
        validators=[
            RegexValidator(
                regex=r'^\d{14}$',
                message='CKYC must be 14 digits'
            )
        ]
    )
```

#### 3. Use Parameterized Queries (Django ORM does this automatically)
```python
# Good (safe from SQL injection)
Order.objects.filter(mem_ord_ref_id=user_input)

# Bad (vulnerable if using raw SQL)
# cursor.execute(f"SELECT * FROM order WHERE ref_id = '{user_input}'")
```

---

## 10. Common Use Cases

### 10.1 Complete UCC Onboarding

```python
from django.db import transaction
from decimal import Decimal
from datetime import date

@transaction.atomic
def onboard_investor(
    member_id,
    client_code,
    holder_data,
    bank_data,
    **ucc_data
):
    """
    Complete UCC onboarding with holder, bank account

    Args:
        member_id: Member identifier
        client_code: UCC client code
        holder_data: Dict with person, contact, identifiers
        bank_data: Dict with bank account details
        **ucc_data: Additional UCC fields

    Returns:
        UCC instance
    """
    # 1. Get member
    member = Member.objects.get(member_id=member_id)

    # 2. Create UCC
    ucc = UCC.objects.create(
        member=member,
        client_code=client_code,
        holding_nature='SI',
        tax_status='01',
        tax_code='01',
        rdmp_idcw_pay_mode='02',
        is_client_physical=True,
        is_client_demat=False,
        comm_mode='E',
        onboarding='Z',
        is_nomination_opted=False,
        status='DRAFT',
        **ucc_data
    )

    # 3. Create person
    person = Person.objects.create(
        first_name=holder_data['first_name'],
        middle_name=holder_data.get('middle_name', ''),
        last_name=holder_data.get('last_name', ''),
        dob=holder_data['dob'],
        gender=holder_data['gender']
    )

    # 4. Create contact
    contact = Contact.objects.create(
        contact_number=holder_data['mobile'],
        email_address=holder_data['email'],
        contact_type='PR',
        whose_contact_number='SE',
        whose_email_address='SE'
    )

    # 5. Create holder
    holder = Holder.objects.create(
        ucc=ucc,
        holder_rank='1',
        person=person,
        contact=contact,
        occ_code='02',
        auth_mode='B',
        is_pan_exempt=False,
        kyc_type='K'
    )

    # 6. Attach PAN
    pan_identifier = Identifier.objects.create(
        identifier_type='pan',
        identifier_number=holder_data['pan']
    )
    HolderIdentifier.objects.create(
        holder=holder,
        identifier=pan_identifier
    )

    # 7. Create bank account
    bank_account = BankAccount.objects.create(
        ucc=ucc,
        ifsc_code=bank_data['ifsc_code'],
        bank_acc_num=bank_data['account_number'],
        bank_acc_type='SB',
        account_owner='SELF'
    )

    # 8. Create communication address
    address = Address.objects.create(
        address_line_1=holder_data['address_line_1'],
        city=holder_data['city'],
        state=holder_data['state'],
        country='IND',
        postalcode=holder_data['pincode']
    )
    UCCAddress.objects.create(
        ucc=ucc,
        address=address,
        address_type='COMM'
    )

    # 9. Create FATCA
    FATCA.objects.create(
        holder=holder,
        place_of_birth=holder_data['place_of_birth'],
        country_of_birth='IND',
        client_name=person.full_name,
        investor_type='Individual',
        dob=holder_data['dob'],
        address_type='1',
        occ_code='02',
        occ_type='S',
        tax_status='01',
        is_self_declared=True
    )

    # 10. Create AOF
    AOF.objects.create(
        ucc=ucc,
        is_aof_submitted=True
    )

    # 11. Update UCC status
    ucc.status = 'ACTIVE'
    ucc.save()

    return ucc

# Usage
ucc = onboard_investor(
    member_id='MEM001',
    client_code='CLI123456',
    holder_data={
        'first_name': 'John',
        'last_name': 'Sharma',
        'dob': date(1990, 1, 15),
        'gender': 'M',
        'mobile': '+919876543210',
        'email': 'john@example.com',
        'pan': 'ABCDE1234F',
        'address_line_1': '123 Main Street, Andheri',
        'city': 'Mumbai',
        'state': 'Maharashtra',
        'pincode': '400001',
        'place_of_birth': 'Mumbai'
    },
    bank_data={
        'ifsc_code': 'SBIN0001234',
        'account_number': '1234567890'
    }
)
```

### 10.2 Place Purchase Order

```python
@transaction.atomic
def place_purchase_order(
    member_id,
    client_code,
    scheme_code,
    amount,
    payment_mode='lumpsum',
    **kwargs
):
    """
    Place a purchase order

    Args:
        member_id: Member identifier
        client_code: UCC client code
        scheme_code: BSE scheme code
        amount: Investment amount
        payment_mode: lumpsum/sip/etc.
        **kwargs: Additional order fields

    Returns:
        Order instance
    """
    # 1. Validate member and UCC
    member = Member.objects.get(member_id=member_id)
    ucc = UCC.objects.get(member=member, client_code=client_code)

    # 2. Validate scheme
    from apps.masters_app.models import Scheme
    scheme = Scheme.objects.get(
        scheme_bse_code=scheme_code,
        is_active=True
    )

    # 3. Validate amount against scheme limits
    txn_detail = scheme.transaction_details.filter(
        transaction_type='PURCHASE',
        transaction_mode_allowed='LUMPSUM',
        is_active=True
    ).first()

    if txn_detail:
        if amount < txn_detail.min_amount:
            raise ValueError(f"Amount below minimum {txn_detail.min_amount}")
        if txn_detail.max_amount and amount > txn_detail.max_amount:
            raise ValueError(f"Amount exceeds maximum {txn_detail.max_amount}")

    # 4. Generate order reference
    import time
    mem_ord_ref_id = f"{member_id}-{int(time.time())}"

    # 5. Create order
    order = Order.objects.create(
        mem_ord_ref_id=mem_ord_ref_id,
        member=member,
        investor=ucc,
        type='p',  # Purchase
        src=payment_mode,
        scheme=scheme_code,
        amount=amount,
        cur='INR',
        is_units=False,
        all_units=False,
        is_fresh=True,
        phys_or_demat='p',
        is_nomination_opted=False,
        kyc_passed=True,
        status='received',
        **kwargs
    )

    # 6. Create member details
    OrderMemberDetails.objects.create(
        order=order,
        euin=member.euin,
        euin_flag=member.euin_flag,
        broker_code=member.broker_code
    )

    # 7. Create primary holder contact
    primary_holder = ucc.holders.get(holder_rank='1')
    OrderHolder.objects.create(
        order=order,
        holder_rank='1',
        email=primary_holder.contact.email_address,
        mobnum=primary_holder.contact.contact_number
    )

    # 8. Create history entry
    OrderHistory.objects.create(
        order=order,
        event_status='received',
        msg='Order received successfully',
        when=timezone.now(),
        user='system'
    )

    return order

# Usage
order = place_purchase_order(
    member_id='MEM001',
    client_code='CLI123456',
    scheme_code='BSE_SCHEME_001',
    amount=Decimal('10000.00'),
    payment_mode='lumpsum',
    email='john@example.com',
    mobnum='+919876543210'
)
```

### 10.3 Register SIP with Mandate

```python
@transaction.atomic
def register_sip_with_mandate(
    member_id,
    client_code,
    scheme_code,
    amount,
    start_date,
    installments,
    frequency='m',
    txn_date=5,
    mandate_id=None,
    **kwargs
):
    """
    Register SIP and link to mandate

    Args:
        member_id: Member identifier
        client_code: UCC client code
        scheme_code: BSE scheme code
        amount: SIP amount per installment
        start_date: SIP start date
        installments: Number of installments
        frequency: m/w/d/q/h/y
        txn_date: Date of month (1-31) or weekday (1-5)
        mandate_id: Mandate ID to link
        **kwargs: Additional SxP fields

    Returns:
        Tuple (SxP, Mandate, MandateSxPLink)
    """
    # 1. Validate entities
    member = Member.objects.get(member_id=member_id)
    ucc = UCC.objects.get(member=member, client_code=client_code)

    from apps.masters_app.models import Scheme
    scheme = Scheme.objects.get(
        scheme_bse_code=scheme_code,
        sip_flag=True,
        is_active=True
    )

    # 2. Get or create mandate
    if mandate_id:
        mandate = Mandate.objects.get(
            id=mandate_id,
            member=member,
            ucc=ucc,
            status='A',  # Active
            is_active=True
        )
    else:
        # Create new mandate
        mandate_bank = MandateBankAccount.objects.create(
            ifsc_code=kwargs['bank_ifsc'],
            account_number=kwargs['bank_account'],
            account_type='SA',
            account_holder_name=kwargs['account_holder_name'],
            branch_name=kwargs['branch_name']
        )

        mandate = Mandate.objects.create(
            member=member,
            ucc=ucc,
            mandate_type='X',  # NACH
            mandate_mode='ACH',
            request_type='REGISTRATION',
            frequency='AS AND WHEN PRESENTED',
            debit_type='Maximum',
            amount=amount * Decimal('1.1'),  # 10% buffer
            registration_date=date.today(),
            start_date=start_date,
            valid_till=date(2030, 12, 31),
            investor_bank_account=mandate_bank,
            status='A',
            is_active=True
        )

    # 3. Validate mandate amount
    if mandate.amount < amount:
        raise ValueError(f"Mandate amount {mandate.amount} is less than SIP amount {amount}")

    # 4. Generate SxP reference
    import time
    mem_sxp_ref_id = f"SIP-{member_id}-{int(time.time())}"

    # 5. Create SxP
    sxp = SxP.objects.create(
        mem_sxp_ref_id=mem_sxp_ref_id,
        sxp_type='SIP',
        member=member,
        investor=ucc,
        src_scheme=scheme_code,
        amount=amount,
        is_fresh=True,
        phys_or_demat='p',
        start_date=start_date,
        ninstallments=installments,
        freq=frequency,
        txn_date=txn_date,
        exch_mandate_id=mandate.exch_mandate_id,
        is_nomination_opted=False,
        kyc_passed=True,
        status='reg',
        **kwargs
    )

    # 6. Link mandate to SxP
    link = MandateSxPLink.objects.create(
        mandate=mandate,
        sxp_registration=sxp,
        is_active=True
    )

    # 7. Create SxP member details
    SxPMemberDetails.objects.create(
        sxp=sxp,
        euin=member.euin,
        euin_flag=member.euin_flag,
        broker_code=member.broker_code
    )

    # 8. Update mandate audit trail
    MandateAuditTrail.objects.create(
        mandate=mandate,
        event_status='sxp_linked',
        message=f'SIP {sxp.reg_no} linked to mandate',
        user='system',
        metadata={'sxp_id': str(sxp.id)}
    )

    return sxp, mandate, link

# Usage
sxp, mandate, link = register_sip_with_mandate(
    member_id='MEM001',
    client_code='CLI123456',
    scheme_code='BSE_SCHEME_001',
    amount=Decimal('5000.00'),
    start_date=date(2025, 11, 1),
    installments=12,
    frequency='m',
    txn_date=5,
    email='john@example.com',
    mobnum='+919876543210',
    # Bank details for new mandate
    bank_ifsc='SBIN0001234',
    bank_account='1234567890',
    account_holder_name='John Sharma',
    branch_name='Mumbai Main'
)
```

### 10.4 Match Payment to Order

```python
@transaction.atomic
def match_payment_to_order(
    payment_ref_id,
    agency_code,
    bank_txn_ref,
    amount,
    order_id=None,
    auto_match=True
):
    """
    Match payment aggregator MIS to order

    Args:
        payment_ref_id: Payment reference ID
        agency_code: Agency code (RZP, ICI, etc.)
        bank_txn_ref: Bank UTR/reference
        amount: Payment amount
        order_id: Specific order ID (if known)
        auto_match: Auto-match if True

    Returns:
        OrderPaymentMapping instance or None
    """
    # 1. Find PA MIS record
    try:
        pa_mis = PaymentAggregatorMIS.objects.get(
            payment_ref_id=payment_ref_id,
            agency_code=agency_code,
            bank_txn_ref=bank_txn_ref
        )
    except PaymentAggregatorMIS.DoesNotExist:
        # Create new PA MIS record
        raise ValueError("PA MIS record not found. Please upload MIS first.")

    # 2. Find matching order
    if order_id:
        # Explicit order ID provided
        order = Order.objects.get(id=order_id)
    elif pa_mis.exch_order_num:
        # Order number in MIS
        order = Order.objects.get(exch_order_id=pa_mis.exch_order_num)
    elif auto_match:
        # Auto-match by UCC, amount, and unmatched status
        potential_orders = Order.objects.filter(
            investor=pa_mis.ucc,
            amount=amount,
            status='match_pending',
            payment_ref_id__isnull=True
        ).order_by('created_at')

        if potential_orders.count() == 0:
            return None  # No match found
        elif potential_orders.count() > 1:
            return None  # Multiple matches - manual review needed
        else:
            order = potential_orders.first()
    else:
        return None  # No auto-match

    # 3. Validate match
    if order.amount != amount:
        # Partial match
        is_full_match = False
        is_partial_match = True
        matched_amount = min(order.amount, amount)
    else:
        # Full match
        is_full_match = True
        is_partial_match = False
        matched_amount = amount

    # 4. Create payment mapping
    mapping = OrderPaymentMapping.objects.create(
        order=order,
        pa_mis=pa_mis,
        matched_amount=matched_amount,
        is_full_match=is_full_match,
        is_partial_match=is_partial_match
    )

    # 5. Update order
    order.payment_ref_id = payment_ref_id
    order.bank_rcpt_id = bank_txn_ref
    order.pa_matched_at = timezone.now()
    order.matched_pa_ids = pa_mis.id
    order.status = 'matched'
    order.save()

    # 6. Update PA MIS
    pa_mis.status = 'A'  # Accepted
    pa_mis.processed_at = timezone.now()
    pa_mis.save()

    # 7. Create history
    OrderHistory.objects.create(
        order=order,
        event_status='matched',
        msg=f'Payment matched - {payment_ref_id} - {bank_txn_ref}',
        when=timezone.now(),
        user='system'
    )

    return mapping

# Usage
mapping = match_payment_to_order(
    payment_ref_id='RZP_123456',
    agency_code='RZP',
    bank_txn_ref='UTR123456789',
    amount=Decimal('10000.00'),
    auto_match=True
)
```

### 10.5 Execute SIP Installment

```python
@transaction.atomic
def execute_sip_installment(sxp_id):
    """
    Execute single SIP installment (generate order)

    Args:
        sxp_id: SxP identifier

    Returns:
        Order instance
    """
    # 1. Get SxP
    sxp = SxP.objects.select_related(
        'member', 'investor'
    ).get(id=sxp_id)

    # 2. Validate SxP status
    if sxp.status != 'active':
        raise ValueError(f"SxP is not active: {sxp.status}")

    # 3. Check if due
    if sxp.next_due_date and sxp.next_due_date.date() > date.today():
        raise ValueError(f"SIP not due until {sxp.next_due_date.date()}")

    # 4. Check if paused
    if sxp.paused_till and sxp.paused_till >= date.today():
        raise ValueError(f"SIP is paused until {sxp.paused_till}")

    # 5. Get linked mandate
    try:
        mandate_link = sxp.sxp_links.get(is_active=True)
        mandate = mandate_link.mandate
    except MandateSxPLink.DoesNotExist:
        raise ValueError("No active mandate linked to SIP")

    # 6. Validate mandate
    if not mandate.can_be_linked_to_sxp():
        raise ValueError("Mandate is not in active state")

    # 7. Generate order reference
    import time
    mem_ord_ref_id = f"{sxp.mem_sxp_ref_id}-{int(time.time())}"

    # 8. Create order
    order = Order.objects.create(
        mem_ord_ref_id=mem_ord_ref_id,
        member=sxp.member,
        investor=sxp.investor,
        type='p',  # Purchase
        src='sip',
        reg_no=sxp.reg_no,
        scheme=sxp.src_scheme,
        amount=sxp.amount,
        cur=sxp.cur,
        is_units=sxp.is_units,
        all_units=sxp.all_units,
        folio=sxp.src_folio,
        is_fresh=sxp.is_fresh,
        phys_or_demat=sxp.phys_or_demat,
        payment_ref_id=sxp.payment_ref_id,
        exch_mandate_id=mandate.exch_mandate_id,
        depository_acct=sxp.depository_acct,
        email=sxp.email,
        mobnum=sxp.mobnum,
        kyc_passed=sxp.kyc_passed,
        is_nomination_opted=sxp.is_nomination_opted,
        nomination_auth_mode=sxp.nomination_auth_mode,
        status='received'
    )

    # 9. Create order source info
    OrderSourceInfo.objects.create(
        order=order,
        sip_rgdt=sxp.reg_no,
        sip_fq=sxp.freq,
        sip_st_dt=str(sxp.start_date),
        sip_end_dt=str(sxp.end_date) if sxp.end_date else ''
    )

    # 10. Create order member details
    sxp_mem_details = sxp.mem_details
    OrderMemberDetails.objects.create(
        order=order,
        euin=sxp_mem_details.euin,
        euin_flag=sxp_mem_details.euin_flag,
        broker_code=sxp_mem_details.broker_code,
        sub_br_code=sxp_mem_details.sub_br_code,
        sub_br_arn=sxp_mem_details.sub_br_arn
    )

    # 11. Create order history
    OrderHistory.objects.create(
        order=order,
        event_status='sxp_order_triggered',
        msg=f'SIP order triggered for {sxp.reg_no}',
        when=timezone.now(),
        user='system'
    )

    # 12. Create SxP history
    SxPHistory.objects.create(
        sxp=sxp,
        order_id=order.id,
        mem_ord_ref_id=order.mem_ord_ref_id,
        txn_type='SIP',
        amount=sxp.amount,
        cur=sxp.cur,
        is_units=sxp.is_units,
        all_units=sxp.all_units,
        src_scheme=sxp.src_scheme,
        folio=sxp.src_folio,
        date=date.today(),
        payment_ref_id=sxp.payment_ref_id,
        phys_or_demat=sxp.phys_or_demat,
        status='triggered',
        member=sxp.member.member_id,
        ucc=sxp.investor.client_code,
        regst_no=sxp.reg_no
    )

    # 13. Update SxP
    sxp.n_installment_paid += 1
    sxp.previous_paid_date = timezone.now()

    # Calculate next due date
    from dateutil.relativedelta import relativedelta
    if sxp.freq == 'm':  # Monthly
        sxp.next_due_date = timezone.now() + relativedelta(months=1)
    elif sxp.freq == 'w':  # Weekly
        sxp.next_due_date = timezone.now() + relativedelta(weeks=1)
    elif sxp.freq == 'd':  # Daily
        sxp.next_due_date = timezone.now() + relativedelta(days=1)
    elif sxp.freq == 'q':  # Quarterly
        sxp.next_due_date = timezone.now() + relativedelta(months=3)
    elif sxp.freq == 'h':  # Half Yearly
        sxp.next_due_date = timezone.now() + relativedelta(months=6)
    elif sxp.freq == 'y':  # Yearly
        sxp.next_due_date = timezone.now() + relativedelta(years=1)

    # Check if matured
    if sxp.ninstallments and sxp.n_installment_paid >= sxp.ninstallments:
        sxp.status = 'matured'

    sxp.save()

    return order

# Usage
order = execute_sip_installment(sxp_id=sxp.id)
```

---

## Summary

This documentation provides a complete reference for developers working on the SimpleMF project. Key takeaways:

1. **UCC Management is the core** - All transactions revolve around UCC (investor accounts)
2. **Reusable entities** - Person, Contact, Address, Identifier are shared across contexts
3. **Complete audit trails** - History/AuditTrail models track all changes
4. **Transaction atomicity** - Use `@transaction.atomic` for multi-model operations
5. **Validation at model level** - Implement `clean()` and call `full_clean()` before `save()`
6. **Query optimization** - Use `select_related`, `prefetch_related`, and custom managers
7. **Clear relationships** - Follow the entity hierarchy and relationship patterns
8. **BSE StARMF compliance** - All models implement BSE API specifications

For any questions or clarifications, refer to:
- BSE StARMF v2 API documentation
- Django documentation: https://docs.djangoproject.com/
- Project codebase: `apps/*/models.py`

---

**Document Version:** 1.0
**Last Updated:** 2025-10-13
**Author:** Development Team
**Status:** Complete
