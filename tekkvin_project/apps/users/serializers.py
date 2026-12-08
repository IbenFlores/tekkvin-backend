from rest_framework import serializers
from .models import LoginLog


class LoginLogSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = LoginLog
        fields = (
            'id',
            'user',
            'email_attempted',
            'full_name',
            'role_name',
            'channel',
            'status',
            'ip_address',
            'failure_reason',
            'login_at',
        )
        read_only_fields = fields

    def get_full_name(self, obj):
        if obj.user:
            name = f'{obj.user.first_name} {obj.user.last_name}'.strip()
            return name or obj.user.email
        return 'Usuario no autenticado'
