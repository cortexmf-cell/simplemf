from django.views.generic import TemplateView
from django.shortcuts import redirect
from django.contrib import messages
from .models import Member
from django.db import IntegrityError
from django.utils.text import get_valid_filename
from django.db import transaction
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile

class EntryPageView(TemplateView):
    """Entry page that lets user choose which onboarding journey to take.

    Dispatches to one of the modular onboarding flows based on either:
    - `?journey=stepwise|fast|complete` query param, or
    - a selection on the entry template.

    Template expected at: members_app/entry_page.html (create or reuse existing selector)
    """
    template_name = 'members_app/entry_page.html'

    def post(self, request, *args, **kwargs):
        journey = request.POST.get('journey') or request.GET.get('journey')
        if journey == 'stepwise':
            return redirect('members_app:onboarding_stepwise')
        if journey == 'fast':
            return redirect('members_app:onboarding_fast')
        if journey == 'complete':
            return redirect('members_app:onboarding_complete')
        # fallback: redirect to stepwise
        return redirect('members_app:onboarding_stepwise')


class OnboardingStepwiseView(TemplateView):
    template_name = 'members_app/onboarding_stepwise.html'


class OnboardingFastView(TemplateView):
    template_name = 'members_app/onboarding_fast.html'


class OnboardingCompleteView(TemplateView):
    template_name = 'members_app/onboarding_complete.html'


class OldLandingWithLoginView(TemplateView):
    """Legacy landing kept for backward compatibility. Shows login option and link back to entry."""
    template_name = 'landing/old_landing_with_login.html'


class MemberOnboardingView(TemplateView):
    template_name = 'members_app/modern_onboarding.html'

    def post(self, request, *args, **kwargs):
        # Validate minimal required fields
        arn = request.POST.get('arn')
        business_name = request.POST.get('business_name')
        business_email = request.POST.get('email')

        if not arn or not business_name or not business_email:
            messages.error(request, 'ARN, business name and email are required.')
            return redirect(request.path)

        uploaded = request.FILES.get('arn_certificate')

        # Prepare member instance without saving so we can attach file via FileField
        member = Member(
            arn_number=arn,
            business_name=business_name,
            business_pan=request.POST.get('pan') or '',
            business_email=business_email,
            contact_number=request.POST.get('phone') or '',
            gst_number=request.POST.get('gst') or None,
        )

        # Pre-check for duplicate ARN to avoid DB IntegrityError during save
        if Member.objects.filter(arn_number=arn).exists():
            messages.error(request, 'A member with this ARN already exists.')
            return redirect(request.path)

        try:
            # Save the member first so FileField.save can update the DB record (some storages
            # may rely on instance PK or expect the instance to be saved).
            member.save()

            print("DEBUG: Member saved, id=", member.id)
            print("DEBUG: uploaded is", bool(uploaded))
            if uploaded:
                print("DEBUG: uploaded name", uploaded.name, "size", getattr(uploaded, 'size', None))
                safe_name = get_valid_filename(uploaded.name)
                # Save via the configured storage to ensure the filename is returned and persisted
                storage_path = default_storage.save(f'arn_certificates/{safe_name}', ContentFile(uploaded.read()))
                print("DEBUG: storage_path returned:", storage_path)
                member.arn_certificate.name = storage_path
                member.save(update_fields=['arn_certificate'])
                print("DEBUG: member.arn_certificate.name after save:", member.arn_certificate.name)

        except Exception as exc:
            messages.error(request, f'Could not register member: {exc}')
            return redirect(request.path)

        messages.success(request, 'Business partner registration successful!')
        return redirect('main:onboarding')
