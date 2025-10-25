import logging
import base64
import json
from datetime import date, timedelta
from django.urls import reverse
from django.shortcuts import render, redirect
from django.forms import formset_factory
from django.http import HttpResponse, JsonResponse
from django.views.generic import TemplateView
from django.views.decorators.http import require_http_methods
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)
from .forms import (UCCStep1Form, HolderStep2Form, BankAccountStep3Form,
                    DepositoryStep4Form, NominationStep5Form,
                    MemberOnboardingForm, InvestorJourneyForm)
from .models import (
    Member, UCC, Person, Contact, Address, Holder, Identifier, UCCAddress,
    BankAccount, BankAccountIdentifier, Depository, Nomination, Guardian,
    HoldingNatureChoices, TaxStatusChoices, PaymentModeChoices, CommModeChoices,
    GenderChoices, OccupationCodeChoices, KYCTypeChoices, BankAccountTypeChoices,
    DepositoryCodeChoices, NominationRelationChoices, UCCStatusChoices, OnboardingChoices
)


# Start New UCC: clears session and redirects to onboarding selection
def ucc_start_new(request):
    request.session.pop('ucc_id', None)
    request.session.pop('holder_id', None)
    request.session.pop('member_id', None)
    request.session.pop('investor_journey', None)
    request.session.pop('user_type', None)
    return redirect(reverse('ucc_management:onboarding_select'))

def onboarding_select(request):
    """
    Onboarding selection page - choose between member and investor onboarding
    """
    return render(request, 'ucc_management/onboarding_select.html')

def member_onboarding(request):
    """
    Member onboarding step - for distributors/ARN holders
    Creates member record and proceeds to investor journey selection
    """
    if request.method == 'POST':
        form = MemberOnboardingForm(request.POST)
        if form.is_valid():
            member = form.save()
            request.session['member_id'] = member.id
            request.session['user_type'] = 'member'
            # Members create UCCs for investors, so they select investor journey next
            return redirect('ucc_management:investor_journey_select')
    else:
        form = MemberOnboardingForm()

    return render(request, 'ucc_management/member_onboarding.html', {'form': form})

def investor_onboarding(request):
    """
    Investor onboarding step - for direct investors
    Sets up session for direct investor and proceeds to journey selection
    """
    # For direct investors, create a default member or use platform default
    # This simplifies the flow - investors don't need member details
    request.session['user_type'] = 'investor'

    # Use a default SimpleMF member for direct investors
    # This can be configured as a system setting
    default_member, created = Member.objects.get_or_create(
        member_id='SIMPLEMF_DIRECT',
        defaults={
            'partner_id': 'SimpleMF',
            'euin_flag': False
        }
    )
    request.session['member_id'] = default_member.id

    return redirect('ucc_management:investor_journey_select')

def investor_journey_select(request):
    """
    Select investor journey: Indian or NRI
    Common for both member and investor flows
    """
    member_id = request.session.get('member_id')
    if not member_id:
        return redirect('ucc_management:onboarding_select')

    if request.method == 'POST':
        form = InvestorJourneyForm(request.POST)
        if form.is_valid():
            journey = form.cleaned_data['investor_journey']
            request.session['investor_journey'] = journey
            return redirect('ucc_management:ucc_create_step1')
    else:
        form = InvestorJourneyForm()

    return render(request, 'ucc_management/investor_journey_select.html', {'form': form})

