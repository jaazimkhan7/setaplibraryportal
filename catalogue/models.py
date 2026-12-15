
from django.db import models


class Book(models.Model):
    title = models.CharField(max_length=255, db_index=True)
    author = models.CharField(max_length=255, db_index=True)
    isbn = models.CharField(max_length=13, unique=True)
    publisher = models.CharField(max_length=255, blank=True)
    publication_year = models.PositiveIntegerField(null=True, blank=True)
    category = models.CharField(max_length=100, blank=True, db_index=True)
    description = models.TextField(blank=True)
    cover_image = models.URLField(blank=True)
    ebook_file = models.FileField(
        upload_to="ebooks/",
        blank=True,
        null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class BookCopy(models.Model):
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="copies"
    )
    accession_number = models.CharField(max_length=50, unique=True)
    is_available = models.BooleanField(default=True, db_index=True)
    location = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.book.title} - {self.accession_number}"
