from django import forms
from .models import Order
from apps.ucc_management.models import Depository

class OrderPlacementForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = [
            'mem_ord_ref_id', 'member', 'investor', 'type', 'scheme', 'amount', 'phys_or_demat', 'depository_acct'
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        investor_id = None
        # Priority: POST data > instance > initial
        if 'investor' in self.data:
            try:
                investor_id = int(self.data.get('investor'))
            except (ValueError, TypeError):
                investor_id = None
        elif getattr(self.instance, 'investor_id', None):
            investor_id = self.instance.investor_id
        elif 'initial' in kwargs and kwargs['initial'].get('investor'):
            investor_id = kwargs['initial'].get('investor')
        if investor_id:
            self.fields['depository_acct'].queryset = Depository.objects.filter(ucc_id=investor_id)
        else:
            self.fields['depository_acct'].queryset = Depository.objects.none()
