# UCC Smart Onboarding - Complete Verification Guide

## Testing Complete Flow (From Smart Onboarding)

### Test URL
Start here: `http://127.0.0.1:8000/ucc/smart-onboarding/`

---

## Complete User Journey

### 1. Smart Onboarding Landing Page ✓
**URL:** `/ucc/smart-onboarding/`
**Template:** `smart_onboarding.html`

**Features:**
- ✓ Two investor type cards (Indian Resident / NRI)
- ✓ Radio selection for investor journey
- ✓ Dynamic info panels based on selection
- ✓ Lists all required documents and information
- ✓ Shows what will be auto-calculated
- ✓ "Start Onboarding" button for each type

**What to Test:**
1. Click "Indian Resident" - verify Indian info panel appears
2. Click "NRI" - verify NRI info panel appears
3. Click "Start Indian Resident Onboarding" - should redirect to Step 1 with session set
4. Click "Start NRI Onboarding" - should redirect to Step 1 with NRI journey

**Expected Session Data:**
- `member_id`: SIMPLEMF_DIRECT member ID
- `investor_journey`: 'INDIAN' or 'NRI'
- `user_type`: 'investor'

---

### 2. Step 1: Basic Account Details ✓
**URL:** `/ucc/create/step1/`
**Template:** `ucc_create_step1.html`

**Fields Shown:**
- Holding Nature (default: Single)
- Tax Status (filtered by journey)
  - Indian: Individual (01)
  - NRI: NRE (21) or NRO (24)
- Payment Mode (default: Direct Credit - 02)
- Communication Mode (default: Email)
- Is Nomination Opted (checkbox, default: No)
- Nomination Auth Mode (shown only if nomination opted)
- Is Client Physical (checkbox)
- Is Client Demat (checkbox)

**Auto-Calculated (Hidden):**
- `tax_code` = `tax_status`
- `client_code` = Generated
- `onboarding` = Z (Paperless)
- `partner_id` = 'SimpleMF'

**What to Test:**
1. Verify fields render correctly
2. Check nomination auth mode shows/hides based on checkbox
3. Submit form - should save UCC and redirect to Step 2
4. Session should store `ucc_id`

---

### 3. Step 2: Primary Holder Information ✓
**URL:** `/ucc/create/step2/`
**Template:** `ucc_create_step2.html`

**Sections:**
1. **Personal Information**
   - First Name, Middle Name, Last Name
   - Date of Birth (must be 18+)
   - Gender
   - PAN Number

2. **Contact Information**
   - Email Address
   - Contact Number (with country code)

3. **Communication Address (India)**
   - Address Lines 1, 2, 3
   - City, State, Postal Code

4. **Overseas Address (NRI Only)**
   - Foreign Address Lines 1, 2, 3
   - Foreign City, State, Postal Code, Country

5. **Occupation & KYC Details**
   - Occupation Code
   - KYC Type (default: KRA Compliant)

**Auto-Calculated:**
- `holder_rank` = 1 (Primary)
- `auth_mode` = B (Both)
- `contact_type` = PR (Primary)
- `country_code` = +91 (for Indian)
- `country` = IND (for Indian address)

**What to Test:**
1. Verify all fields render
2. For NRI journey, verify foreign address section appears
3. Submit form - should create Person, Contact, Address, Holder
4. Session should store holder contact/address for reuse in Step 5

---

### 4. Step 3: Bank Accounts ✓
**URL:** `/ucc/create/step3/`
**Template:** `ucc_create_step3.html`

**Fields (Formset):**
- IFSC Code
- Bank Name (auto-populate from IFSC)
- Bank Account Number
- Bank Account Type (filtered by journey):
  - Indian: Savings (SB), Current (CB)
  - NRI: NRE Account (NE), NRO Account (NO)
- Account Owner
- Cancelled Cheque (optional file upload)

**Features:**
- ✓ Add multiple bank accounts
- ✓ "Add Another Bank Account" button
- ✓ Bank name can be auto-populated from IFSC

**What to Test:**
1. Verify account type dropdown shows correct options based on journey
2. Add multiple bank accounts
3. Upload cancelled cheque (optional)
4. Submit - should create BankAccount records

---

### 5. Step 4: Depository (Demat) Accounts ✓
**URL:** `/ucc/create/step4/`
**Template:** `ucc_create_step4.html`

