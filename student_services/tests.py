
from django.test import TestCase
from django.contrib.auth.models import User, Group
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

from accounts.models import get_policy
from catalogue.models import Book, BookCopy
from .models import BorrowingRequest, Loan, Favourite


class StudentServicesTests(TestCase):

    def setUp(self):
        # Create Student and Librarian groups
        self.student_group, _ = Group.objects.get_or_create(name="Student")
        self.librarian_group, _ = Group.objects.get_or_create(name="Librarian")

        # Create a student account
        self.student = User.objects.create_user(
            username="test_student",
            password="testpassword123"
        )
        self.student.groups.add(self.student_group)

        # Create a librarian account
        self.librarian = User.objects.create_user(
            username="test_librarian",
            password="testpassword123"
        )
        self.librarian.groups.add(self.librarian_group)

        # Create a test book
        self.book = Book.objects.create(
            title="Test Book",
            author="Test Author",
            isbn="1234567890123"
        )

    def test_student_can_submit_request(self):
        self.client.force_login(self.student)

        response = self.client.post(
            reverse("student_services:submit_request"),
            {"book": self.book.id}
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            BorrowingRequest.objects.filter(
                student=self.student,
                book=self.book,
                status="Pending"
            ).exists()
        )

    def test_student_can_view_own_requests(self):
        BorrowingRequest.objects.create(
            student=self.student,
            book=self.book
        )

        self.client.force_login(self.student)

        response = self.client.get(
            reverse("student_services:my_requests")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Book")

    def test_librarian_can_view_requests(self):
        BorrowingRequest.objects.create(
            student=self.student,
            book=self.book
        )

        self.client.force_login(self.librarian)

        response = self.client.get(
            reverse("student_services:manage_requests")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Book")

    def test_librarian_can_approve_request(self):
        borrowing_request = BorrowingRequest.objects.create(
            student=self.student,
            book=self.book
        )

        self.client.force_login(self.librarian)

        self.client.post(
            reverse(
                "student_services:process_request",
                args=[borrowing_request.id]
            ),
            {"action": "approve"}
        )

        borrowing_request.refresh_from_db()
        self.assertEqual(borrowing_request.status, "Approved")

    def test_librarian_can_reject_request(self):
        borrowing_request = BorrowingRequest.objects.create(
            student=self.student,
            book=self.book
        )

        self.client.force_login(self.librarian)

        self.client.post(
            reverse(
                "student_services:process_request",
                args=[borrowing_request.id]
            ),
            {"action": "reject"}
        )

        borrowing_request.refresh_from_db()
        self.assertEqual(borrowing_request.status, "Rejected")

    def test_processed_request_cannot_be_processed_again(self):
        borrowing_request = BorrowingRequest.objects.create(
            student=self.student,
            book=self.book,
            status="Approved"
        )

        self.client.force_login(self.librarian)

        self.client.post(
            reverse(
                "student_services:process_request",
                args=[borrowing_request.id]
            ),
            {"action": "reject"}
        )

        borrowing_request.refresh_from_db()
        self.assertEqual(borrowing_request.status, "Approved")

    def test_student_can_view_active_loans(self):
        from datetime import date

        Loan.objects.create(
            student=self.student,
            book=self.book,
            due_date=date.today()
        )

        self.client.force_login(self.student)

        response = self.client.get(
            reverse("student_services:my_active_loans")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Book")

    def test_student_can_view_borrowing_history(self):
        from datetime import date

        Loan.objects.create(
            student=self.student,
            book=self.book,
            due_date=date.today(),
            returned_at=timezone.now()
        )

        self.client.force_login(self.student)

        response = self.client.get(
            reverse("student_services:my_borrowing_history")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Book")

    def test_student_can_view_favourites(self):
        Favourite.objects.create(
            student=self.student,
            book=self.book
        )

        self.client.force_login(self.student)

        response = self.client.get(
            reverse("student_services:my_favourites")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Book")

    def test_student_can_add_and_remove_favourite(self):
        self.client.force_login(self.student)

        url = reverse(
            "student_services:toggle_favourite",
            args=[self.book.id]
        )

        # Add favourite
        self.client.post(url)

        self.assertTrue(
            Favourite.objects.filter(
                student=self.student,
                book=self.book
            ).exists()
        )

        # Remove favourite
        self.client.post(url)

        self.assertFalse(
            Favourite.objects.filter(
                student=self.student,
                book=self.book
            ).exists()
        )

    # CIRCULATION TESTS

    def test_librarian_can_issue_book(self):
        borrowing_request = BorrowingRequest.objects.create(
            student=self.student,
            book=self.book,
            status="Approved"
        )

        book_copy = BookCopy.objects.create(
            book=self.book,
            accession_number="TEST-001"
        )

        self.client.force_login(self.librarian)

        response = self.client.post(
            reverse(
                "student_services:issue_book",
                args=[borrowing_request.id]
            ),
            {"copy_id": book_copy.id}
        )

        self.assertEqual(response.status_code, 302)

        loan = Loan.objects.get(
            borrowing_request=borrowing_request
        )

        book_copy.refresh_from_db()

        self.assertEqual(loan.student, self.student)
        self.assertEqual(loan.book, self.book)
        self.assertEqual(loan.copy, book_copy)
        self.assertFalse(book_copy.is_available)

    def test_issue_book_calculates_correct_due_date(self):
        borrowing_request = BorrowingRequest.objects.create(
            student=self.student,
            book=self.book,
            status="Approved"
        )

        book_copy = BookCopy.objects.create(
            book=self.book,
            accession_number="TEST-005"
        )

        policy = get_policy()
        expected_due_date = timezone.localdate() + timedelta(
            days=policy.borrowing_days
        )

        self.client.force_login(self.librarian)

        response = self.client.post(
            reverse(
                "student_services:issue_book",
                args=[borrowing_request.id]
            ),
            {"copy_id": book_copy.id}
        )

        self.assertEqual(response.status_code, 302)

        loan = Loan.objects.get(
            borrowing_request=borrowing_request
        )

        self.assertEqual(loan.due_date, expected_due_date)

    def test_same_request_cannot_be_issued_twice(self):
        borrowing_request = BorrowingRequest.objects.create(
            student=self.student,
            book=self.book,
            status="Approved"
        )

        book_copy = BookCopy.objects.create(
            book=self.book,
            accession_number="TEST-003"
        )

        self.client.force_login(self.librarian)

        url = reverse(
            "student_services:issue_book",
            args=[borrowing_request.id]
        )

        # First issue
        self.client.post(url, {"copy_id": book_copy.id})

        # Try to issue the same request again
        self.client.post(url, {"copy_id": book_copy.id})

        self.assertEqual(
            Loan.objects.filter(
                borrowing_request=borrowing_request
            ).count(),
            1
        )

    def test_unavailable_copy_cannot_be_issued(self):
        borrowing_request = BorrowingRequest.objects.create(
            student=self.student,
            book=self.book,
            status="Approved"
        )

        book_copy = BookCopy.objects.create(
            book=self.book,
            accession_number="TEST-004",
            is_available=False
        )

        self.client.force_login(self.librarian)

        response = self.client.post(
            reverse(
                "student_services:issue_book",
                args=[borrowing_request.id]
            ),
            {"copy_id": book_copy.id}
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            Loan.objects.filter(
                borrowing_request=borrowing_request
            ).exists()
        )

    def test_librarian_can_return_book(self):
        book_copy = BookCopy.objects.create(
            book=self.book,
            accession_number="TEST-002",
            is_available=False
        )

        loan = Loan.objects.create(
            student=self.student,
            book=self.book,
            copy=book_copy,
            due_date=timezone.localdate()
        )

        self.client.force_login(self.librarian)

        response = self.client.post(
            reverse(
                "student_services:return_book",
                args=[loan.id]
            )
        )

        self.assertEqual(response.status_code, 302)

        loan.refresh_from_db()
        book_copy.refresh_from_db()

        self.assertIsNotNone(loan.returned_at)
        self.assertEqual(loan.fine_amount, Decimal("0.00"))
        self.assertTrue(book_copy.is_available)

    def test_returning_book_on_time_has_no_fine(self):
        loan = Loan.objects.create(
            student=self.student,
            book=self.book,
            due_date=timezone.localdate()
        )

        self.client.force_login(self.librarian)

        self.client.post(
            reverse(
                "student_services:return_book",
                args=[loan.id]
            )
        )

        loan.refresh_from_db()

        self.assertEqual(loan.fine_amount, Decimal("0.00"))

    def test_returning_overdue_book_calculates_fine(self):
        policy = get_policy()
        policy.daily_fine_rate = Decimal("2.50")
        policy.save()

        loan = Loan.objects.create(
            student=self.student,
            book=self.book,
            due_date=timezone.localdate() - timedelta(days=5)
        )

        self.client.force_login(self.librarian)

        self.client.post(
            reverse(
                "student_services:return_book",
                args=[loan.id]
            )
        )

        loan.refresh_from_db()

        self.assertEqual(loan.fine_amount, Decimal("12.50"))

