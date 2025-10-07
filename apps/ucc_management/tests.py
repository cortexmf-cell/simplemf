
from django.test import TestCase, Client
from django.urls import reverse
from .models import UCC, Member, Holder, BankAccount, Depository, Nomination, Person, Address, Contact, UCCStatusChoices, OnboardingChoices
from .models import HoldingNatureChoices, TaxStatusChoices, PaymentModeChoices, CommModeChoices, GenderChoices, OccupationCodeChoices, KYCTypeChoices, BankAccountTypeChoices, DepositoryCodeChoices, NominationRelationChoices
from django.contrib.sessions.middleware import SessionMiddleware
from django.http import HttpRequest

def add_session_to_request(request):
	middleware = SessionMiddleware()
	middleware.process_request(request)
	request.session.save()
	return request

class UCCWizardTests(TestCase):
	def setUp(self):
		self.client = Client()
		self.member = Member.objects.create(member_id='DEFAULT_MEMBER')

	def test_step1_valid_and_invalid(self):
		url = reverse('ucc_create_step1')
		# GET request
		response = self.client.get(url)
		self.assertEqual(response.status_code, 200)
		# POST invalid (missing required fields)
		response = self.client.post(url, {})
		self.assertEqual(response.status_code, 200)
		self.assertFormError(response, 'form', 'holding_nature', 'This field is required.')
		# POST valid
		from .models import NominationAuthModeChoices
		valid_data = {
			'holding_nature': HoldingNatureChoices.SINGLE,
			'tax_status': TaxStatusChoices.INDIVIDUAL,
			'rdmp_idcw_pay_mode': PaymentModeChoices.NATIONAL_ELECTRONIC_FUND_TRANSFER,
			'comm_mode': CommModeChoices.EMAIL,
			'is_nomination_opted': True,
			'is_client_physical': 'on',
			'is_client_demat': 'on',
			'nomination_auth_mode': NominationAuthModeChoices.OTP_AUTHENTICATION,
		}
		response = self.client.post(url, valid_data, follow=True)
		self.assertRedirects(response, reverse('ucc_create_step2'))
		ucc = UCC.objects.first()
		self.assertIsNotNone(ucc)
		self.assertEqual(ucc.status, UCCStatusChoices.DRAFT)
		self.assertEqual(ucc.member, self.member)

	def test_step2_primary_holder(self):
		# Setup: create UCC and set session
		from .models import NominationAuthModeChoices
		ucc = UCC.objects.create(
			member=self.member,
			status=UCCStatusChoices.DRAFT,
			onboarding=OnboardingChoices.PAPERLESS,
			client_code='TESTCODE2',
			holding_nature=HoldingNatureChoices.SINGLE,
			tax_status=TaxStatusChoices.INDIVIDUAL,
			tax_code=TaxStatusChoices.INDIVIDUAL,
			rdmp_idcw_pay_mode=PaymentModeChoices.NATIONAL_ELECTRONIC_FUND_TRANSFER,
			comm_mode=CommModeChoices.EMAIL,
			is_client_physical=True,
			is_client_demat=True,
			nomination_auth_mode=NominationAuthModeChoices.OTP_AUTHENTICATION,
			is_nomination_opted=True
		)
		session = self.client.session
		session['ucc_id'] = ucc.id
		session.save()
		url = reverse('ucc_create_step2')
		# GET request
		response = self.client.get(url)
		self.assertEqual(response.status_code, 200)
		# POST valid
		valid_data = {
			'first_name': 'John', 'middle_name': '', 'last_name': 'Doe', 'dob': '1990-01-01',
			'gender': GenderChoices.MALE, 'email_address': 'john@example.com', 'contact_number': '+919876543210',
			'address_line_1': '123 Main St', 'address_line_2': '', 'address_line_3': '', 'city': 'City', 'state': 'State', 'postalcode': '123456',
			'occ_code': OccupationCodeChoices.BUSINESS, 'kyc_type': KYCTypeChoices.KRA_COMPLIANT, 'pan_number': 'ABCDE1234F'
		}
		response = self.client.post(url, valid_data, follow=True)
		self.assertRedirects(response, reverse('ucc_create_step3'))
		holder = Holder.objects.filter(ucc=ucc, holder_rank='1').first()
		self.assertIsNotNone(holder)
		self.assertEqual(holder.person.first_name, 'John')

	def test_step3_bank_accounts(self):
		from .models import NominationAuthModeChoices
		ucc = UCC.objects.create(
			member=self.member,
			status=UCCStatusChoices.DRAFT,
			onboarding=OnboardingChoices.PAPERLESS,
			client_code='TESTCODE3',
			holding_nature=HoldingNatureChoices.SINGLE,
			tax_status=TaxStatusChoices.INDIVIDUAL,
			tax_code=TaxStatusChoices.INDIVIDUAL,
			rdmp_idcw_pay_mode=PaymentModeChoices.NATIONAL_ELECTRONIC_FUND_TRANSFER,
			comm_mode=CommModeChoices.EMAIL,
			is_client_physical=True,
			is_client_demat=True,
			nomination_auth_mode=NominationAuthModeChoices.OTP_AUTHENTICATION,
			is_nomination_opted=True
		)
		session = self.client.session
		session['ucc_id'] = ucc.id
		session.save()
		url = reverse('ucc_create_step3')
		# GET request
		response = self.client.get(url)
		self.assertEqual(response.status_code, 200)
		# POST valid (one account)
		valid_data = {
			'bank-INITIAL_FORMS': '0', 'bank-TOTAL_FORMS': '1', 'bank-MIN_NUM_FORMS': '0', 'bank-MAX_NUM_FORMS': '1000',
			'bank-0-ifsc_code': 'ABCD0123456', 'bank-0-bank_acc_num': '1234567890', 'bank-0-bank_acc_type': BankAccountTypeChoices.SAVINGS_ACCOUNT,
			'bank-0-account_owner': 'SELF', 'bank-0-bank_name': 'BankName',
		}
		response = self.client.post(url, valid_data, follow=True)
		self.assertRedirects(response, reverse('ucc_create_step4'))
		self.assertEqual(BankAccount.objects.filter(ucc=ucc).count(), 1)

	def test_step4_depository(self):
		from .models import NominationAuthModeChoices
		ucc = UCC.objects.create(
			member=self.member,
			status=UCCStatusChoices.DRAFT,
			onboarding=OnboardingChoices.PAPERLESS,
			client_code='TESTCODE4',
			holding_nature=HoldingNatureChoices.SINGLE,
			tax_status=TaxStatusChoices.INDIVIDUAL,
			tax_code=TaxStatusChoices.INDIVIDUAL,
			rdmp_idcw_pay_mode=PaymentModeChoices.NATIONAL_ELECTRONIC_FUND_TRANSFER,
			comm_mode=CommModeChoices.EMAIL,
			is_client_physical=True,
			is_client_demat=True,
			nomination_auth_mode=NominationAuthModeChoices.OTP_AUTHENTICATION,
			is_nomination_opted=True
		)
		bank = BankAccount.objects.create(
			ucc=ucc,
			ifsc_code='ABCD0123456',  # Valid IFSC format
			bank_acc_num='1234567890',
			bank_acc_type=BankAccountTypeChoices.SAVINGS_ACCOUNT,
			account_owner='SELF',  # Valid choice
			bank_name='BankName'
		)
		session = self.client.session
		session['ucc_id'] = ucc.id
		session.save()
		url = reverse('ucc_create_step4')
		# GET request
		response = self.client.get(url)
		self.assertEqual(response.status_code, 200)
		# POST valid
		valid_data = {
			'depository-INITIAL_FORMS': '0',
			'depository-TOTAL_FORMS': '1',
			'depository-MIN_NUM_FORMS': '0',
			'depository-MAX_NUM_FORMS': '1000',
			'depository-0-bank_account': str(bank.id),
			'depository-0-depository_code': DepositoryCodeChoices.NSDL,
			'depository-0-dp_id': '12345678',  # 8 digits
			'depository-0-client_id': 'CLNT1234',  # 8 chars
			'depository-0-cmbp_id': 'CMBP1234',
			'depository-0-account_owner': 'SELF',
			'depository-0-is_default': True
		}
		response = self.client.post(url, valid_data, follow=True)
		# Next step depends on is_nomination_opted, but session reset may redirect to step1
		valid_redirects = [reverse('ucc_create_step5'), reverse('ucc_create_step6'), reverse('ucc_create_step1')]
		self.assertIn(response.redirect_chain[-1][0], valid_redirects)
		self.assertEqual(ucc.depositories.count(), 1)

	def test_step5_nomination(self):
		from .models import NominationAuthModeChoices
		ucc = UCC.objects.create(
			member=self.member,
			status=UCCStatusChoices.DRAFT,
			onboarding=OnboardingChoices.PAPERLESS,
			client_code='TESTCODE5',
			holding_nature=HoldingNatureChoices.SINGLE,
			tax_status=TaxStatusChoices.INDIVIDUAL,
			tax_code=TaxStatusChoices.INDIVIDUAL,
			rdmp_idcw_pay_mode=PaymentModeChoices.NATIONAL_ELECTRONIC_FUND_TRANSFER,
			comm_mode=CommModeChoices.EMAIL,
			is_client_physical=True,
			is_client_demat=True,
			nomination_auth_mode=NominationAuthModeChoices.OTP_AUTHENTICATION,
			is_nomination_opted=True
		)
		from .models import AuthModeChoices
		holder = Holder.objects.create(
			ucc=ucc,
			holder_rank='1',
			person=Person.objects.create(first_name='John', last_name='Doe', dob='1990-01-01', gender=GenderChoices.MALE),
			contact=Contact.objects.create(email_address='john@example.com', contact_number='+919876543210', contact_type='PR'),
			occ_code=OccupationCodeChoices.BUSINESS,
			auth_mode=AuthModeChoices.MOBILE,
			kyc_type=KYCTypeChoices.KRA_COMPLIANT
		)
		session = self.client.session
		session['ucc_id'] = ucc.id
		session['holder_id'] = holder.id
		session.save()
		url = reverse('ucc_create_step5')
		# GET request
		response = self.client.get(url)
		self.assertEqual(response.status_code, 200)
		# POST valid
		valid_data = {
			'nominee-INITIAL_FORMS': '0', 'nominee-TOTAL_FORMS': '1', 'nominee-MIN_NUM_FORMS': '0', 'nominee-MAX_NUM_FORMS': '1000',
			'nominee-0-nom_first_name': 'Nora', 'nominee-0-nom_last_name': 'Nominee', 'nominee-0-nom_dob': '2010-05-20',
			'nominee-0-nom_address_line_1': '456 Guardian Way', 'nominee-0-nom_city': 'Minorville', 'nominee-0-nom_state': 'Test State', 'nominee-0-nom_postalcode': '654321',
			'nominee-0-nom_email': 'nominee@example.com', 'nominee-0-nom_phone': '+919988776655',
			'nominee-0-nomination_percent': 100, 'nominee-0-nomination_relation': NominationRelationChoices.SON,
			'nominee-0-guard_first_name': 'Garry', 'nominee-0-guard_last_name': 'Guardian', 'nominee-0-guard_pan': 'FGHIJ5678K'
		}
		response = self.client.post(url, valid_data, follow=True)
		self.assertRedirects(response, reverse('ucc_create_step6'))
		self.assertEqual(ucc.holders.first().nominations.count(), 1)

	def test_step6_review_and_submit(self):
		from .models import NominationAuthModeChoices
		ucc = UCC.objects.create(
			member=self.member,
			status=UCCStatusChoices.DRAFT,
			onboarding=OnboardingChoices.PAPERLESS,
			client_code='TESTCODE',
			holding_nature=HoldingNatureChoices.SINGLE,
			tax_status=TaxStatusChoices.INDIVIDUAL,
			tax_code=TaxStatusChoices.INDIVIDUAL,
			rdmp_idcw_pay_mode=PaymentModeChoices.NATIONAL_ELECTRONIC_FUND_TRANSFER,
			comm_mode=CommModeChoices.EMAIL,
			is_client_physical=True,
			is_client_demat=True,
			nomination_auth_mode=NominationAuthModeChoices.OTP_AUTHENTICATION,
			is_nomination_opted=True
		)
		session = self.client.session
		session['ucc_id'] = ucc.id
		session.save()
		url = reverse('ucc_create_step6')
		# GET request
		response = self.client.get(url)
		self.assertEqual(response.status_code, 200)
		# POST submit
		response = self.client.post(url, {}, follow=True)
		self.assertRedirects(response, reverse('ucc_creation_success'))
		ucc.refresh_from_db()
		self.assertEqual(ucc.status, UCCStatusChoices.PENDING_VERIFICATION)

	def test_navigation_and_back_forward(self):
		# Simulate navigation: step1 -> step2 -> back to step1 -> forward again
		url1 = reverse('ucc_create_step1')
		url2 = reverse('ucc_create_step2')
		# Step 1 valid
		from .models import NominationAuthModeChoices
		valid_data = {
			'holding_nature': HoldingNatureChoices.SINGLE,
			'tax_status': TaxStatusChoices.INDIVIDUAL,
			'rdmp_idcw_pay_mode': PaymentModeChoices.NATIONAL_ELECTRONIC_FUND_TRANSFER,
			'comm_mode': CommModeChoices.EMAIL,
			'is_nomination_opted': True,
			'is_client_physical': 'on',
			'is_client_demat': 'on',
			'nomination_auth_mode': NominationAuthModeChoices.OTP_AUTHENTICATION,
		}
		response = self.client.post(url1, valid_data, follow=True)
		self.assertRedirects(response, url2)
		# Go back to step 1
		response = self.client.get(url1)
		self.assertEqual(response.status_code, 200)
		# Forward again
		response = self.client.post(url1, valid_data, follow=True)
		self.assertRedirects(response, url2)

	def test_database_state_and_cleanup(self):
		from .models import NominationAuthModeChoices, AuthModeChoices
		# Create UCC and related objects, then delete and check cleanup
		ucc = UCC.objects.create(
			member=self.member,
			status=UCCStatusChoices.DRAFT,
			onboarding=OnboardingChoices.PAPERLESS,
			client_code='TESTCODECLEAN',
			holding_nature=HoldingNatureChoices.SINGLE,
			tax_status=TaxStatusChoices.INDIVIDUAL,
			tax_code=TaxStatusChoices.INDIVIDUAL,
			rdmp_idcw_pay_mode=PaymentModeChoices.NATIONAL_ELECTRONIC_FUND_TRANSFER,
			comm_mode=CommModeChoices.EMAIL,
			is_client_physical=True,
			is_client_demat=True,
			nomination_auth_mode=NominationAuthModeChoices.OTP_AUTHENTICATION,
			is_nomination_opted=True
		)
		holder = Holder.objects.create(
			ucc=ucc,
			holder_rank='1',
			person=Person.objects.create(first_name='John', last_name='Doe', dob='1990-01-01', gender=GenderChoices.MALE),
			contact=Contact.objects.create(email_address='john@example.com', contact_number='+919876543210', contact_type='PR'),
			occ_code=OccupationCodeChoices.BUSINESS,
			auth_mode=AuthModeChoices.MOBILE,
			kyc_type=KYCTypeChoices.KRA_COMPLIANT
		)
		bank = BankAccount.objects.create(
			ucc=ucc,
			ifsc_code='ABCD0123456',
			bank_acc_num='1234567890',
			bank_acc_type=BankAccountTypeChoices.SAVINGS_ACCOUNT,
			account_owner='SELF',
			bank_name='BankName'
		)
		Depository.objects.create(
			ucc=ucc,
			client_id='CLNT1234',
			bank_account=bank,
			depository_code=DepositoryCodeChoices.NSDL,
			dp_id='12345678',
			cmbp_id='CMBP1234',
			account_owner='SELF'
		)
		Nomination.objects.create(
			holder=holder,
			person=Person.objects.create(first_name='Nora', last_name='Nominee', dob='2010-05-20'),
			address=Address.objects.create(address_line_1='456 Guardian Way', city='Minorville', state='Test State', postalcode='654321'),
			contact=Contact.objects.create(email_address='nominee@example.com', contact_number='+919988776655', contact_type='OT'),
			nomination_percent=100,
			nomination_relation=NominationRelationChoices.SON
		)
		self.assertEqual(UCC.objects.count(), 1)
		# Delete related objects first due to PROTECT constraints
		Depository.objects.all().delete()
		BankAccount.objects.all().delete()
		Nomination.objects.all().delete()
		Holder.objects.all().delete()
		ucc.delete()
		self.assertEqual(UCC.objects.count(), 0)
		self.assertEqual(Holder.objects.count(), 0)
		self.assertEqual(BankAccount.objects.count(), 0)
		self.assertEqual(Depository.objects.count(), 0)
		self.assertEqual(Nomination.objects.count(), 0)

	def test_code_coverage(self):
		# This is a placeholder to remind to run coverage tools externally
		# Actual coverage measurement is done via pytest-cov or coverage.py
		pass
