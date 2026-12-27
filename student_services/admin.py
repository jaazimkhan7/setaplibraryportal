from django.contrib import admin
from .models import BorrowingRequest, Favourite


admin.site.register(BorrowingRequest)
admin.site.register(Favourite)