from django.db import models
from django.db.models import Q
from django.core.validators import MinValueValidator
from .Coupon import Coupon
from .Customer import Customer


class Order(models.Model):
    DELIVERY_HOME = "envio_domicilio"
    DELIVERY_PICKUP = "recojo_tienda"
    DELIVERY_METHOD_CHOICES = [
        (DELIVERY_HOME, "Envío a domicilio"),
        (DELIVERY_PICKUP, "Recojo en tienda"),
    ]

    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    coupon = models.ForeignKey(Coupon, on_delete=models.SET_NULL, null=True, blank=True)
    coupon_code = models.CharField(max_length=50, blank=True, default="")
    coupon_discount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )
    delivery_method = models.CharField(
        max_length=20,
        choices=DELIVERY_METHOD_CHOICES,
        default=DELIVERY_HOME,
    )
    delivery_address = models.CharField(max_length=255, blank=True, default="")
    status = models.BooleanField(default=True)
    created = models.DateTimeField(auto_now_add=True)
    modified = models.DateTimeField(auto_now=True, null=True, blank=True)
    created_id = models.IntegerField()
    modified_id = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = "orders"
        constraints = [
            models.CheckConstraint(
                condition=Q(total_amount__gte=0),
                name="order_total_nonnegative"
            ),
        ]