from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render, redirect
from django.contrib import messages
from .forms import UserRegisterForm, UserLoginForm

from .models import CustomUser
import logging

logger = logging.getLogger(__name__)


def register_view(request):
	DEBUG = True
	if request.method == 'POST':
		form = UserRegisterForm(request.POST)
		if DEBUG:
			print('POST data:', request.POST)
			print('Form errors:', form.errors)
			print('Cleaned data:', getattr(form, 'cleaned_data', None))
		if form.is_valid():
			user = form.save(commit=False)
			user.email = form.cleaned_data['email']
			user.mobile = form.cleaned_data['mobile']
			user.username = form.cleaned_data['username']
			user.save()
			logger.info(f"User registered: {user.email}")
			messages.success(request, 'Registration successful!')
			login(request, user)
			request.session['just_registered'] = True
			return redirect('user_management:profile')
	else:
		# Prefill form with sample data for demo/testing
		initial_data = {
			'email': 'demo{}@example.com'.format(CustomUser.objects.count()+1),
			'mobile': '90000000{:02d}'.format(CustomUser.objects.count()+1),
			'username': 'demo_user{}'.format(CustomUser.objects.count()+1),
		}
		form = UserRegisterForm(initial=initial_data)
	return render(request, 'user_management/register.html', {'form': form})


def login_view(request):
	if request.method == 'POST':
		username_or_mobile = request.POST.get('username')
		password = request.POST.get('password')
		user = None
		# Try to authenticate by email
		try:
			user_obj = CustomUser.objects.get(email=username_or_mobile)
			user = authenticate(request, email=user_obj.email, password=password)
		except CustomUser.DoesNotExist:
			# Try to authenticate by mobile
			try:
				user_obj = CustomUser.objects.get(mobile=username_or_mobile)
				user = authenticate(request, email=user_obj.email, password=password)
			except CustomUser.DoesNotExist:
				user = None
		if user is not None:
			login(request, user)
			logger.info(f"User logged in: {user.email}")
			return redirect('user_management:profile')
		else:
			messages.error(request, 'Invalid email/mobile or password')
		# Re-render the form with error
		return render(request, 'user_management/login.html', {'form': None})
	else:
		return render(request, 'user_management/login.html', {'form': None})


@login_required
def profile_view(request):
	show_only_ucc = request.session.pop('just_registered', False)
	return render(request, 'user_management/profile.html', {'show_only_ucc': show_only_ucc})

def logout_view(request):
	logger.info(f"User logged out: {request.user.email}")
	logout(request)
	return redirect('user_management:login')
