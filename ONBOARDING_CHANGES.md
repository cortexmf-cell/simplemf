# UCC Smart Onboarding - Implementation Summary

## Changes Made

### 1. Smart Onboarding Landing Page (`/ucc/smart-onboarding/`)
**File**: `apps/ucc_management/templates/ucc_management/smart_onboarding.html`

**Changes**:
- Converted to an informational page (non-assumed)
- Shows what documents and information are needed for onboarding
- Separate information panels for Indian Resident vs NRI investors
- Lists all required fields based on NRI and Indian Validations document
- Clearly indicates what will be auto-calculated
- Redirects to Step 1 after user selects investor type

**Features**:
- Visual card selection for Indian vs NRI
- Detailed requirements breakdown:
  - Personal Information
  - Contact Details  
  - Bank Account (with appropriate types per journey)
  - KYC & FATCA requirements
- Auto-calculation indicators

### 2. Updated SmartOnboardingView
**File**: `apps/ucc_management/views.py`

**Changes**:
- POST handler now sets up default member and investor journey in session
- Redirects to Step 1 with proper context
- Creates SIMPLEMF_DIRECT member for direct investors

### 3. Validation Rules Implementation
All forms now follow the NRI and Indian Validations document:

#### Step 1 - Basic Account Details:
- Tax Status: Auto-set based on journey (Indian=01, NRI=21/24)
- Payment Mode: Default to Direct Credit (02)
- Nomination: Default opted out with OTP authentication mode
- Hidden fields: onboarding (Z-Paperless), parent_client_code (null)

#### Step 2 - Holder Information:
- PAN: Mandatory user input
- Age validation: Must be 18+
- Country code: Default +91 for Indian, user input for NRI
- Foreign address: Required for NRI, hidden for Indian
- KYC Type: Default K (KRA Compliant)

#### Step 3 - Bank Account:
- Account types filtered by journey:
  - Indian: SB (Savings), CB (Current)
  - NRI: NE (NRE), NO (NRO)
- IFSC validation
- Optional document upload

#### Step 4 - Depository:
- Only shown if is_client_demat is true
- Optional step
- Links to bank account

#### Step 5 - Nomination:
- Only shown if is_nomination_opted is true
- **NEW: "Reuse My Details" buttons**
- Auto-fill nominee address/contact from holder
- Guardian fields auto-show when nominee is minor (<18)
- Percentage validation (total must equal 100%)

### 4. "Reuse" Button Functionality
**File**: `apps/ucc_management/templates/ucc_management/ucc_create_step5.html`

**New Features**:
- "Reuse My Email" button - auto-fills nominee email with holder's email
- "Reuse My Phone" button - auto-fills nominee phone with holder's phone  
- "Reuse My Address" button - auto-fills all nominee address fields with holder's address
- Holder details stored in session during Step 2 for reuse

**Implementation**:
- Session storage of holder contact/address in `ucc_create_step2` view
- JavaScript event handlers for reuse buttons
- Visual feedback with success color scheme

### 5. Auto-Calculation Features

The following fields are now auto-calculated per validation rules:

**Auto-Set/Hidden**:
- `tax_code` = `tax_status` (same value)
- `client_code` = Generated (20-digit alphanumeric)
- `onboarding` = Z (Paperless)
- `parent_client_code` = null/blank
- `partner_id` = 'SimpleMF'
- `auth_mode` = B (Both)
- `contact_type` = PR (Primary)
- `whose_contact_number` = SE (Self) 
- `whose_email_address` = SE (Self)
- `is_pan_exempt` = FALSE
- `holder_rank` = 1 (Primary)

**Defaults (User can change)**:
- `rdmp_idcw_pay_mode` = 02 (Direct Credit)
- `comm_mode` = Email
- `nomination_auth_mode` = O (OTP)
- `kyc_type` = K (KRA Compliant)
- `country_code` = +91 (for Indian), user input for NRI
- `country` = IND (for Indian address)

**Conditional Auto-Calculation**:
- `is_minor` = Auto-calculated from nominee DOB
- `bank_name` = Can be auto-populated from IFSC
- Guardian fields = Only shown if nominee is minor
- Foreign address = Only for NRI investors

### 6. Field Validations Applied

Based on NRI and Indian Validations document:

**Length Validations**:
- Name fields: 2-70 characters combined
- Email: 10-200 characters
- Address lines: 10-120 characters
- PAN: Exactly 10 characters (AAAAA9999A format)
- IFSC: 11 characters
- Bank account: 9-20 digits
- Postal code: 6 digits (India)

**Type Validations**:
- Age: Must be 18+ for primary holder
- Tax Status: Filtered by journey (Indian vs NRI)
- Bank Account Type: Filtered by journey
- Occupation: Required user selection
- Nomination percentage: 1-100, total must equal 100%

**Journey-Specific Validations**:
- Indian: Foreign address not required
- NRI: Foreign address mandatory
- Indian: Account types SB/CB only
- NRI: Account types NE/NO only

## User Flow

1. User visits `/ucc/smart-onboarding/`
2. Selects investor type (Indian or NRI)
3. Sees detailed requirements list for their type
4. Clicks "Start Onboarding" button
5. System sets up session with default member and investor journey
6. Redirects to Step 1 with appropriate fields/validations
7. Each step follows validation rules from the document
8. Optional fields have "Reuse" buttons where applicable
9. System auto-calculates all specified fields
10. Final review and submit

## Testing

To test the implementation:
1. Visit: http://127.0.0.1:8000/ucc/smart-onboarding/
2. Select investor type
3. Review requirements
4. Click start button
5. Complete steps with validations
6. Test "Reuse" buttons in nomination step

## Files Modified

1. `apps/ucc_management/templates/ucc_management/smart_onboarding.html` - Complete rewrite
2. `apps/ucc_management/views.py` - Updated SmartOnboardingView and ucc_create_step2
3. `apps/ucc_management/templates/ucc_management/ucc_create_step5.html` - Added reuse buttons
4. `apps/ucc_management/forms.py` - Existing validations maintained

## Validation Rules Source

All validations implemented according to:
`apps/ucc_management/NRI and Indian Validations` (text file)

