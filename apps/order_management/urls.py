from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('place/', views.OrderPlacementView.as_view(), name='order_place'),
    path('preview/<int:order_id>/', views.OrderPreviewView.as_view(), name='order_preview'),
    path('pay/<int:order_id>/', views.PaymentDummyView.as_view(), name='payment_dummy'),
    path('status/<int:order_id>/', views.OrderStatusView.as_view(), name='order_status'),
    path('success/<int:order_id>/', views.OrderSuccessView.as_view(), name='order_success'),
]