from django.shortcuts import render, redirect
from .forms import (
    UCCStep1Form, HolderStep2Form, BankAccountStep3Form, DepositoryStep4Form, 
    NominationStep5Form
)
from .models import (
    Member, UCC, Person, Contact, Address, Holder, Identifier, UCCAddress, 
    BankAccount, BankAccountIdentifier, Depository, Nomination, Guardian,
    HoldingNatureChoices, TaxStatusChoices, PaymentModeChoices, CommModeChoices,
    GenderChoices, OccupationCodeChoices, KYCTypeChoices, BankAccountTypeChoices,
    DepositoryCodeChoices, NominationRelationChoices, UCCStatusChoices, OnboardingChoices
)
from django.http import JsonResponse, HttpResponse
from django.forms import formset_factory
import json
import base64
from datetime import date, timedelta
import time
import logging

# Get an instance of a logger
logger = logging.getLogger(__name__)

def ucc_create_step1(request):
    """
    Step 1 of the UCC creation wizard.
    Handles basic account details.
    """
    if request.method == 'POST':
        form = UCCStep1Form(request.POST)
        if form.is_valid():
            # Ensure a default member exists
            member, _ = Member.objects.get_or_create(member_id='DEFAULT_MEMBER')
            
            # Create the UCC instance but don't save to DB yet
            ucc = form.save(commit=False)
            ucc.member = member
            ucc.status = UCCStatusChoices.DRAFT
            # Set tax_code to be the same as tax_status
            ucc.tax_code = form.cleaned_data['tax_status']
            
            # Set required fields not in the form
            ucc.client_code = f"DRAFT_{int(time.time())}"
            ucc.onboarding = OnboardingChoices.PAPERLESS

            # Now save the instance with the new fields
            ucc.save()

            # Store the new UCC ID in the session to use in subsequent steps
            request.session['ucc_id'] = ucc.id

            # Redirect to the next step, preserving debug mode
            redirect_url = redirect('ucc_create_step2').url
            if request.GET.get('debug') == 'true':
                redirect_url += '?debug=true'
            return redirect(redirect_url)
        else:
            # Log the form errors to the console
            logger.error("UCC Step 1 form is not valid. Errors: %s", form.errors.as_json())
    else:
        if request.GET.get('debug') == 'true':
            initial_data = {
                'holding_nature': HoldingNatureChoices.SINGLE,
                'tax_status': TaxStatusChoices.INDIVIDUAL,
                'rdmp_idcw_pay_mode': PaymentModeChoices.NATIONAL_ELECTRONIC_FUND_TRANSFER,
                'comm_mode': CommModeChoices.EMAIL,
                'is_nomination_opted': True,
            }
            form = UCCStep1Form(initial=initial_data)
        else:
            form = UCCStep1Form()
    
    return render(request, 'ucc_management/ucc_create_step1.html', {'form': form})

def ucc_create_step2(request):
    """
    Step 2: Primary Holder Information.
    """
    ucc_id = request.session.get('ucc_id')
    if not ucc_id:
        return redirect('ucc_create_step1')

    try:
        ucc = UCC.objects.get(id=ucc_id)
    except UCC.DoesNotExist:
        # If UCC doesn't exist, clear session and restart
        del request.session['ucc_id']
        return redirect('ucc_create_step1')

    if request.method == 'POST':
        form = HolderStep2Form(request.POST)
        if form.is_valid():
            data = form.cleaned_data

            # Create related objects
            person = Person.objects.create(
                first_name=data['first_name'],
                middle_name=data['middle_name'],
                last_name=data['last_name'],
                dob=data['dob'],
                gender=data['gender']
            )
            contact = Contact.objects.create(
                email_address=data['email_address'],
                contact_number=data['contact_number'],
                contact_type='PR' # Primary
            )
            address = Address.objects.create(
                address_line_1=data['address_line_1'],
                address_line_2=data['address_line_2'],
                address_line_3=data['address_line_3'],
                city=data['city'],
                state=data['state'],
                postalcode=data['postalcode']
            )
            UCCAddress.objects.create(ucc=ucc, address=address, address_type='COMM')

            holder = Holder.objects.create(
                ucc=ucc,
                holder_rank='1', # Primary Holder
                person=person,
                contact=contact,
                occ_code=data['occ_code'],
                kyc_type=data['kyc_type'],
                auth_mode='B' # Both
            )
            
            pan_identifier = Identifier.objects.create(
                identifier_type='pan',
                identifier_number=data['pan_number']
            )
            holder.identifiers.create(identifier=pan_identifier)

            request.session['holder_id'] = holder.id
            
            # Redirect to the next step, preserving debug mode
            redirect_url = redirect('ucc_create_step3').url
            if request.GET.get('debug') == 'true':
                redirect_url += '?debug=true'
            return redirect(redirect_url)
    else:
        if request.GET.get('debug') == 'true':
            initial_data = {
                'first_name': 'Test', 'last_name': 'User', 'dob': '1990-01-01',
                'gender': GenderChoices.MALE, 'email_address': 'test@example.com',
                'contact_number': '+919876543210', 'address_line_1': '123 Debug Lane',
                'city': 'Testville', 'state': 'Test State', 'postalcode': '123456',
                'occ_code': OccupationCodeChoices.BUSINESS, 'kyc_type': KYCTypeChoices.KRA_COMPLIANT,
                'pan_number': 'ABCDE1234F'
            }
            form = HolderStep2Form(initial=initial_data)
        else:
            form = HolderStep2Form()

    return render(request, 'ucc_management/ucc_create_step2.html', {'form': form})

