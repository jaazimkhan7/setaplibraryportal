
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone

from accounts.permissions import roles_required, STUDENT, LIBRARIAN
from catalogue.models import Book, BookCopy
from accounts.models import get_policy
from django.db import transaction
from datetime import timedelta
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
    ).prefetch_related(
        "book__copies"
    ).order_by("-requested_at")

    for item in requests:
        item.available_copies = item.book.copies.filter(
            is_available=True
        )

    active_loans = Loan.objects.filter(
        returned_at__isnull=True
    ).select_related(
        "student", "book", "copy"
    ).order_by("-issued_at")

    return render(request, "student_services/manage_requests.html", {
        "requests": requests,
        "active_loans": active_loans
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


@login_required
@roles_required(LIBRARIAN)
@require_POST
def issue_book(request, request_id):
    borrowing_request = get_object_or_404(
        BorrowingRequest, id=request_id, status="Approved"
    )

    copy_id = request.POST.get("copy_id")

    if Loan.objects.filter(borrowing_request=borrowing_request).exists():
        messages.error(request, "This request has already been issued.")
        return redirect("student_services:manage_requests")

    if not copy_id:
        messages.error(request, "Please select a book copy.")
        return redirect("student_services:manage_requests")

    # Check that the selected copy belongs to this book and is available.
    if not BookCopy.objects.filter(
        id=copy_id,
        book=borrowing_request.book,
        is_available=True
    ).exists():
        messages.error(request, "This book copy is unavailable.")
        return redirect("student_services:manage_requests")

    with transaction.atomic():
        book_copy = get_object_or_404(
            BookCopy.objects.select_for_update(),
            id=copy_id,
            book=borrowing_request.book,
            is_available=True
        )

        policy = get_policy()
        due_date = timezone.localdate() + timedelta(
            days=policy.borrowing_days
        )

        Loan.objects.create(
            borrowing_request=borrowing_request,
            student=borrowing_request.student,
            book=borrowing_request.book,
            copy=book_copy,
            due_date=due_date
        )

        book_copy.is_available = False
        book_copy.save(update_fields=["is_available"])

    messages.success(request, "Book issued successfully.")
    return redirect("student_services:manage_requests")


@login_required
@roles_required(LIBRARIAN)
@require_POST
def return_book(request, loan_id):
    with transaction.atomic():
        loan = get_object_or_404(
            Loan.objects.select_for_update(),
            id=loan_id,
            returned_at__isnull=True
        )

        today = timezone.localdate()
        policy = get_policy()

        overdue_days = max(0, (today - loan.due_date).days)

        loan.fine_amount = overdue_days * policy.daily_fine_rate
        loan.returned_at = timezone.now()
        loan.save(update_fields=["fine_amount", "returned_at"])

        if loan.copy:
            book_copy = BookCopy.objects.select_for_update().get(
                id=loan.copy_id
            )
            book_copy.is_available = True
            book_copy.save(update_fields=["is_available"])

    messages.success(request, "Book returned successfully.")
    return redirect("student_services:manage_requests")

