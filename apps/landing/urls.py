from django.urls import path
from . import views

app_name = 'landing'

urlpatterns = [
    # Main journey selector
    path('', views.LandingPageView.as_view(), name='landing_page'),
]