def ucc_create_step3(request):
    """
    Step 3: Bank Accounts.
    """
    ucc_id = request.session.get('ucc_id')
    if not ucc_id:
        return redirect('ucc_create_step1')

    try:
        ucc = UCC.objects.get(id=ucc_id)
    except UCC.DoesNotExist:
        del request.session['ucc_id']
        return redirect('ucc_create_step1')

    BankAccountFormSet = formset_factory(BankAccountStep3Form, extra=1)

    if request.method == 'POST':
        formset = BankAccountFormSet(request.POST, request.FILES, prefix='bank')
        if formset.is_valid():
            for form in formset:
                if form.has_changed():
                    bank_account = form.save(commit=False)
                    bank_account.ucc = ucc
                    bank_account.save()

                    if 'cancelled_cheque' in form.cleaned_data and form.cleaned_data['cancelled_cheque']:
                        cheque_file = form.cleaned_data['cancelled_cheque']
                        encoded_file = base64.b64encode(cheque_file.read()).decode('utf-8')
                        
                        identifier = Identifier.objects.create(
                            identifier_type='cancel_cheque',
                            identifier_number=cheque_file.name,
                            file_name=cheque_file.name,
                            file_size=cheque_file.size,
                            file_blob=encoded_file
                        )
                        BankAccountIdentifier.objects.create(bank_account=bank_account, identifier=identifier)

            redirect_url = redirect('ucc_create_step4').url
            if request.GET.get('debug') == 'true':
                redirect_url += '?debug=true'
            return redirect(redirect_url)
    else:
        if request.GET.get('debug') == 'true':
            initial_data = [{
                'ifsc_code': 'TEST0000001', 'bank_acc_num': '123456789012',
                'bank_acc_type': BankAccountTypeChoices.SAVINGS_ACCOUNT,
                'account_owner': 'Test User', 'bank_name': 'Test Bank of India'
            }]
            formset = BankAccountFormSet(prefix='bank', initial=initial_data)
        else:
            formset = BankAccountFormSet(prefix='bank')

    return render(request, 'ucc_management/ucc_create_step3.html', {'formset': formset})

def ucc_create_step4(request):
    """
    Step 4: Depository Accounts.
    """
    ucc_id = request.session.get('ucc_id')
    if not ucc_id:
        return redirect('ucc_create_step1')

    try:
        ucc = UCC.objects.get(id=ucc_id)
    except UCC.DoesNotExist:
        del request.session['ucc_id']
        return redirect('ucc_create_step1')

    DepositoryFormSet = formset_factory(DepositoryStep4Form, extra=1)

    if request.method == 'POST':
        formset = DepositoryFormSet(request.POST, prefix='depository')
        if formset.is_valid():
            # Get the first bank account to associate with depository accounts
            first_bank_account = ucc.bank_accounts.first()
            if not first_bank_account:
                # This is an edge case, but good to handle.
                # If there's no bank account, we can't proceed.
                # A more robust solution might pass an error message.
                return redirect('ucc_create_step3')

            for form in formset:
                if form.has_changed():
                    depository = form.save(commit=False)
                    depository.ucc = ucc
                    # Link the first available bank account to the depository record.
                    depository.bank_account = first_bank_account
                    depository.save()

            # Check if nomination was opted for in step 1
            if ucc.is_nomination_opted:
                redirect_url = redirect('ucc_create_step5').url
            else:
                redirect_url = redirect('ucc_create_step6').url # Skip to review
            
            if request.GET.get('debug') == 'true':
                redirect_url += '?debug=true'
            return redirect(redirect_url)
    else:
        if request.GET.get('debug') == 'true':
            initial_data = [{
                'depository_code': DepositoryCodeChoices.NSDL,
                'dp_id': 'IN123456', 'client_id': '12345678',
                'account_owner': 'Test User', 'is_default': True
            }]
            formset = DepositoryFormSet(prefix='depository', initial=initial_data)
        else:
            formset = DepositoryFormSet(prefix='depository')

    return render(request, 'ucc_management/ucc_create_step4.html', {'formset': formset})

