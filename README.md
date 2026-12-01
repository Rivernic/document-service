# document-service

Microservicio de extracción de texto de PDFs y persistencia de documentos en
MongoDB. Parte del sistema académico distribuido (ver el repo de infraestructura
[`proyecto_desarrollo`](https://github.com/agussalcedo/proyecto_desarrollo) para
levantar el stack completo con Traefik, Consul y MongoDB).

## Qué hace

- Recibe un PDF y lo valida antes de procesarlo: extensión `.pdf`, tipo
  `application/pdf` (en la subida multipart), máximo 15 MB y firma `%PDF` en los
  primeros bytes del contenido (no alcanza con confiar en el nombre).
- Calcula su checksum (SHA-256) y extrae el texto con PyMuPDF, todo en memoria
  (no escribe archivos temporales).
- Persiste el documento en MongoDB; rechaza duplicados por checksum.
- Expone CRUD sobre los documentos persistidos.

## Estructura

```
app/
├── core/          configuración (Settings) y conexión a MongoDB
├── models/        modelo de dominio (Document)
├── schemas/       contratos HTTP (Pydantic) de entrada/salida
├── repositories/  acceso a datos (MongoDB vía Motor)
├── services/      lógica de negocio (checksum, extracción, duplicados)
└── routes/        endpoints FastAPI
tests/
```

## Endpoints

| Método | Ruta | Qué hace |
| --- | --- | --- |
| `POST` | `/documents/upload` | Sube un PDF como archivo (`multipart/form-data`), lo valida, extrae el texto y lo persiste (`201`) |
| `POST` | `/documents/upload-base64` | Igual que el anterior, pero el PDF viaja como Base64 en un JSON: `{"filename": "...", "file_base64": "..."}` |
| `GET` | `/documents/` | Lista documentos (paginado con `skip` y `limit`) |
| `GET` | `/documents/{id}` | Obtiene un documento por id |
| `PUT` | `/documents/{id}` | Actualiza el contenido de un documento |
| `DELETE` | `/documents/{id}` | Elimina un documento (`204`) |
| `GET` | `/health/live` | Liveness: el proceso está vivo |
| `GET` | `/health/ready` (alias `/health`) | Readiness: hace ping a MongoDB (`503` si no responde) |

Documentación interactiva en `/docs` una vez levantado.

## Configuración

Variables de entorno (ver `.env.example`):

| Variable | Qué controla |
| --- | --- |
| `MONGO_URL` | Connection string completo de MongoDB (con usuario/password; si la clave tiene `@`, `:`, `/` o `?` hay que escaparla según RFC 3986, o usar solo letras y números) |
| `MONGO_DB_NAME` | Nombre de la base de datos |
| `LOG_LEVEL` | Nivel de log por salida estándar: `DEBUG`, `INFO` (por defecto), `WARNING` o `ERROR` |

`.env` nunca se commitea (está en `.gitignore`); copiar `.env.example` y completar
con credenciales reales.

## Correr standalone (desarrollo)

```bash
cp .env.example .env   # editar con credenciales reales de un Mongo local
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
pytest tests/ -v
```

## Tareas de mantenimiento (Factor XII - Admin processes)

Para correr una tarea puntual con el mismo código y config que usa el
servicio real (no un script aparte con su propia conexión):

```bash
docker compose run --rm document_service python -m app.scripts.manage_indexes
```

Hoy solo verifica/crea el índice único de `checksum` e imprime los índices
existentes. Cualquier otra tarea de mantenimiento futura va en `app/scripts/`
siguiendo el mismo patrón: importar de `app.core`, nunca reconectar a mano.

## Correr como parte del stack completo

Este repo se construye como imagen Docker desde el `docker-compose.yml` del repo
de infraestructura, que espera encontrarlo como carpeta hermana:

```
../document-service
../orchestrator-service
../proyecto_desarrollo   (este, con docker-compose.yml)
```

Ver el README de `proyecto_desarrollo` para los pasos completos de arranque.
