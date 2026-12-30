
from django.db import models
from django.conf import settings
from catalogue.models import Book, BookCopy


class BorrowingRequest(models.Model):

    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="borrowing_requests"
    )

    book = models.ForeignKey(
        Book,
        on_delete=models.PROTECT,
        related_name="borrowing_requests"
    )

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default="Pending"
    )

    requested_at = models.DateTimeField(auto_now_add=True)

    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="processed_borrowing_requests"
    )

    processed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.student.username} - {self.book.title} ({self.status})"

class Favourite(models.Model):

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favourites"
    )

    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="favourited_by"
    )

    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("student", "book")

    def __str__(self):
        return f"{self.student.username} - {self.book.title}"


class Loan(models.Model):

    borrowing_request = models.OneToOneField(
        BorrowingRequest,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="loan"
    )

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="loans"
    )

    book = models.ForeignKey(
        Book,
        on_delete=models.PROTECT,
        related_name="loans"
    )

    copy = models.ForeignKey(
        BookCopy,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="loans"
    )

    issued_at = models.DateTimeField(auto_now_add=True)

    due_date = models.DateField()

    returned_at = models.DateTimeField(
        null=True,
        blank=True
    )

    fine_amount = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0
    )

    def __str__(self):
        return f"{self.student.username} - {self.book.title}"
