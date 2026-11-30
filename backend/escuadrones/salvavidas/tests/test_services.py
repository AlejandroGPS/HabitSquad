from datetime import date, datetime, time, timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone

from escuadrones.models import Escuadron, Membresia
from escuadrones.salvavidas.services import (
    SalvavidasCupoAgotadoError,
    SalvavidasNoMiembroError,
    SalvavidasNoRecuperableError,
    estado_salvavidas,
    racha_panel,
    registrar_rotura_si_aplica,
    usar_salvavidas,
)
from usuarios.models import CustomUser


@pytest.fixture
def miembro(db):
    return CustomUser.objects.create_user(
        email="svc-miembro@example.com",
        password="S0mething!Secure-497",
        nickname="SvcMiembro",
    )


@pytest.fixture
def otro_usuario(db):
    return CustomUser.objects.create_user(
        email="svc-otro@example.com",
        password="S0mething!Secure-497",
        nickname="SvcOtro",
    )


@pytest.fixture
def escuadron(miembro):
    squad = Escuadron.objects.create(
        nombre="Servicios Salvavidas",
        codigo_invitacion="SVSVC1",
        creador=miembro,
    )
    Membresia.objects.create(
        escuadron=squad,
        usuario=miembro,
        es_administrador=True,
    )
    return squad


@pytest.mark.django_db
def test_estado_salvavidas_disponible_en_ventana(escuadron):
    hoy = timezone.localdate()
    escuadron.salvavidas_racha_recuperable = 5
    escuadron.salvavidas_fecha_rotura = hoy
    escuadron.save(
        update_fields=["salvavidas_racha_recuperable", "salvavidas_fecha_rotura"]
    )

    estado = estado_salvavidas(escuadron)

    assert estado.disponible is True
    assert estado.racha_recuperable == 5
    assert estado.usado_este_mes is False


@pytest.mark.django_db
def test_estado_salvavidas_fuera_de_ventana_oculta_racha_recuperable(escuadron):
    hoy = timezone.localdate()
    escuadron.salvavidas_racha_recuperable = 4
    escuadron.salvavidas_fecha_rotura = hoy
    escuadron.save(
        update_fields=["salvavidas_racha_recuperable", "salvavidas_fecha_rotura"]
    )
    al_cierre = timezone.make_aware(
        datetime.combine(hoy, time(23, 59)),
        timezone.get_current_timezone(),
    )

    estado = estado_salvavidas(escuadron, ahora=al_cierre)

    assert estado.disponible is False
    assert estado.racha_recuperable is None


@pytest.mark.django_db
def test_estado_salvavidas_dia_distinto_fuera_de_ventana(escuadron):
    hoy = timezone.localdate()
    escuadron.salvavidas_racha_recuperable = 4
    escuadron.salvavidas_fecha_rotura = hoy - timedelta(days=1)
    escuadron.save(
        update_fields=["salvavidas_racha_recuperable", "salvavidas_fecha_rotura"]
    )

    estado = estado_salvavidas(escuadron)

    assert estado.disponible is False
    assert estado.racha_recuperable is None


@pytest.mark.django_db
def test_estado_salvavidas_acepta_datetime_naive(escuadron):
    hoy = timezone.localdate()
    escuadron.salvavidas_racha_recuperable = 2
    escuadron.salvavidas_fecha_rotura = hoy
    escuadron.save(
        update_fields=["salvavidas_racha_recuperable", "salvavidas_fecha_rotura"]
    )
    ahora_naive = datetime.combine(hoy, time(12, 0))

    estado = estado_salvavidas(escuadron, ahora=ahora_naive)

    assert estado.disponible is True
    assert estado.racha_recuperable == 2


@pytest.mark.django_db
def test_estado_salvavidas_marca_usado_este_mes(escuadron):
    hoy = timezone.localdate()
    escuadron.salvavidas_racha_recuperable = 3
    escuadron.salvavidas_fecha_rotura = hoy
    escuadron.salvavidas_usado_en = hoy
    escuadron.save(
        update_fields=[
            "salvavidas_racha_recuperable",
            "salvavidas_fecha_rotura",
            "salvavidas_usado_en",
        ]
    )

    estado = estado_salvavidas(escuadron)

    assert estado.usado_este_mes is True
    assert estado.disponible is False


@pytest.mark.django_db
def test_registrar_rotura_si_aplica_guarda_n_y_fecha(escuadron):
    hoy = timezone.localdate()

    registrada = registrar_rotura_si_aplica(
        escuadron,
        racha_antes=6,
        racha_despues=0,
        hoy=hoy,
    )
    escuadron.refresh_from_db()

    assert registrada is True
    assert escuadron.salvavidas_racha_recuperable == 6
    assert escuadron.salvavidas_fecha_rotura == hoy
    assert escuadron.salvavidas_racha_restaurada is None


