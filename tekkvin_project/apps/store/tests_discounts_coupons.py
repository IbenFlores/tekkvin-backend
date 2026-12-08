import json
from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from .models import Coupon, Customer, Order, Product


class DiscountsAndCouponsTests(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name="Kevin",
            last_name="Prueba",
            email="kevin@example.com",
            created_id=0,
        )

        # S/ 100.00 con 20 % de descuento -> S/ 80.00
        self.product = Product.objects.create(
            name="Laptop",
            sale_price=Decimal("100.00"),
            discount_percentage=Decimal("20.00"),
            current_stock=10,
            is_active=True,
            created_id=0,
        )

        # Producto sin descuento
        self.plain = Product.objects.create(
            name="Mouse",
            sale_price=Decimal("50.00"),
            current_stock=10,
            is_active=True,
            created_id=0,
        )

    # ---------- utilidades ----------
    def send(self, method, url, data=None):
        return getattr(self.client, method)(
            url,
            data=json.dumps({} if data is None else data),
            content_type="application/json",
        )

    def cart(self, *products):
        response = self.send(
            "post", "/api/carritos/", {"customer_id": self.customer.pk}
        )
        cart_id = response.json()["id"]

        for product, quantity in products:
            self.send(
                "post",
                f"/api/carritos/{cart_id}/items/",
                {"product_id": product.pk, "quantity": quantity},
            )

        return cart_id

    def coupon(self, **kwargs):
        defaults = dict(
            code="TEK10",
            discount_type=Coupon.PERCENTAGE,
            value=Decimal("10.00"),
            created_id=0,
        )
        defaults.update(kwargs)
        return Coupon.objects.create(**defaults)

    # ---------- descuentos de producto ----------
    def test_final_price_applies_discount(self):
        self.assertEqual(self.product.final_price, Decimal("80.00"))
        self.assertEqual(self.plain.final_price, Decimal("50.00"))

    def test_final_price_rounds_to_cents(self):
        self.product.sale_price = Decimal("19.99")
        self.product.discount_percentage = Decimal("15.00")
        # 19.99 * 0.85 = 16.9915 -> 16.99
        self.assertEqual(self.product.final_price, Decimal("16.99"))

    def test_product_api_exposes_discount(self):
        data = self.client.get(f"/api/products/{self.product.pk}/").json()

        self.assertEqual(data["sale_price"], "100.00")
        self.assertEqual(data["discount_percentage"], "20.00")
        self.assertEqual(data["final_price"], "80.00")
        self.assertTrue(data["has_discount"])

        data = self.client.get(f"/api/products/{self.plain.pk}/").json()
        self.assertFalse(data["has_discount"])
        self.assertEqual(data["final_price"], "50.00")

    def test_cart_uses_discounted_price(self):
        cart_id = self.cart((self.product, 2))
        data = self.client.get(f"/api/carritos/{cart_id}/").json()

        item = data["items"][0]
        self.assertEqual(item["list_price"], "100.00")
        self.assertEqual(item["unit_price"], "80.00")
        self.assertEqual(item["discount_percentage"], "20.00")
        self.assertEqual(item["subtotal"], "160.00")
        self.assertEqual(data["list_total"], "200.00")
        self.assertEqual(data["products_discount"], "40.00")
        self.assertEqual(data["total"], "160.00")

    # ---------- cupones en el carrito ----------
    def test_apply_percentage_coupon(self):
        self.coupon()  # 10 %
        cart_id = self.cart((self.product, 2))  # subtotal 160

        response = self.send(
            "post", f"/api/carritos/{cart_id}/cupon/", {"code": " tek10 "}
        )
        data = response.json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(data["coupon"]["code"], "TEK10")
        self.assertEqual(data["subtotal"], "160.00")
        self.assertEqual(data["coupon_discount"], "16.00")
        self.assertEqual(data["total"], "144.00")

    def test_fixed_coupon_never_exceeds_subtotal(self):
        self.coupon(
            code="GRANDE",
            discount_type=Coupon.FIXED,
            value=Decimal("500.00"),
        )
        cart_id = self.cart((self.plain, 1))  # 50

        data = self.send(
            "post", f"/api/carritos/{cart_id}/cupon/", {"code": "GRANDE"}
        ).json()

        self.assertEqual(data["coupon_discount"], "50.00")
        self.assertEqual(data["total"], "0.00")

    def test_invalid_coupons_are_rejected(self):
        now = timezone.now()
        self.coupon(code="VENCIDO", valid_until=now - timedelta(days=1))
        self.coupon(code="FUTURO", valid_from=now + timedelta(days=1))
        self.coupon(code="APAGADO", status=False)
        self.coupon(code="AGOTADO", max_uses=1, times_used=1)
        self.coupon(code="MINIMO", min_purchase=Decimal("1000.00"))
        cart_id = self.cart((self.plain, 1))

        for code in (
            "NOEXISTE", "VENCIDO", "FUTURO", "APAGADO", "AGOTADO", "MINIMO",
        ):
            response = self.send(
                "post", f"/api/carritos/{cart_id}/cupon/", {"code": code}
            )
            self.assertEqual(response.status_code, 400, code)
            self.assertIn("error", response.json())

        data = self.client.get(f"/api/carritos/{cart_id}/").json()
        self.assertIsNone(data["coupon"])
        self.assertEqual(data["total"], "50.00")

    def test_remove_coupon(self):
        self.coupon()
        cart_id = self.cart((self.plain, 2))  # 100
        self.send("post", f"/api/carritos/{cart_id}/cupon/", {"code": "TEK10"})

        data = self.send("delete", f"/api/carritos/{cart_id}/cupon/").json()

        self.assertIsNone(data["coupon"])
        self.assertEqual(data["total"], "100.00")

    def test_coupon_needs_products_in_cart(self):
        self.coupon()
        cart_id = self.cart()

        response = self.send(
            "post", f"/api/carritos/{cart_id}/cupon/", {"code": "TEK10"}
        )
        self.assertEqual(response.status_code, 400)

    # ---------- pedido ----------
    def test_order_total_is_recalculated_with_discount_and_coupon(self):
        coupon = self.coupon()
        cart_id = self.cart((self.product, 2), (self.plain, 1))
        # 2 * 80 + 50 = 210 ; cupón 10 % = 21 ; total 189
        self.send("post", f"/api/carritos/{cart_id}/cupon/", {"code": "TEK10"})

        response = self.send("post", "/api/pedidos/", {"cart_id": cart_id})
        data = response.json()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(data["subtotal"], "210.00")
        self.assertEqual(data["coupon_code"], "TEK10")
        self.assertEqual(data["coupon_discount"], "21.00")
        self.assertEqual(data["total"], "189.00")

        laptop = next(i for i in data["items"] if i["name"] == "Laptop")
        self.assertEqual(laptop["list_price"], "100.00")
        self.assertEqual(laptop["unit_price"], "80.00")
        self.assertEqual(laptop["discount_percentage"], "20.00")

        coupon.refresh_from_db()
        self.assertEqual(coupon.times_used, 1)

    def test_order_fails_if_coupon_becomes_invalid(self):
        coupon = self.coupon()
        cart_id = self.cart((self.plain, 1))
        self.send("post", f"/api/carritos/{cart_id}/cupon/", {"code": "TEK10"})

        coupon.valid_until = timezone.now() - timedelta(minutes=1)
        coupon.save()

        response = self.send("post", "/api/pedidos/", {"cart_id": cart_id})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

        # El carrito avisa por qué el cupón ya no cuenta.
        data = self.client.get(f"/api/carritos/{cart_id}/").json()
        self.assertEqual(data["coupon_discount"], "0.00")
        self.assertIsNotNone(data["coupon_warning"])

    def test_single_use_coupon_cannot_be_reused(self):
        self.coupon(max_uses=1)

        first = self.cart((self.plain, 1))
        second = self.cart((self.plain, 1))
        self.send("post", f"/api/carritos/{first}/cupon/", {"code": "TEK10"})
        self.send("post", f"/api/carritos/{second}/cupon/", {"code": "TEK10"})

        ok = self.send("post", "/api/pedidos/", {"cart_id": first})
        self.assertEqual(ok.status_code, 201)

        blocked = self.send("post", "/api/pedidos/", {"cart_id": second})
        self.assertEqual(blocked.status_code, 400)

    def test_cancel_order_gives_coupon_use_back(self):
        coupon = self.coupon(max_uses=1)
        cart_id = self.cart((self.plain, 1))
        self.send("post", f"/api/carritos/{cart_id}/cupon/", {"code": "TEK10"})
        order_id = self.send(
            "post", "/api/pedidos/", {"cart_id": cart_id}
        ).json()["id"]

        coupon.refresh_from_db()
        self.assertEqual(coupon.times_used, 1)

        self.send("patch", f"/api/pedidos/{order_id}/cancelar/")

        coupon.refresh_from_db()
        self.assertEqual(coupon.times_used, 0)

    def test_coupon_code_saved_uppercase(self):
        coupon = self.coupon(code="  verano25 ")
        self.assertEqual(coupon.code, "VERANO25")
