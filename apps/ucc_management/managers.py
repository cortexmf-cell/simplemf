"""
Custom managers and querysets for UCC Module models
Provides business logic methods for querying UCC data
"""

from django.db import models
from django.db.models import Q, Count, Sum, Prefetch
from django.utils import timezone
from datetime import timedelta


class MemberQuerySet(models.QuerySet):
    """Custom QuerySet for Member model"""

    def active(self):
        """Return active members"""
        return self.filter(uccs__status='ACTIVE').distinct()

    def with_euin(self):
        """Return members with EUIN flag enabled"""
        return self.filter(euin_flag=True)

    def by_broker_code(self, broker_code):
        """Filter by broker code"""
        return self.filter(broker_code=broker_code)


class MemberManager(models.Manager):
    """Custom manager for Member model"""

    def get_queryset(self):
        return MemberQuerySet(self.model, using=self._db)

    def active(self):
        return self.get_queryset().active()

    def with_euin(self):
        return self.get_queryset().with_euin()

    def by_broker_code(self, broker_code):
        return self.get_queryset().by_broker_code(broker_code)


class UCCQuerySet(models.QuerySet):
    """Custom QuerySet for UCC model"""

    def active(self):
        """Return active UCCs"""
        return self.filter(status='ACTIVE')

    def inactive(self):
        """Return inactive UCCs"""
        return self.filter(status='INACTIVE')

    def pending_verification(self):
        """Return UCCs pending verification"""
        return self.filter(status='PENDING_VERIFICATION')

    def pending_auth(self):
        """Return UCCs pending authentication"""
        return self.filter(status='PENDING_AUTH')

    def by_member(self, member_id):
        """Filter by member ID"""
        return self.filter(member__member_id=member_id)

    def by_holding_nature(self, nature):
        """Filter by holding nature"""
        return self.filter(holding_nature=nature)

    def by_tax_status(self, tax_status):
        """Filter by tax status"""
        return self.filter(tax_status=tax_status)

    def physical_only(self):
        """Return UCCs with physical mode only"""
        return self.filter(is_client_physical=True, is_client_demat=False)

    def demat_only(self):
        """Return UCCs with demat mode only"""
        return self.filter(is_client_physical=False, is_client_demat=True)

    def both_modes(self):
        """Return UCCs with both physical and demat modes"""
        return self.filter(is_client_physical=True, is_client_demat=True)

    def with_nomination(self):
        """Return UCCs with nomination opted"""
        return self.filter(is_nomination_opted=True)

    def without_nomination(self):
        """Return UCCs without nomination"""
        return self.filter(is_nomination_opted=False)

    def multi_ucc(self):
        """Return multi UCCs"""
        return self.filter(is_multi_ucc=True)

    def single_ucc(self):
        """Return single UCCs"""
        return self.filter(is_multi_ucc=False)

    def created_today(self):
        """Return UCCs created today"""
        today = timezone.now().date()
        return self.filter(created_at__date=today)

    def created_last_week(self):
        """Return UCCs created in the last week"""
        week_ago = timezone.now() - timedelta(days=7)
        return self.filter(created_at__gte=week_ago)

    def created_last_month(self):
        """Return UCCs created in the last month"""
        month_ago = timezone.now() - timedelta(days=30)
        return self.filter(created_at__gte=month_ago)

    def with_complete_details(self):
        """Return UCCs with complete holder, bank account and address details"""
        return self.prefetch_related(
            'holders__person',
            'holders__contact',
            'holders__identifiers__identifier',
            'bank_accounts',
            'depositories',
            'addresses__address'
        ).filter(
            holders__isnull=False,
            bank_accounts__isnull=False
        ).distinct()

    def status_summary(self):
        """Return status summary count"""
        return self.values('status').annotate(count=Count('id')).order_by('status')

    def holding_nature_summary(self):
        """Return holding nature summary count"""
        return self.values('holding_nature').annotate(count=Count('id')).order_by('holding_nature')


