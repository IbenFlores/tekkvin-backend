import json
import os
import urllib.parse
import urllib.request
from rest_framework import serializers

# Clave secreta oficial de pruebas de Google reCAPTCHA v2 (funciona en localhost, Codespaces y nube)
GOOGLE_TEST_SECRET_KEY = '6LeIxAcTAAAAAGG-vFI1TnRWxMZNFuojJ4WifJWe'


def verify_recaptcha_token(token: str) -> bool:
    if not token or not isinstance(token, str):
        raise serializers.ValidationError('Completa la verificación CAPTCHA antes de continuar.')

    secret_key = os.getenv('RECAPTCHA_SECRET_KEY', GOOGLE_TEST_SECRET_KEY)
    payload = urllib.parse.urlencode({
        'secret': secret_key,
        'response': token.strip(),
    }).encode('utf-8')

    req = urllib.request.Request(
        'https://www.google.com/recaptcha/api/siteverify',
        data=payload,
        method='POST',
    )

    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            result = json.loads(response.read().decode('utf-8'))
    except Exception:
        raise serializers.ValidationError('No se pudo validar el CAPTCHA. Inténtalo nuevamente.')

    if not result.get('success'):
        raise serializers.ValidationError('Verificación CAPTCHA inválida o expirada.')

    return True
