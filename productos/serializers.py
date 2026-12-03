"""
=====================================================================
 productos/serializers.py — Serializadores DRF (Criterio 3.1.3)
=====================================================================

Transforman instancias de modelos Django (Categoria, Marca, Producto)
a JSON válido y validan los datos JSON entrantes en POST / PUT / PATCH
antes de persistirlos en MySQL.

Formato JSON de Producto (compatible con la Figura 1 de la pauta):
  {
      "codigo": 10,
      "nombre": "TV Digital",
      "descripcion": "Tv Digital de 50 pulgadas",
      "fecha": "2026-12-02",
      "precio": 350000,
      ...
  }
"""

from rest_framework import serializers

from .models import Categoria, Marca, Producto

IMAGEN_POR_DEFECTO = (
    'https://images.unsplash.com/photo-1518770660439-4636190af475'
    '?auto=format&fit=crop&w=800&q=80'
)


class CategoriaSerializer(serializers.ModelSerializer):
    """Serializador de lectura/gestión para la tabla productos_categoria."""

    class Meta:
        model = Categoria
        fields = ['id', 'nombre', 'slug', 'descripcion']
        read_only_fields = ['id', 'slug']


class MarcaSerializer(serializers.ModelSerializer):
    """Serializador de lectura/gestión para la tabla productos_marca."""

    class Meta:
        model = Marca
        fields = ['id', 'nombre', 'pais_origen', 'sitio_web']
        read_only_fields = ['id']


class ProductoSerializer(serializers.ModelSerializer):
    """
    Serializador principal de Producto para la API RESTful.

    - Mapea `id` -> `codigo` y `fecha_creacion` -> `fecha` (YYYY-MM-DD)
      para respetar los campos exactos solicitados en la pauta.
    - Expone campos calculados de solo lectura (`categoria_nombre`,
      `marca_nombre`, `precio_final`, `disponible`).
    - Valida unicidad de `nombre` (insensible a mayúsculas), reglas
      comerciales de `precio`/`descuento` y caracteres inseguros.
    - Si un cliente REST envía un JSON mínimo sin `categoria` (como el
      ejemplo de la pauta), asigna automáticamente una categoría por
      defecto para evitar `IntegrityError` en MySQL (FK NOT NULL).
    """

    codigo = serializers.IntegerField(source='id', read_only=True)
    fecha = serializers.DateTimeField(
        source='fecha_creacion',
        format='%Y-%m-%d',
        read_only=True,
    )
    categoria = serializers.PrimaryKeyRelatedField(
        queryset=Categoria.objects.all(),
        required=False,
    )
    categoria_nombre = serializers.CharField(
        source='categoria.nombre',
        read_only=True,
    )
    marca = serializers.PrimaryKeyRelatedField(
        queryset=Marca.objects.all(),
        required=False,
        allow_null=True,
    )
    marca_nombre = serializers.CharField(
        source='marca.nombre',
        read_only=True,
        default=None,
    )
    imagen = serializers.URLField(
        required=False,
        allow_blank=True,
        max_length=500,
    )
    precio_final = serializers.IntegerField(read_only=True)
    disponible = serializers.BooleanField(read_only=True)

    class Meta:
        model = Producto
        fields = [
            'codigo',
            'nombre',
            'descripcion',
            'fecha',
            'precio',
            'precio_final',
            'categoria',
            'categoria_nombre',
            'marca',
            'marca_nombre',
            'stock',
            'disponible',
            'oferta',
            'descuento',
            'imagen',
        ]
        extra_kwargs = {
            'descripcion': {'required': False, 'allow_blank': True},
            'precio': {'required': True},
            'stock': {'required': False, 'default': 0},
            'oferta': {'required': False, 'default': False},
            'descuento': {'required': False, 'default': 0},
        }

    def validate_nombre(self, value):
        """
        Reglas de negocio y seguridad sobre el nombre:
        1. Mínimo 3 caracteres, no solo dígitos y sin caracteres HTML/script.
        2. Unicidad en base de datos (requisito explícito de la Evaluación 4).
        """
        nombre = value.strip()
        if len(nombre) < 3:
            raise serializers.ValidationError(
                "El nombre del producto debe tener al menos 3 caracteres."
            )
        if nombre.isdigit():
            raise serializers.ValidationError(
                "El nombre no puede estar compuesto únicamente por números."
            )
        if any(char in nombre for char in ['<', '>', '{', '}', ';', '$']):
            raise serializers.ValidationError(
                "El nombre contiene caracteres no permitidos por seguridad."
            )

        qs = Producto.objects.filter(nombre__iexact=nombre)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "Ya existe un producto con este nombre en la base de datos."
            )
        return nombre

    def validate_precio(self, value):
        if value < 500:
            raise serializers.ValidationError(
                "El precio mínimo permitido es de $500 CLP."
            )
        if value > 50_000_000:
            raise serializers.ValidationError(
                "El precio excede el límite máximo comercial ($50.000.000 CLP)."
            )
        return value

    def validate_descuento(self, value):
        if value < 0 or value > 90:
            raise serializers.ValidationError(
                "El descuento debe estar entre 0% y 90%."
            )
        return value

    def validate_descripcion(self, value):
        texto = value.strip()
        lower = texto.lower()
        if any(tag in lower for tag in ('<script', '</script', 'javascript:')):
            raise serializers.ValidationError(
                "No se admiten etiquetas de script en la descripción."
            )
        return texto

    def validate(self, attrs):
        """Validación cruzada oferta/descuento consistente con ProductoForm."""
        oferta = attrs.get(
            'oferta',
            self.instance.oferta if self.instance is not None else False,
        )
        descuento = attrs.get(
            'descuento',
            self.instance.descuento if self.instance is not None else 0,
        )

        if oferta and descuento <= 0:
            raise serializers.ValidationError({
                'descuento': "Si el producto está en oferta, el descuento debe ser mayor a 0%."
            })
        if not oferta and descuento > 0:
            attrs['descuento'] = 0

        return attrs

    def create(self, validated_data):
        """
        Garantiza integridad referencial con MySQL incluso cuando el cliente
        REST envía el JSON mínimo de la pauta (nombre, descripcion, precio).
        """
        if not validated_data.get('categoria'):
            categoria_defecto = Categoria.objects.first()
            if categoria_defecto is None:
                categoria_defecto, _ = Categoria.objects.get_or_create(
                    nombre='General',
                    defaults={'slug': 'general'},
                )
            validated_data['categoria'] = categoria_defecto

        if not validated_data.get('imagen'):
            validated_data['imagen'] = IMAGEN_POR_DEFECTO

        if not validated_data.get('descripcion'):
            validated_data['descripcion'] = validated_data['nombre']

        return super().create(validated_data)

    def update(self, instance, validated_data):
        if 'imagen' in validated_data and not validated_data['imagen']:
            validated_data['imagen'] = instance.imagen or IMAGEN_POR_DEFECTO
        return super().update(instance, validated_data)
