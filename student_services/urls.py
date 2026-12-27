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
    path("favourites/", views.my_favourites, name="my_favourites"),
    path(
        "favourites/<int:book_id>/toggle/",
        views.toggle_favourite,
        name="toggle_favourite"
    ),
    path("active-loans/", views.my_active_loans, name="my_active_loans"),
    path("borrowing-history/", views.my_borrowing_history, name="my_borrowing_history"),
]