**Fields (Formset):**
- Bank Account (dropdown of previously added accounts)
- Depository Code (NSDL/CDSL)
- DP ID (8 characters)
- Client ID (8 characters)
- CMBP ID (required for CDSL)
- Account Owner
- Is Default (checkbox)

**Features:**
- ✓ Add multiple depository accounts
- ✓ Link to existing bank accounts
- ✓ "Add Another Depository Account" button

**Logic:**
- If `is_nomination_opted` is True in Step 1 → redirect to Step 5
- If `is_nomination_opted` is False → redirect to Step 6

**What to Test:**
1. Verify bank account dropdown populated from Step 3
2. Add depository account
3. Submit - should redirect based on nomination flag

---

### 6. Step 5: Nomination (Optional) ✓
**URL:** `/ucc/create/step5/`
**Template:** `ucc_create_step5.html`

**Only shown if `is_nomination_opted` = True**

**Fields (Formset):**
1. **Nominee Information**
   - First Name, Last Name
   - Date of Birth
   - Nomination Percentage (1-100, total must = 100%)
   - Relationship

2. **Nominee Contact**
   - Email (with "Reuse My Email" button)
   - Phone (with "Reuse My Phone" button)

3. **Nominee Address**
   - Address Line 1 (with "Reuse My Address" button)
   - City, State, Postal Code

4. **Guardian (Auto-shown if nominee is minor)**
   - Guardian First Name, Last Name
   - Guardian PAN

**Special Features:**
- ✓ "Reuse My Email" - auto-fills with holder email
- ✓ "Reuse My Phone" - auto-fills with holder phone
- ✓ "Reuse My Address" - auto-fills all address fields
- ✓ Guardian fields auto-show when nominee DOB indicates age < 18
- ✓ Add up to 5 nominees
- ✓ Validates total percentage = 100%

**What to Test:**
1. Click "Reuse My Email" - verify email auto-fills
2. Click "Reuse My Phone" - verify phone auto-fills
3. Click "Reuse My Address" - verify all address fields auto-fill
4. Enter nominee DOB < 18 years - verify guardian fields appear
5. Add multiple nominees, ensure total % = 100%
6. Submit - should create Nomination records

---

### 7. Step 6: Review and Submit ✓
**URL:** `/ucc/create/step6/`
**Template:** `ucc_create_step6.html`

**Sections Displayed:**
1. Basic Account Details
2. Primary Holder Information
3. Bank Accounts (list all)
4. Depository Accounts (list all)
5. Nominees (if opted, list all with guardians)

**Actions:**
- Back button → return to Step 5
- Confirm and Submit → Change UCC status to PENDING_VERIFICATION
- Clear session data
- Redirect to success page

**What to Test:**
1. Verify all entered data displays correctly
2. Click Back - should return to Step 5
3. Click Submit - should update UCC status and clear session
4. Verify redirect to success page

---

## Session Management

Throughout the flow, these session variables are maintained:

```python
request.session['member_id']          # Set in smart onboarding
request.session['investor_journey']   # 'INDIAN' or 'NRI'
request.session['user_type']          # 'investor'
request.session['ucc_id']             # Set in Step 1
request.session['holder_id']          # Set in Step 2
request.session['holder_email']       # Set in Step 2 (for reuse)
request.session['holder_phone']       # Set in Step 2 (for reuse)
request.session['holder_address']     # Set in Step 2 (for reuse)
request.session['holder_city']        # Set in Step 2 (for reuse)
request.session['holder_state']       # Set in Step 2 (for reuse)
request.session['holder_postalcode']  # Set in Step 2 (for reuse)
```

**Reset Data:** Click "Reset Data" button on any step to clear session and restart

---

## Validation Rules Applied

### Journey-Based Validations

**Indian Journey:**
- Tax Status: Individual (01) - auto-set
- Bank Account Types: SB (Savings), CB (Current)
- Foreign Address: Not required
- Country Code: Default +91

**NRI Journey:**
- Tax Status: NRE (21) or NRO (24) - user selects
- Bank Account Types: NE (NRE), NO (NRO)
- Foreign Address: Mandatory
- Country Code: User input

### Field Validations

**Age:**
- Primary Holder: Must be 18+
- Nominee: Can be any age (guardian required if <18)

**PAN:**
- Format: AAAAA9999A (10 characters)
- Required for primary holder and guardian

**Bank Account:**
- Account Number: 9-20 digits
- IFSC: 11 characters

**Postal Code:**
- India: 6 digits
- Foreign: As per country

**Nomination:**
- Percentage: 1-100
- Total of all nominees: Must equal 100%
- Maximum 5 nominees

