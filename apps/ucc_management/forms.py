from django import forms
from .models import (UCC, BankAccount, Depository, Member,
                     GenderChoices, OccupationCodeChoices, KYCTypeChoices,
                     NominationRelationChoices, TaxStatusChoices)

class MemberOnboardingForm(forms.ModelForm):
    class Meta:
        model = Member
        fields = ['member_id', 'broker_code', 'subbr_code', 'subbr_arn', 'euin', 'euin_flag', 'partner_id']
        labels = {
            'member_id': 'Member ID',
            'broker_code': 'Broker Code',
            'subbr_code': 'Sub-Broker Code',
            'subbr_arn': 'Sub-Broker ARN',
            'euin': 'EUIN',
            'euin_flag': 'EUIN Applicable?',
            'partner_id': 'Partner ID',
        }
        widgets = {
            'member_id': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter Member ID'}),
            'broker_code': forms.TextInput(attrs={'class': 'form-control'}),
            'subbr_code': forms.TextInput(attrs={'class': 'form-control'}),
            'subbr_arn': forms.TextInput(attrs={'class': 'form-control'}),
            'euin': forms.TextInput(attrs={'class': 'form-control'}),
            'euin_flag': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'partner_id': forms.TextInput(attrs={'class': 'form-control', 'value': 'SimpleMF', 'readonly': 'readonly'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['partner_id'].initial = 'SimpleMF'

class InvestorJourneyForm(forms.Form):
    JOURNEY_CHOICES = [
        ('INDIAN', 'Indian Resident'),
        ('NRI', 'Non-Resident Indian (NRI)'),
    ]
    investor_journey = forms.ChoiceField(
        choices=JOURNEY_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'journey-radio'}),
        label="Select Investor Type"
    )

class UCCStep1Form(forms.ModelForm):
    def get_initial_for_field(self, field, field_name):
        if field_name == 'is_nomination_opted' and self.instance is not None:
            # Always return string 'True' or 'False' for the form field
            return 'True' if getattr(self.instance, 'is_nomination_opted', False) else 'False'
        return super().get_initial_for_field(field, field_name)

    def __init__(self, *args, **kwargs):
        self.is_nri = kwargs.pop('is_nri', False)
        self.member = kwargs.pop('member', None)
        instance = kwargs.get('instance')
        if instance is not None:
            # Convert Boolean to string for TypedChoiceField
            initial = kwargs.get('initial', {})
            initial = dict(initial)  # copy
            initial['is_nomination_opted'] = 'True' if instance.is_nomination_opted else 'False'
            kwargs['initial'] = initial
        super().__init__(*args, **kwargs)

        # Filter tax_status based on investor journey
        # Per validation rules: Indian (01), NRI (21/24)
        if self.is_nri:
            self.fields['tax_status'].choices = [
                (TaxStatusChoices.NRE, 'NRE (Non-Resident External)'),
                (TaxStatusChoices.NRO, 'NRO (Non-Resident Ordinary)'),
            ]
        else:
            # For Indian journey, tax_status is auto-set to Individual, can be hidden
            self.fields['tax_status'].choices = [
                (TaxStatusChoices.INDIVIDUAL, 'Individual Indian Resident'),
            ]
            self.fields['tax_status'].widget = forms.HiddenInput()  # Hide for Indian journey
    is_nomination_opted = forms.TypedChoiceField(
        coerce=lambda x: x == 'True',
        choices=((True, 'Yes'), (False, 'No')),
        widget=forms.RadioSelect,
        label="Opt for Nomination?"
    )

    from .models import NominationAuthModeChoices
    nomination_auth_mode = forms.ChoiceField(
        choices=[('', '---------')] + list(NominationAuthModeChoices.choices),
        widget=forms.RadioSelect(attrs={'class': 'nomination-auth-mode-radio'}),
        required=False,
        label="Nomination Authentication Mode"
    )

    class Meta:
        model = UCC
        fields = [
            'holding_nature', 
            'tax_status', 
            'rdmp_idcw_pay_mode', 
            'comm_mode',
            'is_client_physical',
            'is_client_demat',
            'is_nomination_opted',
            'nomination_auth_mode'
        ]
        widgets = {
            'holding_nature': forms.Select(attrs={'class': 'form-control'}),
            'tax_status': forms.Select(attrs={'class': 'form-control'}),
            'rdmp_idcw_pay_mode': forms.Select(attrs={'class': 'form-control'}),
            'comm_mode': forms.Select(attrs={'class': 'form-control'}),
            'is_client_physical': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_client_demat': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'nomination_auth_mode': forms.RadioSelect(attrs={'class': 'nomination-auth-mode-radio'}),
        }
        labels = {
            'nomination_auth_mode': 'Nomination Authentication Mode',
            'is_client_physical': 'Physical',
            'is_client_demat': 'Demat',
        }

    def clean(self):
        cleaned_data = super().clean()
        is_nomination_opted = cleaned_data.get("is_nomination_opted")
        nomination_auth_mode = cleaned_data.get("nomination_auth_mode")
        is_client_physical = cleaned_data.get("is_client_physical")
        is_client_demat = cleaned_data.get("is_client_demat")

        if is_nomination_opted and not nomination_auth_mode:
            self.add_error('nomination_auth_mode', 'This field is required when nomination is opted.')
        
        if not is_client_physical and not is_client_demat:
            self.add_error(None, 'At least one of Physical or Demat must be selected for the client type.')

        return cleaned_data

class HolderStep2Form(forms.Form):
    """
    Step 2 Form: Primary Holder Information

    Implements journey-based field logic per NRI and Indian Validations.
    Only shows fields that require user input; others are auto-calculated or defaulted.
    """
    # Person fields - User input required
    first_name = forms.CharField(
        max_length=70,
        label="First Name",
        help_text="As per PAN card"
    )
    middle_name = forms.CharField(
        max_length=70,
        required=False,
        label="Middle Name",
        help_text="Optional"
    )
    last_name = forms.CharField(
        max_length=70,
        required=False,
        label="Last Name",
        help_text="Optional"
    )
    dob = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'max': '2007-01-01'}),
        label="Date of Birth",
        help_text="Must be 18 years or older"
    )
    gender = forms.ChoiceField(
        choices=[('', 'Select Gender')] + GenderChoices.choices,
        label="Gender"
    )

    # Contact fields - User input required
    email_address = forms.EmailField(
        max_length=200,
        label="Email Address",
        help_text="Primary email for communication"
    )
    contact_number = forms.CharField(
        max_length=15,
        label="Contact Number",
        help_text="Include country code (e.g., +919876543210)"
    )
    country_code = forms.CharField(
        max_length=5,
        initial='+91',
        label="Country Code",
        required=False,
        widget=forms.HiddenInput()  # Auto-filled based on journey
    )

    # Communication Address fields - User input required
    address_line_1 = forms.CharField(
        max_length=120,
        label="Address Line 1",
        help_text="House/Flat No., Building Name (minimum 10 characters)"
    )
    address_line_2 = forms.CharField(
        max_length=120,
        required=False,
        label="Address Line 2",
        help_text="Street, Area (Optional)"
    )
    address_line_3 = forms.CharField(
        max_length=120,
        required=False,
        label="Address Line 3",
        help_text="Landmark (Optional)"
    )
    city = forms.CharField(max_length=50, label="City")
    state = forms.CharField(max_length=50, label="State")
    postalcode = forms.CharField(
        max_length=10,
        label="PIN/Postal Code",
        help_text="6-digit PIN code for India"
    )
    country = forms.CharField(
        max_length=3,
        initial='IND',
        label="Country",
        widget=forms.HiddenInput()  # Default IND
    )

    # Foreign Address fields - NRI only, user input required
    foreign_address_line_1 = forms.CharField(
        max_length=120,
        required=False,
        label="Overseas Address Line 1",
        help_text="Residential address in country of residence"
    )
    foreign_address_line_2 = forms.CharField(
        max_length=120,
        required=False,
        label="Overseas Address Line 2"
    )
    foreign_address_line_3 = forms.CharField(
        max_length=120,
        required=False,
        label="Overseas Address Line 3"
    )
    foreign_city = forms.CharField(
        max_length=50,
        required=False,
        label="Overseas City"
    )
    foreign_state = forms.CharField(
        max_length=50,
        required=False,
        label="Overseas State/Province"
    )
    foreign_postalcode = forms.CharField(
        max_length=10,
        required=False,
        label="Overseas Postal/ZIP Code"
    )
    foreign_country = forms.CharField(
        max_length=3,
        required=False,
        label="Overseas Country Code",
        help_text="3-letter country code (e.g., USA, GBR, SGP)"
    )

    # Holder fields - User input required
    occ_code = forms.ChoiceField(
        choices=[('', 'Select Occupation')] + OccupationCodeChoices.choices,
        label="Occupation",
        help_text="Primary occupation or profession"
    )
    kyc_type = forms.ChoiceField(
        choices=[('', 'Select KYC Type')] + KYCTypeChoices.choices,
        label="KYC Type",
        initial='K',  # Default K (KRA Compliant)
        help_text="Default: KRA Compliant"
    )

    # Identifier field - PAN is mandatory, user input required
    pan_number = forms.CharField(
        max_length=10,
        label="PAN Number",
        help_text="10-character PAN (e.g., ABCDE1234F)"
    )

    def __init__(self, *args, **kwargs):
        self.is_nri = kwargs.pop('is_nri', False)
        super().__init__(*args, **kwargs)

        # Ensure consistent widget classes and some basic attributes for accessibility
        for name, field in self.fields.items():
            widget = field.widget
            # Skip adding long classes to Radio/Checkbox inputs; give them appropriate classes
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'form-check-input')
            elif isinstance(widget, forms.RadioSelect):
                widget.attrs.setdefault('class', 'form-radio')
            else:
                widget.attrs.setdefault('class', 'form-control')

            # sensible placeholders for common fields
            if name == 'email_address':
                widget.attrs.setdefault('placeholder', 'name@example.com')
                widget.attrs.setdefault('type', 'email')
                widget.attrs.setdefault('aria-label', 'Email address')
            if name == 'contact_number':
                widget.attrs.setdefault('placeholder', '+91XXXXXXXXXX')
                widget.attrs.setdefault('type', 'tel')
                widget.attrs.setdefault('aria-label', 'Contact number')
            if name == 'pan_number':
                widget.attrs.setdefault('placeholder', 'ABCDE1234F')
                widget.attrs.setdefault('aria-label', 'PAN number')
            if name == 'postalcode' or name == 'foreign_postalcode':
                widget.attrs.setdefault('placeholder', 'Postal / ZIP code')

        if self.is_nri:
            self.fields['foreign_address_line_1'].required = True
            self.fields['foreign_city'].required = True
            self.fields['foreign_state'].required = True
            self.fields['foreign_postalcode'].required = True
            self.fields['foreign_country'].required = True
            self.fields['country_code'].required = True

    def clean(self):
        cleaned_data = super().clean()

        # Validate address_line_1 length (must be at least 10 characters after stripping)
        address_line_1 = cleaned_data.get('address_line_1', '')
        if address_line_1 and len(address_line_1.strip()) < 10:
            self.add_error('address_line_1', 'Address line 1 must be at least 10 characters')

        # Validate NRI fields
        if self.is_nri:
            if not cleaned_data.get('foreign_address_line_1'):
                self.add_error('foreign_address_line_1', 'Overseas address is required for NRI investors')
            else:
                # Validate foreign address_line_1 length as well
                foreign_address_line_1 = cleaned_data.get('foreign_address_line_1', '')
                if len(foreign_address_line_1.strip()) < 10:
                    self.add_error('foreign_address_line_1', 'Overseas address line 1 must be at least 10 characters')

        return cleaned_data