class UCCManager(models.Manager):
    """Custom manager for UCC model"""

    def get_queryset(self):
        return UCCQuerySet(self.model, using=self._db)

    def active(self):
        return self.get_queryset().active()

    def inactive(self):
        return self.get_queryset().inactive()

    def pending_verification(self):
        return self.get_queryset().pending_verification()

    def pending_auth(self):
        return self.get_queryset().pending_auth()

    def by_member(self, member_id):
        return self.get_queryset().by_member(member_id)

    def by_holding_nature(self, nature):
        return self.get_queryset().by_holding_nature(nature)

    def by_tax_status(self, tax_status):
        return self.get_queryset().by_tax_status(tax_status)

    def physical_only(self):
        return self.get_queryset().physical_only()

    def demat_only(self):
        return self.get_queryset().demat_only()

    def both_modes(self):
        return self.get_queryset().both_modes()

    def with_nomination(self):
        return self.get_queryset().with_nomination()

    def without_nomination(self):
        return self.get_queryset().without_nomination()

    def multi_ucc(self):
        return self.get_queryset().multi_ucc()

    def single_ucc(self):
        return self.get_queryset().single_ucc()

    def created_today(self):
        return self.get_queryset().created_today()

    def created_last_week(self):
        return self.get_queryset().created_last_week()

    def created_last_month(self):
        return self.get_queryset().created_last_month()

    def with_complete_details(self):
        return self.get_queryset().with_complete_details()

    def status_summary(self):
        return self.get_queryset().status_summary()

    def holding_nature_summary(self):
        return self.get_queryset().holding_nature_summary()


class PersonQuerySet(models.QuerySet):
    """Custom QuerySet for Person model"""

    def by_name(self, name):
        """Search by name (first, middle, or last)"""
        return self.filter(
            Q(first_name__icontains=name) |
            Q(middle_name__icontains=name) |
            Q(last_name__icontains=name)
        )

    def by_gender(self, gender):
        """Filter by gender"""
        return self.filter(gender=gender)

    def minors(self):
        """Return minors (age < 18)"""
        eighteen_years_ago = timezone.now().date() - timedelta(days=18 * 365)
        return self.filter(dob__gt=eighteen_years_ago)

    def adults(self):
        """Return adults (age >= 18)"""
        eighteen_years_ago = timezone.now().date() - timedelta(days=18 * 365)
        return self.filter(dob__lte=eighteen_years_ago)

    def born_between(self, start_date, end_date):
        """Filter by birth date range"""
        return self.filter(dob__range=[start_date, end_date])


class PersonManager(models.Manager):
    """Custom manager for Person model"""

    def get_queryset(self):
        return PersonQuerySet(self.model, using=self._db)

    def by_name(self, name):
        return self.get_queryset().by_name(name)

    def by_gender(self, gender):
        return self.get_queryset().by_gender(gender)

    def minors(self):
        return self.get_queryset().minors()

    def adults(self):
        return self.get_queryset().adults()

    def born_between(self, start_date, end_date):
        return self.get_queryset().born_between(start_date, end_date)


class HolderQuerySet(models.QuerySet):
    """Custom QuerySet for Holder model"""

    def primary_holders(self):
        """Return primary holders only"""
        return self.filter(holder_rank='1')

    def secondary_holders(self):
        """Return secondary holders (rank 2 and 3)"""
        return self.filter(holder_rank__in=['2', '3'])

    def by_rank(self, rank):
        """Filter by holder rank"""
        return self.filter(holder_rank=rank)

    def pan_exempt(self):
        """Return PAN exempt holders"""
        return self.filter(is_pan_exempt=True)

    def pan_required(self):
        """Return holders requiring PAN"""
        return self.filter(is_pan_exempt=False)

    def by_occupation(self, occ_code):
        """Filter by occupation code"""
        return self.filter(occ_code=occ_code)

    def by_kyc_type(self, kyc_type):
        """Filter by KYC type"""
        return self.filter(kyc_type=kyc_type)

    def ckyc_compliant(self):
        """Return CKYC compliant holders"""
        return self.filter(kyc_type='C')

    def with_nominations(self):
        """Return holders with nominations"""
        return self.filter(nominations__isnull=False).distinct()

    def without_nominations(self):
        """Return holders without nominations"""
        return self.filter(nominations__isnull=True)


