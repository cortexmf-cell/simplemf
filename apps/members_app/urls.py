from django.urls import path
from . import views

app_name = 'members_app'

urlpatterns = [
    # Entry page that decides which modular onboarding journey to start
    path('', views.EntryPageView.as_view(), name='entry'),

    # New modular onboarding journeys
    path('onboarding/stepwise/', views.OnboardingStepwiseView.as_view(), name='onboarding_stepwise'),
    path('onboarding/fast/', views.OnboardingFastView.as_view(), name='onboarding_fast'),
    path('onboarding/complete/', views.OnboardingCompleteView.as_view(), name='onboarding_complete'),

    # Legacy landing with login option (kept for backward compatibility)
    path('landing/', views.OldLandingWithLoginView.as_view(), name='old_landing'),

    # Keep the previous MemberOnboarding view under a legacy path so it remains accessible
    path('onboarding/legacy/', views.MemberOnboardingView.as_view(), name='member_onboarding'),
]
