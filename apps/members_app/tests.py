from django.test import TestCase, Client
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from .models import Member
import os

class MemberOnboardingTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.url = reverse('members_app:member_onboarding')

    def test_member_creation_with_file(self):
        arn = 'ARN12345'
        data = {
            'arn': arn,
            'business_name': 'Test Business',
            'pan': 'ABCDE1234F',
            'email': 'owner@example.com',
            'phone': '9999999999',
            'gst': '27AAAAA0000A1Z5',
        }
        uploaded = SimpleUploadedFile('cert.pdf', b'PDF-DATA', content_type='application/pdf')

        response = self.client.post(self.url, data={**data}, files={'arn_certificate': uploaded}, follow=True)

        # Should redirect to onboarding page on success
        self.assertRedirects(response, reverse('main:onboarding'))

        # Member should be created
        member = Member.objects.filter(arn_number=arn).first()
        self.assertIsNotNone(member)
        self.assertEqual(member.business_name, 'Test Business')
        # Uploaded file should be attached
        self.assertTrue(bool(member.arn_certificate.name))
        # The filename should end with cert.pdf (sanitized)
        self.assertTrue(member.arn_certificate.name.endswith('cert.pdf'))

    def test_duplicate_arn_returns_error(self):
        arn = 'DUPARN'
        Member.objects.create(
            arn_number=arn,
            business_name='Existing',
            business_pan='PAN1234567',
            business_email='exist@example.com',
            contact_number='1111111111'
        )

        data = {
            'arn': arn,
            'business_name': 'New Business',
            'email': 'new@example.com',
        }

        response = self.client.post(self.url, data=data, follow=True)

        # Should not create a second member with same ARN
        members = Member.objects.filter(arn_number=arn)
        self.assertEqual(members.count(), 1)

        # Check that an error message about duplicate ARN was added
        messages = list(response.context.get('messages'))
        self.assertTrue(any('already exists' in m.message for m in messages))

# Create your tests here.
