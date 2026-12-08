from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

from .api_common import InvalidRequest
from .models import Coupon

CENT = Decimal("0.01")


def money(value):
    """Redondea a 2 decimales (S/ 12.345 -> S/ 12.35)."""
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def clean_code(raw):
    """Normaliza lo que escribe el usuario: sin espacios y en mayúsculas."""
    if not isinstance(raw, str) or not raw.strip():
        raise InvalidRequest("Ingresa un código de cupón.")

    return raw.strip().upper()


def find_coupon(raw_code):
    coupon = Coupon.objects.filter(code=clean_code(raw_code)).first()

    if coupon is None:
        raise InvalidRequest("El cupón ingresado no existe.")

    return coupon


def validate_coupon(coupon, subtotal, now=None):
    """Lanza InvalidRequest si el cupón no se puede usar con este subtotal."""
    now = now or timezone.now()

    if not coupon.status:
        raise InvalidRequest("El cupón no está activo.")

    if coupon.valid_from and now < coupon.valid_from:
        raise InvalidRequest("El cupón todavía no está vigente.")

    if coupon.valid_until and now > coupon.valid_until:
        raise InvalidRequest("El cupón ha vencido.")

    if (
        coupon.max_uses is not None
        and coupon.times_used >= coupon.max_uses
    ):
        raise InvalidRequest("El cupón alcanzó su límite de usos.")

    if subtotal < coupon.min_purchase:
        raise InvalidRequest(
            "Este cupón requiere una compra mínima de "
            f"S/ {coupon.min_purchase:.2f}."
        )


def coupon_discount(coupon, subtotal):
    """Monto en soles que descuenta el cupón (nunca más que el subtotal)."""
    if coupon.discount_type == Coupon.PERCENTAGE:
        amount = money(subtotal * coupon.value / Decimal("100"))
    else:
        amount = money(coupon.value)

    return min(amount, subtotal)
