from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q


class Coupon(models.Model):
    PERCENTAGE = "percentage"
    FIXED = "fixed"
    DISCOUNT_TYPES = [
        (PERCENTAGE, "Porcentaje"),
        (FIXED, "Monto fijo (S/)"),
    ]

    code = models.CharField(max_length=50, unique=True)
    description = models.CharField(max_length=255, blank=True, default="")
    discount_type = models.CharField(
        max_length=10,
        choices=DISCOUNT_TYPES,
        default=PERCENTAGE,
    )
    value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    min_purchase = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(0)],
    )
    # None significa "usos ilimitados".
    max_uses = models.PositiveIntegerField(null=True, blank=True)
    times_used = models.PositiveIntegerField(default=0)
    valid_from = models.DateTimeField(null=True, blank=True)
    valid_until = models.DateTimeField(null=True, blank=True)
    status = models.BooleanField(default=True)
    created = models.DateTimeField(auto_now_add=True)
    modified = models.DateTimeField(auto_now=True, null=True, blank=True)
    created_id = models.IntegerField()
    modified_id = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = "coupons"
        constraints = [
            models.CheckConstraint(
                condition=Q(value__gt=0),
                name="coupon_value_positive",
            ),
            models.CheckConstraint(
                condition=Q(discount_type="fixed") | Q(value__lte=100),
                name="coupon_percentage_max_100",
            ),
            models.CheckConstraint(
                condition=(
                    Q(max_uses__isnull=True)
                    | Q(times_used__lte=F("max_uses"))
                ),
                name="coupon_times_used_within_limit",
            ),
        ]

    def clean(self):
        super().clean()
        errors = {}

        if (
            self.discount_type == self.PERCENTAGE
            and self.value is not None
            and self.value > 100
        ):
            errors["value"] = "Un cupón de porcentaje no puede superar 100."

        if (
            self.valid_from
            and self.valid_until
            and self.valid_until <= self.valid_from
        ):
            errors["valid_until"] = (
                "La fecha de fin debe ser posterior a la de inicio."
            )

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        # El código siempre se guarda en mayúsculas y sin espacios.
        self.code = (self.code or "").strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.code