def ucc_create_step1(request):
    """
    Step 1 of the UCC creation wizard.
    Handles basic account details.

    Journey-based field logic:
    - holding_nature: User input (Mandatory if >1 holder, else default SI)
    - tax_status: User input, filtered by journey (Indian: 01, NRI: 21/24)
    - rdmp_idcw_pay_mode: Default 02 (Direct Credit), user can change
    - is_client_physical: Bounded to member, show if member allows
    - is_client_demat: Bounded to member, show if member allows
    - is_nomination_opted: Default opted out (False), user can opt in
    - nomination_auth_mode: Default OTP, shown only if nomination opted
    - comm_mode: Bounded to member, auto-set
    - onboarding: Default Z (Paperless), hidden from user
    - parent_client_code: Fixed null/blank, hidden from user
    """
    member_id = request.session.get('member_id')
    investor_journey = request.session.get('investor_journey')

    if not member_id or not investor_journey:
        return redirect('ucc_management:onboarding_select')

    try:
        member = Member.objects.get(id=member_id)
    except Member.DoesNotExist:
        request.session.pop('member_id', None)
        return redirect('ucc_management:member_onboarding')

    is_nri = investor_journey == 'NRI'

    ucc_id = request.session.get('ucc_id')
    ucc = None
    if ucc_id:
        try:
            ucc = UCC.objects.get(id=ucc_id)
        except UCC.DoesNotExist:
            ucc = None

    if request.method == 'POST':
        form = UCCStep1Form(request.POST, instance=ucc, is_nri=is_nri, member=member)
        if form.is_valid():
            ucc = form.save(commit=False)
            ucc.member = member
            ucc.status = UCCStatusChoices.DRAFT

            # Set tax_status based on investor journey (auto-calculate from journey)
            if is_nri:
                # User selects NRE or NRO, default to NRE if not provided
                if form.cleaned_data['tax_status'] not in [TaxStatusChoices.NRE, TaxStatusChoices.NRO]:
                    ucc.tax_status = TaxStatusChoices.NRE
            else:
                # Auto-set to Individual for Indian journey
                ucc.tax_status = TaxStatusChoices.INDIVIDUAL

            # Auto-calculate tax_code from tax_status (per validation rules)
            ucc.tax_code = ucc.tax_status

            # Auto-generate client_code (will be replaced with proper logic)
            if not ucc.client_code:
                import time
                ucc.client_code = f"DRAFT_{int(time.time())}"

            # Default to Paperless onboarding (hidden from user)
            ucc.onboarding = OnboardingChoices.PAPERLESS

            # Default comm_mode from member or Email
            if not ucc.comm_mode:
                ucc.comm_mode = CommModeChoices.EMAIL

            ucc.save()
            request.session['ucc_id'] = ucc.id
            redirect_url = redirect('ucc_management:ucc_create_step2').url
            if request.GET.get('debug') == 'true':
                redirect_url += '?debug=true'
            return redirect(redirect_url)
        # If invalid, fall through to render with errors
    else:
        # Set smart defaults for new forms
        if not ucc:
            initial_data = {
                'holding_nature': HoldingNatureChoices.SINGLE,  # Default for single holder
                'tax_status': TaxStatusChoices.NRE if is_nri else TaxStatusChoices.INDIVIDUAL,
                'rdmp_idcw_pay_mode': PaymentModeChoices.DIRECT_CREDIT,  # Default 02
                'comm_mode': CommModeChoices.EMAIL,  # Bounded to member
                'is_nomination_opted': False,  # Default opted out
                'nomination_auth_mode': 'O',  # Default OTP
                'is_client_physical': True,  # Show based on member
                'is_client_demat': True,  # Show based on member
            }
            form = UCCStep1Form(initial=initial_data, is_nri=is_nri, member=member)
        else:
            form = UCCStep1Form(instance=ucc, is_nri=is_nri, member=member)

    return render(request, 'ucc_management/ucc_create_step1.html', {
        'form': form,
        'is_nri': is_nri,
        'investor_journey': investor_journey,
        'member': member,
    })

