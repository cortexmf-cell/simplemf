from django import forms
from .models import UCC, Person, BankAccount, Depository, Nomination, GenderChoices, OccupationCodeChoices, KYCTypeChoices, NominationRelationChoices

class UCCStep1Form(forms.ModelForm):
    def get_initial_for_field(self, field, field_name):
        if field_name == 'is_nomination_opted' and self.instance is not None:
            # Always return string 'True' or 'False' for the form field
            return 'True' if getattr(self.instance, 'is_nomination_opted', False) else 'False'
        return super().get_initial_for_field(field, field_name)
    def __init__(self, *args, **kwargs):
        instance = kwargs.get('instance')
        if instance is not None:
            # Convert Boolean to string for TypedChoiceField
            initial = kwargs.get('initial', {})
            initial = dict(initial)  # copy
            initial['is_nomination_opted'] = 'True' if instance.is_nomination_opted else 'False'
            kwargs['initial'] = initial
        super().__init__(*args, **kwargs)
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
    # Person fields
    first_name = forms.CharField(max_length=70, label="First Name")
    middle_name = forms.CharField(max_length=70, required=False, label="Middle Name")
    last_name = forms.CharField(max_length=70, required=False, label="Last Name")
    dob = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), label="Date of Birth")
    gender = forms.ChoiceField(choices=[('', '---------')] + GenderChoices.choices, label="Gender")

    # Contact fields
    email_address = forms.EmailField(max_length=200, label="Email Address")
    contact_number = forms.CharField(max_length=15, label="Contact Number", help_text="Format: +91XXXXXXXXXX")

    # Address fields
    address_line_1 = forms.CharField(max_length=120, label="Address Line 1")
    address_line_2 = forms.CharField(max_length=120, required=False, label="Address Line 2")
    address_line_3 = forms.CharField(max_length=120, required=False, label="Address Line 3")
    city = forms.CharField(max_length=50, label="City")
    state = forms.CharField(max_length=50, label="State")
    postalcode = forms.CharField(max_length=10, label="Postal Code")

    # Holder fields
    occ_code = forms.ChoiceField(choices=[('', '---------')] + OccupationCodeChoices.choices, label="Occupation")
    kyc_type = forms.ChoiceField(choices=[('', '---------')] + KYCTypeChoices.choices, label="KYC Type")

    # Identifier field
    pan_number = forms.CharField(max_length=10, label="PAN Number")


class BankAccountStep3Form(forms.ModelForm):
    cancelled_cheque = forms.FileField(required=False, label="Cancelled Cheque")

    class Meta:
        model = BankAccount
        fields = ['ifsc_code', 'bank_acc_num', 'bank_acc_type', 'account_owner', 'bank_name']
        labels = {
            'ifsc_code': 'IFSC Code',
            'bank_acc_num': 'Bank Account Number',
            'bank_acc_type': 'Bank Account Type',
            'account_owner': 'Account Owner',
            'bank_name': 'Bank Name',
        }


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


class NominationStep5Form(forms.Form):
    # Nominee Person fields
    nom_first_name = forms.CharField(max_length=70, label="Nominee First Name")
    nom_last_name = forms.CharField(max_length=70, label="Nominee Last Name")
    nom_dob = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), label="Nominee Date of Birth")
    
    # Nominee Address fields
    nom_address_line_1 = forms.CharField(max_length=120, label="Nominee Address")
    nom_city = forms.CharField(max_length=50, label="Nominee City")
    nom_state = forms.CharField(max_length=50, label="Nominee State")
    nom_postalcode = forms.CharField(max_length=10, label="Nominee Postal Code")

    # Nominee Contact fields
    nom_email = forms.EmailField(label="Nominee Email")
    nom_phone = forms.CharField(max_length=15, label="Nominee Phone")

    # Nomination fields
    nomination_percent = forms.IntegerField(min_value=1, max_value=100, label="Nomination %")
    nomination_relation = forms.ChoiceField(choices=[('', '---------')] + NominationRelationChoices.choices, label="Relationship")

    # Guardian Person fields (conditionally required)
    guard_first_name = forms.CharField(max_length=70, required=False, label="Guardian First Name")
    guard_last_name = forms.CharField(max_length=70, required=False, label="Guardian Last Name")
    guard_pan = forms.CharField(max_length=10, required=False, label="Guardian PAN")
