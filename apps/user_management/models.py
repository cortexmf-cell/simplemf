from django.contrib.auth.models import AbstractUser
from django.db import models

class CustomUser(AbstractUser):
	email = models.EmailField(unique=True)
	mobile = models.CharField(max_length=15, unique=True)

	USERNAME_FIELD = 'email'
	REQUIRED_FIELDS = ['username', 'mobile']

	def __str__(self):
		return self.email
