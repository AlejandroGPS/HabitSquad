from django.shortcuts import get_object_or_404
from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
)
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication

from escuadrones.models import Escuadron
from escuadrones.salvavidas.services import (
    SalvavidasCupoAgotadoError,
    SalvavidasNoMiembroError,
    SalvavidasNoRecuperableError,
    usar_salvavidas,
)

from .serializers import (
    ErrorDetalleSalvavidasSerializer,
    SalvavidasResponseSerializer,
)

_CONTRATO = "Contrato: docs/SALVAVIDAS.md."


class SalvavidasView(APIView):
    """Usa el salvavidas de racha grupal."""

    authentication_classes = (JWTAuthentication,)
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        operation_id="usarSalvavidasEscuadron",
        tags=["Escuadrones"],
        summary="Usar el salvavidas de racha del escuadrón",
        request=None,
        parameters=[
            OpenApiParameter(
                name="escuadron_id",
                type=int,
                location=OpenApiParameter.PATH,
                description="Identificador del escuadrón.",
            ),
        ],
        responses={
            200: OpenApiResponse(
                response=SalvavidasResponseSerializer,
                description="Racha restaurada a N; cupo del mes consumido.",
            ),
            400: OpenApiResponse(
                response=ErrorDetalleSalvavidasSerializer,
                description=(
                    "Fuera de la ventana (después de las 23:59 o día distinto "
                    "al de la rotura), o no hay racha recuperable."
                ),
            ),
            401: OpenApiResponse(
                response=ErrorDetalleSalvavidasSerializer,
                description="Falta el access token, es inválido o ha expirado.",
            ),
            403: OpenApiResponse(
                response=ErrorDetalleSalvavidasSerializer,
                description=(
                    "El usuario está autenticado pero no pertenece al escuadrón."
                ),
            ),
            404: OpenApiResponse(
                response=ErrorDetalleSalvavidasSerializer,
                description="El escuadrón no existe.",
            ),
            409: OpenApiResponse(
                response=ErrorDetalleSalvavidasSerializer,
                description=(
                    "El escuadrón ya usó el salvavidas en el mes natural actual."
                ),
            ),
        },
        description=(
            "Permite a cualquier miembro recuperar la racha del escuadrón el "
            "mismo día en que pasa de N a 0, antes de las 23:59 (Europe/Madrid), "
            "restaurándola a N. Cada escuadrón solo puede usarlo una vez por mes "
            f"natural. Sin body. {_CONTRATO}"
        ),
        examples=[
            OpenApiExample(
                "Uso exitoso",
                value={
                    "racha": 5,
                    "salvavidas_disponible": False,
                    "salvavidas_racha_recuperable": None,
                    "salvavidas_usado_este_mes": True,
                },
                response_only=True,
                status_codes=["200"],
            ),
            OpenApiExample(
                "Cupo mensual agotado",
                value={"detail": "Este escuadrón ya usó el salvavidas este mes."},
                response_only=True,
                status_codes=["409"],
            ),
            OpenApiExample(
                "Sin racha recuperable",
                value={
                    "detail": (
                        "No hay una racha recuperable en la ventana del salvavidas."
                    )
                },
                response_only=True,
                status_codes=["400"],
            ),
        ],
    )
    def post(self, request, escuadron_id):
        escuadron = get_object_or_404(Escuadron, pk=escuadron_id)
        try:
            resultado = usar_salvavidas(escuadron, request.user)
        except SalvavidasNoMiembroError as error:
            raise PermissionDenied(str(error)) from error
        except SalvavidasNoRecuperableError as error:
            raise ValidationError({"detail": str(error)}) from error
        except SalvavidasCupoAgotadoError as error:
            return Response(
                {"detail": str(error)},
                status=status.HTTP_409_CONFLICT,
            )

        payload = {
            "racha": resultado.racha,
            "salvavidas_disponible": resultado.estado.disponible,
            "salvavidas_racha_recuperable": resultado.estado.racha_recuperable,
            "salvavidas_usado_este_mes": resultado.estado.usado_este_mes,
        }
        serializer = SalvavidasResponseSerializer(payload)
        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )
