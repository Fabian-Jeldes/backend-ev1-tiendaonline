"""
Tabla principal de rutas del proyecto.
Cada include() delega un prefijo de URL a las rutas de una app.
"""

from django.contrib import admin
from django.urls import path, include
from rest_framework.authtoken.views import obtain_auth_token
from productos import views as productos_views

urlpatterns = [
    path('admin/', admin.site.urls),                            # Admin oficial de Django (solo staff)
    path('', productos_views.inicio, name='inicio'),            # Portada pública
    path('productos/', include('productos.urls')),              # Catálogo web público con filtros
    path('contacto/', productos_views.contacto, name='contacto'),
    path('administracion/', include('administracion.urls')),    # CRUD web protegido con login + permisos
    path('usuarios/', include('usuarios.urls')),                # Login, logout y perfil

    # API RESTful con Django REST Framework (Evaluación 4)
    path('api/', include('productos.api_urls')),                # /api/productos/, /api/categorias/, /api/marcas/
    path('api/token/', obtain_auth_token, name='api_token_auth'),  # POST username/password -> token JSON
    path('api-auth/', include('rest_framework.urls')),          # Login/Logout para la Browsable API
]
