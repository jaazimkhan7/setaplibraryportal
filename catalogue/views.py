
from django.shortcuts import render
from django.db.models import Q
from .models import Book


def book_list(request):
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()

    books = Book.objects.prefetch_related("copies").all()

    if query:
        books = books.filter(
            Q(title__icontains=query) |
            Q(author__icontains=query) |
            Q(isbn__icontains=query)
        )

    if category:
        books = books.filter(category__iexact=category)

    categories = (
        Book.objects.exclude(category="")
        .values_list("category", flat=True)
        .distinct()
    )

    return render(
        request,
        "catalogue/book_list.html",
        {
            "books": books,
            "query": query,
            "categories": categories,
            "selected_category": category,
        },
    )