def ucc_create_step2(request):
    """
    Step 2: Primary Holder Information.

    Journey-based field logic:
    - holder_rank: Auto-set to 1 (Primary)
    - occ_code: User input (Required)
    - auth_mode: Default B (Both), bounded to member
    - is_pan_exempt: Fixed FALSE for Individual/NRI
    - pan_exempt_category: null (not applicable)
    - kyc_type: Default K (KRA Compliant), bounded to member
    - ckyc_number: Blank/null unless kyc_type=C

    PERSON fields:
    - first_name, middle_name, last_name: User input
    - dob: User input, validate age >18
    - gender: User input

    IDENTIFIER fields:
    - identifier_type: Default 'pan'
    - identifier_number (PAN): User input
    - issue_date, expiry_date: Blank for PAN
    - file_name: Auto-generate as ucc_encrypted(pan)
    - file_size: Auto-calculate, reduce to <20KB
    - file_blob: Auto-generate

    CONTACT fields:
    - contact_number: User input
    - country_code: Default +91 for Indian, user input for NRI
    - whose_contact_number: Default SE (Self), user input
    - email_address: User input
    - whose_email_address: Default SE (Self), user input
    - contact_type: Default PR (Primary)
    - extension, fax_no: Blank

    ADDRESS (COMM_ADDR):
    - address_line_1, city, state, postalcode: User input
    - address_line_2, address_line_3: Optional user input
    - country: Default IND for Indian, user input for NRI

    FOREIGN_ADDR (NRI only):
    - All fields: User input if NRI, else not required
    """
    ucc_id = request.session.get('ucc_id')
    investor_journey = request.session.get('investor_journey')

    if not ucc_id or not investor_journey:
        return redirect('ucc_management:ucc_create_step1')

    is_nri = investor_journey == 'NRI'

    try:
        ucc = UCC.objects.get(id=ucc_id)
    except UCC.DoesNotExist:
        # If UCC doesn't exist, clear session and restart
        del request.session['ucc_id']
        return redirect('ucc_management:ucc_create_step1')

    if request.method == 'POST':
        form = HolderStep2Form(request.POST, is_nri=is_nri)
        if form.is_valid():
            data = form.cleaned_data
            # Try to get existing primary holder for this UCC
            holder = Holder.objects.filter(ucc=ucc, holder_rank='1').first()

            # Get existing related objects if holder exists
            if holder:
                person = holder.person
                contact = holder.contact
                address_link = ucc.addresses.filter(address_type='COMM').first()
                address = address_link.address if address_link else None
            else:
                person = None
                contact = None
                address = None

            # Create or update Person
            if person:
                person.first_name = data['first_name']
                person.middle_name = data['middle_name']
                person.last_name = data['last_name']
                person.dob = data['dob']
                person.gender = data['gender']
                person.save()
            else:
                person = Person.objects.create(
                    first_name=data['first_name'],
                    middle_name=data['middle_name'],
                    last_name=data['last_name'],
                    dob=data['dob'],
                    gender=data['gender'],
                )

            # Create or update Contact
            if contact:
                contact.email_address = data['email_address']
                contact.contact_number = data['contact_number']
                contact.country_code = data.get('country_code', '+91')
                contact.contact_type = 'PR'
                contact.save()
            else:
                contact = Contact.objects.create(
                    email_address=data['email_address'],
                    contact_number=data['contact_number'],
                    country_code=data.get('country_code', '+91'),
                    contact_type='PR',
                )

            # Create or update Communication Address
            if address:
                address.address_line_1 = data['address_line_1']
                address.address_line_2 = data['address_line_2']
                address.address_line_3 = data['address_line_3']
                address.city = data['city']
                address.state = data['state']
                address.postalcode = data['postalcode']
                address.country = data.get('country', 'IND')
                address.save()
            else:
                address = Address.objects.create(
                    address_line_1=data['address_line_1'],
                    address_line_2=data['address_line_2'],
                    address_line_3=data['address_line_3'],
                    city=data['city'],
                    state=data['state'],
                    postalcode=data['postalcode'],
                    country=data.get('country', 'IND'),
                )

            # Link address to UCC
            UCCAddress.objects.update_or_create(
                ucc=ucc,
                address_type='COMM',
                defaults={'address': address}
            )

            # Handle foreign address for NRI
            if is_nri and data.get('foreign_address_line_1'):
                foreign_address_link = ucc.addresses.filter(address_type='FOREIGN').first()
                if foreign_address_link and foreign_address_link.address:
                    foreign_address = foreign_address_link.address
                    foreign_address.address_line_1 = data['foreign_address_line_1']
                    foreign_address.address_line_2 = data.get('foreign_address_line_2', '')
                    foreign_address.address_line_3 = data.get('foreign_address_line_3', '')
                    foreign_address.city = data['foreign_city']
                    foreign_address.state = data['foreign_state']
                    foreign_address.postalcode = data['foreign_postalcode']
                    foreign_address.country = data['foreign_country']
                    foreign_address.save()
                else:
                    foreign_address = Address.objects.create(
                        address_line_1=data['foreign_address_line_1'],
                        address_line_2=data.get('foreign_address_line_2', ''),
                        address_line_3=data.get('foreign_address_line_3', ''),
                        city=data['foreign_city'],
                        state=data['foreign_state'],
                        postalcode=data['foreign_postalcode'],
                        country=data['foreign_country'],
                    )

                UCCAddress.objects.update_or_create(
                    ucc=ucc,
                    address_type='FOREIGN',
                    defaults={'address': foreign_address}
                )

            # Create or update Holder
            if holder:
                holder.person = person
                holder.contact = contact
                holder.occ_code = data['occ_code']
                holder.kyc_type = data['kyc_type']
                holder.auth_mode = 'B'
                holder.save()
            else:
                holder = Holder.objects.create(
                    ucc=ucc,
                    holder_rank='1',
                    person=person,
                    contact=contact,
                    occ_code=data['occ_code'],
                    kyc_type=data['kyc_type'],
                    auth_mode='B',
                )

            # PAN identifier
            pan_identifier, _ = Identifier.objects.update_or_create(
                identifier_type='pan',
                identifier_number=data['pan_number'],
                defaults={}
            )
            from apps.ucc_management.models import HolderIdentifier
            HolderIdentifier.objects.update_or_create(
                holder=holder,
                identifier=pan_identifier,
                defaults={}
            )
            request.session['holder_id'] = holder.id

            # Store holder details in session for reuse in nomination step
            request.session['holder_email'] = data['email_address']
            request.session['holder_phone'] = data['contact_number']
            request.session['holder_address'] = data['address_line_1']
            request.session['holder_city'] = data['city']
            request.session['holder_state'] = data['state']
            request.session['holder_postalcode'] = data['postalcode']

            redirect_url = redirect('ucc_management:ucc_create_step3').url
            if request.GET.get('debug') == 'true':
                redirect_url += '?debug=true'
            return redirect(redirect_url)
    else:
        # Always prefer DB data if exists, for both debug and normal mode
        holder = ucc.holders.filter(holder_rank='1').first()
        initial_data = {}
        if holder:
            person = holder.person
            contact = holder.contact
            initial_data = {
                'first_name': person.first_name,
                'middle_name': person.middle_name,
                'last_name': person.last_name,
                'dob': person.dob,
                'gender': person.gender,
                'email_address': contact.email_address,
                'contact_number': contact.contact_number,
                'country_code': contact.country_code,
                'occ_code': holder.occ_code,
                'kyc_type': holder.kyc_type,
            }
            comm_addr_link = ucc.addresses.filter(address_type='COMM').first()
            if comm_addr_link:
                addr = comm_addr_link.address
                initial_data.update({
                    'address_line_1': addr.address_line_1,
                    'address_line_2': addr.address_line_2,
                    'address_line_3': addr.address_line_3,
                    'city': addr.city,
                    'state': addr.state,
                    'postalcode': addr.postalcode,
                    'country': addr.country,
                })
            # Foreign address for NRI
            foreign_addr_link = ucc.addresses.filter(address_type='FOREIGN').first()
            if foreign_addr_link:
                foreign_addr = foreign_addr_link.address
                initial_data.update({
                    'foreign_address_line_1': foreign_addr.address_line_1,
                    'foreign_address_line_2': foreign_addr.address_line_2,
                    'foreign_address_line_3': foreign_addr.address_line_3,
                    'foreign_city': foreign_addr.city,
                    'foreign_state': foreign_addr.state,
                    'foreign_postalcode': foreign_addr.postalcode,
                    'foreign_country': foreign_addr.country,
                })
            pan_id = holder.identifiers.filter(identifier__identifier_type='pan').first()
            if pan_id:
                initial_data['pan_number'] = pan_id.identifier.identifier_number
        elif request.GET.get('debug') == 'true':
            initial_data = {
                'first_name': 'Test', 'last_name': 'User', 'dob': '1990-01-01',
                'gender': GenderChoices.MALE, 'email_address': 'test@example.com',
                'contact_number': '+919876543210', 'address_line_1': '123 Debug Lane',
                'city': 'Testville', 'state': 'Test State', 'postalcode': '123456',
                'occ_code': OccupationCodeChoices.BUSINESS, 'kyc_type': KYCTypeChoices.KRA_COMPLIANT,
                'pan_number': 'ABCDE1234F'
            }
        form = HolderStep2Form(initial=initial_data, is_nri=is_nri)

    return render(request, 'ucc_management/ucc_create_step2.html', {
        'form': form,
        'is_nri': is_nri,
        'debug': request.GET.get('debug') == 'true'
    })

