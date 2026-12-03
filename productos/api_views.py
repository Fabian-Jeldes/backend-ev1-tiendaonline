"""
=====================================================================
 productos/api_views.py — Vistas RESTful con DRF (Criterios 3.1.2-3.1.4)
=====================================================================

Implementa ViewSets oficiales de Django REST Framework:
  - ProductoViewSet (ModelViewSet): CRUD completo sobre /api/productos/
      * GET    /api/productos/       -> 200 OK (lista JSON + filtros opcionales)
      * GET    /api/productos/<id>/  -> 200 OK (detalle JSON) / 404 JSON
      * POST   /api/productos/       -> 201 Created / 400 / 401 / 403
      * PUT    /api/productos/<id>/  -> 200 OK / 400 / 401 / 403 / 404
      * PATCH  /api/productos/<id>/  -> 200 OK (actualización parcial)
      * DELETE /api/productos/<id>/  -> 204 No Content / 401 / 403 / 404
  - CategoriaViewSet y MarcaViewSet (ReadOnlyModelViewSet): consulta de
    catálogos auxiliares en /api/categorias/ y /api/marcas/.

Seguridad (heredada de REST_FRAMEWORK en settings.py):
  - TokenAuthentication + SessionAuthentication + BasicAuthentication
  - DjangoModelPermissionsOrAnonReadOnly: lectura pública en JSON, pero
    toda operación de escritura exige autenticación y el permiso del modelo
    (add_producto, change_producto, delete_producto).
"""

from rest_framework import viewsets

from .filtros import FiltroProductosForm, aplicar_filtros
from .models import Categoria, Marca, Producto
from .serializers import CategoriaSerializer, MarcaSerializer, ProductoSerializer


class ProductoViewSet(viewsets.ModelViewSet):
    """
    Endpoint RESTful principal para la gestión de productos en MySQL.
    Usa select_related('categoria', 'marca') para evitar consultas N+1
    y reutiliza los filtros ORM de productos/filtros.py cuando llegan
    parámetros de consulta (?q=, ?categoria=, ?precio_min=, etc.).
    """

    serializer_class = ProductoSerializer

    def get_queryset(self):
        qs = Producto.objects.select_related('categoria', 'marca').all()
        if self.action == 'list' and self.request.query_params:
            form = FiltroProductosForm(self.request.query_params)
            return aplicar_filtros(qs, form.datos_validos())
        return qs.order_by('id')


class CategoriaViewSet(viewsets.ReadOnlyModelViewSet):
    """Listado y detalle de categorías en JSON (/api/categorias/)."""

    queryset = Categoria.objects.all().order_by('nombre')
    serializer_class = CategoriaSerializer


class MarcaViewSet(viewsets.ReadOnlyModelViewSet):
    """Listado y detalle de marcas en JSON (/api/marcas/)."""

    queryset = Marca.objects.all().order_by('nombre')
    serializer_class = MarcaSerializer