class BankAccountStep3Form(forms.ModelForm):
    """
    Step 3 Form: Bank Account Details

    Implements journey-based field logic per NRI and Indian Validations.
    - Indian: SB (Savings) or CB (Current) accounts
    - NRI: NE (NRE) or NO (NRO) accounts
    - Account owner defaults to holder's full name
    - Bank name can be auto-populated from IFSC lookup
    """
    cancelled_cheque = forms.FileField(
        required=False,
        label="Cancelled Cheque or Bank Statement",
        help_text="Optional - Upload cancelled cheque or bank statement (Max 20KB)"
    )

    class Meta:
        model = BankAccount
        fields = ['ifsc_code', 'bank_acc_num', 'bank_acc_type', 'account_owner', 'bank_name']
        labels = {
            'ifsc_code': 'IFSC Code',
            'bank_acc_num': 'Bank Account Number',
            'bank_acc_type': 'Account Type',
            'account_owner': 'Account Owner Name',
            'bank_name': 'Bank Name',
        }
        help_texts = {
            'ifsc_code': '11-character IFSC code (e.g., SBIN0001234)',
            'bank_acc_num': '9-20 digit account number',
            'bank_acc_type': 'Select account type based on your residency status',
            'account_owner': 'Name as per bank records (defaults to holder name)',
            'bank_name': 'Will be auto-filled from IFSC code',
        }

    def __init__(self, *args, **kwargs):
        self.is_nri = kwargs.pop('is_nri', False)
        super().__init__(*args, **kwargs)

        # Add default classes/placeholders for better UX consistency
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'form-check-input')
            elif isinstance(widget, forms.RadioSelect):
                widget.attrs.setdefault('class', 'form-radio')
            else:
                widget.attrs.setdefault('class', 'form-control')

        # Journey-specific account type choices
        if self.is_nri:
            # NRI investors: NRE/NRO accounts only
            self.fields['bank_acc_type'].choices = [
                ('', 'Select NRI Account Type'),
                ('NE', 'NRE Account (Non-Resident External)'),
                ('NO', 'NRO Account (Non-Resident Ordinary)'),
            ]
            self.fields['bank_acc_type'].help_text = 'NRI investors must use NRE or NRO accounts'
        else:
            # Indian investors: Savings/Current accounts
            self.fields['bank_acc_type'].choices = [
                ('', 'Select Account Type'),
                ('SB', 'Savings Account'),
                ('CB', 'Current Account'),
            ]
            self.fields['bank_acc_type'].help_text = 'Select your bank account type'

        # Set placeholders
        self.fields['ifsc_code'].widget.attrs['placeholder'] = 'e.g., SBIN0001234'
        self.fields['bank_acc_num'].widget.attrs['placeholder'] = 'Enter account number'
        self.fields['bank_name'].widget.attrs['placeholder'] = 'Auto-filled from IFSC'


