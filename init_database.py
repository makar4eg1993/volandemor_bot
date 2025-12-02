"""
Инициализация базы данных - создание всех таблиц
"""
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from src.database.models import Base
from config.config import settings


async def init_database():
    print("🗄️  Создание таблиц в базе данных...")
    print(f"📁 DATABASE_URL: {settings.DATABASE_URL}\n")

    # Создаём движок
    engine = create_async_engine(settings.DATABASE_URL, echo=True)

    # Создаём все таблицы
    async with engine.begin() as conn:
        # Удаляем старые таблицы (опционально)
        # await conn.run_sync(Base.metadata.drop_all)

        # Создаём новые таблицы
        await conn.run_sync(Base.metadata.create_all)

    print("\n✅ Таблицы успешно созданы!")
    print("\nСозданные таблицы:")
    print("  - sources (источники контента)")
    print("  - topics (темы в группе)")
    print("  - content (весь контент)")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(init_database())