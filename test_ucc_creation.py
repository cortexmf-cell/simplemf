"""
Comprehensive test script to verify UCC creation flow
Tests each step of the UCC creation process
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'simplemf.settings')
django.setup()

from apps.ucc_management.models import (
    UCC, Member, Holder, Person, Contact, Address, UCCAddress,
    BankAccount, Depository, Nomination, Guardian, Identifier,
    HolderIdentifier, TaxStatusChoices, HoldingNatureChoices,
    UCCStatusChoices, GenderChoices, OccupationCodeChoices, KYCTypeChoices
)

print("=" * 60)
print("UCC CREATION FLOW TEST")
print("=" * 60)

# Step 1: Create or get member
print("\n1. Creating/Getting Member...")
member, created = Member.objects.get_or_create(
    member_id='TEST_MEMBER_001',
    defaults={
        'partner_id': 'SimpleMF',
        'euin_flag': False,
        'broker_code': 'BR001'
    }
)
print(f"   ✓ Member: {member.member_id} (Created: {created})")

# Step 2: Create UCC
print("\n2. Creating UCC...")
ucc = UCC.objects.create(
    member=member,
    client_code='TEST_CLIENT_001',
    holding_nature=HoldingNatureChoices.SINGLE,
    tax_status=TaxStatusChoices.INDIVIDUAL,
    tax_code=TaxStatusChoices.INDIVIDUAL,
    status=UCCStatusChoices.DRAFT,
    rdmp_idcw_pay_mode='02',
    is_client_physical=True,
    is_client_demat=True,
    is_nomination_opted=False,
    comm_mode='E',
    onboarding='Z'
)
print(f"   ✓ UCC ID: {ucc.id}, Client Code: {ucc.client_code}")

# Step 3: Create Person
print("\n3. Creating Person...")
person = Person.objects.create(
    first_name='John',
    middle_name='M',
    last_name='Doe',
    dob='1990-01-15',
    gender=GenderChoices.MALE
)
print(f"   ✓ Person: {person.first_name} {person.last_name}")

# Step 4: Create Contact
print("\n4. Creating Contact...")
contact = Contact.objects.create(
    email_address='john.doe@example.com',
    contact_number='+919876543210',
    country_code='+91',
    contact_type='PR'
)
print(f"   ✓ Contact: {contact.email_address}")

# Step 5: Create Address
print("\n5. Creating Address...")
address = Address.objects.create(
    address_line_1='123 Main Street',
    address_line_2='Apartment 4B',
    address_line_3='Near Central Park',
    city='Mumbai',
    state='Maharashtra',
    postalcode='400001',
    country='IND'
)
print(f"   ✓ Address: {address.city}, {address.state}")

# Step 6: Link Address to UCC
print("\n6. Linking Address to UCC...")
ucc_address = UCCAddress.objects.create(
    ucc=ucc,
    address=address,
    address_type='COMM'
)
print(f"   ✓ UCC Address linked (Type: {ucc_address.address_type})")

# Step 7: Create Holder
print("\n7. Creating Holder...")
holder = Holder.objects.create(
    ucc=ucc,
    person=person,
    contact=contact,
    holder_rank='1',
    occ_code=OccupationCodeChoices.SERVICE,
    kyc_type=KYCTypeChoices.KRA_COMPLIANT,
    auth_mode='B'
)
print(f"   ✓ Holder: Rank {holder.holder_rank}")

# Step 8: Create PAN Identifier
print("\n8. Creating PAN Identifier...")
pan_identifier = Identifier.objects.create(
    identifier_type='pan',
    identifier_number='ABCDE1234F'
)
print(f"   ✓ PAN: {pan_identifier.identifier_number}")

# Step 9: Link PAN to Holder
print("\n9. Linking PAN to Holder...")
holder_identifier = HolderIdentifier.objects.create(
    holder=holder,
    identifier=pan_identifier
)
print(f"   ✓ Holder-PAN link created")

# Step 10: Create Bank Account
print("\n10. Creating Bank Account...")
bank_account = BankAccount.objects.create(
    ucc=ucc,
    ifsc_code='SBIN0001234',
    bank_acc_num='1234567890123',
    bank_acc_type='SB',
    account_owner='John M Doe',
    bank_name='State Bank of India'
)
print(f"   ✓ Bank Account: {bank_account.bank_acc_num}")

# Step 11: Create Depository (optional)
print("\n11. Creating Depository...")
depository = Depository.objects.create(
    ucc=ucc,
    bank_account=bank_account,
    depository_code='NSDL',
    dp_id='IN123456',
    client_id='12345678',
    account_owner='SELF',
    is_default=True
)
print(f"   ✓ Depository: {depository.depository_code} - {depository.client_id}")

# Verification: Check all relationships
print("\n" + "=" * 60)
print("VERIFICATION")
print("=" * 60)

# Reload UCC from database
ucc = UCC.objects.get(id=ucc.id)

print(f"\nUCC ID: {ucc.id}")
print(f"  Client Code: {ucc.client_code}")
print(f"  Status: {ucc.status}")
print(f"  Member: {ucc.member.member_id}")
print(f"  Tax Status: {ucc.tax_status}")

# Check holders
holders = ucc.holders.all()
print(f"\n  Holders: {holders.count()}")
for h in holders:
    print(f"    - Rank {h.holder_rank}: {h.person.first_name} {h.person.last_name}")
    print(f"      Email: {h.contact.email_address}")
    print(f"      Occupation: {h.occ_code}")

    # Check PAN
    pan_links = h.identifiers.filter(identifier__identifier_type='pan')
    if pan_links.exists():
        pan = pan_links.first().identifier
        print(f"      PAN: {pan.identifier_number}")

# Check addresses
addresses = ucc.addresses.all()
print(f"\n  Addresses: {addresses.count()}")
for addr_link in addresses:
    addr = addr_link.address
    print(f"    - Type {addr_link.address_type}: {addr.address_line_1}, {addr.city}")

# Check bank accounts
banks = ucc.bank_accounts.all()
print(f"\n  Bank Accounts: {banks.count()}")
for bank in banks:
    print(f"    - {bank.bank_name}: {bank.bank_acc_num}")

# Check depositories
depositories = ucc.depositories.all()
print(f"\n  Depositories: {depositories.count()}")
for dep in depositories:
    print(f"    - {dep.depository_code}: {dep.client_id}")

print("\n" + "=" * 60)
print("✓ TEST COMPLETED SUCCESSFULLY")
print("=" * 60)

# Cleanup
print("\nCleaning up test data...")
ucc.delete()
member.delete()
print("✓ Test data cleaned up")

