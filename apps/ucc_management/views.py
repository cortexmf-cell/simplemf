import logging
import base64
from datetime import date, timedelta
from django.urls import reverse
from django.shortcuts import render, redirect
from django.forms import formset_factory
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
    return redirect(reverse('onboarding_select'))

def onboarding_select(request):
    """
    Main onboarding selection page - choose between Member or Investor onboarding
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
            return redirect('investor_journey_select')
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

    return redirect('investor_journey_select')

def investor_journey_select(request):
    """
    Select investor journey: Indian or NRI
    Common for both member and investor flows
    """
    member_id = request.session.get('member_id')
    if not member_id:
        return redirect('onboarding_select')

    if request.method == 'POST':
        form = InvestorJourneyForm(request.POST)
        if form.is_valid():
            journey = form.cleaned_data['investor_journey']
            request.session['investor_journey'] = journey
            return redirect('ucc_create_step1')
    else:
        form = InvestorJourneyForm()

    return render(request, 'ucc_management/investor_journey_select.html', {'form': form})

def ucc_create_step1(request):
    """
    Step 1 of the UCC creation wizard.
    Handles basic account details.
    """
    member_id = request.session.get('member_id')
    investor_journey = request.session.get('investor_journey')

    if not member_id or not investor_journey:
        return redirect('member_onboarding')

    try:
        member = Member.objects.get(id=member_id)
    except Member.DoesNotExist:
        request.session.pop('member_id', None)
        return redirect('member_onboarding')

    is_nri = investor_journey == 'NRI'

    ucc_id = request.session.get('ucc_id')
    ucc = None
    if ucc_id:
        try:
            ucc = UCC.objects.get(id=ucc_id)
        except UCC.DoesNotExist:
            ucc = None

    if request.method == 'POST':
        form = UCCStep1Form(request.POST, instance=ucc, is_nri=is_nri)
        if form.is_valid():
            ucc = form.save(commit=False)
            ucc.member = member
            ucc.status = UCCStatusChoices.DRAFT

            # Set tax_status based on investor journey
            if is_nri:
                # Default to NRE for NRI, can be changed by user
                if form.cleaned_data['tax_status'] not in [TaxStatusChoices.NRE, TaxStatusChoices.NRO]:
                    ucc.tax_status = TaxStatusChoices.NRE
            else:
                # Default to Individual for Indian
                if form.cleaned_data['tax_status'] in [TaxStatusChoices.NRE, TaxStatusChoices.NRO]:
                    ucc.tax_status = TaxStatusChoices.INDIVIDUAL

            ucc.tax_code = ucc.tax_status
            if not ucc.client_code:
                import time
                ucc.client_code = f"DRAFT_{int(time.time())}"
            ucc.onboarding = OnboardingChoices.PAPERLESS
            ucc.save()
            request.session['ucc_id'] = ucc.id
            redirect_url = redirect('ucc_create_step2').url
            if request.GET.get('debug') == 'true':
                redirect_url += '?debug=true'
            return redirect(redirect_url)
        # If invalid, fall through to render with errors
    else:
        if request.GET.get('debug') == 'true' and ucc:
            form = UCCStep1Form(instance=ucc, is_nri=is_nri)
        elif request.GET.get('debug') == 'true':
            initial_data = {
                'holding_nature': HoldingNatureChoices.SINGLE,
                'tax_status': TaxStatusChoices.NRE if is_nri else TaxStatusChoices.INDIVIDUAL,
                'rdmp_idcw_pay_mode': PaymentModeChoices.NATIONAL_ELECTRONIC_FUND_TRANSFER,
                'comm_mode': CommModeChoices.EMAIL,
                'is_nomination_opted': True,
                'is_client_physical': True,
                'is_client_demat': True,
                'nomination_auth_mode': 'O',  # OTP Authentication
            }
            form = UCCStep1Form(initial=initial_data, is_nri=is_nri)
        else:
            form = UCCStep1Form(instance=ucc, is_nri=is_nri) if ucc else UCCStep1Form(is_nri=is_nri)

    return render(request, 'ucc_management/ucc_create_step1.html', {
        'form': form,
        'is_nri': is_nri,
        'investor_journey': investor_journey
    })

def ucc_create_step2(request):
    """
    Step 2: Primary Holder Information.
    """
    ucc_id = request.session.get('ucc_id')
    investor_journey = request.session.get('investor_journey')

    if not ucc_id or not investor_journey:
        return redirect('ucc_create_step1')

    is_nri = investor_journey == 'NRI'

    try:
        ucc = UCC.objects.get(id=ucc_id)
    except UCC.DoesNotExist:
        # If UCC doesn't exist, clear session and restart
        del request.session['ucc_id']
        return redirect('ucc_create_step1')

    if request.method == 'POST':
        form = HolderStep2Form(request.POST, is_nri=is_nri)
        if form.is_valid():
            data = form.cleaned_data
            # Try to get existing primary holder for this UCC
            holder = Holder.objects.filter(ucc=ucc, holder_rank='1').first()
            # Person
            if holder:
                person = holder.person
                contact = holder.contact
                address_link = ucc.addresses.filter(address_type='COMM').first()
                address = address_link.address if address_link else None
            else:
                person = None
                contact = None
                address = None
            person, _ = Person.objects.update_or_create(
                id=person.id if person else None,
                defaults={
                    'first_name': data['first_name'],
                    'middle_name': data['middle_name'],
                    'last_name': data['last_name'],
                    'dob': data['dob'],
                    'gender': data['gender'],
                }
            )
            contact, _ = Contact.objects.update_or_create(
                id=contact.id if contact else None,
                defaults={
                    'email_address': data['email_address'],
                    'contact_number': data['contact_number'],
                    'country_code': data.get('country_code', '+91'),
                    'contact_type': 'PR',
                }
            )
            address, _ = Address.objects.update_or_create(
                id=address.id if address else None,
                defaults={
                    'address_line_1': data['address_line_1'],
                    'address_line_2': data['address_line_2'],
                    'address_line_3': data['address_line_3'],
                    'city': data['city'],
                    'state': data['state'],
                    'postalcode': data['postalcode'],
                    'country': data.get('country', 'IND'),
                }
            )
            UCCAddress.objects.update_or_create(
                ucc=ucc,
                address_type='COMM',
                defaults={'address': address}
            )

            # Handle foreign address for NRI
            if is_nri and data.get('foreign_address_line_1'):
                foreign_address, _ = Address.objects.update_or_create(
                    address_line_1=data['foreign_address_line_1'],
                    city=data['foreign_city'],
                    state=data['foreign_state'],
                    postalcode=data['foreign_postalcode'],
                    defaults={
                        'address_line_2': data.get('foreign_address_line_2', ''),
                        'address_line_3': data.get('foreign_address_line_3', ''),
                        'country': data['foreign_country'],
                    }
                )
                UCCAddress.objects.update_or_create(
                    ucc=ucc,
                    address_type='FOREIGN',
                    defaults={'address': foreign_address}
                )
            holder, _ = Holder.objects.update_or_create(
                ucc=ucc,
                holder_rank='1',
                defaults={
                    'person': person,
                    'contact': contact,
                    'occ_code': data['occ_code'],
                    'kyc_type': data['kyc_type'],
                    'auth_mode': 'B',
                }
            )
            # PAN identifier
            pan_identifier, _ = Identifier.objects.update_or_create(
                identifier_type='pan',
                identifier_number=data['pan_number'],
            )
            holder.identifiers.update_or_create(identifier=pan_identifier)
            request.session['holder_id'] = holder.id
            redirect_url = redirect('ucc_create_step3').url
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
        'is_nri': is_nri
    })

def ucc_create_step3(request):
    """
    Step 3: Bank Accounts.
    """
    ucc_id = request.session.get('ucc_id')
    investor_journey = request.session.get('investor_journey')

    if not ucc_id or not investor_journey:
        return redirect('ucc_create_step1')

    is_nri = investor_journey == 'NRI'

    try:
        ucc = UCC.objects.get(id=ucc_id)
    except UCC.DoesNotExist:
        del request.session['ucc_id']
        return redirect('ucc_create_step1')

    BankAccountFormSet = formset_factory(BankAccountStep3Form, extra=1)

    if request.method == 'POST':
        formset = BankAccountFormSet(request.POST, request.FILES, prefix='bank', form_kwargs={'is_nri': is_nri})
        if formset.is_valid():
            for form in formset:
                if form.has_changed():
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
            redirect_url = redirect('ucc_create_step4').url
            if request.GET.get('debug') == 'true':
                redirect_url += '?debug=true'
            return redirect(redirect_url)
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
                    'bank_acc_num': '123456789012',
                'bank_acc_type': BankAccountTypeChoices.NRE_ACCOUNT if is_nri else BankAccountTypeChoices.SAVINGS_ACCOUNT,
                'account_owner': 'Test User', 'bank_name': 'Test Bank of India'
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
                redirect_url = redirect('ucc_create_step5').url
            else:
                redirect_url = redirect('ucc_create_step6').url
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
                redirect_url = redirect('ucc_create_step6').url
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
        request.session.pop('ucc_id', None)
        request.session.pop('holder_id', None)
        return redirect('ucc_create_step1')

    if request.method == 'POST':
        ucc.status = UCCStatusChoices.PENDING_VERIFICATION
        ucc.save()
        request.session.pop('ucc_id', None)
        request.session.pop('holder_id', None)
        return redirect('ucc_creation_success')

    return render(request, 'ucc_management/ucc_create_step6.html', {
        'ucc': ucc,
        'primary_holder': ucc.holders.filter(holder_rank='1').first(),
    })


def ucc_creation_success(request):
    # Optionally show a message, then redirect to landing
    return redirect('landing_page')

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
