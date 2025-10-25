from django.db import models

# Create your models here.
class Member(models.Model):
    arn_number = models.CharField(max_length=50, unique=True)
    business_name = models.CharField(max_length=200)
    business_pan = models.CharField(max_length=10)
    business_email = models.EmailField()
    contact_number = models.CharField(max_length=15)
    gst_number = models.CharField(max_length=15, blank=True, null=True)
    arn_certificate = models.FileField(upload_to='arn_certificates/', null=True)
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.business_name} ({self.arn_number})"
