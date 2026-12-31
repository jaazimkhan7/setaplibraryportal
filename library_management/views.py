from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.db import transaction
from django.db.models import Count, Q

from catalogue.models import Book, BookCopy
from student_services.models import Loan, BorrowingRequest

from accounts.permissions import (
    roles_required,
    ADMINISTRATOR,
    LIBRARIAN,
    STUDENT,
)

from .models import Requisition

from .forms import (
    RequisitionForm,
    RequisitionDecisionForm,
    MonthlyReportForm,
    DepartmentReportForm,
)


# -----------------------------------------
# PURCHASE REQUISITIONS
# -----------------------------------------

@roles_required(LIBRARIAN)
def create_requisition(request):

    if request.method == "POST":
        form = RequisitionForm(request.POST)

        if form.is_valid():
            requisition = form.save(commit=False)
            requisition.requested_by = request.user
            requisition.save()

            messages.success(
                request,
                "Purchase requisition submitted successfully."
            )

            return redirect(
                "library_management:my_requisitions"
            )

    else:
        form = RequisitionForm()

    return render(
        request,
        "library_management/requisition_form.html",
        {"form": form},
    )


@roles_required(LIBRARIAN)
def my_requisitions(request):

    requisitions = Requisition.objects.filter(
        requested_by=request.user
    ).order_by("-requested_at")

    return render(
        request,
        "library_management/requisition_list.html",
        {"requisitions": requisitions},
    )


@roles_required(ADMINISTRATOR)
def manage_requisitions(request):

    requisitions = Requisition.objects.select_related(
        "requested_by", "processed_by"
    ).order_by("-requested_at")

    return render(
        request,
        "library_management/manage_requisitions.html",
        {"requisitions": requisitions},
    )


@roles_required(ADMINISTRATOR)
def process_requisition(request, requisition_id):

    requisition = get_object_or_404(
        Requisition,
        pk=requisition_id,
    )

    if requisition.status != "Pending":

        messages.error(
            request,
            "This requisition has already been processed."
        )

        return redirect(
            "library_management:manage_requisitions"
        )

    if request.method == "POST":

        form = RequisitionDecisionForm(request.POST)

        if form.is_valid():

            with transaction.atomic():

                requisition = get_object_or_404(
                    Requisition.objects.select_for_update(),
                    pk=requisition_id,
                )

                if requisition.status != "Pending":

                    messages.error(
                        request,
                        "This requisition has already been processed."
                    )

                    return redirect(
                        "library_management:manage_requisitions"
                    )

                requisition.status = form.cleaned_data["status"]
                requisition.remarks = form.cleaned_data["remarks"]
                requisition.processed_by = request.user
                requisition.processed_at = timezone.now()
                requisition.save()

            messages.success(
                request,
                "Requisition processed successfully."
            )

            return redirect(
                "library_management:manage_requisitions"
            )

    else:
        form = RequisitionDecisionForm()

    return render(
        request,
        "library_management/process_requisition.html",
        {
            "form": form,
            "requisition": requisition,
        },
    )


# -----------------------------------------
# MONTHLY CIRCULATION REPORT
# -----------------------------------------

@roles_required(LIBRARIAN, ADMINISTRATOR)
def monthly_report(request):

    today = timezone.localdate()

    form = MonthlyReportForm(
        request.GET or {
            "month": today.month,
            "year": today.year,
        }
    )

    issued_loans = Loan.objects.none()
    returned_loans = Loan.objects.none()

    if form.is_valid():

        month = form.cleaned_data["month"]
        year = form.cleaned_data["year"]

        issued_loans = Loan.objects.filter(
            issued_at__month=month,
            issued_at__year=year,
        ).select_related(
            "book", "student", "copy"
        ).order_by("-issued_at")

        returned_loans = Loan.objects.filter(
            returned_at__month=month,
            returned_at__year=year,
        ).select_related(
            "book", "student", "copy"
        ).order_by("-returned_at")

    return render(
        request,
        "library_management/monthly_report.html",
        {
            "form": form,
            "issued_loans": issued_loans,
            "returned_loans": returned_loans,
            "issued_count": issued_loans.count(),
            "returned_count": returned_loans.count(),
        },
    )


# -----------------------------------------
# ADMINISTRATOR DASHBOARD
# -----------------------------------------

@roles_required(ADMINISTRATOR)
def dashboard(request):

    today = timezone.localdate()

    active_loans = Loan.objects.filter(
        returned_at__isnull=True
    )

    context = {

        "total_books": Book.objects.count(),

        "total_copies": BookCopy.objects.count(),

        "available_copies": BookCopy.objects.filter(
            is_available=True
        ).count(),

        "unavailable_copies": BookCopy.objects.filter(
            is_available=False
        ).count(),

        "total_students": get_user_model().objects.filter(
            groups__name=STUDENT
        ).distinct().count(),

        "active_loans": active_loans.count(),

        "overdue_loans": active_loans.filter(
            due_date__lt=today
        ).count(),

        "pending_requests": BorrowingRequest.objects.filter(
            status="Pending"
        ).count(),

        "pending_requisitions": Requisition.objects.filter(
            status="Pending"
        ).count(),

        "issued_this_month": Loan.objects.filter(
            issued_at__month=today.month,
            issued_at__year=today.year
        ).count(),

        "returned_this_month": Loan.objects.filter(
            returned_at__month=today.month,
            returned_at__year=today.year
        ).count(),

        "recent_loans": Loan.objects.select_related(
            "book", "student"
        ).order_by("-issued_at")[:5],

        "recent_requisitions": Requisition.objects.select_related(
            "requested_by"
        ).order_by("-requested_at")[:5],

    }

    return render(
        request,
        "library_management/dashboard.html",
        context,
    )


# -----------------------------------------
# DEPARTMENT-WISE BOOK REPORT
# -----------------------------------------

@roles_required(LIBRARIAN, ADMINISTRATOR)
def department_report(request):

    form = DepartmentReportForm(request.GET)

    departments = {}

    if form.is_valid():

        selected_department = form.cleaned_data["department"]

        books = Book.objects.annotate(

            total_copies=Count(
                "copies",
                distinct=True
            ),

            available_copies=Count(
                "copies",
                filter=Q(copies__is_available=True),
                distinct=True
            ),

        ).order_by("category", "title")

        if selected_department:

            books = books.filter(
                category=selected_department
            )

        for book in books:

            department = departments.setdefault(
                book.category,
                {
                    "name": book.category or "Unspecified Category",
                    "total_books": 0,
                    "total_copies": 0,
                    "available_copies": 0,
                    "books": [],
                }
            )

            department["total_books"] += 1
            department["total_copies"] += book.total_copies
            department["available_copies"] += book.available_copies
            department["books"].append(book)

    return render(
        request,
        "library_management/department_report.html",
        {
            "form": form,
            "departments": list(departments.values()),
        },
    )