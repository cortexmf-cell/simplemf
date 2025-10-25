from django.urls import path
from django.views.generic import RedirectView
from . import views

app_name = 'ucc_management'

urlpatterns = [
    # Onboarding Selection Routes
    path('onboarding-select/', views.onboarding_select, name='onboarding_select'),
    path('member-onboarding/', views.member_onboarding, name='member_onboarding'),
    path('investor-onboarding/', views.investor_onboarding, name='investor_onboarding'),
    path('investor-journey/', views.investor_journey_select, name='investor_journey_select'),

    # Smart Onboarding Routes
    path('smart-onboarding/', views.SmartOnboardingView.as_view(), name='smart_onboarding'),
    path('get-nri-fields/', views.get_nri_fields, name='get_nri_fields'),
    path('get-indian-fields/', views.get_indian_fields, name='get_indian_fields'),

    # UCC Creation Steps
    path('create/step1/', views.ucc_create_step1, name='ucc_create_step1'),
    path('create/step2/', views.ucc_create_step2, name='ucc_create_step2'),
    path('create/step3/', views.ucc_create_step3, name='ucc_create_step3'),
    path('create/step4/', views.ucc_create_step4, name='ucc_create_step4'),
    path('create/step5/', views.ucc_create_step5, name='ucc_create_step5'),
    path('create/step6/', views.ucc_create_step6, name='ucc_create_step6'),

    # Validation endpoint used by the create UCC form JS
    path('validate-form/', views.validate_form_field, name='validate_form_field'),

    # Redirects and utilities
    path('', RedirectView.as_view(pattern_name='ucc_management:onboarding_select', permanent=False)),
    path('start-new/', views.ucc_start_new, name='ucc_start_new'),
    path('success/', views.ucc_creation_success, name='ucc_creation_success'),
]
