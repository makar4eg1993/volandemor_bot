"""
Диагностика - где находится база данных
"""
import asyncio
from pathlib import Path
from sqlalchemy import select
from src.database.connection import init_db, AsyncSessionLocal, engine
from src.database.models import Source
from config.config import settings


async def debug_database():
    print("🔍 ДИАГНОСТИКА БАЗЫ ДАННЫХ\n")
    print("=" * 60)

    # 1. Показать DATABASE_URL
    print(f"\n1️⃣ DATABASE_URL из .env:")
    print(f"   {settings.DATABASE_URL}")

    # 2. Показать реальный путь к БД
    db_path = settings.DATABASE_URL.replace("sqlite+aiosqlite:///", "")
    if db_path.startswith("./"):
        db_path = Path.cwd() / db_path[2:]
    else:
        db_path = Path(db_path)

    print(f"\n2️⃣ Абсолютный путь к БД:")
    print(f"   {db_path.resolve()}")
    print(f"   Существует: {db_path.exists()}")

    if db_path.exists():
        size = db_path.stat().st_size
        print(f"   Размер: {size} байт")

    # 3. Инициализировать БД
    print(f"\n3️⃣ Инициализация БД...")
    await init_db()
    print(f"   ✅ Успешно")

    # 4. Проверить источники
    print(f"\n4️⃣ Источники в БД:")
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Source))
        sources = result.scalars().all()

        print(f"   Найдено: {len(sources)}")

        if sources:
            for source in sources:
                print(f"\n   📌 ID: {source.id}")
                print(f"      Название: {source.name}")
                print(f"      Тип: {source.type}")
                print(f"      URL: {source.url}")
                print(f"      Активен: {source.is_active}")
        else:
            print("   ⚠️ Источников нет!")

    # 5. Показать все файлы bot.db
    print(f"\n5️⃣ Поиск всех файлов bot.db:")
    cwd = Path.cwd()
    for db_file in cwd.rglob("bot.db"):
        print(f"   - {db_file}")
        print(f"     Размер: {db_file.stat().st_size} байт")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    asyncio.run(debug_database())