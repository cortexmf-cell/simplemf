from django.urls import path
from . import views

urlpatterns = [
    path('create/', views.create_ucc, name='create_ucc'),
    path('success/', views.ucc_creation_success, name='ucc_creation_success'),
    path('validate/', views.validate_form_field, name='validate_form_field'),
]