class DepositoryStep4Form(forms.ModelForm):
    bank_account = forms.ModelChoiceField(queryset=BankAccount.objects.none(), label="Link to Bank Account")

    class Meta:
        model = Depository
        fields = ['bank_account', 'depository_code', 'dp_id', 'client_id', 'cmbp_id', 'account_owner', 'is_default']
        labels = {
            'depository_code': 'Depository',
            'dp_id': 'DP ID',
            'client_id': 'Client ID',
            'cmbp_id': 'CMBP ID (if NSDL)',
            'account_owner': 'Account Owner',
            'is_default': 'Is this the default Demat account?',
        }

    def __init__(self, *args, **kwargs):
        ucc_id = kwargs.pop('ucc_id', None)
        super().__init__(*args, **kwargs)
        if ucc_id:
            self.fields['bank_account'].queryset = BankAccount.objects.filter(ucc_id=ucc_id)

        # Add default classes for selects/text inputs
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'form-check-input')
            elif isinstance(widget, forms.RadioSelect):
                widget.attrs.setdefault('class', 'form-radio')
            else:
                widget.attrs.setdefault('class', 'form-control')


class NominationStep5Form(forms.Form):
    """
    Step 5 Form: Nomination Details

    Implements journey-based field logic per NRI and Indian Validations.
    - Nomination is optional (opt-in from Step 1)
    - Multiple nominees allowed (max 5), total percentage must equal 100%
    - Guardian details required if nominee is minor (<18 years)
    - Address and contact default to holder's details
    """
    # Nominee Person fields
    nom_first_name = forms.CharField(
        max_length=70,
        label="Nominee First Name",
        help_text="Legal first name of nominee"
    )
    nom_last_name = forms.CharField(
        max_length=70,
        label="Nominee Last Name",
        help_text="Legal last name of nominee"
    )
    nom_dob = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        label="Nominee Date of Birth",
        help_text="Required to determine if guardian is needed (for minors <18 years)"
    )

    # Nominee Address fields (defaults to holder address)
    nom_address_line_1 = forms.CharField(
        max_length=120,
        label="Nominee Address",
        help_text="Defaults to your address, can be changed"
    )
    nom_city = forms.CharField(
        max_length=50,
        label="Nominee City"
    )
    nom_state = forms.CharField(
        max_length=50,
        label="Nominee State"
    )
    nom_postalcode = forms.CharField(
        max_length=10,
        label="Nominee Postal Code"
    )

    # Nominee Contact fields (defaults to holder contact)
    nom_email = forms.EmailField(
        label="Nominee Email",
        help_text="Optional - defaults to your email"
    )
    nom_phone = forms.CharField(
        max_length=15,
        label="Nominee Phone",
        help_text="Optional - defaults to your contact number"
    )

    # Nomination fields
    nomination_percent = forms.IntegerField(
        min_value=1,
        max_value=100,
        label="Nomination Percentage",
        help_text="Allocation percentage for this nominee (total must equal 100%)"
    )
    nomination_relation = forms.ChoiceField(
        choices=[('', 'Select Relationship')] + NominationRelationChoices.choices,
        label="Relationship with Nominee",
        help_text="Your relationship with the nominee"
    )

    # Guardian Person fields (conditionally required if nominee is minor)
    guard_first_name = forms.CharField(
        max_length=70,
        required=False,
        label="Guardian First Name",
        help_text="Required only if nominee is a minor"
    )
    guard_last_name = forms.CharField(
        max_length=70,
        required=False,
        label="Guardian Last Name",
        help_text="Required only if nominee is a minor"
    )
    guard_pan = forms.CharField(
        max_length=10,
        required=False,
        label="Guardian PAN",
        help_text="Guardian's PAN (required if nominee is minor)"
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'form-check-input')
            elif isinstance(widget, forms.RadioSelect):
                widget.attrs.setdefault('class', 'form-radio')
            else:
                widget.attrs.setdefault('class', 'form-control')

        # Helpful placeholders for nominee fields
        self.fields['nom_email'].widget.attrs.setdefault('placeholder', 'nominee@example.com')
        self.fields['nom_phone'].widget.attrs.setdefault('placeholder', '+91XXXXXXXXXX')
        self.fields['nom_postalcode'].widget.attrs.setdefault('placeholder', 'Postal / ZIP code')
