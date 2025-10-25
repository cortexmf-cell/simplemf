"""
URL configuration for simplemf project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    # Root now served by main app (landing app removed)
    path('', include('apps.main.urls', namespace='main')),
    # Preserve UCC, members, user management routes
    path('ucc/', include('apps.ucc_management.urls', namespace='ucc_management')),
    path('members/', include('apps.members_app.urls', namespace='members_app')),
    path('user/', include('apps.user_management.urls', namespace='user_management')),
    # Include order management so 'Place Order' can be reached from the landing page
    path('orders/', include('apps.order_management.urls')),
    # Redirect /onboarding to members_app entry (new modular flows)
    path('onboarding/', RedirectView.as_view(pattern_name='members_app:entry', permanent=False)),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
