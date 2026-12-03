# Especificación de Arquitectura y Contrato de Interfaz: API de Métricas de manu.dev (`manudev-metricas-api`)

**Autor:** Manuel Herrera · **Versión:** 1.0 · **Dirección pública:** `https://manudev-metricas-api.vercel.app`

## PASO 1 DE 6: Contexto y Objetivo General

**Servicio:** API de Métricas (`manudev-metricas-api`). Está hecha con FastAPI, GraphQL (Strawberry) y PostgreSQL, y parte del proyecto que nos dio el profesor.

**Objetivo:** Esta API cuenta las visitas de mi blog. Cada página le avisa cuando alguien entra, ella lo guarda sin saber quién es la persona y después entrega los totales: vistas, sesiones, visitantes, vistas por día y de dónde llegaron. Esos datos se ven en el panel del CMS.

**Límites (No hace):**

- No guarda el contenido de las entradas. Eso es del CMS.
- No guarda nombres, correos ni direcciones IP de los lectores del blog.
- No mide rebote, conversión ni anuncios.
- No hace gráficas. Solo da los datos y el panel los muestra.

**Consumidores:** las páginas del blog, que mandan las visitas; la API del CMS, que pide los resultados; el administrador, que usa GraphQL, y un monitor que revisa si está encendida.

## PASO 2 DE 6: Glosario de Sustantivos del Dominio

| Entidad | Definición en este contexto | ID |
|---|---|---|
| `Propiedad` (Sitio) | Un sitio que se mide, por ejemplo el blog. | `id` y `slug` |
| `Dominio` | Una dirección que pertenece a un sitio. | `id` |
| `Canal` | Una forma de recibir datos de un sitio. El blog usa el canal `BEACON`. | `id` |
| `Clave pública` | Texto que identifica al canal. Va dentro de la página, así que no es secreta. | No lleva |
| `Beacon` | El script `beacon.js` que cada página carga para avisar de una visita. | No lleva |
| `EventoNavegacion` | Algo que pasó en una página: una vista, un clic de salida, una descarga, etc. | `id_evento` |
| `Trafico` | Reporte calculado con los eventos de un periodo. No se guarda. | No lleva |
| `Cobertura` | Lista de qué métricas se pueden medir en un sitio y cuáles no. | No lleva |
| `VisitaEdge` | Petición registrada por un servidor, incluidos los robots. Hoy no se usa en manu.dev. | `id` |
| `Agente` | Robot conocido, como el de un buscador. | `id` |
| `ReglaAlerta` | Condición que se vigila para mandar un aviso. Hoy no se usa en manu.dev. | `id` |
| `Sonda` | Prueba que revisa si un sitio responde. Hoy no se usa en manu.dev. | `id` |

## PASO 3 DE 6: Modelado de Datos e Invariantes

Símbolos que uso: `!` obligatorio, `?` opcional, `#` solo lectura y `@` no cambia después de crearse.

### Entidad: `Propiedad`

**Estados:** `ACTIVO`, `PAUSADO` o `ARCHIVADO`.

**Atributos:**

| Atributo | Tipo | Símbolo | Qué es |
|---|---|---|---|
| `id` | String | `! # @` | Identificador del sitio |
| `slug` | String | `! @` | Nombre corto y único del sitio |
| `nombre` | String | `!` | Nombre del sitio |
| `tipo` | Enum | `?` | Si es propio, ajeno o de prueba |
| `zona_horaria` | String | `?` | Con cuál se calculan los días |
| `estado` | Enum | `! #` | Si está activo, pausado o archivado |
| `estado_verificacion` | Enum | `! #` | Si ya se verificó que el sitio es de uno |
| `retencion_eventos_dias` | Integer | `?` | Cuántos días conservar las visitas |
| `retencion_agregados_meses` | Integer | `?` | Cuántos meses conservar los totales |
| `dominio_canonico_id` | String | `? #` | Su dominio principal |
| `etiquetas` | List[0..N] | `?` | Palabras para clasificarlo |
| `creado_en` | Timestamp | `! # @` | Cuándo se registró |

- **Invariante 1:** El `slug` no se repite.
- **Invariante 2:** Solo un sitio `ACTIVO` recibe visitas.
- **Invariante 3:** La retención mínima es de 30 días para eventos y de 13 meses para agregados.
- **Invariante 4:** Los días de los reportes se calculan en la zona horaria del sitio.

### Entidad: `Dominio`

