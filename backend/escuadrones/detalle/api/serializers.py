from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from escuadrones.models import Escuadron, Membresia
from escuadrones.salvavidas.services import estado_salvavidas, racha_panel
from habitos.api.serializers import HabitoDiarioSerializer
from habitos.models import RegistroDiario
from habitos.prueba.services import build_signed_foto_url


class ResumenPruebaSerializer(serializers.ModelSerializer):
    class Meta:
        model = RegistroDiario
        fields = ("id", "estado")
        read_only_fields = fields


class DiaSemanaSerializer(serializers.Serializer):
    fecha = serializers.DateField()
    estado = serializers.ChoiceField(
        choices=RegistroDiario.Estado.choices,
        allow_null=True,
    )


class MembresiaDetalleSerializer(serializers.ModelSerializer):
    usuario_id = serializers.IntegerField(read_only=True)
    habito = HabitoDiarioSerializer(
        source="habito_diario",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Membresia
        fields = ("usuario_id", "es_administrador", "habito")
        read_only_fields = fields


class MembresiaConPruebaSerializer(MembresiaDetalleSerializer):
    nickname = serializers.CharField(
        source="usuario.nickname",
        read_only=True,
        help_text="Nombre público del usuario (perfil/registro).",
    )
    foto_url = serializers.SerializerMethodField(
        help_text=(
            "URL firmada o temporal de la foto de perfil. null si no hay foto. "
            "No es una URL pública permanente."
        ),
    )
    es_usuario = serializers.SerializerMethodField()
    prueba_hoy = serializers.SerializerMethodField()
    semana = serializers.SerializerMethodField()

    class Meta(MembresiaDetalleSerializer.Meta):
        fields = (
            *MembresiaDetalleSerializer.Meta.fields,
            "nickname",
            "foto_url",
            "es_usuario",
            "prueba_hoy",
            "semana",
        )
        read_only_fields = fields

    def get_es_usuario(self, obj) -> bool:
        return obj.usuario_id == self.context["request"].user.pk

    @extend_schema_field(serializers.URLField(allow_null=True))
    def get_foto_url(self, obj) -> str | None:
        public_id = obj.usuario.foto_perfil_public_id
        if not public_id:
            return None
        return build_signed_foto_url(public_id)

    @extend_schema_field(ResumenPruebaSerializer(allow_null=True))
    def get_prueba_hoy(self, obj):
        habito = getattr(obj, "habito_diario", None)
        if habito and habito.pruebas_hoy:
            return ResumenPruebaSerializer(habito.pruebas_hoy[0]).data
        return None

    @extend_schema_field(DiaSemanaSerializer(many=True))
    def get_semana(self, obj):
        return DiaSemanaSerializer(self.context["resumen"].semana(obj), many=True).data


class EscuadronConMiembrosSerializer(serializers.ModelSerializer):
    creador_id = serializers.IntegerField(read_only=True)
    miembros = MembresiaDetalleSerializer(
        source="membresias",
        many=True,
        read_only=True,
    )

    class Meta:
        model = Escuadron
        fields = (
            "id",
            "nombre",
            "codigo_invitacion",
            "es_publico",
            "limite_miembros",
            "creador_id",
            "miembros",
        )
        read_only_fields = fields


class EscuadronDetalleSerializer(EscuadronConMiembrosSerializer):
    miembros = MembresiaConPruebaSerializer(
        source="membresias",
        many=True,
        read_only=True,
    )
    racha = serializers.SerializerMethodField()
    salvavidas_disponible = serializers.SerializerMethodField(
        help_text=(
            "true si el salvavidas se puede usar ahora. Detalle en docs/SALVAVIDAS.md."
        ),
    )
    salvavidas_racha_recuperable = serializers.SerializerMethodField(
        help_text="N que se restauraría; null si no hay rotura elegible.",
    )
    salvavidas_usado_este_mes = serializers.SerializerMethodField(
        help_text=(
            "true si el escuadrón ya usó el salvavidas en el mes natural actual."
        ),
    )

    class Meta(EscuadronConMiembrosSerializer.Meta):
        fields = (
            *EscuadronConMiembrosSerializer.Meta.fields,
            "racha",
            "salvavidas_disponible",
            "salvavidas_racha_recuperable",
            "salvavidas_usado_este_mes",
        )
        read_only_fields = fields

    def get_racha(self, obj) -> int:
        return racha_panel(obj, self.context["resumen"].racha)

    def get_salvavidas_disponible(self, obj) -> bool:
        return estado_salvavidas(obj).disponible

    @extend_schema_field(serializers.IntegerField(allow_null=True))
    def get_salvavidas_racha_recuperable(self, obj) -> int | None:
        return estado_salvavidas(obj).racha_recuperable

    def get_salvavidas_usado_este_mes(self, obj) -> bool:
        return estado_salvavidas(obj).usado_este_mes
