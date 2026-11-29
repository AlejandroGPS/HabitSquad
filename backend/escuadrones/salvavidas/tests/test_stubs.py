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
def no_miembro(db):
    return CustomUser.objects.create_user(
        email="nomiembro@example.com",
        password="clave-segura-123",
        nickname="NoMiembro",
    )


@pytest.fixture
def auth_client(api_client, miembro):
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(miembro)}")
    return api_client


@pytest.fixture
def auth_client_no_miembro(api_client, no_miembro):
    api_client.credentials(
        HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(no_miembro)}"
    )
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
    escuadron.refresh_from_db()
    assert escuadron.salvavidas_racha_restaurada == 4
    assert escuadron.salvavidas_usado_en == timezone.localdate()
    assert escuadron.salvavidas_racha_recuperable is None
    assert escuadron.salvavidas_fecha_rotura is None


@pytest.mark.django_db
def test_usar_salvavidas_devuelve_403_si_autenticado_no_es_miembro(
    auth_client_no_miembro, escuadron
):
    response = auth_client_no_miembro.post(
        reverse("escuadrones:usar-salvavidas", kwargs={"escuadron_id": escuadron.pk})
    )

    assert response.status_code == 403
    assert response.data["detail"] == "El usuario no pertenece a este escuadrón."


@pytest.mark.django_db
def test_usar_salvavidas_devuelve_404_si_escuadron_no_existe(auth_client):
    response = auth_client.post(
        reverse("escuadrones:usar-salvavidas", kwargs={"escuadron_id": 999999})
    )

    assert response.status_code == 404


@pytest.mark.django_db
def test_usar_salvavidas_devuelve_409_si_ya_usado_este_mes(auth_client, escuadron):
    hoy = timezone.localdate()
    Escuadron.objects.filter(pk=escuadron.pk).update(
        salvavidas_racha_recuperable=4,
        salvavidas_fecha_rotura=hoy,
        salvavidas_usado_en=hoy,
    )

    response = auth_client.post(
        reverse("escuadrones:usar-salvavidas", kwargs={"escuadron_id": escuadron.pk})
    )

    assert response.status_code == 409
    assert response.data["detail"] == "Este escuadrón ya usó el salvavidas este mes."