**Estados:** `PENDIENTE`, `VERIFICADO` o `RETIRADO`.

**Atributos:**

| Atributo | Tipo | Símbolo | Qué es |
|---|---|---|---|
| `id` | String | `! # @` | Identificador del dominio |
| `propiedad_id` | String | `! @` | Sitio al que pertenece |
| `host` | String | `!` | La dirección, por ejemplo manudev-blog.vercel.app |
| `tipo` | Enum | `?` | Qué clase de dominio es |
| `estado` | Enum | `! #` | Si está pendiente, verificado o retirado |
| `es_canonico` | Boolean | `?` | Si es el principal del sitio |
| `entorno` | Enum | `?` | Producción, vista previa o local |
| `vigente_desde` | Timestamp | `! #` | Desde cuándo se usa |
| `vigente_hasta` | Timestamp | `? #` | Cuándo se retiró |
| `metodo_verificacion` | String | `?` | Cómo se verificó |
| `creado_en` | Timestamp | `! # @` | Cuándo se registró |

- **Invariante 1:** Un sitio tiene como máximo un dominio canónico (el principal).
- **Invariante 2:** Un dominio de tipo `PREVIEW` no puede ser canónico.
- **Invariante 3:** Un dominio `RETIRADO` no se puede verificar.
- **Invariante 4:** Registrar dos veces el mismo dominio en un sitio no lo duplica.

### Entidad: `Canal`

**Estados:** `ACTIVO`, `DEGRADADO` o `INACTIVO`.

**Atributos:**

| Atributo | Tipo | Símbolo | Qué es |
|---|---|---|---|
| `id` | String | `! # @` | Identificador del canal |
| `propiedad_id` | String | `! @` | Sitio al que pertenece |
| `tipo` | Enum | `! @` | De dónde recibe los datos |
| `estado` | Enum | `! #` | Si está funcionando |
| `clave_publica_hash` | String | `? #` | Hash de la clave |
| `clave_publica_prefijo` | String | `? #` | Primeros 12 caracteres de la clave, para reconocerla |
| `modo_origen` | Enum | `?` | Cómo se revisa desde dónde llegan las visitas |
| `origenes_permitidos` | List[0..N] | `?` | Direcciones que pueden mandar visitas |
| `entornos_permitidos` | List[0..N] | `?` | Entornos que pueden mandar visitas |
| `path_prefix` | String | `?` | Si se llena, solo acepta páginas que empiecen con esa ruta |
| `ultima_senal_en` | Timestamp | `? #` | Última vez que recibió algo |
| `creado_en` | Timestamp | `! # @` | Cuándo se creó |

- **Invariante 1:** Un sitio tiene un solo canal de cada tipo.
- **Invariante 2:** De la clave pública solo se guardan su hash y sus primeros 12 caracteres. La clave completa se muestra una vez, al crear el canal.
- **Invariante 3:** Una clave solo sirve para su sitio y, según `modo_origen`, solo desde los orígenes permitidos.

### Entidad: `EventoNavegacion`

**Atributos:**

| Atributo | Tipo | Símbolo | Qué es |
|---|---|---|---|
| `id_evento` | String | `! @` | Identificador del evento. Si no llega, lo genera el sistema |
| `propiedad_id` | String | `! # @` | Sitio donde pasó |
| `canal_id` | String | `! # @` | Canal por el que llegó |
| `host` | String | `!` | Dirección donde pasó |
| `entorno` | Enum | `! #` | Producción, vista previa o local |
| `tipo` | Enum | `!` | Qué pasó: una vista, un clic, una descarga, etc. |
| `ocurrio_en` | Timestamp | `!` | Cuándo pasó |
| `path` | String | `!` | Ruta de la página |
| `ruta_patron` | String | `! #` | Ruta ya limpia, para agrupar las vistas |
| `referrer` | String | `?` | De qué página venía |
| `utm` | Object | `?` | Datos de campaña que trae el enlace |
| `dispositivo` | String | `! #` | Móvil, tablet o escritorio |
| `clave_sesion` | String | `! #` | Hash de la sesión |
| `clave_visitante` | String | `! #` | Hash del visitante |
| `duracion_ms` | Integer | `?` | Cuánto tiempo duró, en milisegundos |
| `profundidad_scroll` | Float | `?` | Hasta dónde bajó en la página, de 0 a 1 |
| `web_vitals` | Object | `?` | Medidas de velocidad de la página |
| `metadatos` | Object | `?` | Tamaño de pantalla e idioma |
| `creado_en` | Timestamp | `! # @` | Cuándo se guardó |

