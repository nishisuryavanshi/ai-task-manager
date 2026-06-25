from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path('admin/', admin.site.urls),

    # Frontend pages
    path('', TemplateView.as_view(template_name='tasks/index.html'), name='home'),
    path('login/', TemplateView.as_view(template_name='registration/login.html'), name='login'),
    path('register/', TemplateView.as_view(template_name='registration/register.html'), name='register'),

    # REST API
    path('api/', include('tasks.urls')),

    # JWT auth endpoints
    path('api/auth/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]
