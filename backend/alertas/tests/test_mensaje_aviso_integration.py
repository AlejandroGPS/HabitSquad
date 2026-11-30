import json
from datetime import datetime, time
from unittest.mock import MagicMock

import pytest
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from alertas.models import SuscripcionPush
from alertas.services import enviar_aviso_a_usuario
from escuadrones.models import Escuadron, Membresia
from habitos.models import HabitoDiario
from usuarios.models import CustomUser

ENDPOINT = "https://fcm.googleapis.com/fcm/send/integracion"


@pytest.fixture
def user(db):
    return CustomUser.objects.create_user(
        email="integracion-aviso@example.com",
        password="S0mething!Secure-497",
        nickname="IntegracionAviso",
        hora_aviso=time(20, 0),
    )


@pytest.fixture
def auth_client(user):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")
    return client


@pytest.fixture
def habito_y_suscripcion(user):
    escuadron = Escuadron.objects.create(
        nombre="Integracion",
        creador=user,
        codigo_invitacion="INTMSG",
    )
    membresia = Membresia.objects.create(escuadron=escuadron, usuario=user)
    HabitoDiario.objects.create(
        membresia=membresia,
        opcion=HabitoDiario.Opcion.LEER,
    )
    SuscripcionPush.objects.create(
        usuario=user,
        endpoint=ENDPOINT,
        p256dh="p256dh",
        auth="auth",
    )


def _ahora_a_las(hora: int, minuto: int):
    return timezone.make_aware(datetime(2026, 11, 22, hora, minuto, 30))


@override_settings(
    VAPID_PUBLIC_KEY="publica",
    VAPID_PRIVATE_KEY="privada",
    VAPID_ADMIN_EMAIL="ops@habitsquad.local",
)
@pytest.mark.django_db
def test_patch_perfil_luego_push_usa_mensaje_personalizado(
    auth_client, user, habito_y_suscripcion
):
    patch_response = auth_client.patch(
        reverse("perfil:detalle"),
        {"mensaje_aviso": "  ¡Sube la prueba ya!  "},
        format="json",
    )
    assert patch_response.status_code == 200
    assert patch_response.data["mensaje_aviso"] == "¡Sube la prueba ya!"

    user.refresh_from_db()
    sender = MagicMock()
    enviados = enviar_aviso_a_usuario(
        user,
        ahora=_ahora_a_las(20, 0),
        webpush_fn=sender,
    )

    assert enviados == 1
    payload = json.loads(sender.call_args.kwargs["data"])
    assert payload == {
        "title": "HabitSquad",
        "body": "¡Sube la prueba ya!",
    }


@override_settings(
    VAPID_PUBLIC_KEY="publica",
    VAPID_PRIVATE_KEY="privada",
    VAPID_ADMIN_EMAIL="ops@habitsquad.local",
)
@pytest.mark.django_db
def test_limpiar_mensaje_en_perfil_luego_push_usa_default(
    auth_client, user, habito_y_suscripcion
):
    user.mensaje_aviso = "Texto previo"
    user.save(update_fields=["mensaje_aviso"])

    patch_response = auth_client.patch(
        reverse("perfil:detalle"),
        {"mensaje_aviso": "   "},
        format="json",
    )
    assert patch_response.status_code == 200
    assert patch_response.data["mensaje_aviso"] is None

    user.refresh_from_db()
    sender = MagicMock()
    enviados = enviar_aviso_a_usuario(
        user,
        ahora=_ahora_a_las(20, 0),
        webpush_fn=sender,
    )

    assert enviados == 1
    payload = json.loads(sender.call_args.kwargs["data"])
    assert payload == {
        "title": "HabitSquad",
        "body": "Todavía no has subido la prueba de hoy.",
    }
