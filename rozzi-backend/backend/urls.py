"""
URL configuration for backend project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
"""
from django.contrib import admin
from django.urls import path, include

# Django Admin Site Customization
admin.site.site_header = "Rozzi Administration"
admin.site.site_title = "Rozzi Admin"
admin.site.index_title = "Rozzi Management Dashboard"

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('core.urls')),  # Mobile app core API routes
    path('api/payments/', include('payments.urls')),  # Payments & subscriptions
]