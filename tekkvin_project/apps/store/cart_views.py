from decimal import Decimal

from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404

from .api_common import (
    InvalidRequest,
    active_cart,
    body,
    endpoint,
    positive,
    valid_product,
)
from .models import Cart, CartItem, Customer, Product
from .pricing import (
    coupon_discount,
    find_coupon,
    validate_coupon,
)


def cart_data(cart):
    items = []
    list_total = Decimal("0.00")      # suma a precio original
    products_total = Decimal("0.00")  # suma con descuento de producto

    queryset = (
        cart.cartitem_set
        .filter(status=True)
        .select_related("product")
        .order_by("pk")
    )

    for item in queryset:
        product = item.product
        list_price = product.sale_price if product else None
        unit_price = product.final_price if product else None

        subtotal = (
            unit_price * item.quantity
            if unit_price is not None and item.quantity
            else None
        )

        if subtotal is not None:
            products_total += subtotal
            list_total += list_price * item.quantity

        items.append({
            "id": item.pk,
            "product_id": item.product_id,
            "name": product.name if product else None,
            "quantity": item.quantity,
            "list_price": (
                str(list_price) if list_price is not None else None
            ),
            "discount_percentage": (
                str(product.discount_percentage)
                if product and product.has_discount
                else "0.00"
            ),
            # unit_price ya incluye el descuento del producto.
            "unit_price": (
                str(unit_price) if unit_price is not None else None
            ),
            "subtotal": (
                str(subtotal) if subtotal is not None else None
            ),
        })

    coupon_info = None
    coupon_amount = Decimal("0.00")
    coupon_warning = None

    if cart.coupon_id:
        coupon = cart.coupon

        coupon_info = {
            "code": coupon.code,
            "description": coupon.description,
            "discount_type": coupon.discount_type,
            "value": str(coupon.value),
        }

        try:
            validate_coupon(coupon, products_total)
            coupon_amount = coupon_discount(coupon, products_total)
        except InvalidRequest as exc:
            # El cupón dejó de ser válido (venció, se quitaron productos...).
            coupon_warning = str(exc)

    return {
        "id": cart.pk,
        "customer_id": cart.customer_id,
        "active": cart.status,
        "items": items,
        "list_total": str(list_total),
        "products_discount": str(list_total - products_total),
        "subtotal": str(products_total),
        "coupon": coupon_info,
        "coupon_discount": str(coupon_amount),
        "coupon_warning": coupon_warning,
        # total = lo que realmente se va a pagar.
        "total": str(products_total - coupon_amount),
    }


@endpoint(["POST"])
def carts(request):
    data = body(request)

    customer = get_object_or_404(
        Customer,
        pk=positive(data.get("customer_id"), "customer_id"),
        status=True,
    )

    cart = Cart.objects.create(
        customer=customer,
        created_id=0,
    )

    return JsonResponse(cart_data(cart), status=201)


@endpoint(["GET"])
def cart_detail(request, cart_id):
    cart = get_object_or_404(Cart, pk=cart_id)

    return JsonResponse(cart_data(cart))


@endpoint(["POST"])
@transaction.atomic
def cart_items(request, cart_id):
    data = body(request)
    quantity = positive(data.get("quantity"), "quantity")

    cart = get_object_or_404(
        Cart.objects.select_for_update(),
        pk=cart_id,
    )
    active_cart(cart)

    product = get_object_or_404(
        Product,
        pk=positive(data.get("product_id"), "product_id"),
    )

    existing = list(
        cart.cartitem_set
        .filter(product=product, status=True)
        .order_by("pk")
    )

    quantity += sum(item.quantity or 0 for item in existing)

    positive(quantity, "quantity acumulada")
    valid_product(product, quantity)

    if existing:
        item = existing[0]
        item.quantity = quantity
        item.modified_id = 0
        item.save()

        CartItem.objects.filter(
            pk__in=[item.pk for item in existing[1:]]
        ).delete()
    else:
        CartItem.objects.create(
            cart=cart,
            product=product,
            quantity=quantity,
            created_id=0,
        )

    return JsonResponse(cart_data(cart), status=201)


@endpoint(["PATCH", "DELETE"])
@transaction.atomic
def cart_item_detail(request, cart_id, item_id):
    cart = get_object_or_404(
        Cart.objects.select_for_update(),
        pk=cart_id,
    )
    active_cart(cart)

    item = get_object_or_404(
        CartItem,
        pk=item_id,
        cart=cart,
        status=True,
    )

    if request.method == "DELETE":
        item.delete()
    else:
        quantity = positive(
            body(request).get("quantity"),
            "quantity",
        )

        if item.product is None:
            raise InvalidRequest(
                "El ítem no tiene un producto válido."
            )

        valid_product(item.product, quantity)

        item.quantity = quantity
        item.modified_id = 0
        item.save()

    return JsonResponse(cart_data(cart))


@endpoint(["POST", "DELETE"])
@transaction.atomic
def cart_coupon(request, cart_id):
    cart = get_object_or_404(
        Cart.objects.select_for_update(),
        pk=cart_id,
    )
    active_cart(cart)

    if request.method == "DELETE":
        cart.coupon = None
    else:
        coupon = find_coupon(body(request).get("code"))

        subtotal = sum(
            (
                item.product.final_price * item.quantity
                for item in cart.cartitem_set
                .filter(status=True)
                .select_related("product")
                if item.product
                and item.product.final_price is not None
                and item.quantity
            ),
            Decimal("0.00"),
        )

        if subtotal <= 0:
            raise InvalidRequest(
                "Agrega productos al carrito antes de usar un cupón."
            )

        validate_coupon(coupon, subtotal)
        cart.coupon = coupon

    cart.modified_id = 0
    cart.save()

    return JsonResponse(cart_data(cart))
