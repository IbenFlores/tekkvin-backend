from django.contrib import admin
from django.urls import include, path
from apps.store.views import (
    LoginView,
    LogoutView,
    ProductDetailView,
    ProductListView,
    ProfileView,
    RegisterView,
)
from apps.users.views import LoginLogListView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/register/', RegisterView.as_view(), name='register'),
    path('api/auth/login/', LoginView.as_view(), name='login'),
    path('api/auth/logout/', LogoutView.as_view(), name='logout'),
    path('api/auth/profile/', ProfileView.as_view(), name='profile'),
    path('api/auth/login-logs/', LoginLogListView.as_view(), name='login-logs'),
    path('api/products/', ProductListView.as_view(), name='product-list'),
    path('api/products/<int:pk>/', ProductDetailView.as_view(), name='product-detail'),
    path('api/', include('apps.store.urls')),
]
