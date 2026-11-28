from drf_spectacular.utils import extend_schema_serializer
from rest_framework import serializers


@extend_schema_serializer(component_name="SalvavidasResponse")
class SalvavidasResponseSerializer(serializers.Serializer):
    racha = serializers.IntegerField(
        help_text="Contador restaurado a N tras usar el salvavidas.",
    )
    salvavidas_disponible = serializers.BooleanField(
        help_text="Tras un uso exitoso es false.",
    )
    salvavidas_racha_recuperable = serializers.IntegerField(
        allow_null=True,
        help_text="Tras un uso exitoso es null.",
    )
    salvavidas_usado_este_mes = serializers.BooleanField(
        help_text="Tras un uso exitoso es true.",
    )


@extend_schema_serializer(component_name="ErrorDetalleSalvavidas")
class ErrorDetalleSalvavidasSerializer(serializers.Serializer):
    detail = serializers.CharField()
