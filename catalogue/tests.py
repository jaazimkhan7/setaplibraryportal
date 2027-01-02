from django.test import TestCase
from django.urls import reverse
from django.core.exceptions import ValidationError

from .models import Book, BookCopy


class CatalogueModelTests(TestCase):

    def setUp(self):
        self.book = Book.objects.create(
            title="Clean Code",
            author="Robert C. Martin",
            isbn="9780132350884",
            publisher="Prentice Hall",
            publication_year=2008,
            category="Programming"
        )

    def test_book_creation(self):
        self.assertEqual(self.book.title, "Clean Code")

    def test_book_string_representation(self):
        self.assertEqual(str(self.book), "Clean Code")

    def test_duplicate_isbn_prevention(self):
        duplicate = Book(
            title="Another Book",
            author="Another Author",
            isbn="9780132350884",
            publisher="Test Publisher",
            publication_year=2020,
            category="Programming"
        )

        with self.assertRaises(ValidationError):
            duplicate.full_clean()

    def test_book_copy_creation(self):
        copy = BookCopy.objects.create(
            book=self.book,
            accession_number="ACC001",
            location="Shelf A1",
            is_available=True
        )

        self.assertEqual(copy.book, self.book)
        self.assertTrue(copy.is_available)

    def test_duplicate_accession_number_prevention(self):
        BookCopy.objects.create(
            book=self.book,
            accession_number="ACC002",
            location="Shelf A1",
            is_available=True
        )

        duplicate = BookCopy(
            book=self.book,
            accession_number="ACC002",
            location="Shelf A2",
            is_available=True
        )

        with self.assertRaises(ValidationError):
            duplicate.full_clean()


class CatalogueViewTests(TestCase):

    def setUp(self):
        self.url = reverse("catalogue:book_list")

        self.book1 = Book.objects.create(
            title="Clean Code",
            author="Robert C. Martin",
            isbn="9780132350884",
            publisher="Prentice Hall",
            publication_year=2008,
            category="Programming"
        )

        self.book2 = Book.objects.create(
            title="Python Crash Course",
            author="Eric Matthes",
            isbn="9781593279288",
            publisher="No Starch Press",
            publication_year=2019,
            category="Programming"
        )

    def test_catalogue_page_loads(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_all_books_are_displayed(self):
        response = self.client.get(self.url)
        self.assertEqual(len(response.context["books"]), 2)

    def test_search_by_title(self):
        response = self.client.get(self.url, {"q": "Clean"})
        self.assertEqual(len(response.context["books"]), 1)

    def test_search_by_author(self):
        response = self.client.get(self.url, {"q": "Eric"})
        self.assertEqual(len(response.context["books"]), 1)

    def test_search_by_isbn(self):
        response = self.client.get(
            self.url,
            {"q": "9780132350884"}
        )
        self.assertEqual(len(response.context["books"]), 1)

    def test_search_for_nonexistent_book(self):
        response = self.client.get(
            self.url,
            {"q": "Nonexistent Book"}
        )
        self.assertEqual(len(response.context["books"]), 0)

    def test_filter_books_by_category(self):
        response = self.client.get(
            self.url,
            {"category": "Programming"}
        )
        self.assertEqual(len(response.context["books"]), 2)

    def test_search_and_category_filter_together(self):
        response = self.client.get(
            self.url,
            {"q": "Clean", "category": "Programming"}
        )
        self.assertEqual(len(response.context["books"]), 1)

    def test_empty_search_displays_all_books(self):
        response = self.client.get(self.url, {"q": ""})
        self.assertEqual(len(response.context["books"]), 2)
