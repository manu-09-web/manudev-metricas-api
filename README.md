# manu.dev · API de Métricas

Servicio hecho con **FastAPI**, **GraphQL** (Strawberry) y **PostgreSQL** que cuenta las visitas del blog sin identificar a las
personas y entrega los resultados al panel del CMS.
Parte del proyecto de métricas proporcionado por el profesor y conserva su organización por **módulos y capas**.

- **En línea:** https://manudev-metricas-api.vercel.app/health
- **Documentación de la API:** [PDF](docs/Especificacion_API_Metricas_v1.pdf) · [Markdown](docs/Especificacion_API_Metricas_v1.md)
- **API del CMS:** [manudev-cms-api](https://github.com/manu-09-web/manudev-cms-api)

| Puerto | Clave de administración | Base de datos |
|---|---|---|
| 8002 | variable `ADMIN_API_KEY` (encabezado `X-Admin-Key`) | PostgreSQL (variable `DATABASE_URL`) o memoria |

## Estructura

Cada petición recorre las capas en orden: **entrypoint → application → persistence**, y todas usan el **domain**.

| Capa | Qué hace | Equivale a |
|---|---|---|
| `app/entrypoints/` | Recibe la petición (REST o GraphQL) y llama al servicio | Controllers |
| `app/modules/*/application/` | Aplica las reglas | Services |
| `app/modules/*/persistence/` | Lee y escribe los datos. `repository.py` es el contrato | Repositories |
| `app/modules/*/domain/` | Cómo son los datos | Models |

```
metrics-navigation/
├── app/
│   ├── main.py                        ← arma la app y registra las rutas
│   ├── bootstrap/
│   │   ├── settings.py                ← variables de entorno
│   │   ├── container.py               ← conecta servicios con repositorios
│   │   └── seed.py                    ← registra los sitios iniciales
│   ├── entrypoints/
│   │   ├── ingest/rest/routes.py      ← recibe las visitas
│   │   └── query/
│   │       ├── rest/                  ← document_metrics.py y site_summary.py
│   │       └── graphql/               ← queries, mutations, types, schema
│   ├── modules/                       ← cada uno con application/ domain/ persistence/
│   │   ├── properties/                ← sitios, dominios y canales      (lo usa manu.dev)
│   │   ├── navigation/                ← visitas y reportes              (lo usa manu.dev)
│   │   ├── edge/                      ← visitas registradas por un servidor
│   │   ├── agents/                    ← robots conocidos
│   │   ├── alerts/                    ← reglas y avisos
│   │   ├── synthetic/                 ← pruebas de disponibilidad
│   │   └── integrations/              ← datos de otros servicios
│   ├── shared/                        ← errores, fechas, hashes y conexión
│   └── static/beacon.js               ← script que carga el blog
├── config/bootstrap.yaml              ← sitios: demo, blog-manudev y landing-manudev
├── docs/                              ← especificación de la API y documentos del proyecto original
├── tests/
├── pruebas-curl.txt
├── index.py                           ← entrada en Vercel
├── run.py                             ← entrada en local
├── Dockerfile   docker-compose.yml
└── requirements.txt   pyproject.toml
```

`properties` y `navigation` guardan en PostgreSQL. Los demás módulos guardan en memoria, así que sus datos se pierden al reiniciar.

## Instalar y correr

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
Copy-Item .env.example .env
python run.py
```

Con `STORAGE=memory` funciona sin base de datos, pero las visitas se borran al apagarlo. Para guardarlas, pon en `.env`
`STORAGE=postgres` y tu `DATABASE_URL`. **El `.env` no se sube a GitHub.**

Página de prueba: http://localhost:8002/v1/demo · GraphQL: http://localhost:8002/v1/query · Pruebas: `pruebas-curl.txt`.

## Rutas

| # | Método y ruta | Qué hace | Pide |
|---|---|---|---|
| 1 | `GET /v1/beacon.js` | Script que carga cada página del blog | — |
| 2 | `POST /v1/collect` | Recibir visitas | Clave pública |
| 3 | `POST /v1/collect/edge` | Recibir visitas desde un servidor | Clave pública `EDGE` |
| 4 | `GET /api/v1/documents/{slug}/metrics` | Vistas, sesiones y visitantes de una entrada | — |
| 5 | `GET /api/v1/sites/{sitio}/summary?days=` | Resumen del sitio: por día, por ruta y de dónde llegan | — |
| 6 | `POST /v1/query` | Consultas GraphQL | — |
| 7 | `POST /v1/query` (mutaciones) | Registrar sitios, dominios, canales, etc. | `X-Admin-Key` |
| 8 | `GET /health` | Saber si está encendida y dónde guarda | — |
| 9 | `GET /v1/demo` | Página de prueba | — |

## Cómo se cuentan las visitas

El [Generador](https://github.com/manu-09-web/manudev-generador-api) agrega esta etiqueta a cada página del blog:

```html
<script defer src="URL-DE-METRICAS/v1/beacon.js" data-key="CLAVE-DEL-BLOG" data-site="blog-manudev"></script>
```

No usa cookies. La sesión y el visitante son identificadores al azar que se guardan como hash, y el del visitante cambia cada día.

## Variables de entorno

| Variable | Para qué |
|---|---|
| `APP_ENV` | `local` o `production` |
| `STORAGE` | `memory`, `postgres` o `mongo` |
| `DATABASE_URL` | Conexión a PostgreSQL |
| `ADMIN_API_KEY` | Clave para las mutaciones |
| `IP_HASH_SALT` | Sal secreta de los hashes |
| `CORS_ORIGINS`, `CORS_ORIGIN_REGEX` | Desde qué sitios se puede llamar a la API |
| `BLOG_BEACON_KEY`, `LANDING_BEACON_KEY`, `DEV_BEACON_KEY` | Clave pública de cada sitio |
| `BEACON_RATE_LIMIT_PER_MINUTE` | Límite de lotes por minuto |

## Pruebas

```powershell
pytest tests -q
```
