import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from escuadrones.models import Escuadron, Membresia
from usuarios.models import CustomUser


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def miembro(db):
    return CustomUser.objects.create_user(
        email="miembro@example.com",
        password="clave-segura-123",
        nickname="Miembro",
    )


@pytest.fixture
def escuadron(miembro):
    squad = Escuadron.objects.create(
        nombre="Salvavidas stub",
        codigo_invitacion="SVSTUB",
        creador=miembro,
    )
    Membresia.objects.create(
        escuadron=squad,
        usuario=miembro,
        es_administrador=True,
    )
    return squad


@pytest.fixture
def auth_client(api_client, miembro):
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(miembro)}")
    return api_client


@pytest.mark.django_db
def test_usar_salvavidas_devuelve_400_si_no_hay_racha_recuperable(
    auth_client, escuadron
):
    response = auth_client.post(
        reverse("escuadrones:usar-salvavidas", kwargs={"escuadron_id": escuadron.pk})
    )

    assert response.status_code == 400
    assert (
        response.data["detail"]
        == "No hay una racha recuperable en la ventana del salvavidas."
    )


@pytest.mark.django_db
def test_usar_salvavidas_sin_jwt_devuelve_401(api_client, escuadron):
    response = api_client.post(
        reverse("escuadrones:usar-salvavidas", kwargs={"escuadron_id": escuadron.pk})
    )

    assert response.status_code == 401


@pytest.mark.django_db
def test_usar_salvavidas_restablece_racha_y_consumo_del_mes(auth_client, escuadron):
    Escuadron.objects.filter(pk=escuadron.pk).update(
        salvavidas_racha_recuperable=4,
        salvavidas_fecha_rotura=timezone.localdate(),
    )

    response = auth_client.post(
        reverse("escuadrones:usar-salvavidas", kwargs={"escuadron_id": escuadron.pk})
    )

    assert response.status_code == 200
    assert response.data == {
        "racha": 4,
        "salvavidas_disponible": False,
        "salvavidas_racha_recuperable": None,
        "salvavidas_usado_este_mes": True,
    }
