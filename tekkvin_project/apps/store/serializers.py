
from urllib.parse import quote

from django.conf import settings
from django.contrib.auth import (
    authenticate,
    get_user_model,
    password_validation,
)
from django.db import transaction

from rest_framework import serializers

from apps.users.captcha import verify_recaptcha_token
from apps.users.models import Role

from .models import (
    Brand,
    Category,
    Customer,
    Product,
    ProductImage,
)


User = get_user_model()


# =====================================================
# REGISTRO DE USUARIOS
# =====================================================

class RegisterSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    email = serializers.EmailField(max_length=150)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    captcha_token = serializers.CharField(write_only=True)

    def validate_captcha_token(self, value):
        verify_recaptcha_token(value)
        return value

    def validate_email(self, value):
        value = value.strip().lower()

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                'Ya existe una cuenta con este correo.'
            )

        if Customer.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                'Ya existe un cliente con este correo.'
            )

        return value

    def validate_password(self, value):
        password_validation.validate_password(value)
        return value

    @transaction.atomic
    def create(self, validated_data):
        validated_data.pop('captcha_token', None)
        password = validated_data.pop('password')

        cliente_role, _ = Role.objects.get_or_create(
            name='Cliente',
            defaults={
                'description': 'Cliente registrado de la tienda'
            },
        )

        user = User.objects.create_user(
            email=validated_data['email'],
            password=password,
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            role=cliente_role,
        )

        Customer.objects.create(
            user=user,
            first_name=user.first_name,
            last_name=user.last_name,
            email=user.email,
            created_id=user.pk,
        )

        return user


# =====================================================
# INICIO DE SESIÓN
# =====================================================

class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=150)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    captcha_token = serializers.CharField(write_only=True)

    def validate_captcha_token(self, value):
        verify_recaptcha_token(value)
        return value

    def validate(self, attrs):
        email = attrs['email'].strip().lower()

        user = authenticate(
            request=self.context.get('request'),
            username=email,
            password=attrs['password'],
        )

        if user is None:
            raise serializers.ValidationError(
                'Correo o contraseña incorrectos.'
            )

        attrs['user'] = user
        return attrs


# =====================================================
# CATEGORÍAS
# =====================================================

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = (
            'id',
            'name',
            'description',
            'parent_category',
        )
        read_only_fields = fields


# =====================================================
# MARCAS
# =====================================================

class BrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = (
            'id',
            'name',
            'support_url',
        )
        read_only_fields = fields


# =====================================================
# IMÁGENES DE PRODUCTOS
# =====================================================


class ProductImageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = ProductImage
        fields = (
            'id',
            'image_url',
            'storage_path',
            'alt_text',
            'is_primary',
            'sort_order',
        )
        read_only_fields = fields

    def get_image_url(self, obj):
        storage_path = (obj.storage_path or '').strip()

        if not storage_path:
            return None

        # Si ya guardaste una URL completa, devolverla directamente.
        if storage_path.startswith(('https://', 'http://')):
            return storage_path

        # Si guardaste una ruta relativa, construir la URL pública.
        supabase_url = getattr(settings, 'SUPABASE_URL', '').rstrip('/')
        bucket = getattr(
            settings,
            'SUPABASE_STORAGE_BUCKET',
            'products'
        )

        if not supabase_url:
            return None

        path = quote(storage_path.lstrip('/'), safe='/')

        return (
            f'{supabase_url}/storage/v1/object/public/'
            f'{bucket}/{path}'
        )


class ProductSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    brand = BrandSerializer(read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    main_image = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            'id',
            'sku',
            'name',
            'technical_specifications',
            'sale_price',
            'current_stock',
            'minimum_stock',
            'is_active',
            'category',
            'brand',
            'images',
            'main_image',
        )
        read_only_fields = fields

    def get_main_image(self, obj):
        images = list(obj.images.all())

        if not images:
            return None

        primary = next(
            (image for image in images if image.is_primary),
            images[0]
        )

        return ProductImageSerializer(
            primary,
            context=self.context
        ).data['image_url']



# =====================================================
# PRODUCTOS
# =====================================================

class ProductSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    brand = BrandSerializer(read_only=True)

    # Devuelve todas las imágenes relacionadas con el producto.
    images = ProductImageSerializer(
        many=True,
        read_only=True
    )

    # Devuelve directamente la imagen principal para facilitar
    # su utilización en las tarjetas del catálogo.
    main_image = serializers.SerializerMethodField()

    # Precio con descuento ya calculado por el backend.
    final_price = serializers.SerializerMethodField()
    has_discount = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            'id',
            'sku',
            'name',
            'technical_specifications',
            'sale_price',
            'discount_percentage',
            'final_price',
            'has_discount',
            'current_stock',
            'minimum_stock',
            'is_active',
            'category',
            'brand',
            'images',
            'main_image',
        )
        read_only_fields = fields

    def get_final_price(self, obj):
        price = obj.final_price
        return str(price) if price is not None else None

    def get_has_discount(self, obj):
        return obj.has_discount

    def get_main_image(self, obj):
        images = list(obj.images.all())

        if not images:
            return None

        primary_image = next(
            (image for image in images if image.is_primary),
            images[0]
        )

        return ProductImageSerializer(
            primary_image,
            context=self.context
        ).data['image_url']