@pytest.mark.django_db
def test_registrar_rotura_no_aplica_si_no_hay_rotura(escuadron):
    registrada = registrar_rotura_si_aplica(
        escuadron,
        racha_antes=2,
        racha_despues=1,
    )

    assert registrada is False


@pytest.mark.django_db
def test_registrar_rotura_no_pisa_captura_del_mismo_dia(escuadron):
    hoy = timezone.localdate()
    escuadron.salvavidas_racha_recuperable = 4
    escuadron.salvavidas_fecha_rotura = hoy
    escuadron.save(
        update_fields=["salvavidas_racha_recuperable", "salvavidas_fecha_rotura"]
    )

    registrada = registrar_rotura_si_aplica(
        escuadron,
        racha_antes=9,
        racha_despues=0,
        hoy=hoy,
    )
    escuadron.refresh_from_db()

    assert registrada is False
    assert escuadron.salvavidas_racha_recuperable == 4


@pytest.mark.django_db
def test_racha_panel_usa_racha_restaurada_si_calculada_es_menor(escuadron):
    escuadron.salvavidas_racha_restaurada = 5
    escuadron.save(update_fields=["salvavidas_racha_restaurada"])

    assert racha_panel(escuadron, racha_calculada=2) == 5
    assert racha_panel(escuadron, racha_calculada=5) == 5
    assert racha_panel(escuadron, racha_calculada=7) == 7


@pytest.mark.django_db
def test_racha_panel_sin_restaurada_devuelve_calculada(escuadron):
    assert escuadron.salvavidas_racha_restaurada is None
    assert racha_panel(escuadron, racha_calculada=3) == 3


@pytest.mark.django_db
def test_registrar_rotura_no_aplica_si_racha_antes_no_positiva(escuadron):
    registrada = registrar_rotura_si_aplica(
        escuadron,
        racha_antes=0,
        racha_despues=0,
        hoy=date.today(),
    )

    assert registrada is False


@pytest.mark.django_db
def test_usar_salvavidas_falla_fuera_de_ventana(escuadron, miembro):
    hoy = timezone.localdate()
    escuadron.salvavidas_racha_recuperable = 4
    escuadron.salvavidas_fecha_rotura = hoy
    escuadron.save(
        update_fields=["salvavidas_racha_recuperable", "salvavidas_fecha_rotura"]
    )
    fuera = timezone.make_aware(
        datetime.combine(hoy, time(23, 59)),
        timezone.get_current_timezone(),
    )

    with pytest.raises(SalvavidasNoRecuperableError, match="No hay una racha"):
        usar_salvavidas(escuadron, miembro, ahora=fuera)


@pytest.mark.django_db
def test_usar_salvavidas_exito_consumo_y_evento(escuadron, miembro):
    hoy = timezone.localdate()
    escuadron.salvavidas_racha_recuperable = 4
    escuadron.salvavidas_fecha_rotura = hoy
    escuadron.save(
        update_fields=["salvavidas_racha_recuperable", "salvavidas_fecha_rotura"]
    )

    with patch(
        "escuadrones.salvavidas.services.salvavidas.programar_actualizacion_panel"
    ) as publicar:
        resultado = usar_salvavidas(escuadron, miembro)

    escuadron.refresh_from_db()
    assert resultado.racha == 4
    assert resultado.estado.disponible is False
    assert resultado.estado.racha_recuperable is None
    assert resultado.estado.usado_este_mes is True
    assert escuadron.salvavidas_racha_restaurada == 4
    assert escuadron.salvavidas_usado_en == hoy
    assert escuadron.salvavidas_racha_recuperable is None
    assert escuadron.salvavidas_fecha_rotura is None
    publicar.assert_called_once_with(
        escuadron_id=escuadron.pk,
        motivo="salvavidas_usado",
    )


@pytest.mark.django_db
def test_usar_salvavidas_falla_si_no_es_miembro(escuadron, otro_usuario):
    with pytest.raises(SalvavidasNoMiembroError, match="no pertenece"):
        usar_salvavidas(escuadron, otro_usuario)


@pytest.mark.django_db
def test_usar_salvavidas_falla_si_ya_usado_este_mes(escuadron, miembro):
    hoy = timezone.localdate()
    escuadron.salvavidas_racha_recuperable = 3
    escuadron.salvavidas_fecha_rotura = hoy
    escuadron.salvavidas_usado_en = hoy
    escuadron.save(
        update_fields=[
            "salvavidas_racha_recuperable",
            "salvavidas_fecha_rotura",
            "salvavidas_usado_en",
        ]
    )

    with pytest.raises(SalvavidasCupoAgotadoError, match="ya usó"):
        usar_salvavidas(escuadron, miembro)


@pytest.mark.django_db
def test_usar_salvavidas_falla_sin_racha_recuperable(escuadron, miembro):
    with pytest.raises(SalvavidasNoRecuperableError, match="No hay una racha"):
        usar_salvavidas(escuadron, miembro)
