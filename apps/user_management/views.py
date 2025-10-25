from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render, redirect
from django.contrib import messages
from .forms import UserRegisterForm, UserLoginForm

from .models import CustomUser
import logging

logger = logging.getLogger(__name__)


def register_view(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.email = form.cleaned_data['email']
            user.mobile = form.cleaned_data['mobile']
            user.username = form.cleaned_data['username']
            user.save()
            logger.info(f"User registered: {user.email}")
            messages.success(request, 'Registration successful!')
            login(request, user)
            # After registration, take user directly to investor onboarding for a smooth flow
            return redirect('ucc_management:investor_onboarding')
    else:
        # Prefill form with sample data for demo/testing
        initial_data = {
            'email': 'demo{}@example.com'.format(CustomUser.objects.count() + 1),
            'mobile': '90000000{:02d}'.format(CustomUser.objects.count() + 1),
            'username': 'demo_user{}'.format(CustomUser.objects.count() + 1),
        }
        form = UserRegisterForm(initial=initial_data)
    return render(request, 'user_management/register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        username_or_mobile = request.POST.get('username')
        password = request.POST.get('password')
        user = None
        # Try to authenticate by email or mobile; CustomUser.USERNAME_FIELD is 'email'
        try:
            user_obj = CustomUser.objects.get(email=username_or_mobile)
            user = authenticate(request, username=user_obj.email, password=password)
        except CustomUser.DoesNotExist:
            try:
                user_obj = CustomUser.objects.get(mobile=username_or_mobile)
                user = authenticate(request, username=user_obj.email, password=password)
            except CustomUser.DoesNotExist:
                user = None
        if user is not None:
            login(request, user)
            logger.info(f"User logged in: {user.email}")
            return redirect('user_management:profile')
        else:
            messages.error(request, 'Invalid email/mobile or password')
            # Re-render the form with error; preserve entered username for convenience
            return render(request, 'user_management/login.html', {'username': username_or_mobile})
    else:
        return render(request, 'user_management/login.html', {'username': ''})


@login_required
def profile_view(request):
    show_only_ucc = request.session.pop('just_registered', False)
    return render(request, 'user_management/profile.html', {'show_only_ucc': show_only_ucc})


def logout_view(request):
    if request.user and hasattr(request.user, 'email'):
        logger.info(f"User logged out: {request.user.email}")
    logout(request)
    return redirect('user_management:login')
