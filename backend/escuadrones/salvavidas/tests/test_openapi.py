import pytest
from django.urls import reverse
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_salvavidas_openapi_documenta_ruta_operation_id_y_respuestas():
    response = APIClient().get(reverse("schema"))

    assert response.status_code == 200
    operation = response.data["paths"]["/api/escuadrones/{escuadron_id}/salvavidas/"][
        "post"
    ]

    assert operation["operationId"] == "usarSalvavidasEscuadron"
    assert operation["summary"] == "Usar el salvavidas de racha del escuadrón"
    assert operation["tags"] == ["Escuadrones"]
    assert "docs/SALVAVIDAS.md" in operation["description"]
    assert "requestBody" not in operation

    parameters = {parameter["name"]: parameter for parameter in operation["parameters"]}
    assert "escuadron_id" in parameters
    assert parameters["escuadron_id"]["in"] == "path"
    assert parameters["escuadron_id"]["required"] is True
    assert parameters["escuadron_id"]["schema"]["type"] == "integer"

    assert set(operation["responses"]) == {"200", "400", "401", "403", "404", "409"}
    assert (
        operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
        == "#/components/schemas/SalvavidasResponse"
    )
    for code in ("400", "401", "403", "404", "409"):
        assert (
            operation["responses"][code]["content"]["application/json"]["schema"][
                "$ref"
            ]
            == "#/components/schemas/ErrorDetalleSalvavidas"
        )

    schemas = response.data["components"]["schemas"]
    response_schema = schemas["SalvavidasResponse"]
    assert set(response_schema["properties"]) == {
        "racha",
        "salvavidas_disponible",
        "salvavidas_racha_recuperable",
        "salvavidas_usado_este_mes",
    }
    assert response_schema["properties"]["salvavidas_racha_recuperable"].get("nullable")


@pytest.mark.django_db
def test_panel_openapi_incluye_campos_salvavidas():
    response = APIClient().get(reverse("schema"))

    assert response.status_code == 200
    schemas = response.data["components"]["schemas"]
    squad_schema = schemas.get("EscuadronDetalle") or schemas.get(
        "EscuadronDetalleSerializer"
    )
    assert squad_schema is not None
    props = squad_schema["properties"]
    assert "salvavidas_disponible" in props
    assert props["salvavidas_disponible"]["type"] == "boolean"
    assert "salvavidas_racha_recuperable" in props
    assert props["salvavidas_racha_recuperable"].get("nullable") is True
    assert "salvavidas_usado_este_mes" in props
    assert props["salvavidas_usado_este_mes"]["type"] == "boolean"


@pytest.mark.django_db
def test_documentacion_interactiva_openapi_esta_disponible():
    response = APIClient().get(reverse("swagger-ui"))

    assert response.status_code == 200
