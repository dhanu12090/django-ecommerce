from django.urls import path
from . import views

urlpatterns = [
    # Example: login page
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
]