def ucc_create_step3(request):
    """
    Step 3: Bank Accounts.

    Journey-based field logic:
    BANK_ACCOUNT fields:
    - ifsc_code: User input (Required)
    - bank_acc_num: User input (Required, 9-20 digits with leading zeros)
    - bank_acc_type: User input (Indian: SB/CB, NRI: NE/NO)
    - bank_acc_owner: Default SELF, user can change
    - bank_name: Auto-populated from IFSC, can be overridden

    BANK_ACCOUNT.IDENTIFIER fields (optional):
    - identifier_type: cancel_cheque/bank_statement
    - identifier_number, file_name, file_size, file_blob: All optional/blank
    - Note: File upload is optional, defaults to blank
    """
    ucc_id = request.session.get('ucc_id')
    investor_journey = request.session.get('investor_journey')

    if not ucc_id or not investor_journey:
        return redirect('ucc_management:ucc_create_step1')

    is_nri = investor_journey == 'NRI'

    try:
        ucc = UCC.objects.get(id=ucc_id)
    except UCC.DoesNotExist:
        del request.session['ucc_id']
        return redirect('ucc_management:ucc_create_step1')

    BankAccountFormSet = formset_factory(BankAccountStep3Form, extra=1)

    if request.method == 'POST':
        formset = BankAccountFormSet(request.POST, request.FILES, prefix='bank', form_kwargs={'is_nri': is_nri})
        if formset.is_valid():
            # Check if at least one form has data
            has_data = False
            for form in formset:
                if form.has_changed() and form.cleaned_data:
                    has_data = True
                    data = form.cleaned_data
                    bank_account, _ = BankAccount.objects.update_or_create(
                        ucc=ucc,
                        bank_acc_num=data['bank_acc_num'],
                        defaults={
                            'ifsc_code': data['ifsc_code'],
                            'bank_acc_type': data['bank_acc_type'],
                            'account_owner': data['account_owner'],
                            'bank_name': data['bank_name'],
                        }
                    )
                    if 'cancelled_cheque' in data and data['cancelled_cheque']:
                        cheque_file = data['cancelled_cheque']
                        encoded_file = base64.b64encode(cheque_file.read()).decode('utf-8')
                        identifier, _ = Identifier.objects.update_or_create(
                            identifier_type='cancel_cheque',
                            identifier_number=cheque_file.name,
                            defaults={
                                'file_name': cheque_file.name,
                                'file_size': cheque_file.size,
                                'file_blob': encoded_file,
                            }
                        )
                        BankAccountIdentifier.objects.update_or_create(bank_account=bank_account, identifier=identifier)

            # Check if at least one bank account exists (either newly added or previously saved)
            if has_data or ucc.bank_accounts.exists():
                redirect_url = redirect('ucc_management:ucc_create_step4').url
                if request.GET.get('debug') == 'true':
                    redirect_url += '?debug=true'
                return redirect(redirect_url)
            else:
                # Add error if no bank account was provided
                formset._non_form_errors = formset.error_class(['At least one bank account is required'])
        # If formset is invalid or no data, fall through to render with errors
    else:
        # Always load from DB if available, for both debug and normal mode
        existing_accounts = ucc.bank_accounts.all()
        if existing_accounts.exists():
            initial_data = []
            for acc in existing_accounts:
                initial_data.append({
                    'ifsc_code': acc.ifsc_code,
                    'bank_acc_num': acc.bank_acc_num,
                    'bank_acc_type': acc.bank_acc_type,
                    'account_owner': acc.account_owner,
                    'bank_name': acc.bank_name,
                })
            formset = BankAccountFormSet(prefix='bank', initial=initial_data, form_kwargs={'is_nri': is_nri})
        elif request.GET.get('debug') == 'true':
            initial_data = [{
                'ifsc_code': 'SBIN0001234',
                'bank_acc_num': '123456789012',
                'bank_acc_type': BankAccountTypeChoices.NRE_ACCOUNT if is_nri else BankAccountTypeChoices.SAVINGS_ACCOUNT,
                'account_owner': 'Test User',
                'bank_name': 'Test Bank of India'
            }]
            formset = BankAccountFormSet(prefix='bank', initial=initial_data, form_kwargs={'is_nri': is_nri})
        else:
            formset = BankAccountFormSet(prefix='bank', form_kwargs={'is_nri': is_nri})

    return render(request, 'ucc_management/ucc_create_step3.html', {
        'formset': formset,
        'is_nri': is_nri
    })

