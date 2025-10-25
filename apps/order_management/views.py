import time
from django.urls import reverse
from django.views import View
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from .forms import OrderPlacementForm
from .models import Order

class OrderPlacementView(View):
    def get(self, request):
        from apps.ucc_management.models import UCC, Depository
        # Pick the first available investor (UCC) for demo/testing
        investor = UCC.objects.first()
        unique_ref = str(int(time.time() * 1000))  # Millisecond timestamp as unique number
        initial_data = {
            'mem_ord_ref_id': unique_ref,
            'type': 'p',
            'scheme': 'BSESCHEME001',
            'amount': 10000.00,
            'phys_or_demat': 'p',
            'investor': investor.id if investor else None,
        }
        form = OrderPlacementForm(initial=initial_data)
        # Set depository_acct queryset for initial GET
        if investor:
            form.fields['depository_acct'].queryset = Depository.objects.filter(ucc=investor)
        else:
            form.fields['depository_acct'].queryset = Depository.objects.none()
        return render(request, 'order_management/order_place.html', {'form': form})

    def post(self, request):
        form = OrderPlacementForm(request.POST)
        if form.is_valid():
            order = form.save()
            return redirect('order_preview', order_id=order.id)
        return render(request, 'order_management/order_place.html', {'form': form})

class OrderPreviewView(View):
    def get(self, request, order_id):
        order = get_object_or_404(Order, id=order_id)
        return render(request, 'order_management/order_preview.html', {'order': order})

    def post(self, request, order_id):
        order = get_object_or_404(Order, id=order_id)
        # Dummy payment page: just redirect to order status
        return redirect('order_status', order_id=order.id)

class PaymentDummyView(View):
    def get(self, request, order_id):
        return render(request, 'order_management/payment_dummy.html', {'order_id': order_id})

    def post(self, request, order_id):
        return redirect('order_status', order_id=order_id)

class OrderStatusView(View):
    def get(self, request, order_id):
        order = get_object_or_404(Order, id=order_id)
        payment_status = 'Success'  # Dummy status
        return render(request, 'order_management/order_status.html', {'order': order, 'payment_status': payment_status})

class OrderSuccessView(View):
    def get(self, request, order_id=None):
        # Optionally show a message, then redirect to landing
        return redirect('main:onboarding')
