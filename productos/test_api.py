"""
=====================================================================
 productos/test_api.py — Pruebas de la API RESTful (Evaluación 4)
=====================================================================

Verifica todos los criterios de la Evaluación Sumativa 4 contra MySQL:
  - 3.1.1: DRF configurado, Browsable API y rutas RESTful limpias.
  - 3.1.2: Autenticación por Token y Sesión, rechazo 401 a anónimos y
           403 a usuarios sin permiso (cliente / editor en DELETE).
  - 3.1.3: Respuestas JSON válidas, campos requeridos (codigo, nombre,
           descripcion, fecha, precio), validación de nombre duplicado
           y códigos HTTP exactos (200, 201, 204, 400, 401, 403, 404).
  - 3.1.4: Operaciones CRUD completas (GET, POST, PUT, PATCH, DELETE).

Ejecución:
    python manage.py test productos.test_api -v 2
"""

from django.contrib.auth.models import Group, User
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Categoria, Marca, Producto


class ApiProductosTests(APITestCase):
    """Pruebas integrales de los endpoints /api/productos/ contra MySQL."""

    @classmethod
    def setUpTestData(cls):
        cls.categoria = Categoria.objects.get(slug='audio')
        cls.marca = Marca.objects.get(nombre='Sony')
        cls.producto = Producto.objects.create(
            nombre='Audífonos Sony WH-1000XM5',
            categoria=cls.categoria,
            marca=cls.marca,
            precio=299990,
            stock=10,
            oferta=True,
            descuento=10,
            descripcion='Audífonos inalámbricos con cancelación de ruido.',
            imagen='https://example.com/sony.jpg',
        )

        # Tres niveles de acceso para validar Criterio 3.1.2.
        cls.cliente = User.objects.create_user('cliente_api', password='PasswordSegura123!')
        cls.token_cliente = Token.objects.create(user=cls.cliente)

        cls.editor = User.objects.create_user('editor_api', password='PasswordSegura123!')
        cls.editor.groups.add(Group.objects.get(name='Editores de catálogo'))
        cls.token_editor = Token.objects.create(user=cls.editor)

        cls.admin = User.objects.create_superuser('admin_api', 'admin@test.cl', 'PasswordSegura123!')
        cls.token_admin = Token.objects.create(user=cls.admin)

        cls.list_url = reverse('api-productos-list')
        cls.detail_url = reverse('api-productos-detail', args=[cls.producto.pk])
        cls.missing_url = reverse('api-productos-detail', args=[999999])

    def autenticar(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')

    # -----------------------------------------------------------------
    # 1. GET — Lectura pública y formato JSON (Criterios 3.1.3 y 3.1.4)
    # -----------------------------------------------------------------

    def test_get_lista_productos_devuelve_json_200(self):
        respuesta = self.client.get(self.list_url)
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta['Content-Type'], 'application/json')
        self.assertEqual(len(respuesta.data), 1)
        item = respuesta.data[0]
        for campo in ('codigo', 'nombre', 'descripcion', 'fecha', 'precio', 'categoria'):
            self.assertIn(campo, item)
        self.assertEqual(item['codigo'], self.producto.pk)
        self.assertEqual(item['nombre'], 'Audífonos Sony WH-1000XM5')
        self.assertEqual(item['precio'], 299990)

    def test_get_detalle_producto_devuelve_json_200(self):
        respuesta = self.client.get(self.detail_url)
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta.data['codigo'], self.producto.pk)
        self.assertEqual(respuesta.data['categoria_nombre'], 'Audio')

    def test_get_producto_inexistente_devuelve_404_json(self):
        respuesta = self.client.get(self.missing_url)
        self.assertEqual(respuesta.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn('detail', respuesta.data)

    def test_get_lista_con_filtro_por_texto(self):
        respuesta = self.client.get(self.list_url, {'q': 'sony'})
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(len(respuesta.data), 1)

        vacio = self.client.get(self.list_url, {'q': 'inexistente-xyz'})
        self.assertEqual(vacio.status_code, status.HTTP_200_OK)
        self.assertEqual(len(vacio.data), 0)

    def test_get_categorias_y_marcas_devuelven_json_200(self):
        r_cat = self.client.get(reverse('api-categorias-list'))
        r_mar = self.client.get(reverse('api-marcas-list'))
        self.assertEqual(r_cat.status_code, status.HTTP_200_OK)
        self.assertEqual(r_mar.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(r_cat.data), 6)

    # -----------------------------------------------------------------
    # 2. Autenticación y permisos (Criterio 3.1.2)
    # -----------------------------------------------------------------

    def test_obtener_token_con_credenciales_validas_e_invalidas(self):
        ok = self.client.post(
            reverse('api_token_auth'),
            {'username': 'admin_api', 'password': 'PasswordSegura123!'},
            format='json',
        )
        self.assertEqual(ok.status_code, status.HTTP_200_OK)
        self.assertEqual(ok.data['token'], self.token_admin.key)

        mal = self.client.post(
            reverse('api_token_auth'),
            {'username': 'admin_api', 'password': 'wrong'},
            format='json',
        )
        self.assertEqual(mal.status_code, status.HTTP_400_BAD_REQUEST)

    def test_anonimo_no_puede_crear_editar_ni_borrar(self):
        payload = {'nombre': 'TV Digital', 'descripcion': 'TV 50 pulgadas', 'precio': 350000}
        self.assertEqual(self.client.post(self.list_url, payload, format='json').status_code, 401)
        self.assertEqual(self.client.put(self.detail_url, payload, format='json').status_code, 401)
        self.assertEqual(self.client.delete(self.detail_url).status_code, 401)
        self.assertEqual(Producto.objects.count(), 1)

    def test_usuario_sin_permisos_recibe_403_en_escritura(self):
        self.autenticar(self.token_cliente)
        payload = {'nombre': 'TV Digital', 'descripcion': 'TV 50 pulgadas', 'precio': 350000}
        self.assertEqual(self.client.post(self.list_url, payload, format='json').status_code, 403)
        self.assertEqual(self.client.put(self.detail_url, payload, format='json').status_code, 403)
        self.assertEqual(self.client.delete(self.detail_url).status_code, 403)

    def test_editor_puede_crear_y_editar_pero_no_eliminar(self):
        self.autenticar(self.token_editor)
        creado = self.client.post(
            self.list_url,
            {'nombre': 'Monitor OLED 27', 'descripcion': 'Monitor 240Hz', 'precio': 450000},
            format='json',
        )
        self.assertEqual(creado.status_code, status.HTTP_201_CREATED)

        editado = self.client.put(
            self.detail_url,
            {'nombre': 'Audífonos Sony WH-1000XM5', 'descripcion': 'Actualizado', 'precio': 289990},
            format='json',
        )
        self.assertEqual(editado.status_code, status.HTTP_200_OK)

        borrado = self.client.delete(self.detail_url)
        self.assertEqual(borrado.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Producto.objects.filter(pk=self.producto.pk).exists())

    # -----------------------------------------------------------------
    # 3. POST, PUT, PATCH, DELETE y validaciones (Criterios 3.1.3-3.1.4)
    # -----------------------------------------------------------------

    def test_post_crea_producto_con_json_minimo_de_la_pauta(self):
        """Valida que el JSON exacto de la pauta funcione sin IntegrityError."""
        self.autenticar(self.token_admin)
        payload = {
            'nombre': 'TV Digital',
            'descripcion': 'Tv Digital de 50 pulgadas',
            'precio': 350000,
        }
        respuesta = self.client.post(self.list_url, payload, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        self.assertIn('codigo', respuesta.data)
        self.assertIn('fecha', respuesta.data)
        self.assertEqual(respuesta.data['nombre'], 'TV Digital')
        self.assertEqual(respuesta.data['precio'], 350000)
        self.assertIsNotNone(respuesta.data['categoria'])

    def test_post_rechaza_nombre_duplicado_con_400_json(self):
        self.autenticar(self.token_admin)
        payload = {
            'nombre': 'audífonos sony wh-1000xm5',  # mismo nombre en minúsculas
            'descripcion': 'Duplicado',
            'precio': 150000,
        }
        respuesta = self.client.post(self.list_url, payload, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('nombre', respuesta.data)

    def test_post_rechaza_datos_invalidos_e_inyeccion_script(self):
        self.autenticar(self.token_admin)
        payload = {
            'nombre': '<script>alert(1)</script>',
            'descripcion': 'Prueba XSS',
            'precio': 100,
            'oferta': True,
            'descuento': 0,
        }
        respuesta = self.client.post(self.list_url, payload, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('nombre', respuesta.data)
        self.assertIn('precio', respuesta.data)

    def test_put_actualiza_producto_y_retorna_404_si_no_existe(self):
        self.autenticar(self.token_admin)
        payload = {
            'nombre': 'Audífonos Sony WH-1000XM5 Pro',
            'descripcion': 'Nueva versión con ANC mejorado.',
            'precio': 319990,
            'categoria': self.categoria.pk,
            'marca': self.marca.pk,
            'stock': 15,
            'oferta': False,
            'descuento': 0,
        }
        respuesta = self.client.put(self.detail_url, payload, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.nombre, 'Audífonos Sony WH-1000XM5 Pro')
        self.assertEqual(self.producto.precio, 319990)

        inexistente = self.client.put(self.missing_url, payload, format='json')
        self.assertEqual(inexistente.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn('detail', inexistente.data)

    def test_patch_actualizacion_parcial(self):
        self.autenticar(self.token_admin)
        respuesta = self.client.patch(self.detail_url, {'precio': 259990}, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.precio, 259990)

    def test_delete_elimina_producto_con_204_y_404_si_no_existe(self):
        self.autenticar(self.token_admin)
        respuesta = self.client.delete(self.detail_url)
        self.assertEqual(respuesta.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Producto.objects.filter(pk=self.producto.pk).exists())

        segundo = self.client.delete(self.detail_url)
        self.assertEqual(segundo.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn('detail', segundo.data)
