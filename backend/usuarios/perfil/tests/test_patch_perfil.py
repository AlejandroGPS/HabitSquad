import pytest
from django.urls import reverse

from usuarios.models import CustomUser

from .conftest import CURRENT_PASSWORD


@pytest.mark.django_db
def test_patch_perfil_requires_auth(api_client):
    response = api_client.patch(
        reverse("perfil:detalle"),
        {"nickname": "NuevoHero"},
        format="json",
    )

    assert response.status_code == 401


@pytest.mark.django_db
def test_patch_perfil_updates_nickname_and_hora_aviso(auth_client, user):
    response = auth_client.patch(
        reverse("perfil:detalle"),
        {"nickname": "NuevoHero", "hora_aviso": "21:30"},
        format="json",
    )

    user.refresh_from_db()
    assert response.status_code == 200
    assert response.data["nickname"] == "NuevoHero"
    assert response.data["hora_aviso"] == "21:30"
    assert user.nickname == "NuevoHero"
    assert user.hora_aviso.strftime("%H:%M") == "21:30"


@pytest.mark.django_db
def test_patch_perfil_updates_only_hora_aviso(auth_client, user):
    response = auth_client.patch(
        reverse("perfil:detalle"),
        {"hora_aviso": "09:05"},
        format="json",
    )

    user.refresh_from_db()
    assert response.status_code == 200
    assert response.data["nickname"] == "PerfilUser"
    assert response.data["hora_aviso"] == "09:05"
    assert user.nickname == "PerfilUser"
    assert user.hora_aviso.strftime("%H:%M") == "09:05"


@pytest.mark.django_db
def test_patch_perfil_rejects_duplicate_nickname_and_keeps_current(auth_client, user):
    CustomUser.objects.create_user(
        email="otro@example.com",
        password=CURRENT_PASSWORD,
        nickname="HabitHero",
    )

    response = auth_client.patch(
        reverse("perfil:detalle"),
        {"nickname": "habithero"},
        format="json",
    )

    user.refresh_from_db()
    assert response.status_code == 400
    assert response.data["nickname"] == ["Ya existe una cuenta con este nickname."]
    assert user.nickname == "PerfilUser"


@pytest.mark.django_db
def test_patch_perfil_allows_same_nickname_different_casing(auth_client, user):
    response = auth_client.patch(
        reverse("perfil:detalle"),
        {"nickname": "perfiluser"},
        format="json",
    )

    user.refresh_from_db()
    assert response.status_code == 200
    assert user.nickname == "perfiluser"


@pytest.mark.django_db
def test_patch_perfil_rejects_invalid_hora_aviso_and_keeps_current(auth_client, user):
    response = auth_client.patch(
        reverse("perfil:detalle"),
        {"hora_aviso": "25:99"},
        format="json",
    )

    user.refresh_from_db()
    assert response.status_code == 400
    assert response.data["hora_aviso"] == ["Indica la hora en formato HH:MM."]
    assert user.hora_aviso.strftime("%H:%M") == "20:00"


@pytest.mark.django_db
def test_patch_perfil_rejects_empty_body(auth_client):
    response = auth_client.patch(reverse("perfil:detalle"), {}, format="json")

    assert response.status_code == 400
    assert "nickname, hora_aviso y/o mensaje_aviso" in str(response.data).lower()


@pytest.mark.django_db
def test_patch_perfil_updates_mensaje_aviso(auth_client, user):
    response = auth_client.patch(
        reverse("perfil:detalle"),
        {"mensaje_aviso": "  ¡Ánimo, sube la prueba!  "},
        format="json",
    )

    user.refresh_from_db()
    assert response.status_code == 200
    assert response.data["mensaje_aviso"] == "¡Ánimo, sube la prueba!"
    assert user.mensaje_aviso == "¡Ánimo, sube la prueba!"


@pytest.mark.django_db
def test_patch_perfil_mensaje_aviso_se_lee_en_get_posterior(auth_client, user):
    patch_response = auth_client.patch(
        reverse("perfil:detalle"),
        {"mensaje_aviso": "Mensaje persistido"},
        format="json",
    )
    assert patch_response.status_code == 200

    get_response = auth_client.get(reverse("perfil:detalle"))

    assert get_response.status_code == 200
    assert get_response.data["mensaje_aviso"] == "Mensaje persistido"


@pytest.mark.django_db
def test_patch_perfil_limpia_mensaje_aviso_con_espacios(auth_client, user):
    user.mensaje_aviso = "Texto previo"
    user.save(update_fields=["mensaje_aviso"])

    response = auth_client.patch(
        reverse("perfil:detalle"),
        {"mensaje_aviso": "   "},
        format="json",
    )

    user.refresh_from_db()
    assert response.status_code == 200
    assert response.data["mensaje_aviso"] is None
    assert user.mensaje_aviso is None


@pytest.mark.django_db
def test_patch_perfil_limpia_mensaje_aviso_con_null(auth_client, user):
    user.mensaje_aviso = "Texto previo"
    user.save(update_fields=["mensaje_aviso"])

    response = auth_client.patch(
        reverse("perfil:detalle"),
        {"mensaje_aviso": None},
        format="json",
    )

    user.refresh_from_db()
    assert response.status_code == 200
    assert response.data["mensaje_aviso"] is None
    assert user.mensaje_aviso is None


@pytest.mark.django_db
def test_patch_perfil_acepta_mensaje_aviso_de_150_caracteres(auth_client, user):
    texto = "a" * 150

    response = auth_client.patch(
        reverse("perfil:detalle"),
        {"mensaje_aviso": texto},
        format="json",
    )

    user.refresh_from_db()
    assert response.status_code == 200
    assert response.data["mensaje_aviso"] == texto
    assert user.mensaje_aviso == texto


@pytest.mark.django_db
def test_patch_perfil_rejects_mensaje_aviso_demasiado_largo(auth_client, user):
    user.mensaje_aviso = "Texto corto"
    user.save(update_fields=["mensaje_aviso"])

    response = auth_client.patch(
        reverse("perfil:detalle"),
        {"mensaje_aviso": "x" * 151},
        format="json",
    )

    user.refresh_from_db()
    assert response.status_code == 400
    assert response.data["mensaje_aviso"] == [
        "El mensaje de aviso admite como máximo 150 caracteres."
    ]
    assert user.mensaje_aviso == "Texto corto"


@pytest.mark.django_db
def test_patch_perfil_mensaje_aviso_requires_auth(api_client):
    response = api_client.patch(
        reverse("perfil:detalle"),
        {"mensaje_aviso": "Sin token"},
        format="json",
    )

    assert response.status_code == 401


@pytest.mark.django_db
def test_patch_perfil_rejects_blank_nickname(auth_client, user):
    response = auth_client.patch(
        reverse("perfil:detalle"),
        {"nickname": "   "},
        format="json",
    )

    user.refresh_from_db()
    assert response.status_code == 400
    assert response.data["nickname"] == ["Este campo no puede estar en blanco."]
    assert user.nickname == "PerfilUser"
