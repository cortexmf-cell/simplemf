from django.views import View
from django.shortcuts import render
from django.views.generic import TemplateView
from django.urls import reverse_lazy

class LandingPageView(TemplateView):
    template_name = 'landing/journey_selector.html'

class ModernOnboardingView(TemplateView):
    template_name = 'landing/modern_onboarding.html'
