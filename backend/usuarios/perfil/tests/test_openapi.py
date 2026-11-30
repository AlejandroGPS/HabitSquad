from django.urls import reverse
from rest_framework.test import APIClient


def _schema_properties(components, schema_node):
    """Resuelve $ref de un schema OpenAPI hasta sus properties."""
    if "$ref" in schema_node:
        ref_name = schema_node["$ref"].rsplit("/", 1)[-1]
        return components["schemas"][ref_name].get("properties", {})
    return schema_node.get("properties", {})


def test_perfil_endpoints_are_included_in_openapi_schema():
    response = APIClient().get(reverse("schema"))

    assert response.status_code == 200
    paths = response.data["paths"]
    components = response.data["components"]

    assert "/api/perfil/" in paths
    assert "get" in paths["/api/perfil/"]
    assert "patch" in paths["/api/perfil/"]
    assert "/api/perfil/foto/" in paths
    assert "post" in paths["/api/perfil/foto/"]
    assert "/api/perfil/email/" in paths
    assert "post" in paths["/api/perfil/email/"]
    assert "/api/perfil/email/confirm/" in paths
    assert "post" in paths["/api/perfil/email/confirm/"]
    assert "/api/perfil/password/" in paths
    assert "post" in paths["/api/perfil/password/"]

    get_op = paths["/api/perfil/"]["get"]
    get_description = get_op["description"]
    assert "docs/PERFIL_USUARIO.md" in get_description
    assert "mensaje_aviso" in get_description
    assert "implementación pendiente" not in get_description.lower()

    get_schema = get_op["responses"]["200"]["content"]["application/json"]["schema"]
    get_props = _schema_properties(components, get_schema)
    assert "mensaje_aviso" in get_props
    assert "hora_aviso" in get_props

    patch_op = paths["/api/perfil/"]["patch"]
    assert "mensaje_aviso" in patch_op["description"]
    assert "150" in patch_op["responses"]["400"]["description"]
    patch_req = patch_op["requestBody"]["content"]["application/json"]["schema"]
    patch_props = _schema_properties(components, patch_req)
    assert "mensaje_aviso" in patch_props

    assert "PerfilUsuario" in components["schemas"]
    assert "mensaje_aviso" in components["schemas"]["PerfilUsuario"]["properties"]

    update_schema_names = [
        name
        for name, schema in components["schemas"].items()
        if "mensaje_aviso" in schema.get("properties", {})
        and "hora_aviso" in schema.get("properties", {})
        and name != "PerfilUsuario"
    ]
    assert update_schema_names, "falta el schema de actualización con mensaje_aviso"

    # schema inline sin $ref
    inline_props = _schema_properties(
        components,
        {"properties": {"mensaje_aviso": {"type": "string"}}},
    )
    assert "mensaje_aviso" in inline_props
