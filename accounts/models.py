from decimal import Decimal

from django.db import models
from django.core.validators import (
    MinValueValidator,
    MaxValueValidator,
)


class LibraryPolicy(models.Model):

    borrowing_days = models.PositiveIntegerField(
        default=14,
        validators=[
            MinValueValidator(1),
            MaxValueValidator(365),
        ],
    )

    daily_fine_rate = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=Decimal("1.00"),
        validators=[
            MinValueValidator(Decimal("0.00")),
            MaxValueValidator(Decimal("1000.00")),
        ],
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(id=1),
                name="single_library_policy",
            ),

            models.CheckConstraint(
                condition=models.Q(
                    borrowing_days__gte=1,
                    borrowing_days__lte=365,
                ),
                name="valid_borrowing_days",
            ),

            models.CheckConstraint(
                condition=models.Q(
                    daily_fine_rate__gte=0,
                    daily_fine_rate__lte=1000,
                ),
                name="valid_fine_rate",
            ),
        ]

    def __str__(self):
        return "Library Policy"


def get_policy():
    policy, _ = LibraryPolicy.objects.get_or_create(
        pk=1
    )

    return policy