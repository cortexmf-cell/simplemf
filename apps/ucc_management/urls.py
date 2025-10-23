from django.urls import path
from . import views
from django.views.generic import RedirectView

urlpatterns = [
    # Main onboarding selection
    path('', RedirectView.as_view(pattern_name='onboarding_select', permanent=False)),
    path('onboard/', views.onboarding_select, name='onboarding_select'),

    # Member onboarding flow (for distributors/ARNs)
    path('onboard/member/', views.member_onboarding, name='member_onboarding'),

    # Investor onboarding flow (for direct investors)
    path('onboard/investor/', views.investor_onboarding, name='investor_onboarding'),
    path('onboard/investor/journey/', views.investor_journey_select, name='investor_journey_select'),

    # UCC Creation steps (common for both flows after onboarding)
    path('create/', RedirectView.as_view(pattern_name='onboarding_select', permanent=False)),
    path('create/step1/', views.ucc_create_step1, name='ucc_create_step1'),
    path('create/step2/', views.ucc_create_step2, name='ucc_create_step2'),
    path('create/step3/', views.ucc_create_step3, name='ucc_create_step3'),
    path('create/step4/', views.ucc_create_step4, name='ucc_create_step4'),
    path('create/step5/', views.ucc_create_step5, name='ucc_create_step5'),
    path('create/step6/', views.ucc_create_step6, name='ucc_create_step6'),
    path('success/', views.ucc_creation_success, name='ucc_creation_success'),

    # Utilities
    path('validate/', views.validate_form_field, name='validate_form_field'),
    path('ucc/start-new/', views.ucc_start_new, name='ucc_start_new'),
]