class HolderManager(models.Manager):
    """Custom manager for Holder model"""

    def get_queryset(self):
        return HolderQuerySet(self.model, using=self._db)

    def primary_holders(self):
        return self.get_queryset().primary_holders()

    def secondary_holders(self):
        return self.get_queryset().secondary_holders()

    def by_rank(self, rank):
        return self.get_queryset().by_rank(rank)

    def pan_exempt(self):
        return self.get_queryset().pan_exempt()

    def pan_required(self):
        return self.get_queryset().pan_required()

    def by_occupation(self, occ_code):
        return self.get_queryset().by_occupation(occ_code)

    def by_kyc_type(self, kyc_type):
        return self.get_queryset().by_kyc_type(kyc_type)

    def ckyc_compliant(self):
        return self.get_queryset().ckyc_compliant()

    def with_nominations(self):
        return self.get_queryset().with_nominations()

    def without_nominations(self):
        return self.get_queryset().without_nominations()


class BankAccountQuerySet(models.QuerySet):
    """Custom QuerySet for BankAccount model"""

    def by_ifsc(self, ifsc_code):
        """Filter by IFSC code"""
        return self.filter(ifsc_code=ifsc_code)

    def by_account_type(self, account_type):
        """Filter by account type"""
        return self.filter(bank_acc_type=account_type)

    def savings_accounts(self):
        """Return savings accounts"""
        return self.filter(bank_acc_type='SB')

    def current_accounts(self):
        """Return current accounts"""
        return self.filter(bank_acc_type='CB')

    def nre_accounts(self):
        """Return NRE accounts"""
        return self.filter(bank_acc_type='NE')

    def nro_accounts(self):
        """Return NRO accounts"""
        return self.filter(bank_acc_type='NO')

    def self_owned(self):
        """Return self-owned accounts"""
        return self.filter(account_owner='SELF')

    def guardian_owned(self):
        """Return guardian-owned accounts"""
        return self.filter(account_owner='GUARDIAN')

    def by_bank_name(self, bank_name):
        """Filter by bank name"""
        return self.filter(bank_name__icontains=bank_name)


class BankAccountManager(models.Manager):
    """Custom manager for BankAccount model"""

    def get_queryset(self):
        return BankAccountQuerySet(self.model, using=self._db)

    def by_ifsc(self, ifsc_code):
        return self.get_queryset().by_ifsc(ifsc_code)

    def by_account_type(self, account_type):
        return self.get_queryset().by_account_type(account_type)

    def savings_accounts(self):
        return self.get_queryset().savings_accounts()

    def current_accounts(self):
        return self.get_queryset().current_accounts()

    def nre_accounts(self):
        return self.get_queryset().nre_accounts()

    def nro_accounts(self):
        return self.get_queryset().nro_accounts()

    def self_owned(self):
        return self.get_queryset().self_owned()

    def guardian_owned(self):
        return self.get_queryset().guardian_owned()

    def by_bank_name(self, bank_name):
        return self.get_queryset().by_bank_name(bank_name)


class DepositoryQuerySet(models.QuerySet):
    """Custom QuerySet for Depository model"""

    def nsdl(self):
        """Return NSDL accounts"""
        return self.filter(depository_code='NSDL')

    def cdsl(self):
        """Return CDSL accounts"""
        return self.filter(depository_code='CDSL')

    def default_accounts(self):
        """Return default depository accounts"""
        return self.filter(is_default=True)

    def by_dp_id(self, dp_id):
        """Filter by DP ID"""
        return self.filter(dp_id=dp_id)

    def self_owned(self):
        """Return self-owned accounts"""
        return self.filter(account_owner='SELF')

    def guardian_owned(self):
        """Return guardian-owned accounts"""
        return self.filter(account_owner='GUARDIAN')


