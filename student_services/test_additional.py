
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User, Group
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalogue.models import Book, BookCopy
from .models import BorrowingRequest, Favourite, Loan


class StudentServicesAdditionalTests(TestCase):

    def setUp(self):
        self.student_group, _ = Group.objects.get_or_create(
            name="Student"
        )
        self.librarian_group, _ = Group.objects.get_or_create(
            name="Librarian"
        )

        self.student = User.objects.create_user(
            username="student_one",
            password="testpassword123"
        )
        self.student.groups.add(self.student_group)

        self.other_student = User.objects.create_user(
            username="student_two",
            password="testpassword123"
        )
        self.other_student.groups.add(self.student_group)

        self.librarian = User.objects.create_user(
            username="librarian_one",
            password="testpassword123"
        )
        self.librarian.groups.add(self.librarian_group)

        self.book = Book.objects.create(
            title="Student One Book",
            author="Test Author",
            isbn="1111111111111"
        )

        self.other_book = Book.objects.create(
            title="Student Two Book",
            author="Test Author",
            isbn="2222222222222"
        )

    def test_student_cannot_view_another_students_requests(self):
        BorrowingRequest.objects.create(
            student=self.student,
            book=self.book
        )
        BorrowingRequest.objects.create(
            student=self.other_student,
            book=self.other_book
        )

        self.client.force_login(self.student)

        response = self.client.get(
            reverse("student_services:my_requests")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Student One Book")
        self.assertNotContains(response, "Student Two Book")

    def test_student_cannot_view_another_students_active_loans(self):
        Loan.objects.create(
            student=self.student,
            book=self.book,
            due_date=date.today()
        )
        Loan.objects.create(
            student=self.other_student,
            book=self.other_book,
            due_date=date.today()
        )

        self.client.force_login(self.student)

        response = self.client.get(
            reverse("student_services:my_active_loans")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Student One Book")
        self.assertNotContains(response, "Student Two Book")

    def test_student_cannot_view_another_students_history(self):
        Loan.objects.create(
            student=self.student,
            book=self.book,
            due_date=date.today(),
            returned_at=timezone.now()
        )
        Loan.objects.create(
            student=self.other_student,
            book=self.other_book,
            due_date=date.today(),
            returned_at=timezone.now()
        )

        self.client.force_login(self.student)

        response = self.client.get(
            reverse("student_services:my_borrowing_history")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Student One Book")
        self.assertNotContains(response, "Student Two Book")

    def test_student_cannot_view_another_students_favourites(self):
        Favourite.objects.create(
            student=self.student,
            book=self.book
        )
        Favourite.objects.create(
            student=self.other_student,
            book=self.other_book
        )

        self.client.force_login(self.student)

        response = self.client.get(
            reverse("student_services:my_favourites")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Student One Book")
        self.assertNotContains(response, "Student Two Book")

    def test_student_cannot_approve_or_reject_requests(self):
        borrowing_request = BorrowingRequest.objects.create(
            student=self.other_student,
            book=self.other_book
        )

        self.client.force_login(self.student)

        url = reverse(
            "student_services:process_request",
            args=[borrowing_request.id]
        )

        for action in ("approve", "reject"):
            response = self.client.post(url, {"action": action})
            self.assertEqual(response.status_code, 403)

        borrowing_request.refresh_from_db()
        self.assertEqual(borrowing_request.status, "Pending")
        self.assertIsNone(borrowing_request.processed_by)

    def test_librarian_cannot_access_student_only_pages(self):
        self.client.force_login(self.librarian)

        urls = [
            reverse("student_services:submit_request"),
            reverse("student_services:my_requests"),
            reverse("student_services:my_favourites"),
            reverse("student_services:my_active_loans"),
            reverse("student_services:my_borrowing_history"),
        ]

        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 403)

    def test_student_cannot_access_librarian_request_management(self):
        self.client.force_login(self.student)

        response = self.client.get(
            reverse("student_services:manage_requests")
        )

        self.assertEqual(response.status_code, 403)

    def test_anonymous_user_cannot_access_student_services(self):
        urls = [
            reverse("student_services:submit_request"),
            reverse("student_services:my_requests"),
            reverse("student_services:my_favourites"),
            reverse("student_services:my_active_loans"),
            reverse("student_services:my_borrowing_history"),
            reverse("student_services:manage_requests"),
        ]

        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn("/accounts/login/", response.url)

    def test_invalid_book_id_does_not_create_favourite(self):
        self.client.force_login(self.student)

        response = self.client.post(
            reverse(
                "student_services:toggle_favourite",
                args=[999999]
            )
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(Favourite.objects.count(), 0)

    def test_get_cannot_toggle_favourite(self):
        self.client.force_login(self.student)

        url = reverse(
            "student_services:toggle_favourite",
            args=[self.book.id]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 405)
        self.assertFalse(
            Favourite.objects.filter(
                student=self.student,
                book=self.book
            ).exists()
        )

    def test_duplicate_favourite_is_rejected_by_database(self):
        Favourite.objects.create(
            student=self.student,
            book=self.book
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Favourite.objects.create(
                    student=self.student,
                    book=self.book
                )

        self.assertEqual(
            Favourite.objects.filter(
                student=self.student,
                book=self.book
            ).count(),
            1
        )

    def test_invalid_borrowing_book_id_is_rejected(self):
        self.client.force_login(self.student)

        response = self.client.post(
            reverse("student_services:submit_request"),
            {"book": 999999}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            BorrowingRequest.objects.filter(
                student=self.student
            ).count(),
            0
        )

    def test_invalid_processing_action_does_not_change_request(self):
        borrowing_request = BorrowingRequest.objects.create(
            student=self.student,
            book=self.book
        )

        self.client.force_login(self.librarian)

        response = self.client.post(
            reverse(
                "student_services:process_request",
                args=[borrowing_request.id]
            ),
            {"action": "invalid"}
        )

        self.assertEqual(response.status_code, 302)

        borrowing_request.refresh_from_db()
        self.assertEqual(borrowing_request.status, "Pending")
        self.assertIsNone(borrowing_request.processed_by)

    def test_nonexistent_request_returns_404(self):
        self.client.force_login(self.librarian)

        response = self.client.post(
            reverse(
                "student_services:process_request",
                args=[999999]
            ),
            {"action": "approve"}
        )

        self.assertEqual(response.status_code, 404)

    def test_zero_fine_is_stored_correctly(self):
        loan = Loan.objects.create(
            student=self.student,
            book=self.book,
            due_date=date.today(),
            fine_amount=Decimal("0.00")
        )

        loan.refresh_from_db()
        self.assertEqual(loan.fine_amount, Decimal("0.00"))

    def test_returned_loan_is_not_shown_as_active(self):
        Loan.objects.create(
            student=self.student,
            book=self.book,
            due_date=date.today(),
            returned_at=timezone.now()
        )

        self.client.force_login(self.student)

        response = self.client.get(
            reverse("student_services:my_active_loans")
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Student One Book")

    def test_active_loan_is_not_shown_in_borrowing_history(self):
        Loan.objects.create(
            student=self.student,
            book=self.book,
            due_date=date.today()
        )

        self.client.force_login(self.student)

        response = self.client.get(
            reverse("student_services:my_borrowing_history")
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Student One Book")

    def test_borrowing_request_string_representation(self):
        borrowing_request = BorrowingRequest.objects.create(
            student=self.student,
            book=self.book
        )

        self.assertEqual(
            str(borrowing_request),
            "student_one - Student One Book (Pending)"
        )

    def test_favourite_string_representation(self):
        favourite = Favourite.objects.create(
            student=self.student,
            book=self.book
        )

        self.assertEqual(
            str(favourite),
            "student_one - Student One Book"
        )

    def test_loan_string_representation(self):
        loan = Loan.objects.create(
            student=self.student,
            book=self.book,
            due_date=date.today()
        )

        self.assertEqual(
            str(loan),
            "student_one - Student One Book"
        )

    def test_student_can_open_borrowing_request_form(self):
        self.client.force_login(self.student)

        response = self.client.get(
            reverse("student_services:submit_request")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Student One Book")    