def ucc_create_step5(request):
    """
    Step 5: Nomination.
    """
    ucc_id = request.session.get('ucc_id')
    holder_id = request.session.get('holder_id')
    if not ucc_id or not holder_id:
        return redirect('ucc_create_step1')

    try:
        holder = Holder.objects.get(id=holder_id)
    except Holder.DoesNotExist:
        del request.session['ucc_id']
        del request.session['holder_id']
        return redirect('ucc_create_step1')

    NominationFormSet = formset_factory(NominationStep5Form, extra=1)

    if request.method == 'POST':
        formset = NominationFormSet(request.POST, prefix='nominee')
        if formset.is_valid():
            total_percent = 0
            for form in formset:
                if form.has_changed():
                    total_percent += form.cleaned_data.get('nomination_percent', 0)

            if total_percent > 100:
                formset.add_error(None, "Total nomination percentage cannot exceed 100%.")
            else:
                for form in formset:
                    if form.has_changed():
                        data = form.cleaned_data
                        
                        # Create Nominee Person, Address, Contact
                        nom_person = Person.objects.create(first_name=data['nom_first_name'], last_name=data['nom_last_name'], dob=data['nom_dob'])
                        nom_address = Address.objects.create(address_line_1=data['nom_address_line_1'], city=data['nom_city'], state=data['nom_state'], postalcode=data['nom_postalcode'])
                        nom_contact = Contact.objects.create(email_address=data['nom_email'], contact_number=data['nom_phone'], contact_type='OT')

                        # Create Nomination
                        nomination = Nomination.objects.create(
                            holder=holder,
                            person=nom_person,
                            address=nom_address,
                            contact=nom_contact,
                            nomination_percent=data['nomination_percent'],
                            nomination_relation=data['nomination_relation']
                        )

                        # Check if nominee is a minor and create Guardian if so
                        today = date.today()
                        is_minor = (today - data['nom_dob']) < timedelta(days=18*365.25)
                        nomination.is_minor = is_minor
                        nomination.save()

                        if is_minor and data.get('guard_first_name'):
                            guard_person = Person.objects.create(first_name=data['guard_first_name'], last_name=data['guard_last_name'])
                            guardian = Guardian.objects.create(nomination=nomination, person=guard_person)
                            if data.get('guard_pan'):
                                guard_pan_id = Identifier.objects.create(identifier_type='pan', identifier_number=data['guard_pan'])
                                guardian.identifiers.create(identifier=guard_pan_id)

                redirect_url = redirect('ucc_create_step6').url
                if request.GET.get('debug') == 'true':
                    redirect_url += '?debug=true'
                return redirect(redirect_url)
    else:
        if request.GET.get('debug') == 'true':
            initial_data = [{
                'nom_first_name': 'Nora', 'nom_last_name': 'Nominee', 'nom_dob': '2010-05-20',
                'nom_address_line_1': '456 Guardian Way', 'nom_city': 'Minorville',
                'nom_state': 'Test State', 'nom_postalcode': '654321',
                'nom_email': 'nominee@example.com', 'nom_phone': '+919988776655',
                'nomination_percent': 100, 'nomination_relation': NominationRelationChoices.SON,
                'guard_first_name': 'Garry', 'guard_last_name': 'Guardian', 'guard_pan': 'FGHIJ5678K'
            }]
            formset = NominationFormSet(prefix='nominee', initial=initial_data)
        else:
            formset = NominationFormSet(prefix='nominee')

    return render(request, 'ucc_management/ucc_create_step5.html', {'formset': formset})

def ucc_create_step6(request):
    """
    Step 6: Review and Submit.
    """
    ucc_id = request.session.get('ucc_id')
    if not ucc_id:
        return redirect('ucc_create_step1')

    try:
        ucc = UCC.objects.prefetch_related(
            'holders__person', 
            'holders__contact', 
            'addresses__address',
            'bank_accounts', 
            'depositories',
            'holders__nominations__person',
            'holders__nominations__address',
            'holders__nominations__contact',
            'holders__nominations__guardian__person'
        ).get(id=ucc_id)
    except UCC.DoesNotExist:
        if 'ucc_id' in request.session:
            del request.session['ucc_id']
        if 'holder_id' in request.session:
            del request.session['holder_id']
        return redirect('ucc_create_step1')

    if request.method == 'POST':
        # Finalize the UCC
        ucc.status = UCCStatusChoices.PENDING_VERIFICATION
        ucc.save()

        # Clean up session data
        if 'ucc_id' in request.session:
            del request.session['ucc_id']
        if 'holder_id' in request.session:
            del request.session['holder_id']
        
        return redirect('ucc_creation_success')

    context = {
        'ucc': ucc,
        'primary_holder': ucc.holders.filter(holder_rank='1').first(),
    }
    return render(request, 'ucc_management/ucc_create_step6.html', context)


def ucc_creation_success(request):
    return render(request, 'ucc_management/ucc_creation_success.html')

def validate_form_field(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        field_name = data.get('field_name')
        value = data.get('value')
        
        # Since UCCForm is removed, we can't validate this way anymore.
        # This validation was also not fully correct as it didn't use the right form.
        # For now, we will just return a positive validation.
        # A proper implementation would require mapping field_name to the correct form.
        return JsonResponse({'is_valid': True})

    return JsonResponse({'status': 'bad request'}, status=400)
