"""Creates any missing tables from the models (idempotent). Development only: schema changes are migrations."""

import asyncio

import app.db.models  # noqa: F401  (registers the starter model)
import app.db.schema  # noqa: F401  (registers the generated models)
from app.db.session import Database


async def main() -> None:
    database = Database.from_url()
    try:
        await database.create_all()
    finally:
        await database.dispose()
    print("db push done")


if __name__ == "__main__":
    asyncio.run(main())
