
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone

from accounts.permissions import roles_required, STUDENT, LIBRARIAN
from catalogue.models import Book
from .models import BorrowingRequest
from .forms import BorrowingRequestForm


@login_required
@roles_required(STUDENT)
def submit_request(request):
    if request.method == "POST":
        form = BorrowingRequestForm(request.POST)
        if form.is_valid():
            borrowing_request = form.save(commit=False)
            borrowing_request.student = request.user
            borrowing_request.save()
            messages.success(request, "Borrowing request submitted successfully.")
            return redirect("student_services:my_requests")
    else:
        form = BorrowingRequestForm()

    return render(request, "student_services/submit_request.html", {
        "form": form
    })


@login_required
@roles_required(STUDENT)
def my_requests(request):
    requests = BorrowingRequest.objects.filter(
        student=request.user
    ).select_related("book").order_by("-requested_at")

    return render(request, "student_services/my_requests.html", {
        "requests": requests
    })


@login_required
@roles_required(LIBRARIAN)
def manage_requests(request):
    requests = BorrowingRequest.objects.select_related(
        "student", "book"
    ).order_by("-requested_at")

    return render(request, "student_services/manage_requests.html", {
        "requests": requests
    })


@login_required
@roles_required(LIBRARIAN)
def process_request(request, request_id):
    borrowing_request = get_object_or_404(
        BorrowingRequest, id=request_id
    )

    if request.method == "POST":
        action = request.POST.get("action")

        if borrowing_request.status != "Pending":
            messages.error(request, "This request has already been processed.")
            return redirect("student_services:manage_requests")

        if action == "approve":
            borrowing_request.status = "Approved"
        elif action == "reject":
            borrowing_request.status = "Rejected"
        else:
            messages.error(request, "Invalid action.")
            return redirect("student_services:manage_requests")

        borrowing_request.processed_by = request.user
        borrowing_request.processed_at = timezone.now()
        borrowing_request.save()

        messages.success(request, "Request processed successfully.")

    return redirect("student_services:manage_requests")
