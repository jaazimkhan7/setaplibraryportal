from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Book, BookCopy


class BookCopyInline(admin.TabularInline):
    model = BookCopy
    extra = 1


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "isbn", "category")
    search_fields = ("title", "author", "isbn")
    list_filter = ("category",)
    inlines = [BookCopyInline]


@admin.register(BookCopy)
class BookCopyAdmin(admin.ModelAdmin):
    list_display = ("book", "accession_number", "is_available", "location")
    list_filter = ("is_available",)
    search_fields = ("accession_number", "book__title")