from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time

from django.db import transaction
from django.utils import timezone

from escuadrones.models import Escuadron, Membresia
from escuadrones.tiempo_real.events import programar_actualizacion_panel

_DETALLE_NO_RECUPERABLE = "No hay una racha recuperable en la ventana del salvavidas."
_DETALLE_CUPO = "Este escuadrón ya usó el salvavidas este mes."
_DETALLE_NO_MIEMBRO = "El usuario no pertenece a este escuadrón."


class SalvavidasError(Exception):
    """Error de negocio del salvavidas."""


class SalvavidasNoRecuperableError(SalvavidasError):
    """Fuera de ventana o sin N recuperable."""


class SalvavidasCupoAgotadoError(SalvavidasError):
    """El escuadrón ya usó el salvavidas en el mes natural actual."""


class SalvavidasNoMiembroError(SalvavidasError):
    """El solicitante no es miembro del escuadrón."""


@dataclass(frozen=True, slots=True)
class EstadoSalvavidas:
    disponible: bool
    racha_recuperable: int | None
    usado_este_mes: bool


@dataclass(frozen=True, slots=True)
class ResultadoUsoSalvavidas:
    racha: int
    estado: EstadoSalvavidas


def _ahora_local(ahora: datetime | None = None) -> datetime:
    if ahora is None:
        return timezone.localtime()
    if timezone.is_naive(ahora):
        return timezone.make_aware(ahora, timezone.get_current_timezone())
    return timezone.localtime(ahora)


def _fin_ventana(dia: date) -> datetime:
    """La ventana cierra al llegar a las 23:59 del día de la rotura."""
    return timezone.make_aware(
        datetime.combine(dia, time(23, 59)),
        timezone.get_current_timezone(),
    )


def _en_ventana(escuadron: Escuadron, ahora: datetime) -> bool:
    fecha_rotura = escuadron.salvavidas_fecha_rotura
    if fecha_rotura is None:
        return False
    momento = _ahora_local(ahora)
    return fecha_rotura == momento.date() and momento < _fin_ventana(fecha_rotura)


def _usado_este_mes(escuadron: Escuadron, hoy: date) -> bool:
    usado = escuadron.salvavidas_usado_en
    if usado is None:
        return False
    return (usado.year, usado.month) == (hoy.year, hoy.month)


def estado_salvavidas(
    escuadron: Escuadron,
    *,
    ahora: datetime | None = None,
) -> EstadoSalvavidas:
    momento = _ahora_local(ahora)
    hoy = momento.date()
    usado = _usado_este_mes(escuadron, hoy)
    recuperable = escuadron.salvavidas_racha_recuperable
    en_ventana = _en_ventana(escuadron, momento)
    disponible = (
        recuperable is not None and recuperable > 0 and en_ventana and not usado
    )
    return EstadoSalvavidas(
        disponible=disponible,
        racha_recuperable=recuperable if en_ventana else None,
        usado_este_mes=usado,
    )


def racha_panel(escuadron: Escuadron, racha_calculada: int) -> int:
    """
    Si hay racha restaurada por salvavidas y el cálculo natural aún no la
    alcanza, el panel muestra ese N.
    """
    restaurada = escuadron.salvavidas_racha_restaurada
    if restaurada is None:
        return racha_calculada
    if racha_calculada >= restaurada:
        return racha_calculada
    return restaurada


def registrar_rotura_si_aplica(
    escuadron: Escuadron,
    *,
    racha_antes: int,
    racha_despues: int,
    hoy: date | None = None,
) -> bool:
    """
    Si la racha pasa de N>0 a 0, guarda N y el día de rotura.
    Devuelve True si se registró una rotura nueva.
    """
    dia = hoy if hoy is not None else timezone.localdate()
    if racha_antes <= 0 or racha_despues != 0:
        return False

    # Una sola captura por día: no pisar una rotura ya registrada hoy
    if (
        escuadron.salvavidas_fecha_rotura == dia
        and escuadron.salvavidas_racha_recuperable
    ):
        return False

    escuadron.salvavidas_racha_recuperable = racha_antes
    escuadron.salvavidas_fecha_rotura = dia
    # La racha restaurada deja de aplicar: hay una rotura real nueva
    escuadron.salvavidas_racha_restaurada = None
    escuadron.save(
        update_fields=[
            "salvavidas_racha_recuperable",
            "salvavidas_fecha_rotura",
            "salvavidas_racha_restaurada",
        ]
    )
    return True


@transaction.atomic
def usar_salvavidas(
    escuadron: Escuadron,
    usuario,
    *,
    ahora: datetime | None = None,
) -> ResultadoUsoSalvavidas:
    """
    Restaura la racha a N si la ventana y el cupo mensual lo permiten.
    Emite panel.actualizado con motivo salvavidas_usado.
    """
    if not Membresia.objects.filter(
        escuadron=escuadron,
        usuario=usuario,
    ).exists():
        raise SalvavidasNoMiembroError(_DETALLE_NO_MIEMBRO)

    escuadron = Escuadron.objects.select_for_update().get(pk=escuadron.pk)
    momento = _ahora_local(ahora)
    hoy = momento.date()

    if _usado_este_mes(escuadron, hoy):
        raise SalvavidasCupoAgotadoError(_DETALLE_CUPO)

    estado = estado_salvavidas(escuadron, ahora=momento)
    if not estado.disponible or estado.racha_recuperable is None:
        raise SalvavidasNoRecuperableError(_DETALLE_NO_RECUPERABLE)

    n = estado.racha_recuperable
    escuadron.salvavidas_racha_restaurada = n
    escuadron.salvavidas_usado_en = hoy
    escuadron.salvavidas_racha_recuperable = None
    escuadron.salvavidas_fecha_rotura = None
    escuadron.save(
        update_fields=[
            "salvavidas_racha_restaurada",
            "salvavidas_usado_en",
            "salvavidas_racha_recuperable",
            "salvavidas_fecha_rotura",
        ]
    )

    programar_actualizacion_panel(
        escuadron_id=escuadron.pk,
        motivo="salvavidas_usado",
    )
    return ResultadoUsoSalvavidas(
        racha=n,
        estado=estado_salvavidas(escuadron, ahora=momento),
    )
