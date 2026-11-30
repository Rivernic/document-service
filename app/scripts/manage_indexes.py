"""
Proceso puntual (Factor XII - Admin processes): correr tareas de
mantenimiento con el MISMO código y la MISMA config que usa la app en
producción, en vez de scripts sueltos con su propia conexión aparte.

Uso (contra el stack levantado, mismas variables de entorno que el
servicio real):

    docker compose run --rm document_service python -m app.scripts.manage_indexes
"""
import asyncio

from app.core.database import ensure_indexes, database


async def _main() -> None:
    await ensure_indexes()
    indexes = await database.get_collection("documents").index_information()
    print("Indices actuales de 'documents':")
    for name, info in indexes.items():
        print(f"  - {name}: {info}")


if __name__ == "__main__":
    asyncio.run(_main())
