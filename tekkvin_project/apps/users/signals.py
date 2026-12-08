from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver

from .models import LoginLog


def get_client_ip(request):
    if not request:
        return None
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def resolve_role_label(user):
    if not user:
        return 'Desconocido'
    if user.role:
        return user.role.name
    if user.is_superuser:
        return 'Administrador'
    if user.is_staff:
        return 'Empleado'
    return 'Cliente'


def record_login_event(request, user=None, email_attempted='', channel='WEB_API', status='SUCCESS', failure_reason=''):
    if getattr(request, '_login_logged', False):
        return
    if request is not None:
        request._login_logged = True

    email_value = user.email if user else (email_attempted or '').strip().lower()
    LoginLog.objects.create(
        user=user,
        email_attempted=email_value[:150],
        role_name=resolve_role_label(user),
        channel=channel,
        status=status,
        ip_address=get_client_ip(request),
        user_agent=(request.META.get('HTTP_USER_AGENT', '') if request else '')[:500],
        failure_reason=failure_reason[:255],
    )


@receiver(user_logged_in)
def log_django_admin_login(sender, request, user, **kwargs):
    channel = 'DJANGO_ADMIN' if (request and request.path.startswith('/admin')) else 'WEB_API'
    record_login_event(
        request=request,
        user=user,
        email_attempted=user.email,
        channel=channel,
        status='SUCCESS',
    )


@receiver(user_login_failed)
def log_failed_login(sender, credentials, request, **kwargs):
    channel = 'DJANGO_ADMIN' if (request and request.path.startswith('/admin')) else 'WEB_API'
    email = credentials.get('username') or credentials.get('email') or ''
    record_login_event(
        request=request,
        user=None,
        email_attempted=email,
        channel=channel,
        status='FAILED',
        failure_reason='Credenciales inválidas',
    )
