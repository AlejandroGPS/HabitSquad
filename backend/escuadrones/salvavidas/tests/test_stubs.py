import pytest
from django.urls import reverse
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
def test_usar_salvavidas_stub_devuelve_501(auth_client, escuadron):
    response = auth_client.post(
        reverse("escuadrones:usar-salvavidas", kwargs={"escuadron_id": escuadron.pk})
    )

    assert response.status_code == 501
    assert response.data["detail"] == "Pendiente de implementar (T108)."


@pytest.mark.django_db
def test_usar_salvavidas_sin_jwt_devuelve_401(api_client, escuadron):
    response = api_client.post(
        reverse("escuadrones:usar-salvavidas", kwargs={"escuadron_id": escuadron.pk})
    )

    assert response.status_code == 401
