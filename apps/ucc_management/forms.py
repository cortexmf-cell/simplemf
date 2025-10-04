from django import forms
from .models import UCC

class UCCForm(forms.ModelForm):
    class Meta:
        model = UCC
        fields = [
            'client_code',
            'holding_nature',
            'tax_status',
            'tax_code',
            'rdmp_idcw_pay_mode',
            'is_client_physical',
            'is_client_demat',
            'is_nomination_opted',
            'nomination_auth_mode',
            'nominee_soa',
            'comm_mode',
            'onboarding',
            'pms_client',
            'pms_code',
        ]