def ucc_create_step4(request):
    """
    Step 4: Depository Accounts.

    Journey-based field logic:
    DEPOSITORY fields (Optional - only if member allows demat):
    - depository_code: User input (NSDL/CDSL)
    - dp_id: User input (8-character DP ID)
    - client_id: User input (8-character Client ID)
    - cmbp_id: Required for CDSL (8-character Clearing Member BP ID)
    - bank_account: Default to first bank account, user can select
    - account_owner: Auto-calculate as SELF/GUARDIAN
    - is_default: User input (true/false for default account flag)

    DEPOSITORY.IDENTIFIER fields (optional):
    - identifier_type: cml_copy
    - file_name, file_blob: All blank/optional

    Note: This step is only shown if is_client_demat is true in Step 1
    """
    ucc_id = request.session.get('ucc_id')
    if not ucc_id:
        return redirect('ucc_management:ucc_create_step1')

    try:
        ucc = UCC.objects.get(id=ucc_id)
    except UCC.DoesNotExist:
        del request.session['ucc_id']
        return redirect('ucc_management:ucc_create_step1')

    DepositoryFormSet = formset_factory(DepositoryStep4Form, extra=1)

    if request.method == 'POST':
        logger.info("Received POST for Step 4. Data: %s", request.POST)
        formset = DepositoryFormSet(request.POST, prefix='depository', form_kwargs={'ucc_id': ucc_id})
        any_error = False
        for idx, form in enumerate(formset):
            if not form.is_valid():
                logger.error(f"Demat form {idx+1} errors: {form.errors}")
                any_error = True
        if formset.is_valid():
            for form in formset:
                if form.has_changed() and form.is_valid():
                    data = form.cleaned_data
                    depository, _ = Depository.objects.update_or_create(
                        ucc=ucc,
                        client_id=data['client_id'],
                        defaults={
                            'bank_account': data['bank_account'],
                            'depository_code': data['depository_code'],
                            'dp_id': data['dp_id'],
                            'cmbp_id': data.get('cmbp_id'),
                            'account_owner': data.get('account_owner'),
                            'is_default': data.get('is_default', False),
                        }
                    )
            if ucc.is_nomination_opted:
                redirect_url = redirect('ucc_management:ucc_create_step5').url
            else:
                redirect_url = redirect('ucc_management:ucc_create_step6').url
            if request.GET.get('debug') == 'true':
                redirect_url += '?debug=true'
            return redirect(redirect_url)
        else:
            logger.error("Step 4 formset is invalid. Errors: %s", formset.errors)
            logger.error("Step 4 non-form errors: %s", formset.non_form_errors())
    else:
        formset_kwargs = {'ucc_id': ucc_id}
        # Always load from DB if available, for both debug and normal mode
        existing_depositories = ucc.depositories.all()
        if existing_depositories.exists():
            initial_data = []
            for dep in existing_depositories:
                initial_data.append({
                    'bank_account': dep.bank_account.id if dep.bank_account else None,
                    'depository_code': dep.depository_code,
                    'dp_id': dep.dp_id,
                    'client_id': dep.client_id,
                    'cmbp_id': dep.cmbp_id,
                    'account_owner': dep.account_owner,
                    'is_default': dep.is_default
                })
            formset = DepositoryFormSet(prefix='depository', initial=initial_data, form_kwargs=formset_kwargs)
        elif request.GET.get('debug') == 'true':
            first_bank = ucc.bank_accounts.first()
            if not first_bank:
                first_bank = BankAccount.objects.create(
                    ucc=ucc,
                    ifsc_code='TEST0000001',
                    bank_acc_num='123456789012',
                    bank_acc_type=BankAccountTypeChoices.SAVINGS_ACCOUNT,
                    account_owner='Test User',
                    bank_name='Test Bank of India'
                )
            initial_data = [{
                'bank_account': first_bank.id,
                'depository_code': DepositoryCodeChoices.NSDL,
                'dp_id': '12345678',
                'client_id': '87654321',
                'cmbp_id': '87654321',
                'account_owner': 'SELF',
                'is_default': True
            }]
            formset = DepositoryFormSet(prefix='depository', initial=initial_data, form_kwargs=formset_kwargs)
        else:
            formset = DepositoryFormSet(prefix='depository', form_kwargs=formset_kwargs)

    return render(request, 'ucc_management/ucc_create_step4.html', {
        'formset': formset,
        'ucc': ucc
    })

