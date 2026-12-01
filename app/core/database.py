"""
Database Configuration - Infrastructure Layer
"""
import asyncio
import logging

from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings

logger = logging.getLogger(__name__)

# Tiempo máximo de espera del ping. Sin este límite, Motor tarda hasta 30 s en
# rendirse cuando Mongo está caído, y un health check no puede colgarse así.
DB_PING_TIMEOUT_SECONDS = 2.0

# Inicialización del cliente asíncrono utilizando la URL de conexión del entorno
client = AsyncIOMotorClient(settings.MONGO_URL)

# Instancia de la base de datos especificada en la configuración
database = client[settings.MONGO_DB_NAME]

async def ping_database() -> bool:
    """
    Comprueba en silencio (sin imprimir nada) si MongoDB responde.
    Pensada para los health checks, que se ejecutan muy seguido.
    """
    try:
        await asyncio.wait_for(
            client.admin.command("ping"),
            timeout=DB_PING_TIMEOUT_SECONDS,
        )
        return True
    except Exception:
        return False

async def ensure_indexes() -> None:
    """
    Crea el índice único de `checksum` si todavía no existe.

    El repositorio ya chequea duplicados antes de insertar (`get_by_checksum`),
    pero ese chequeo + insert no es atómico: dos uploads del mismo PDF en
    paralelo pueden pasar el chequeo los dos antes de que cualquiera persista,
    y terminar duplicados en la base. El índice único es la garantía real,
    a nivel de base de datos: el segundo insert concurrente falla con
    DuplicateKeyError en vez de crear la copia.
    """
    collection = database.get_collection("documents")
    await collection.create_index("checksum", unique=True)


async def check_db_connection() -> bool:
    """
    Verifica la integridad de la conexión con el servidor MongoDB.
    Realiza una operación de 'ping' para validar la autenticación y disponibilidad.
    """
    try:
        # Ejecución de comando de administración para validar estado
        await client.admin.command('ping')
        logger.info("MongoDB connection established successfully (database: %s)", settings.MONGO_DB_NAME)
        return True
    except Exception as e:
        logger.error("MongoDB connection failed: %s", e)
        return False