class DepositoryManager(models.Manager):
    """Custom manager for Depository model"""

    def get_queryset(self):
        return DepositoryQuerySet(self.model, using=self._db)

    def nsdl(self):
        return self.get_queryset().nsdl()

    def cdsl(self):
        return self.get_queryset().cdsl()

    def default_accounts(self):
        return self.get_queryset().default_accounts()

    def by_dp_id(self, dp_id):
        return self.get_queryset().by_dp_id(dp_id)

    def self_owned(self):
        return self.get_queryset().self_owned()

    def guardian_owned(self):
        return self.get_queryset().guardian_owned()


class NominationQuerySet(models.QuerySet):
    """Custom QuerySet for Nomination model"""

    def minors(self):
        """Return minor nominees"""
        return self.filter(is_minor=True)

    def adults(self):
        """Return adult nominees"""
        return self.filter(is_minor=False)

    def by_relation(self, relation):
        """Filter by nomination relation"""
        return self.filter(nomination_relation=relation)

    def with_guardians(self):
        """Return nominations with guardians"""
        return self.filter(guardian__isnull=False)

    def without_guardians(self):
        """Return nominations without guardians"""
        return self.filter(guardian__isnull=True)

    def by_percentage_range(self, min_percent, max_percent):
        """Filter by nomination percentage range"""
        return self.filter(
            nomination_percent__gte=min_percent,
            nomination_percent__lte=max_percent
        )

    def full_nominations(self):
        """Return 100% nominations"""
        return self.filter(nomination_percent=100)

    def validate_total_percentage(self, holder_id):
        """Validate that total nomination percentage for a holder is 100%"""
        total = self.filter(holder_id=holder_id).aggregate(
            total=Sum('nomination_percent')
        )['total'] or 0
        return total == 100


class NominationManager(models.Manager):
    """Custom manager for Nomination model"""

    def get_queryset(self):
        return NominationQuerySet(self.model, using=self._db)

    def minors(self):
        return self.get_queryset().minors()

    def adults(self):
        return self.get_queryset().adults()

    def by_relation(self, relation):
        return self.get_queryset().by_relation(relation)

    def with_guardians(self):
        return self.get_queryset().with_guardians()

    def without_guardians(self):
        return self.get_queryset().without_guardians()

    def by_percentage_range(self, min_percent, max_percent):
        return self.get_queryset().by_percentage_range(min_percent, max_percent)

    def full_nominations(self):
        return self.get_queryset().full_nominations()

    def validate_total_percentage(self, holder_id):
        return self.get_queryset().validate_total_percentage(holder_id)


class IdentifierQuerySet(models.QuerySet):
    """Custom QuerySet for Identifier model"""

    def by_type(self, identifier_type):
        """Filter by identifier type"""
        return self.filter(identifier_type=identifier_type)

    def pan_identifiers(self):
        """Return PAN identifiers"""
        return self.filter(identifier_type='pan')

    def passport_identifiers(self):
        """Return passport identifiers"""
        return self.filter(identifier_type='passport')

    def driving_license_identifiers(self):
        """Return driving license identifiers"""
        return self.filter(identifier_type='driving_license')

    def aadhaar_identifiers(self):
        """Return Aadhaar identifiers"""
        return self.filter(identifier_type='aadhar_card')

    def expired(self):
        """Return expired identifiers"""
        today = timezone.now().date()
        return self.filter(expiry_date__lt=today)

    def valid(self):
        """Return valid (non-expired) identifiers"""
        today = timezone.now().date()
        return self.filter(
            Q(expiry_date__isnull=True) |
            Q(expiry_date__gte=today)
        )

    def expiring_soon(self, days=30):
        """Return identifiers expiring within specified days"""
        future_date = timezone.now().date() + timedelta(days=days)
        return self.filter(
            expiry_date__lte=future_date,
            expiry_date__gte=timezone.now().date()
        )

    def with_files(self):
        """Return identifiers with file attachments"""
        return self.exclude(file_blob='')

    def without_files(self):
        """Return identifiers without file attachments"""
        return self.filter(file_blob='')