- **Invariante 1:** Un evento con el mismo `id_evento` se cuenta una sola vez, aunque el navegador lo reenvíe.
- **Invariante 2:** No se aceptan eventos de hace más de 30 días ni de más de 5 minutos en el futuro.
- **Invariante 3:** La sesión y el visitante se guardan como hash SHA-256 con una sal secreta, nunca como llegaron.
- **Invariante 4:** `ruta_patron` es la ruta sin parámetros ni diagonal final, para que `/blog/x/` y `/blog/x` cuenten como la misma página.

### Objeto: `Trafico`

**Atributos:**

| Atributo | Tipo | Símbolo | Qué es |
|---|---|---|---|
| `desde` | Timestamp | `! #` | Inicio del periodo |
| `hasta` | Timestamp | `! #` | Fin del periodo |
| `grano` | Enum | `! #` | Si se agrupa por hora o por día |
| `pageviews` | Integer | `! #` | Total de vistas |
| `sesiones` | Integer | `! #` | Total de sesiones |
| `visitantes_unicos_estimados` | Integer | `! #` | Visitantes aproximados |
| `por_ruta` | List[0..N] | `! #` | Vistas de cada página |
| `por_host` | List[0..N] | `! #` | Vistas de cada dirección |
| `por_referrer` | List[0..N] | `! #` | Vistas según de dónde llegaron |
| `serie` | List[0..N] | `! #` | Vistas y sesiones de cada hora o día |
| `procedencia` | Object | `! #` | De dónde salieron los datos y hasta cuándo llegan |
| `cobertura` | List[0..N] | `! #` | Qué métricas se pueden medir y cuáles no |

- **Invariante 1:** Solo los eventos `PAGEVIEW` cuentan como vistas.
- **Invariante 2:** El identificador del visitante cambia cada día en su navegador. Si alguien regresa otro día se cuenta otra vez, por eso el número de visitantes es aproximado.
- **Invariante 3:** El periodo máximo es de 366 días; por hora, de 7 días.
- **Invariante 4:** Un día sin visitas aparece con 0.

## PASO 4 DE 6: Diccionario de Tipos de Datos

| Campo | Tipo | Formato / Regla | Ejemplo |
|---|---|---|---|
| `id` | string | UUID de 32 caracteres, sin guiones | `5f0c6f0e2a5b4c0d9a3e7b1f8c2d4e6a` |
| `slug` | string | 2 a 63 caracteres: minúsculas, números o guiones | `blog-manudev` |
| `tipo` (sitio) | string | `PROPIA`, `AJENA` o `LABORATORIO` | `PROPIA` |
| `tipo` (dominio) | string | `PROPIO`, `PLATAFORMA`, `PREVIEW` o `TEMPORAL` | `PLATAFORMA` |
| `tipo` (canal) | string | `BEACON`, `EDGE`, `API_EXTERNA`, `SINTETICO` o `IMPORTACION` | `BEACON` |
| `modo_origen` | string | `EXACTO`, `PATRON` o `ABIERTO_CON_CUOTA` | `EXACTO` |
| `entorno` | string | `production`, `preview` o `local` | `production` |
| `key` | string | Clave pública del canal, de 8 a 256 caracteres | `pk_live_ejemplo` |
| `site` | string | `slug` del sitio o `auto` | `blog-manudev` |
| `events` | array | De 1 a 50 eventos (500 en edge) | `[{"path": "/blog/mi-entrada/"}]` |
| `type` | string | `PAGEVIEW`, `ENGAGEMENT`, `SCROLL`, `OUTBOUND_CLICK`, `DOWNLOAD` o `WEB_VITAL`. Por defecto `PAGEVIEW` | `PAGEVIEW` |
| `ts` | string | ISO 8601. Por defecto, la hora del servidor | `2026-12-02T18:30:00Z` |
| `path` | string | Se corta a 2048 caracteres | `/blog/mi-entrada/` |
| `session` | string | ID al azar que dura lo que la pestaña | `b1c2…` |
| `visitor` | string | ID al azar que cambia cada día | `a9f8…` |
| `screen` | string | Ancho por alto; de ahí sale el dispositivo | `1440x900` |
| `durationMs` | integer | De 0 a 86 400 000 | `15000` |
| `scroll` | number | De 0 a 1 | `0.75` |
| `vitals` | object | `lcp`, `cls`, `inp`, `ttfb` y `fcp` | `{"lcp": 1200}` |
| `utm` | object | `utm_source`, `utm_medium`, `utm_campaign`, `utm_term` y `utm_content` | `{"utm_source": "github"}` |
| `dispositivo` | string | `movil`, `tablet`, `escritorio` o `desconocido` | `escritorio` |
| `aceptados` | integer | Eventos guardados | `1` |
| `duplicados` | integer | Eventos que ya estaban | `0` |
| `rechazados` | integer | Eventos no válidos del lote | `0` |
| `grano` | string | `HORA` o `DIA` | `DIA` |
| `views_total` | integer | Vistas de una entrada | `12` |
| `unique_visitors` | integer | Visitantes estimados de una entrada | `9` |
| `days` | integer | De 1 a 365, por defecto 30 | `30` |
| `date_from` | string | ISO 8601. Por defecto, 30 días antes de `date_to` | `2026-11-01T00:00:00Z` |
| `date_to` | string | ISO 8601. Por defecto, ahora | `2026-12-01T00:00:00Z` |

