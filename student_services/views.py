
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone

from accounts.permissions import roles_required, STUDENT, LIBRARIAN
from catalogue.models import Book
from .models import BorrowingRequest, Favourite, Loan
from .forms import BorrowingRequestForm
from django.views.decorators.http import require_POST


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

@login_required
@roles_required(STUDENT)
def my_favourites(request):
    favourites = Favourite.objects.filter(
        student=request.user
    ).select_related("book").order_by("-added_at")

    return render(request, "student_services/my_favourites.html", {
        "favourites": favourites
    })


@login_required
@roles_required(STUDENT)
@require_POST
def toggle_favourite(request, book_id):
    book = get_object_or_404(Book, id=book_id)

    favourite = Favourite.objects.filter(
        student=request.user,
        book=book
    ).first()

    if favourite:
        favourite.delete()
        messages.success(request, "Book removed from favourites.")
    else:
        Favourite.objects.create(
            student=request.user,
            book=book
        )
        messages.success(request, "Book added to favourites.")

    return redirect("catalogue:book_list")

@login_required
@roles_required(STUDENT)
def my_active_loans(request):
    loans = Loan.objects.filter(
        student=request.user,
        returned_at__isnull=True
    ).select_related("book").order_by("-issued_at")

    return render(request, "student_services/my_active_loans.html", {
        "loans": loans
    })


@login_required
@roles_required(STUDENT)
def my_borrowing_history(request):
    loans = Loan.objects.filter(
        student=request.user,
        returned_at__isnull=False
    ).select_related("book").order_by("-returned_at")

    return render(request, "student_services/my_borrowing_history.html", {
        "loans": loans
    })