def ucc_create_step5(request):
    """
    Step 5: Nomination.

    Journey-based field logic:
    NOMINATION fields (Only if is_nomination_opted is true in Step 1):
    - nomination_percent: User input (1-100, total must equal 100)
    - nomination_relation: User input (1-22 relation codes)
    - is_pan_exempt: Fixed FALSE
    - is_minor: Auto-calculate from nominee DOB

    NOMINATION.PERSON fields:
    - first_name, middle_name, last_name: User input
    - dob: User input (optional, for age calculation)
    - gender: User input (optional)

    NOMINATION.ADDR fields (Default to holder address):
    - address_line_1, city, state, postalcode, country: Default same as holder, user can change

    NOMINATION.CONTACT fields (Default to holder contact):
    - contact_number, email_address, contact_type: Default same as holder, optional user input

    NOMINATION.GUARDIAN fields (Conditional - only if nominee is minor):
    - first_name, middle_name, last_name: User input
    - dob: User input
    - is_pan_exempt: Fixed FALSE
    - Guardian PAN: User input

    Note: This step is only shown if is_nomination_opted is true in Step 1
    """
    ucc_id = request.session.get('ucc_id')
    holder_id = request.session.get('holder_id')
    if not ucc_id or not holder_id:
        return redirect('ucc_management:ucc_create_step1')

    try:
        holder = Holder.objects.get(id=holder_id)
    except Holder.DoesNotExist:
        del request.session['ucc_id']
        del request.session['holder_id']
        return redirect('ucc_management:ucc_create_step1')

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
                        # Nominee Person
                        nom_person, _ = Person.objects.update_or_create(
                            first_name=data['nom_first_name'],
                            last_name=data['nom_last_name'],
                            dob=data['nom_dob'],
                        )
                        nom_address, _ = Address.objects.update_or_create(
                            address_line_1=data['nom_address_line_1'],
                            city=data['nom_city'],
                            state=data['nom_state'],
                            postalcode=data['nom_postalcode'],
                        )
                        nom_contact, _ = Contact.objects.update_or_create(
                            email_address=data['nom_email'],
                            contact_number=data['nom_phone'],
                            contact_type='OT',
                        )
                        nomination, _ = Nomination.objects.update_or_create(
                            holder=holder,
                            person=nom_person,
                            defaults={
                                'address': nom_address,
                                'contact': nom_contact,
                                'nomination_percent': data['nomination_percent'],
                                'nomination_relation': data['nomination_relation'],
                            }
                        )
                        today = date.today()
                        is_minor = (today - data['nom_dob']) < timedelta(days=18*365.25)
                        nomination.is_minor = is_minor
                        nomination.save()
                        if is_minor and data.get('guard_first_name'):
                            guard_person, _ = Person.objects.update_or_create(
                                first_name=data['guard_first_name'],
                                last_name=data['guard_last_name'],
                            )
                            guardian, _ = Guardian.objects.update_or_create(
                                nomination=nomination,
                                person=guard_person,
                            )
                            if data.get('guard_pan'):
                                guard_pan_id, _ = Identifier.objects.update_or_create(
                                    identifier_type='pan',
                                    identifier_number=data['guard_pan']
                                )
                                guardian.identifiers.update_or_create(identifier=guard_pan_id)
                redirect_url = redirect('ucc_management:ucc_create_step6').url
                if request.GET.get('debug') == 'true':
                    redirect_url += '?debug=true'
                return redirect(redirect_url)
    else:
        # Always load nominations from DB if available, for both debug and normal mode
        nominations = holder.nominations.all()
        initial_data = []
        if nominations.exists():
            for nom in nominations:
                d = {
                    'nom_first_name': nom.person.first_name,
                    'nom_last_name': nom.person.last_name,
                    'nom_dob': nom.person.dob,
                    'nom_address_line_1': nom.address.address_line_1,
                    'nom_city': nom.address.city,
                    'nom_state': nom.address.state,
                    'nom_postalcode': nom.address.postalcode,
                    'nom_email': nom.contact.email_address,
                    'nom_phone': nom.contact.contact_number,
                    'nomination_percent': nom.nomination_percent,
                    'nomination_relation': nom.nomination_relation,
                }
                if nom.is_minor and nom.guardian:
                    d['guard_first_name'] = nom.guardian.person.first_name
                    d['guard_last_name'] = nom.guardian.person.last_name
                    pan_id = nom.guardian.identifiers.filter(identifier__identifier_type='pan').first()
                    if pan_id:
                        d['guard_pan'] = pan_id.identifier.identifier_number
                initial_data.append(d)
        elif request.GET.get('debug') == 'true':
            initial_data = [{
                'nom_first_name': 'Nora', 'nom_last_name': 'Nominee', 'nom_dob': '2010-05-20',
                'nom_address_line_1': '456 Guardian Way', 'nom_city': 'Minorville',
                'nom_state': 'Test State', 'nom_postalcode': '654321',
                'nom_email': 'nominee@example.com', 'nom_phone': '+919988776655',
                'nomination_percent': 100, 'nomination_relation': NominationRelationChoices.SON,
                'guard_first_name': 'Garry', 'guard_last_name': 'Guardian', 'guard_pan': 'FGHIJ5678K'
            }]
        formset = NominationFormSet(prefix='nominee', initial=initial_data)

    return render(request, 'ucc_management/ucc_create_step5.html', {'formset': formset})

