
from django.db import models
from .Product import Product


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images"
    )

    storage_path = models.CharField(max_length=500)

    alt_text = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    is_primary = models.BooleanField(default=False)

    sort_order = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "product_images"
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"{self.product.name} - {self.storage_path}"
