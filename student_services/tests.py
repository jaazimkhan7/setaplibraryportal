
from django.test import TestCase
from django.contrib.auth.models import User, Group
from django.urls import reverse

from catalogue.models import Book
from .models import BorrowingRequest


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

