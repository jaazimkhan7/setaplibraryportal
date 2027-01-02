"""
URL configuration for config project.
"""

from django.contrib import admin
from django.urls import path, include
from .views import homepage

urlpatterns = [
    path("", homepage, name="homepage"),
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("catalogue/", include("catalogue.urls")),
    path("student-services/", include("student_services.urls")),
    path("library-management/", include("library_management.urls")),
]