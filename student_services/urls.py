
from django.urls import path
from . import views

app_name = "student_services"

urlpatterns = [
    path("request/", views.submit_request, name="submit_request"),
    path("my-requests/", views.my_requests, name="my_requests"),
    path("manage-requests/", views.manage_requests, name="manage_requests"),
    path(
        "manage-requests/<int:request_id>/process/",
        views.process_request,
        name="process_request"
    ),
]
