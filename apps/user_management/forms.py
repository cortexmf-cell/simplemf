from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import CustomUser

class UserRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    mobile = forms.CharField(max_length=15, required=True)

    class Meta:
        model = CustomUser
        fields = ('email', 'mobile', 'username', 'password1', 'password2')

class UserLoginForm(AuthenticationForm):
    username = forms.CharField(label='Email or Mobile')
