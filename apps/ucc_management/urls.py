from django.urls import path
from . import views
from django.views.generic import RedirectView

urlpatterns = [
    path('', RedirectView.as_view(pattern_name='ucc_create_step1', permanent=False)),
    path('create/', RedirectView.as_view(pattern_name='ucc_create_step1', permanent=False)),
    path('create/step1/', views.ucc_create_step1, name='ucc_create_step1'),
    path('create/step2/', views.ucc_create_step2, name='ucc_create_step2'),
    path('create/step3/', views.ucc_create_step3, name='ucc_create_step3'),
    path('create/step4/', views.ucc_create_step4, name='ucc_create_step4'),
    path('create/step5/', views.ucc_create_step5, name='ucc_create_step5'),
    path('create/step6/', views.ucc_create_step6, name='ucc_create_step6'),
    path('success/', views.ucc_creation_success, name='ucc_creation_success'),
    path('validate/', views.validate_form_field, name='validate_form_field'),
    path('ucc/start-new/', views.ucc_start_new, name='ucc_start_new'),
]

