from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    path('dashboard/', views.dashboard, name='dashboard'),
    path('', views.landing_page, name='home'),
    path('simulate/<int:payment_id>/', views.simulate_payment, name='simulate_payment'),
    
    path('mpesa/callback/', views.mpesa_callback, name='mpesa_callback'),
    
    path('attendant/', views.attendant_dashboard, name='attendant_dashboard'),
    path('attendant/release/<int:payment_id>/', views.release_water, name='release_water'),
    
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-report/', views.admin_report, name='admin_report'),
    path('admin-report/pdf/', views.admin_pdf_report, name='admin_pdf_report'),
]
