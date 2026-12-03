"""
=====================================================================
 productos/api_urls.py — Enrutamiento RESTful (Criterio 3.1.4)
=====================================================================

Usa DefaultRouter de DRF para generar rutas limpias orientadas a recursos
sin verbos en la URL:

  /api/                    -> API Root (navegable en Browsable API)
  /api/productos/          -> GET (listar), POST (crear)
  /api/productos/<id>/     -> GET (detalle), PUT/PATCH (editar), DELETE (borrar)
  /api/categorias/         -> GET (listar)
  /api/categorias/<id>/    -> GET (detalle)
  /api/marcas/             -> GET (listar)
  /api/marcas/<id>/        -> GET (detalle)
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import CategoriaViewSet, MarcaViewSet, ProductoViewSet

router = DefaultRouter()
router.register(r'productos', ProductoViewSet, basename='api-productos')
router.register(r'categorias', CategoriaViewSet, basename='api-categorias')
router.register(r'marcas', MarcaViewSet, basename='api-marcas')

urlpatterns = [
    path('', include(router.urls)),
]
