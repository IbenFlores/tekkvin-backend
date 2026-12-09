
from django.contrib import admin

from .models.Category import Category
from .models.Brand import Brand
from .models.Product import Product
from .models.Supplier import Supplier
from .models.Customer import Customer
from .models.Cart import Cart
from .models.Coupon import Coupon
from .models.CartItem import CartItem
from .models.ProductSupplier import ProductSupplier
from .models.Order import Order
from .models.OrderItem import OrderItem
from .models.Sale import Sale
from .models.ProductImage import ProductImage


# =====================================================
# CONFIGURACIÓN GENERAL DE AUDITORÍA
# =====================================================

class AuditAdmin(admin.ModelAdmin):
    exclude = ("created_id", "modified_id")
    list_per_page = 25

    def save_model(self, request, obj, form, change):
        if not obj.pk:
            obj.created_id = request.user.id

        obj.modified_id = request.user.id

        super().save_model(request, obj, form, change)


# =====================================================
# IMÁGENES DE PRODUCTOS (SUPABASE STORAGE)
# =====================================================

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1

    fields = (
        "storage_path",
        "alt_text",
        "is_primary",
        "sort_order",
    )

    ordering = ("sort_order",)

    verbose_name = "Imagen del producto"
    verbose_name_plural = "Galería de imágenes del producto"


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "product",
        "storage_path",
        "is_primary",
        "sort_order",
        "created_at",
    )

    search_fields = (
        "product__name",
        "product__sku",
        "storage_path",
        "alt_text",
    )

    list_filter = (
        "is_primary",
        "product",
    )

    list_editable = (
        "is_primary",
        "sort_order",
    )

    list_select_related = ("product",)

    ordering = ("product", "sort_order")


# =====================================================
# CATEGORÍAS
# =====================================================

@admin.register(Category)
class CategoryAdmin(AuditAdmin):
    list_display = (
        "id",
        "name",
        "parent_category",
        "status",
        "created",
    )

    search_fields = ("name", "description")
    list_filter = ("status",)


# =====================================================
# MARCAS
# =====================================================

@admin.register(Brand)
class BrandAdmin(AuditAdmin):
    list_display = (
        "id",
        "name",
        "status",
        "created",
    )

    search_fields = ("name", "support_url")
    list_filter = ("status",)


# =====================================================
# PRODUCTOS
# =====================================================

@admin.register(Product)
class ProductAdmin(AuditAdmin):
    list_display = (
        "id",
        "sku",
        "name",
        "sale_price",
        "discount_percentage",
        "current_stock",
        "minimum_stock",
        "category",
        "brand",
        "status",
    )

    # Permite cambiar el descuento directamente desde la lista de productos.
    list_editable = ("discount_percentage",)

    search_fields = ("sku", "name")

    list_filter = (
        "status",
        "category",
        "brand",
    )

    list_select_related = (
        "category",
        "brand",
    )

    inlines = [ProductImageInline]


# =====================================================
# CUPONES DE DESCUENTO
# =====================================================

@admin.register(Coupon)
class CouponAdmin(AuditAdmin):
    list_display = (
        "id",
        "code",
        "discount_type",
        "value",
        "min_purchase",
        "times_used",
        "max_uses",
        "valid_from",
        "valid_until",
        "status",
    )

    search_fields = ("code", "description")
    list_filter = ("status", "discount_type")
    readonly_fields = ("times_used",)


# =====================================================
# PROVEEDORES
# =====================================================

@admin.register(Supplier)
class SupplierAdmin(AuditAdmin):
    list_display = (
        "id",
        "company_name",
        "tax_id",
        "contact_email",
        "phone",
        "status",
    )

    search_fields = (
        "company_name",
        "tax_id",
        "contact_email",
    )

    list_filter = ("status",)


# =====================================================
# CLIENTES
# =====================================================

@admin.register(Customer)
class CustomerAdmin(AuditAdmin):
    list_display = (
        "id",
        "first_name",
        "last_name",
        "email",
        "status",
        "created",
    )

    search_fields = (
        "first_name",
        "last_name",
        "email",
    )

    list_filter = ("status",)


# =====================================================
# CARRITOS
# =====================================================

@admin.register(Cart)
class CartAdmin(AuditAdmin):
    list_display = (
        "id",
        "customer",
        "status",
        "created",
    )

    search_fields = (
        "customer__first_name",
        "customer__last_name",
    )

    list_filter = ("status",)

    list_select_related = ("customer",)


# =====================================================
# DETALLES DEL CARRITO
# =====================================================

@admin.register(CartItem)
class CartItemAdmin(AuditAdmin):
    list_display = (
        "id",
        "cart",
        "product",
        "quantity",
        "status",
        "created",
    )

    search_fields = (
        "product__name",
        "product__sku",
    )

    list_filter = ("status",)

    list_select_related = (
        "cart",
        "product",
    )


# =====================================================
# RELACIÓN PRODUCTOS Y PROVEEDORES
# =====================================================

@admin.register(ProductSupplier)
class ProductSupplierAdmin(AuditAdmin):
    list_display = (
        "id",
        "product",
        "supplier",
        "purchase_price",
        "estimated_delivery_days",
        "status",
    )

    search_fields = (
        "product__name",
        "supplier__company_name",
    )

    list_filter = ("status",)

    list_select_related = (
        "product",
        "supplier",
    )


# =====================================================
# PEDIDOS
# =====================================================

@admin.register(Order)
class OrderAdmin(AuditAdmin):
    list_display = (
        "id",
        "customer",
        "delivery_method",
        "coupon_code",
        "coupon_discount",
        "total_amount",
        "status",
        "created",
    )

    search_fields = (
        "customer__first_name",
        "customer__last_name",
        "customer__email",
        "delivery_address",
    )

    list_filter = ("status", "delivery_method")

    list_select_related = ("customer",)


# =====================================================
# DETALLES DE PEDIDOS
# =====================================================

@admin.register(OrderItem)
class OrderItemAdmin(AuditAdmin):
    list_display = (
        "id",
        "order",
        "product",
        "quantity",
        "unit_price",
        "subtotal",
    )

    search_fields = (
        "product__name",
        "product__sku",
    )

    list_select_related = (
        "order",
        "product",
    )


# =====================================================
# VENTAS
# =====================================================

@admin.register(Sale)
class SaleAdmin(AuditAdmin):
    list_display = (
        "id",
        "order",
        "receipt_number",
        "receipt_type",
        "payment_status",
        "payment_method",
        "total_amount",
    )

    search_fields = (
        "receipt_number",
        "payment_status",
        "payment_method",
    )

    list_filter = (
        "receipt_type",
        "payment_status",
        "payment_method",
    )

    list_select_related = ("order",)