## PASO 5 DE 6: Especificación de Endpoints

**Reglas generales:**

- Para mandar visitas se usa la clave pública del canal, y se revisa desde qué origen llega.
- Las consultas no piden token. Solo las mutaciones de GraphQL piden el encabezado `X-Admin-Key`.
- En REST, los errores de reglas tienen la forma `{"error": {"code": "...", "message": "...", "retryable": false}}`. Si los datos están mal formados, FastAPI responde 422 con `{"detail": [...]}`.
- En GraphQL los errores llegan en `errors[]`, con el código en `extensions.code`.
- Cada canal acepta hasta 600 lotes por minuto (configurable).

### A. Captura de visitas

#### 1. Obtener el script

- **Ruta:** `GET /v1/beacon.js`
- **Actor:** Páginas del blog
- **Operación:** El navegador lo guarda 5 minutos en caché.
- **Entra:** sin parámetros. La clave y el sitio van en la etiqueta: `data-key` y `data-site`.
- **Sale (200):** `application/javascript`.

#### 2. Recibir visitas

- **Ruta:** `POST /v1/collect`
- **Actor:** `beacon.js`
- **Operación:** Se puede repetir sin contar doble, gracias al `id` de cada evento.
- **Reglas:** 401 si la clave no existe; 403 si el origen no está permitido o la clave es de otro sitio; 409 si el sitio o el canal no están activos; 422 si ningún evento es válido o el lote no tiene entre 1 y 50; 429 si se pasa del límite por minuto.
- **Entra:** `key`, `site?`, `events[]` con `path`, `id?`, `type?`, `ts?`, `host?`, `referrer?`, `session?`, `visitor?`, `screen?`, `language?`, `durationMs?`, `scroll?`, `vitals?{}`, `utm?{}`.
- **Sale (202):** `aceptados`, `duplicados`, `rechazados`.

#### 3. Recibir visitas desde un servidor

- **Ruta:** `POST /v1/collect/edge`
- **Actor:** Servidor o CDN (hoy no se usa en manu.dev)
- **Reglas:** Las mismas de la ruta 2, además de 403 si la clave no es de un canal `EDGE`.
- **Entra:** `key`, `site?`, `events[]` (de 1 a 500) con `path`, `host`, `user_agent`, `ip`, `status_code` y datos opcionales de la petición. La IP se guarda como hash.
- **Sale (202):** `aceptados`, `duplicados`, `rechazados`.

### B. Consulta de resultados

#### 4. Métricas de una entrada

- **Ruta:** `GET /api/v1/documents/{document_id}/metrics`
- **Actor:** API del CMS
- **Reglas:** 422 si `date_from` no es anterior a `date_to` o el periodo pasa de 366 días. `document_id` es el slug de la entrada: se cuentan las vistas de `/blog/{slug}`. Una entrada sin visitas responde con 0, no con 404.
- **Entra:** `document_id` (en la ruta), `?date_from`, `?date_to`.
- **Sale (200):** `document_id`, `sitio`, `ruta`, `desde`, `hasta`, `views_total`, `sesiones`, `unique_visitors`.

#### 5. Resumen de un sitio

