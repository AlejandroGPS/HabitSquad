# Salvavidas de racha grupal — contrato de API

Contrato acordado para recuperar la racha del escuadrón cuando pasa de N a 0:
cualquier miembro autenticado puede usarlo el mismo día de la rotura, antes de
las 23:59 (Europe/Madrid), restaurando el contador a N. Cada escuadrón solo
puede usarlo una vez por mes natural. La implementación y la documentación
OpenAPI (`/api/docs/`) deben respetar este documento.

La racha del panel y su cálculo están en
[HABITOS.md](HABITOS.md). El cierre diario, la zona Europe/Madrid y el
evento `panel.actualizado` están en
[SINCRONIZACION_TIEMPO_REAL.md](SINCRONIZACION_TIEMPO_REAL.md). La sesión JWT
sigue [AUTENTICACION_JWT.md](AUTENTICACION_JWT.md). El detalle de petición,
respuestas y errores de cada endpoint se completa en pasos posteriores de este
contrato.

## Decisiones de diseño

| Tema                        | Acuerdo                                                                                                                                                                        |
| --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Uso                         | `POST /api/escuadrones/{escuadron_id}/salvavidas/` (sin body)                                                                                                                  |
| Auth                        | JWT (`Authorization: Bearer <access>`) + pertenencia al escuadrón → 401 sin JWT válido; 403 autenticado pero no miembro; 404 escuadrón inexistente (mismo patrón que el panel) |
| Quién                       | Cualquier miembro autenticado del escuadrón                                                                                                                                    |
| Ventana                     | El día calendario (Europe/Madrid) en que la racha pasa de N → 0, hasta las 23:59 de ese mismo día                                                                              |
| Efecto                      | La racha del escuadrón vuelve a **N** (el valor justo antes de la rotura), no a N+1 ni a un valor arbitrario                                                                   |
| Límite                      | 1 uso por escuadrón y mes natural (Europe/Madrid); un segundo intento en el mismo mes se rechaza                                                                               |
| Panel                       | Ampliar `GET /api/escuadrones/{escuadron_id}/` con `salvavidas_disponible` (bool), `salvavidas_racha_recuperable` (entero o null) y `salvavidas_usado_este_mes` (bool)         |
| Tiempo real                 | Tras un uso exitoso se emite `panel.actualizado` con motivo `salvavidas_usado`; el cliente vuelve a pedir el detalle                                                           |
| Racha base                  | Hoy la racha se calcula a partir de los estados diarios, el salvavidas exige recordar N recuperable (persistencia en T108)                                                     |
| Fuera de este contrato HTTP | UI del botón y textos de ayuda (frontend)                                                                                                                                      |

## Rutas

| Método | Ruta | Auth | Función |
| --- | --- | --- | --- |
| `POST` | `/api/escuadrones/{escuadron_id}/salvavidas/` | JWT + miembro | Usa el salvavidas: restaura la racha a N si la ventana y el cupo mensual lo permiten |
| `GET` | `/api/escuadrones/{escuadron_id}/` | JWT + miembro | Panel existente; incluye los campos de disponibilidad del salvavidas (sin ruta nueva) |
