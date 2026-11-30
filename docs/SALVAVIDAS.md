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
sigue [AUTENTICACION_JWT.md](AUTENTICACION_JWT.md).

## Decisiones de diseño

| Tema | Acuerdo |
| --- | --- |
| Uso | `POST /api/escuadrones/{escuadron_id}/salvavidas/` (sin body) |
| Auth | JWT (`Authorization: Bearer <access>`) + pertenencia al escuadrón → `401` sin JWT válido; `403` autenticado pero no miembro; `404` escuadrón inexistente (mismo patrón que el panel) |
| Quién | Cualquier miembro autenticado del escuadrón |
| Ventana | El día calendario (`Europe/Madrid`) en que la racha pasa de N → 0, hasta las 23:59 de ese mismo día |
| Efecto | La `racha` del escuadrón vuelve a **N** (el valor justo antes de la rotura); no a N+1 ni a un valor arbitrario |
| Límite | 1 uso por escuadrón y mes natural (`Europe/Madrid`); un segundo intento en el mismo mes se rechaza |
| Panel | Ampliar `GET /api/escuadrones/{escuadron_id}/` con `salvavidas_disponible` (bool), `salvavidas_racha_recuperable` (entero o `null`) y `salvavidas_usado_este_mes` (bool) |
| Tiempo real | Tras un uso exitoso se emite `panel.actualizado` con motivo `salvavidas_usado`; el cliente vuelve a pedir el detalle |
| Racha base | La racha visible se calcula a partir de los estados diarios; el salvavidas exige recordar N recuperable al romperse |
| Fuera de este contrato HTTP | UI del botón y textos de ayuda (frontend) |

## Rutas

| Método | Ruta | Auth | Función |
| --- | --- | --- | --- |
| `POST` | `/api/escuadrones/{escuadron_id}/salvavidas/` | JWT + miembro | Usa el salvavidas: restaura la racha a N si la ventana y el cupo mensual lo permiten |
| `GET` | `/api/escuadrones/{escuadron_id}/` | JWT + miembro | Panel existente; incluye los campos de disponibilidad del salvavidas (sin ruta nueva) |

## Usar el salvavidas

### Endpoint

`POST /api/escuadrones/{escuadron_id}/salvavidas/`

Requiere autenticación JWT y pertenencia al escuadrón. No lleva cuerpo. Si la
racha acaba de pasar de N a 0 en el día local actual y el escuadrón aún no ha
consumido el cupo del mes, restaura el contador a N.

### Petición

```http
POST /api/escuadrones/1/salvavidas/
Authorization: Bearer <access>
```

Sin `Content-Type` ni body.

### Elegibilidad

El salvavidas solo se aplica cuando se cumplen **todas** estas condiciones
(calendario y hora en `Europe/Madrid`):

1. El solicitante es miembro del escuadrón.
2. Existe una racha recuperable **N > 0** asociada a una rotura del día local
   actual (la racha visible es 0 tras esa rotura).
3. La petición llega el mismo día de esa rotura y **antes de las 23:59**.
4. El escuadrón **no** ha usado ya el salvavidas en el mes natural actual
   (año-mes de `Europe/Madrid`).

Si falta alguna condición, la operación no modifica la racha ni el cupo mensual.

### Respuesta correcta

`200 OK`

```json
{
  "racha": 5,
  "salvavidas_disponible": false,
  "salvavidas_racha_recuperable": null,
  "salvavidas_usado_este_mes": true
}
```

| Campo | Tipo | Descripción |
| --- | --- | --- |
| `racha` | integer | Contador restaurado a N. |
| `salvavidas_disponible` | boolean | Tras el uso exitoso es `false`. |
| `salvavidas_racha_recuperable` | integer o `null` | Tras el uso exitoso es `null`. |
| `salvavidas_usado_este_mes` | boolean | Tras el uso exitoso es `true`. |

### Efectos

1. La `racha` del escuadrón pasa de 0 a N (el valor guardado al romperse).
2. Se consume el cupo del mes natural actual: un nuevo `POST` ese mes responde
   `409` y no cambia la racha.
3. `salvavidas_disponible` queda en `false` y `salvavidas_racha_recuperable`
   en `null` para ese escuadrón hasta una rotura elegible futura (y, si aplica,
   el mes siguiente para el cupo).
