from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class Role(models.Model):
    name = models.CharField(max_length=50, unique=True)
    description = models.CharField(max_length=255, blank=True, null=True)
    status = models.BooleanField(default=True)
    created = models.DateTimeField(auto_now_add=True)
    modified = models.DateTimeField(auto_now=True, null=True, blank=True)
    created_id = models.IntegerField(default=1)
    modified_id = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = 'roles'

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('El correo electrónico es obligatorio')
        email = self.normalize_email(email)
        extra_fields.setdefault('username', email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('status', True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    username = models.CharField(max_length=150, unique=True, blank=True)
    email = models.EmailField(unique=True)
    role = models.ForeignKey(Role, on_delete=models.PROTECT, null=True, blank=True)
    status = models.BooleanField(default=True)
    created = models.DateTimeField(auto_now_add=True)
    modified = models.DateTimeField(auto_now=True, null=True, blank=True)
    created_id = models.IntegerField(default=1)
    modified_id = models.IntegerField(null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    class Meta:
        db_table = 'users'

    def __str__(self):
        return self.email


class LoginLog(models.Model):
    CHANNEL_CHOICES = (
        ('WEB_API', 'Tienda Web (API)'),
        ('DJANGO_ADMIN', 'Panel Administrativo'),
    )
    STATUS_CHOICES = (
        ('SUCCESS', 'Exitoso'),
        ('FAILED', 'Fallido'),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='login_logs',
    )
    email_attempted = models.EmailField(max_length=150)
    role_name = models.CharField(max_length=50, default='Sin rol')
    channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES, default='WEB_API')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='SUCCESS')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, default='')
    failure_reason = models.CharField(max_length=255, blank=True, default='')
    login_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'login_logs'
        ordering = ['-login_at']

    def __str__(self):
        return f'{self.email_attempted} ({self.role_name}) - {self.status} - {self.login_at:%Y-%m-%d %H:%M}'
