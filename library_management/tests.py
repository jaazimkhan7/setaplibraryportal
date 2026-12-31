from datetime import datetime, date, timedelta

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone

from catalogue.models import Book, BookCopy
from student_services.models import BorrowingRequest, Loan
from .models import Requisition


class LibraryManagementTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        User = get_user_model()

        admin_group, _ = Group.objects.get_or_create(
            name="Administrator"
        )

        librarian_group, _ = Group.objects.get_or_create(
            name="Librarian"
        )

        student_group, _ = Group.objects.get_or_create(
            name="Student"
        )

        cls.admin = User.objects.create_user(
            username="test_admin"
        )

        cls.admin.groups.add(admin_group)

        cls.librarian = User.objects.create_user(
            username="test_librarian"
        )

        cls.librarian.groups.add(librarian_group)

        cls.other_librarian = User.objects.create_user(
            username="other_test_librarian"
        )

        cls.other_librarian.groups.add(librarian_group)

        cls.student = User.objects.create_user(
            username="test_student"
        )

        cls.student.groups.add(student_group)

        cls.book = Book.objects.create(
            title="Test Programming Book",
            author="Test Author",
            isbn="9780000000001",
            category="Programming",
        )

        cls.other_book = Book.objects.create(
            title="Test Networking Book",
            author="Test Author",
            isbn="9780000000002",
            category="Computer Networking",
        )

        cls.copy = BookCopy.objects.create(
            book=cls.book,
            accession_number="TEST001",
            is_available=False,
        )

        cls.returned_copy = BookCopy.objects.create(
            book=cls.book,
            accession_number="TEST002",
            is_available=True,
        )

        BookCopy.objects.create(
            book=cls.other_book,
            accession_number="TEST003",
            is_available=True,
        )

        BorrowingRequest.objects.create(
            student=cls.student,
            book=cls.book,
            status="Pending",
        )

        cls.active_loan = Loan.objects.create(
            student=cls.student,
            book=cls.book,
            copy=cls.copy,
            due_date=timezone.localdate() - timedelta(days=1),
        )

        Loan.objects.filter(
            pk=cls.active_loan.pk
        ).update(
            issued_at=timezone.make_aware(
                datetime(2025, 1, 15, 12)
            )
        )

        cls.returned_loan = Loan.objects.create(
            student=cls.student,
            book=cls.book,
            copy=cls.returned_copy,
            due_date=date(2025, 1, 10),
            returned_at=timezone.make_aware(
                datetime(2025, 1, 5, 12)
            ),
        )

        Loan.objects.filter(
            pk=cls.returned_loan.pk
        ).update(
            issued_at=timezone.make_aware(
                datetime(2024, 12, 25, 12)
            )
        )

        cls.requisition = Requisition.objects.create(
            title="Test Programming Book",
            author="Test Author",
            isbn="9780000000001",
            department="Programming",
            quantity=1,
            justification="Automated test",
            requested_by=cls.librarian,
        )

        cls.other_requisition = Requisition.objects.create(
            title="Other Test Requisition",
            author="Test Author",
            department="Computer Networking",
            quantity=1,
            justification="Automated test",
            requested_by=cls.other_librarian,
        )

    def requisition_data(self):

        return {
            "title": "New Test Requisition",
            "author": "Test Author",
            "isbn": "9780000000001",
            "department": "Programming",
            "quantity": 2,
            "justification": "Automated test",
        }

    def test_librarian_can_open_requisition_form(self):

        self.client.force_login(self.librarian)

        response = self.client.get(
            reverse("library_management:create_requisition")
        )

        self.assertEqual(response.status_code, 200)

    def test_librarian_can_submit_requisition(self):

        self.client.force_login(self.librarian)

        data = self.requisition_data()

        data["status"] = "Approved"
        data["requested_by"] = self.admin.pk

        response = self.client.post(
            reverse("library_management:create_requisition"),
            data,
        )

        self.assertRedirects(
            response,
            reverse("library_management:my_requisitions"),
        )

        requisition = Requisition.objects.get(
            title="New Test Requisition"
        )

        self.assertEqual(requisition.status, "Pending")
        self.assertEqual(requisition.requested_by, self.librarian)
        self.assertEqual(requisition.quantity, 2)

    def test_invalid_quantity_is_rejected(self):

        self.client.force_login(self.librarian)

        data = self.requisition_data()
        data["quantity"] = 0

        response = self.client.post(
            reverse("library_management:create_requisition"),
            data,
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("quantity", response.context["form"].errors)

        self.assertFalse(
            Requisition.objects.filter(
                title="New Test Requisition"
            ).exists()
        )

    def test_librarian_sees_only_own_requisitions(self):

        self.client.force_login(self.librarian)

        response = self.client.get(
            reverse("library_management:my_requisitions")
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            list(response.context["requisitions"]),
            [self.requisition],
        )

    def test_administrator_can_view_all_requisitions(self):

        self.client.force_login(self.admin)

        response = self.client.get(
            reverse("library_management:manage_requisitions")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["requisitions"].count(), 2
        )

    def test_administrator_can_open_review_form(self):

        self.client.force_login(self.admin)

        response = self.client.get(
            reverse(
                "library_management:process_requisition",
                args=[self.requisition.pk],
            )
        )

        self.assertEqual(response.status_code, 200)

    def test_administrator_can_approve_requisition(self):

        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                "library_management:process_requisition",
                args=[self.requisition.pk],
            ),
            {
                "status": "Approved",
                "remarks": "Approved for testing",
            },
        )

        self.assertRedirects(
            response,
            reverse("library_management:manage_requisitions"),
        )

        self.requisition.refresh_from_db()

        self.assertEqual(
            self.requisition.status, "Approved"
        )

        self.assertEqual(
            self.requisition.processed_by, self.admin
        )

        self.assertIsNotNone(
            self.requisition.processed_at
        )

        self.assertEqual(Book.objects.count(), 2)

    def test_administrator_can_reject_requisition(self):

        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                "library_management:process_requisition",
                args=[self.requisition.pk],
            ),
            {
                "status": "Rejected",
                "remarks": "Rejected for testing",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.requisition.refresh_from_db()

        self.assertEqual(
            self.requisition.status, "Rejected"
        )

        self.assertEqual(
            self.requisition.remarks,
            "Rejected for testing",
        )

    def test_requisition_cannot_be_processed_twice(self):

        self.client.force_login(self.admin)

        url = reverse(
            "library_management:process_requisition",
            args=[self.requisition.pk],
        )

        self.client.post(
            url,
            {
                "status": "Approved",
                "remarks": "First decision",
            },
        )

        self.client.post(
            url,
            {
                "status": "Rejected",
                "remarks": "Second decision",
            },
        )

        self.requisition.refresh_from_db()

        self.assertEqual(
            self.requisition.status, "Approved"
        )

        self.assertEqual(
            self.requisition.remarks,
            "First decision",
        )

    def test_invalid_decision_is_rejected(self):

        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                "library_management:process_requisition",
                args=[self.requisition.pk],
            ),
            {
                "status": "Pending",
                "remarks": "",
            },
        )

        self.assertEqual(response.status_code, 200)

        self.requisition.refresh_from_db()

        self.assertEqual(
            self.requisition.status, "Pending"
        )

    def test_monthly_report_accuracy(self):

        self.client.force_login(self.librarian)

        response = self.client.get(
            reverse("library_management:monthly_report"),
            {"month": 1, "year": 2025},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["issued_count"], 1)
        self.assertEqual(response.context["returned_count"], 1)

        self.assertEqual(
            list(response.context["issued_loans"]),
            [self.active_loan],
        )

        self.assertEqual(
            list(response.context["returned_loans"]),
            [self.returned_loan],
        )

    def test_invalid_month_is_rejected(self):

        self.client.force_login(self.librarian)

        response = self.client.get(
            reverse("library_management:monthly_report"),
            {"month": 13, "year": 2025},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("month", response.context["form"].errors)

    def test_department_report_accuracy(self):

        self.client.force_login(self.librarian)

        response = self.client.get(
            reverse("library_management:department_report")
        )

        self.assertEqual(response.status_code, 200)

        departments = {
            item["name"]: item
            for item in response.context["departments"]
        }

        self.assertEqual(len(departments), 2)

        self.assertEqual(
            departments["Programming"]["total_books"], 1
        )

        self.assertEqual(
            departments["Programming"]["total_copies"], 2
        )

        self.assertEqual(
            departments["Programming"]["available_copies"], 1
        )

    def test_department_report_filter(self):

        self.client.force_login(self.librarian)

        response = self.client.get(
            reverse("library_management:department_report"),
            {"department": "Programming"},
        )

        self.assertEqual(response.status_code, 200)

        departments = response.context["departments"]

        self.assertEqual(len(departments), 1)
        self.assertEqual(departments[0]["name"], "Programming")

    def test_dashboard_statistics(self):

        self.client.force_login(self.admin)

        response = self.client.get(
            reverse("library_management:dashboard")
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.context["total_books"], 2)
        self.assertEqual(response.context["total_copies"], 3)
        self.assertEqual(response.context["available_copies"], 2)
        self.assertEqual(response.context["unavailable_copies"], 1)
        self.assertEqual(response.context["total_students"], 1)
        self.assertEqual(response.context["active_loans"], 1)
        self.assertEqual(response.context["overdue_loans"], 1)
        self.assertEqual(response.context["pending_requests"], 1)
        self.assertEqual(response.context["pending_requisitions"], 2)

    def test_administrator_can_access_reports(self):

        self.client.force_login(self.admin)

        for name in [
            "monthly_report",
            "department_report",
        ]:

            response = self.client.get(
                reverse(f"library_management:{name}")
            )

            self.assertEqual(response.status_code, 200)

    def test_students_cannot_access_management_features(self):

        self.client.force_login(self.student)

        for name in [
            "create_requisition",
            "my_requisitions",
            "manage_requisitions",
            "monthly_report",
            "department_report",
            "dashboard",
        ]:

            response = self.client.get(
                reverse(f"library_management:{name}")
            )

            self.assertEqual(response.status_code, 403)

        response = self.client.get(
            reverse(
                "library_management:process_requisition",
                args=[self.requisition.pk],
            )
        )

        self.assertEqual(response.status_code, 403)

    def test_librarian_cannot_access_admin_features(self):

        self.client.force_login(self.librarian)

        for name in [
            "dashboard",
            "manage_requisitions",
        ]:

            response = self.client.get(
                reverse(f"library_management:{name}")
            )

            self.assertEqual(response.status_code, 403)

        response = self.client.post(
            reverse(
                "library_management:process_requisition",
                args=[self.requisition.pk],
            ),
            {"status": "Approved"},
        )

        self.assertEqual(response.status_code, 403)

        self.requisition.refresh_from_db()

        self.assertEqual(
            self.requisition.status, "Pending"
        )

    def test_unauthenticated_user_requires_login(self):

        response = self.client.get(
            reverse("library_management:dashboard")
        )

        self.assertEqual(response.status_code, 302)