- **Ruta:** `GET /api/v1/sites/{sitio_slug}/summary`
- **Actor:** API del CMS
- **Reglas:** 404 si el sitio no existe; 422 si `days` está fuera de rango o el sitio no tiene un canal `BEACON` activo.
- **Entra:** `sitio_slug` (en la ruta), `?days`.
- **Sale (200):** `sitio`, `desde`, `hasta`, `pageviews`, `sesiones`, `visitantes`, `por_dia[]`, `por_ruta[]`, `por_referrer[]` (hasta 50 en cada una de las dos últimas listas).

#### 6. Consultas GraphQL

- **Ruta:** `POST /v1/query`
- **Actor:** Administrador
- **Operación:** Una sola ruta; en la consulta se pide qué datos se quieren.
- **Reglas:** Los errores de reglas llegan con HTTP 200 dentro de `errors[]`.
- **Entra:** `query`, `variables?{}`.
- **Sale (200):** `data{}`, `errors?[]`.

**Consultas que usan los datos del blog:**

| Consulta | Entra | Qué devuelve |
|---|---|---|
| `sitios` | Nada | Todos los sitios |
| `sitio` | `slug` | Un sitio o `null` |
| `dominios` | `sitioSlug` | Los dominios de un sitio |
| `canales` | `sitioSlug` | Los canales de un sitio, sin la clave completa |
| `trafico` | `sitioSlug`, `desde`, `hasta`, `grano?`, `ruta?` | El `Trafico` del periodo |
| `cobertura` | `sitioSlug` | Qué métricas se pueden medir y por qué no las demás |

**Consultas de los demás módulos del proyecto original:**

| Módulo | Consultas |
|---|---|
| Servidor | `traficoEdge` |
| Agentes | `agentes`, `agente`, `traficoAgentes`, `panelAgentes`, `analisisCosteBeneficio` |
| Alertas | `reglasAlerta`, `reglaAlerta`, `canalesNotificacion`, `canalNotificacion`, `historialNotificaciones` |
| Sondas | `sondas`, `sonda`, `reporteSondas`, `ejecutarSonda` |

### C. Administración

#### 7. Mutaciones GraphQL

- **Ruta:** `POST /v1/query`
- **Actor:** Administrador
- **Operación:** Pide el encabezado `X-Admin-Key`.
- **Reglas:** `NO_AUTORIZADO` si falta la clave o no es correcta.

| Mutación | Entra (`input`) | Reglas |
|---|---|---|
| `crearSitio` | `slug`, `nombre`, `tipo?`, `zonaHoraria?`, `retencionEventosDias?`, `retencionAgregadosMeses?`, `etiquetas?` | `SLUG_INVALIDO`, `SLUG_DUPLICADO`, `RETENCION_INVALIDA` |
| `registrarDominio` | `sitioSlug`, `host`, `tipo?`, `entorno?`, `esCanonico?`, `metodoVerificacion?` | `SITIO_NO_ENCONTRADO`, `DOMINIO_INVALIDO` |
| `verificarDominio` | ID del dominio | `DOMINIO_NO_ENCONTRADO`, `DOMINIO_RETIRADO` |
| `retirarDominio` | ID del dominio | `DOMINIO_NO_ENCONTRADO` |
| `crearCanal` | `sitioSlug`, `tipo?`, `modoOrigen?`, `origenes?`, `entornos?` y otros opcionales | `SITIO_NO_ENCONTRADO`. Si ya hay un canal de ese tipo, devuelve el existente sin la clave |

**Mutaciones de los demás módulos:**

| Módulo | Mutaciones |
|---|---|
| Agentes | `crearAgente`, `actualizarAgente`, `eliminarAgente`, `activarAgente`, `desactivarAgente` |
| Alertas | `crearReglaAlerta`, `actualizarReglaAlerta`, `eliminarReglaAlerta`, `crearCanalNotificacion`, `actualizarCanalNotificacion`, `eliminarCanalNotificacion`, `probarNotificacion` |
| Sondas | `crearSonda`, `actualizarSonda`, `eliminarSonda`, `ejecutarSonda` |

### D. Operación

| # | Ruta | Actor | Qué hace | Sale |
|---|---|---|---|---|
| 8 | `GET /health` | Monitor | Dice si el servicio está encendido y dónde guarda los datos | 200 `status`, `env`, `storage` |
| 9 | `GET /v1/demo` | Navegador | Página de prueba que manda una visita al sitio `demo` | 200 `text/html` |

### Catálogo de errores