4. Se emite `panel.actualizado` con `motivo: "salvavidas_usado"` (sin
   `registro_id`). Los clientes deben volver a consultar
   `GET /api/escuadrones/{escuadron_id}/`.

### Errores

| Código | Condición |
| --- | --- |
| `400 Bad Request` | Fuera de la ventana (después de las 23:59 o día distinto al de la rotura), o no hay racha recuperable (sin rotura elegible / N no disponible). |
| `401 Unauthorized` | Falta el access token, es inválido o ha expirado. |
| `403 Forbidden` | El usuario está autenticado pero no pertenece al escuadrón. |
| `404 Not Found` | El escuadrón no existe. |
| `409 Conflict` | El escuadrón ya usó el salvavidas en el mes natural actual. |

Ejemplo de cupo mensual agotado (`409`):

```json
{
  "detail": "Este escuadrón ya usó el salvavidas este mes."
}
```

Ejemplo de ventana o N no recuperable (`400`):

```json
{
  "detail": "No hay una racha recuperable en la ventana del salvavidas."
}
```

## Campos del panel

`GET /api/escuadrones/{escuadron_id}/` sigue siendo el detalle del panel
([HABITOS.md](HABITOS.md)). Además de `racha`, el objeto del escuadrón incluye:

| Campo | Tipo | Descripción |
| --- | --- | --- |
| `salvavidas_disponible` | boolean | `true` solo si un miembro podría usar el salvavidas ahora (hay N recuperable, estamos en la ventana y el cupo del mes sigue libre). |
| `salvavidas_racha_recuperable` | integer o `null` | N que se restauraría; `null` si no hay rotura elegible en la ventana actual. |
| `salvavidas_usado_este_mes` | boolean | `true` si el escuadrón ya consumió el salvavidas en el mes natural actual (`Europe/Madrid`). |

### Ejemplo (racha rota, salvavidas disponible)

```json
{
  "id": 1,
  "nombre": "Madrugadores",
  "codigo_invitacion": "X8K9QL",
  "es_publico": false,
  "limite_miembros": 5,
  "creador_id": 42,
  "racha": 0,
  "salvavidas_disponible": true,
  "salvavidas_racha_recuperable": 5,
  "salvavidas_usado_este_mes": false,
  "miembros": []
}
```

`miembros` conserva la forma documentada en [HABITOS.md](HABITOS.md); aquí se
omite el detalle.

### Lectura de los campos

| Situación | `racha` | `salvavidas_disponible` | `salvavidas_racha_recuperable` | `salvavidas_usado_este_mes` |
| --- | --- | --- | --- | --- |
| Racha activa, sin rotura hoy | N ≥ 1 | `false` | `null` | según el mes |
| Rotura hoy, cupo libre, antes de 23:59 | `0` | `true` | N | `false` |
| Rotura hoy, ya usado este mes | `0` | `false` | N o `null`* | `true` |
| Tras uso exitoso el mismo día | N | `false` | `null` | `true` |
| Día distinto / pasadas las 23:59 sin usar | `0` (u otra) | `false` | `null` | según el mes |

\* Si el cupo del mes ya se gastó en una rotura anterior, puede no quedar N
recuperable aunque `salvavidas_usado_este_mes` sea `true`.

## Zona horaria, mes natural y cierre diario

- Toda la ventana del salvavidas y el mes natural usan el calendario de
  `Europe/Madrid` (igual que el cierre diario y el panel).
- La rotura N → 0 ocurre cuando el cierre diario deja una jornada cerrada sin
  cumplimiento de todos los elegibles; a partir de ese momento (día local en
  que la racha visible pasa a 0) corre la ventana hasta las 23:59.
- El valor N recuperable se recuerda al producirse esa rotura; no se inventa ni
  se incrementa al restaurar.
- Pasadas las 23:59 del día de la rotura sin uso, N deja de ser recuperable y
  `salvavidas_disponible` es `false`.
- El cupo es por escuadrón y mes natural: al cambiar de mes (1 de cada mes en
  `Europe/Madrid`) vuelve a estar libre un uso, con independencia de si el mes
  anterior se usó o no.

## Fuera de alcance

- UI del botón, confirmaciones y textos de ayuda en el frontend.
- Persistencia y lógica de restauración (T108) y pytest (T12): respetan este
  contrato, pero no forman parte de la documentación OpenAPI en sí.
