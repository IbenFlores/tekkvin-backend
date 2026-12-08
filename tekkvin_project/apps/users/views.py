from rest_framework import generics, permissions
from rest_framework.authentication import TokenAuthentication

from .models import LoginLog
from .serializers import LoginLogSerializer


class LoginLogListView(generics.ListAPIView):
    authentication_classes = (TokenAuthentication,)
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = LoginLogSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = LoginLog.objects.select_related('user').all()
        # Si es administrador o empleado (staff), ve los inicios de sesión de todos;
        # si es cliente, ve únicamente su propio historial.
        if user.is_superuser or user.is_staff or (user.role and user.role.name.lower() in ['administrador', 'empleado', 'admin']):
            return queryset[:200]
        return queryset.filter(user=user)[:50]
