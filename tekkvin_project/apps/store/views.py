from rest_framework import generics, permissions, serializers as drf_serializers, status
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.users.signals import record_login_event
from .models import Product
from .serializers import LoginSerializer, ProductSerializer, RegisterSerializer


class RegisterView(APIView):
    permission_classes = (permissions.AllowAny,)

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        record_login_event(
            request=request,
            user=user,
            email_attempted=user.email,
            channel='WEB_API',
            status='SUCCESS',
        )
        return Response(
            {
                'token': token.key,
                'user_id': user.pk,
                'email': user.email,
                'role': user.role.name if user.role else 'Cliente',
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = (permissions.AllowAny,)

    def post(self, request):
        serializer = LoginSerializer(
            data=request.data,
            context={'request': request},
        )
        try:
            serializer.is_valid(raise_exception=True)
        except drf_serializers.ValidationError as exc:
            record_login_event(
                request=request,
                user=None,
                email_attempted=request.data.get('email', ''),
                channel='WEB_API',
                status='FAILED',
                failure_reason=str(exc.detail),
            )
            raise

        user = serializer.validated_data['user']
        token, _ = Token.objects.get_or_create(user=user)
        record_login_event(
            request=request,
            user=user,
            email_attempted=user.email,
            channel='WEB_API',
            status='SUCCESS',
        )
        return Response(
            {
                'token': token.key,
                'user_id': user.pk,
                'email': user.email,
                'role': user.role.name if user.role else ('Administrador' if user.is_superuser else 'Usuario'),
            }
        )


class LogoutView(APIView):
    authentication_classes = (TokenAuthentication,)
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(
            {'detail': 'Sesión cerrada correctamente.'},
            status=status.HTTP_200_OK,
        )


class ProfileView(APIView):
    authentication_classes = (TokenAuthentication,)
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        customer = getattr(request.user, 'customer', None)
        return Response(
            {
                'user_id': request.user.pk,
                'customer_id': customer.pk if customer else None,
                'email': request.user.email,
                'first_name': request.user.first_name,
                'last_name': request.user.last_name,
                'role': request.user.role.name if request.user.role else ('Administrador' if request.user.is_superuser else None),
            },
            status=status.HTTP_200_OK,
        )


class ProductListView(generics.ListAPIView):
    permission_classes = (permissions.AllowAny,)
    serializer_class = ProductSerializer

    def get_queryset(self):
        queryset = Product.objects.filter(status=True, is_active=True).select_related(
            'category', 'brand'
        )
        category_id = self.request.query_params.get('category')
        brand_id = self.request.query_params.get('brand')
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        if brand_id:
            queryset = queryset.filter(brand_id=brand_id)
        return queryset


class ProductDetailView(generics.RetrieveAPIView):
    permission_classes = (permissions.AllowAny,)
    serializer_class = ProductSerializer
    queryset = Product.objects.filter(status=True, is_active=True).select_related(
        'category', 'brand'
    )
