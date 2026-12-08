from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db.models import Q
from .Category import Category
from .Brand import Brand

class Product(models.Model):
    sku = models.CharField(max_length=255, unique=True, null=True, blank=True)
    name = models.CharField(max_length=255, null=True, blank=True)
    technical_specifications = models.JSONField(null=True, blank=True)
    sale_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)],)
    discount_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    current_stock = models.IntegerField(null=True, blank=True, validators=[MinValueValidator(0)],)
    minimum_stock = models.IntegerField(null=True, blank=True, validators=[MinValueValidator(0)],)
    is_active = models.BooleanField(null=True, blank=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    brand = models.ForeignKey(Brand, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.BooleanField(default=True)
    created = models.DateTimeField(auto_now_add=True)
    modified = models.DateTimeField(auto_now=True, null=True, blank=True)
    created_id = models.IntegerField()
    modified_id = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = "products"
        constraints = [
            models.CheckConstraint(
                condition=Q(sale_price__gte=0) | Q(sale_price__isnull=True),
                name="product_sale_price_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(discount_percentage__gte=0)
                & Q(discount_percentage__lte=100),
                name="product_discount_between_0_and_100",
            ),
            models.CheckConstraint(
                condition=Q(current_stock__gte=0) | Q(current_stock__isnull=True),
                name="product_stock_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(minimum_stock__gte=0) | Q(minimum_stock__isnull=True),
                name="product_min_stock_nonnegative",
            ),
        ]

    def clean(self):
        super().clean()
        errors = {}

        if self.sale_price is not None and self.sale_price < 0:
            errors["sale_price"] = "El precio no puede ser negativo."

        if (
            self.discount_percentage is not None
            and not 0 <= self.discount_percentage <= 100
        ):
            errors["discount_percentage"] = (
                "El descuento debe estar entre 0 y 100."
            )

        if self.current_stock is not None and self.current_stock < 0:
            errors["current_stock"] = "El stock no puede ser negativo."

        if self.minimum_stock is not None and self.minimum_stock < 0:
            errors["minimum_stock"] = "El stock mínimo no puede ser negativo."

        if errors:
            raise ValidationError(errors)

    @property
    def has_discount(self):
        return (
            self.sale_price is not None
            and self.discount_percentage is not None
            and self.discount_percentage > 0
        )

    @property
    def final_price(self):
        """Precio que realmente paga el cliente (con descuento aplicado)."""
        if self.sale_price is None:
            return None

        if not self.has_discount:
            return self.sale_price

        factor = (Decimal("100") - self.discount_percentage) / Decimal("100")

        return (self.sale_price * factor).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

    def __str__(self):
        return str(self.name)