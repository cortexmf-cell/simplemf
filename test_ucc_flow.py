"""
Test script to verify UCC creation data flow
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'simplemf.settings')
django.setup()

from apps.ucc_management.models import UCC, Member, Holder, Person, Contact, Address
from apps.members_app.models import Member as MembersAppMember

# Check if any UCC records exist
uccs = UCC.objects.all()
print(f"Total UCC records: {uccs.count()}")

if uccs.exists():
    for ucc in uccs[:5]:
        print(f"\nUCC ID: {ucc.id}")
        print(f"Client Code: {ucc.client_code}")
        print(f"Status: {ucc.status}")
        print(f"Member: {ucc.member}")
        print(f"Holdings: {ucc.holding_nature}")
        print(f"Tax Status: {ucc.tax_status}")

        # Check holders
        holders = ucc.holders.all()
        print(f"Number of holders: {holders.count()}")
        for holder in holders:
            print(f"  Holder Rank: {holder.holder_rank}")
            if holder.person:
                print(f"  Person: {holder.person.first_name} {holder.person.last_name}")
            else:
                print(f"  Person: NOT SET")

        # Check bank accounts
        banks = ucc.bank_accounts.all()
        print(f"Number of bank accounts: {banks.count()}")

        # Check addresses
        addresses = ucc.addresses.all()
        print(f"Number of addresses: {addresses.count()}")

print("\n\nChecking Members:")
members = Member.objects.all()
print(f"Total Members: {members.count()}")
for member in members[:3]:
    print(f"  Member ID: {member.member_id}, Partner: {member.partner_id}")