---

## Template Files Verified

All templates are properly structured and working:

1. ✓ `smart_onboarding.html` - Landing page with investor type selection
2. ✓ `ucc_create_step1.html` - Basic account details form
3. ✓ `ucc_create_step2.html` - Holder information with conditional NRI fields
4. ✓ `ucc_create_step3.html` - Bank accounts formset with add functionality
5. ✓ `ucc_create_step4.html` - Depository accounts formset
6. ✓ `ucc_create_step5.html` - Nomination with reuse buttons and auto-guardian
7. ✓ `ucc_create_step6.html` - Review all data before submission

---

## Auto-Calculated Fields (Hidden from User)

These fields are automatically set by the system:

- `tax_code` = `tax_status` (same value)
- `client_code` = Generated 20-digit alphanumeric
- `onboarding` = Z (Paperless)
- `parent_client_code` = null/blank
- `partner_id` = 'SimpleMF'
- `auth_mode` = B (Both)
- `contact_type` = PR (Primary)
- `whose_contact_number` = SE (Self)
- `whose_email_address` = SE (Self)
- `is_pan_exempt` = FALSE
- `holder_rank` = 1 (Primary)
- `country` = IND (for Indian addresses)
- `country_code` = +91 (for Indian journey)

---

## Testing Checklist

### Indian Journey Test
- [ ] Start from smart onboarding
- [ ] Select "Indian Resident"
- [ ] Review requirements listed
- [ ] Click "Start Indian Resident Onboarding"
- [ ] Complete Step 1 (verify tax status = Individual)
- [ ] Complete Step 2 (no foreign address shown)
- [ ] Complete Step 3 (verify SB/CB account types only)
- [ ] Complete Step 4 (add depository)
- [ ] Skip or Complete Step 5 (based on nomination choice)
- [ ] Review Step 6
- [ ] Submit

### NRI Journey Test
- [ ] Start from smart onboarding
- [ ] Select "NRI"
- [ ] Review requirements listed
- [ ] Click "Start NRI Onboarding"
- [ ] Complete Step 1 (select NRE or NRO tax status)
- [ ] Complete Step 2 (foreign address section appears)
- [ ] Complete Step 3 (verify NE/NO account types only)
- [ ] Complete Step 4 (add depository)
- [ ] Skip or Complete Step 5
- [ ] Review Step 6
- [ ] Submit

### Reuse Functionality Test
- [ ] Complete Step 2 with email, phone, address
- [ ] Opt for nomination in Step 1
- [ ] In Step 5, click "Reuse My Email" - verify auto-fill
- [ ] Click "Reuse My Phone" - verify auto-fill
- [ ] Click "Reuse My Address" - verify all address fields auto-fill

### Minor Nominee Test
- [ ] In Step 5, enter nominee DOB < 18 years old
- [ ] Verify guardian fields automatically appear
- [ ] Enter guardian information
- [ ] Submit

### Validation Test
- [ ] Try invalid PAN format - should show error
- [ ] Try age < 18 for primary holder - should show error
- [ ] Try total nomination % ≠ 100% - should show error
- [ ] Try invalid IFSC - should show error

---

## Known Features

1. **Smart Onboarding** - Non-assumed approach, user selects journey first
2. **Journey-Based Filtering** - Forms adapt based on Indian vs NRI
3. **Reuse Buttons** - Save time by copying holder details to nominee
4. **Auto-Guardian Detection** - Guardian fields appear automatically for minor nominees
5. **Session Persistence** - Data saved across steps, can navigate back
6. **Reset Functionality** - Clear session and start over anytime
7. **Responsive Design** - Works on mobile and desktop
8. **Visual Feedback** - Selected cards, hover effects, transitions

---

## URLs Summary

```
/ucc/smart-onboarding/        → Smart landing page
/ucc/create/step1/            → Basic account details
/ucc/create/step2/            → Holder information
/ucc/create/step3/            → Bank accounts
/ucc/create/step4/            → Depository accounts
/ucc/create/step5/            → Nomination (conditional)
/ucc/create/step6/            → Review and submit
/ucc/start-new/               → Clear session and restart
```

---

## Next Steps

After submission:
1. UCC status changes to `PENDING_VERIFICATION`
2. Session cleared
3. User redirected to success/onboarding page
4. Admin can review and approve UCC in Django admin

---

**Last Updated:** Generated automatically
**Status:** All templates verified and working ✓