class IdentifierManager(models.Manager):
    """Custom manager for Identifier model"""

    def get_queryset(self):
        return IdentifierQuerySet(self.model, using=self._db)

    def by_type(self, identifier_type):
        return self.get_queryset().by_type(identifier_type)

    def pan_identifiers(self):
        return self.get_queryset().pan_identifiers()

    def passport_identifiers(self):
        return self.get_queryset().passport_identifiers()

    def driving_license_identifiers(self):
        return self.get_queryset().driving_license_identifiers()

    def aadhaar_identifiers(self):
        return self.get_queryset().aadhaar_identifiers()

    def expired(self):
        return self.get_queryset().expired()

    def valid(self):
        return self.get_queryset().valid()

    def expiring_soon(self, days=30):
        return self.get_queryset().expiring_soon(days)

    def with_files(self):
        return self.get_queryset().with_files()

    def without_files(self):
        return self.get_queryset().without_files()


class ContactQuerySet(models.QuerySet):
    """Custom QuerySet for Contact model"""

    def by_type(self, contact_type):
        """Filter by contact type"""
        return self.filter(contact_type=contact_type)

    def residential(self):
        """Return residential contacts"""
        return self.filter(contact_type='RE')

    def office(self):
        """Return office contacts"""
        return self.filter(contact_type='OF')

    def primary(self):
        """Return primary contacts"""
        return self.filter(contact_type='PR')

    def by_email_domain(self, domain):
        """Filter by email domain"""
        return self.filter(email_address__icontains=f'@{domain}')

    def with_mobile(self):
        """Return contacts with mobile numbers"""
        return self.exclude(contact_number='')

    def without_mobile(self):
        """Return contacts without mobile numbers"""
        return self.filter(contact_number='')

    def self_contacts(self):
        """Return self contacts"""
        return self.filter(
            whose_email_address='SE',
            whose_contact_number='SE'
        )


class ContactManager(models.Manager):
    """Custom manager for Contact model"""

    def get_queryset(self):
        return ContactQuerySet(self.model, using=self._db)

    def by_type(self, contact_type):
        return self.get_queryset().by_type(contact_type)

    def residential(self):
        return self.get_queryset().residential()

    def office(self):
        return self.get_queryset().office()

    def primary(self):
        return self.get_queryset().primary()

    def by_email_domain(self, domain):
        return self.get_queryset().by_email_domain(domain)

    def with_mobile(self):
        return self.get_queryset().with_mobile()

    def without_mobile(self):
        return self.get_queryset().without_mobile()

    def self_contacts(self):
        return self.get_queryset().self_contacts()


class AddressQuerySet(models.QuerySet):
    """Custom QuerySet for Address model"""

    def by_city(self, city):
        """Filter by city"""
        return self.filter(city__iexact=city)

    def by_state(self, state):
        """Filter by state"""
        return self.filter(state__iexact=state)

    def by_country(self, country):
        """Filter by country"""
        return self.filter(country=country)

    def by_pincode(self, pincode):
        """Filter by pincode"""
        return self.filter(postalcode=pincode)

    def indian_addresses(self):
        """Return Indian addresses"""
        return self.filter(country='IND')

    def foreign_addresses(self):
        """Return foreign addresses"""
        return self.exclude(country='IND')

    def by_pincode_range(self, start_pin, end_pin):
        """Filter by pincode range"""
        return self.filter(
            postalcode__gte=start_pin,
            postalcode__lte=end_pin
        )


class AddressManager(models.Manager):
    """Custom manager for Address model"""

    def get_queryset(self):
        return AddressQuerySet(self.model, using=self._db)

    def by_city(self, city):
        return self.get_queryset().by_city(city)

    def by_state(self, state):
        return self.get_queryset().by_state(state)

    def by_country(self, country):
        return self.get_queryset().by_country(country)

    def by_pincode(self, pincode):
        return self.get_queryset().by_pincode(pincode)

    def indian_addresses(self):
        return self.get_queryset().indian_addresses()

    def foreign_addresses(self):
        return self.get_queryset().foreign_addresses()

    def by_pincode_range(self, start_pin, end_pin):
        return self.get_queryset().by_pincode_range(start_pin, end_pin)