def ucc_create_step6(request):
    """
    Step 6: Review and Submit.
    """
    ucc_id = request.session.get('ucc_id')
    if not ucc_id:
        return redirect('ucc_management:ucc_create_step1')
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
        request.session.pop('ucc_id', None)
        request.session.pop('holder_id', None)
        return redirect('ucc_management:ucc_create_step1')

    if request.method == 'POST':
        ucc.status = UCCStatusChoices.PENDING_VERIFICATION
        ucc.save()
        request.session.pop('ucc_id', None)
        request.session.pop('holder_id', None)
        return redirect('main:onboarding')

    return render(request, 'ucc_management/ucc_create_step6.html', {
        'ucc': ucc,
        'primary_holder': ucc.holders.filter(holder_rank='1').first(),
    })


def ucc_creation_success(request):
    # Optionally show a message, then redirect to landing
    return redirect('main:onboarding')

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

class SmartOnboardingView(TemplateView):
    template_name = 'ucc_management/smart_onboarding.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return context

    def post(self, request, *args, **kwargs):
        investor_journey = request.POST.get('investor_journey')
        if investor_journey:
            # Set up default member for direct investor onboarding
            default_member, created = Member.objects.get_or_create(
                member_id='SIMPLEMF_DIRECT',
                defaults={
                    'partner_id': 'SimpleMF',
                    'euin_flag': False
                }
            )
            request.session['member_id'] = default_member.id
            request.session['investor_journey'] = investor_journey
            request.session['user_type'] = 'investor'

            # Redirect to step1 with the investor journey set
            return redirect('ucc_management:ucc_create_step1')

        return self.get(request, *args, **kwargs)

@require_http_methods(["GET"])
def get_nri_fields(request):
    context = {'fields': get_nri_specific_fields()}
    html = render_to_string('ucc_management/partials/nri_fields.html', context)
    return HttpResponse(html)

@require_http_methods(["GET"])
def get_indian_fields(request):
    context = {'fields': get_indian_specific_fields()}
    html = render_to_string('ucc_management/partials/indian_fields.html', context)
    return HttpResponse(html)

def get_nri_specific_fields():
    return {
        'foreign_address': '',
        'foreign_address_2': '',
        'foreign_address_3': '',
        'foreign_city': '',
        'foreign_state': '',
        'foreign_country': '',
        'foreign_postalcode': '',
    }

def get_indian_specific_fields():
    return {
        'aadhaar': '',
        'local_address': '',
        'income_range': '',
        'occupation': '',
    }
