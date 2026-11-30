from datetime import timedelta

from django.utils import timezone

from escuadrones.detalle.services import ResumenEscuadron
from escuadrones.models import Escuadron
from escuadrones.salvavidas.services import registrar_rotura_si_aplica
from escuadrones.tiempo_real.events import programar_actualizacion_panel
from habitos.models import RegistroDiario
from habitos.validacion.services.closing import cerrar_pruebas_pendientes


def cerrar_jornadas_pendientes() -> int:
    """Cierra pruebas pendientes anteriores a hoy, en Europe/Madrid."""
    hoy = timezone.localdate()
    # Vista de racha del día que termina: aún no incorpora la jornada de ayer.
    dia_previo = hoy - timedelta(days=1)

    escuadrones = list(Escuadron.objects.prefetch_related("membresias").all())
    rachas_antes = {
        escuadron.pk: ResumenEscuadron(
            escuadron,
            escuadron.membresias.all(),
            hoy=dia_previo,
        ).racha
        for escuadron in escuadrones
    }

    fechas = list(
        RegistroDiario.objects.filter(
            fecha__lt=hoy,
            estado=RegistroDiario.Estado.PENDIENTE,
        )
        .order_by()
        .values_list("fecha", flat=True)
        .distinct()
    )
    cerrados = sum(
        cerrar_pruebas_pendientes(fecha=fecha, notificar=False) for fecha in fechas
    )

    for escuadron in escuadrones:
        racha_despues = ResumenEscuadron(
            escuadron,
            escuadron.membresias.all(),
            hoy=hoy,
        ).racha
        registrar_rotura_si_aplica(
            escuadron,
            racha_antes=rachas_antes[escuadron.pk],
            racha_despues=racha_despues,
            hoy=hoy,
        )
        programar_actualizacion_panel(
            escuadron_id=escuadron.pk,
            motivo="cierre_diario",
        )
    return cerrados