| HTTP | Cuándo | Códigos |
|---|---|---|
| 401 | La clave pública no existe | `CLAVE_INVALIDA` |
| 403 | La clave no corresponde | `ORIGEN_NO_PERMITIDO`, `SITIO_NO_COINCIDE`, `CANAL_NO_EDGE` |
| 404 | No existe | `SITIO_NO_ENCONTRADO`, `DOMINIO_NO_ENCONTRADO`, `AGENTE_NO_ENCONTRADO` |
| 409 | Choca con el estado o con otro dato | `SITIO_PAUSADO`, `CANAL_INACTIVO`, `SLUG_DUPLICADO`, `DOMINIO_RETIRADO` |
| 422 | Datos no válidos | `EVENTO_INVALIDO`, `VISITA_INVALIDA`, `RANGO_INVALIDO`, `SLUG_INVALIDO`, `RETENCION_INVALIDA`, `DOMINIO_INVALIDO`, `COBERTURA_INSUFICIENTE`, `SIN_SONDAS` |
| 429 | Demasiadas peticiones; se puede reintentar | `CUOTA_AGOTADA` |

`NO_AUTORIZADO` solo aparece en GraphQL, dentro de `errors[]`.

## PASO 6 DE 6: Tabla de Relevo y Priorización

| Vecino | Rol | Obligación impuesta | Prio |
|---|---|---|---|
| **PostgreSQL (Neon)** | Soporte | Guardar sitios, dominios, canales y eventos. | 1 |
| **Páginas del blog** | Productor | Cargar `beacon.js` con la clave y el sitio correctos, desde un origen permitido. | 1 |
| **API del CMS** | Consumidor | Consultar por el slug de la entrada o del sitio y mostrar el error si Métricas no responde. | 2 |
| **Generador** | Configurador | Poner la etiqueta del script en cada página que arma. | 2 |
| **Vercel** | Soporte (alojamiento) | Mantener la API en línea. | 2 |
| **Administrador** | Operador | Cuidar la `X-Admin-Key` y registrar los sitios nuevos. | 3 |

## Anexo A: Cómo está organizado el código

Dejé la organización que ya traía el proyecto. Está dividido en módulos, y cada módulo tiene las mismas capas:

- `app/entrypoints/` recibe las peticiones REST y GraphQL. Son como los controllers.
- `app/modules/*/application/` aplica las reglas del Paso 3. Son como los services.
- `app/modules/*/persistence/` lee y guarda los datos. Son como los repositories, y el archivo `repository.py` es el contrato.
- `app/modules/*/domain/` tiene cómo son los datos. Son como los models.
- `app/bootstrap/` lee la configuración, conecta las piezas y registra los sitios iniciales.
- `app/shared/` tiene lo que usan todos: errores, fechas, hashes y la conexión.

De los módulos, manu.dev usa dos: `properties`, donde están los sitios, dominios y canales, y `navigation`, donde están las visitas y los reportes. Los otros (`edge`, `agents`, `alerts`, `synthetic` e `integrations`) ya venían en el proyecto y los dejé.

Por ejemplo, cuando llega una visita, `routes.py` la recibe y se la pasa a `NavigationService`, que revisa la clave, el origen y el límite por minuto. Si todo está bien, `PostgresEventoRepository` la guarda.

Las tablas son `propiedades`, `dominios`, `canales_captura` y `eventos_navegacion`, y están en `app/shared/postgres.py`.

## Anexo B: Qué cambió del proyecto original

- **Base de datos:** guardaba en MongoDB o en memoria. Agregué PostgreSQL para los sitios, dominios, canales y visitas, porque es lo mismo que usa el CMS.
- **Métricas de una entrada:** la ruta regresaba números fijos. Ahora cuenta las visitas reales.
- **Resumen del sitio:** no había una ruta REST para eso y el dashboard del panel la necesitaba, así que agregué la ruta 5.
- **Sitios:** solo venía uno de demostración. Registré también `blog-manudev` y `landing-manudev`.

Lo que todavía le falta:

- Los módulos que no uso guardan en memoria, así que en Vercel sus datos se pierden.
- El límite de peticiones también se cuenta en memoria, y cada instancia del servidor lleva su propia cuenta.
- Cada sitio tiene guardado cuántos días conservar las visitas, pero todavía no hay un proceso que borre las viejas.
- Las consultas no piden token, así que quien tenga la dirección puede ver los totales.
