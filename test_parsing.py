"""
Тестирование парсинга - УЛУЧШЕННАЯ ВЕРСИЯ
"""
import asyncio
from pathlib import Path
from aiogram import Bot
from src.database.connection import init_db, AsyncSessionLocal
from src.database.crud import SourceCRUD, ContentCRUD, TopicCRUD
from src.services.scheduler import ContentScheduler
from config.config import settings


async def test_parsing():
    print("=" * 70)
    print("🧪 ТЕСТ ПАРСИНГА - ПОЛНАЯ ДИАГНОСТИКА")
    print("=" * 70)

    # 1. Проверка конфигурации
    print("\n📋 1. ПРОВЕРКА КОНФИГУРАЦИИ")
    print("-" * 70)
    print(f"BOT_TOKEN: {settings.BOT_TOKEN[:15]}...")
    print(f"DATABASE_URL: {settings.DATABASE_URL}")
    print(f"PARSE_INTERVAL: {settings.PARSE_INTERVAL_MINUTES} минут")

    # Проверка путей
    db_path = settings.DATABASE_URL.replace("sqlite+aiosqlite:///", "").replace("./", "")
    db_full_path = Path.cwd() / db_path
    print(f"\nПуть к БД: {db_full_path}")
    print(f"БД существует: {db_full_path.exists()}")
    if db_full_path.exists():
        print(f"Размер БД: {db_full_path.stat().st_size} байт")

    # 2. Инициализация
    print("\n🔧 2. ИНИЦИАЛИЗАЦИЯ")
    print("-" * 70)

    try:
        print("Инициализация БД...")
        await init_db()
        print("✅ БД инициализирована")
    except Exception as e:
        print(f"❌ Ошибка инициализации БД: {e}")
        return

    try:
        print("Создание бота...")
        bot = Bot(token=settings.BOT_TOKEN)
        print("✅ Бот создан")
    except Exception as e:
        print(f"❌ Ошибка создания бота: {e}")
        return

    # 3. Проверка источников
    print("\n📚 3. ПРОВЕРКА ИСТОЧНИКОВ")
    print("-" * 70)

    async with AsyncSessionLocal() as session:
        sources = await SourceCRUD.get_active(session)
        print(f"Активных источников: {len(sources)}\n")

        if not sources:
            print("❌ НЕТ ИСТОЧНИКОВ!")
            print("\nДобавьте источник через бота:")
            print("  1. Запустите: python src/main.py")
            print("  2. В Telegram отправьте боту: /add_source")
            print("  3. Выберите YouTube")
            print("  4. Введите URL: https://www.youtube.com/@mkbhd")
            await bot.session.close()
            return

        for i, source in enumerate(sources, 1):
            print(f"{i}. {source.name}")
            print(f"   Тип: {source.type.value}")
            print(f"   URL: {source.url}")
            print(f"   Ключевые слова: {source.keywords or 'нет'}")
            print(f"   Активен: {source.is_active}")
            print()

    # 4. Проверка тем
    print("📁 4. ПРОВЕРКА ТЕМ")
    print("-" * 70)

    async with AsyncSessionLocal() as session:
        topics = await TopicCRUD.get_all(session)
        print(f"Тем: {len(topics)}\n")

        if not topics:
            print("⚠️ НЕТ ТЕМ!")
            print("\nДобавьте темы для модерации:")
            print("  python add_test_topic.py")
        else:
            for topic in topics:
                print(f"  - {topic.name} (ID: {topic.telegram_topic_id})")

    # 5. Запуск парсинга
    print("\n🔄 5. ЗАПУСК ПАРСИНГА")
    print("-" * 70)
    print("Парсинг может занять 10-30 секунд...\n")

    try:
        scheduler = ContentScheduler(bot)
        await scheduler.parse_all_sources()
        print("\n✅ Парсинг завершён!")
    except Exception as e:
        print(f"\n❌ Ошибка при парсинге: {e}")
        import traceback
        traceback.print_exc()

    # 6. Проверка результатов
    print("\n📊 6. РЕЗУЛЬТАТЫ ПАРСИНГА")
    print("-" * 70)

    async with AsyncSessionLocal() as session:
        # Весь контент
        from sqlalchemy import select, func
        from src.database.models import Content, ContentStatus

        result = await session.execute(select(func.count(Content.id)))
        total_content = result.scalar()

        # По статусам
        result = await session.execute(
            select(func.count(Content.id))
            .where(Content.status == ContentStatus.PENDING)
        )
        pending = result.scalar()

        result = await session.execute(
            select(func.count(Content.id))
            .where(Content.status == ContentStatus.APPROVED)
        )
        approved = result.scalar()

        result = await session.execute(
            select(func.count(Content.id))
            .where(Content.status == ContentStatus.REJECTED)
        )
        rejected = result.scalar()

        result = await session.execute(
            select(func.count(Content.id))
            .where(Content.status == ContentStatus.PUBLISHED)
        )
        published = result.scalar()

        print(f"Всего контента в БД: {total_content}")
        print(f"  ⏳ На модерации: {pending}")
        print(f"  ✅ Одобрено: {approved}")
        print(f"  ❌ Отклонено: {rejected}")
        print(f"  📤 Опубликовано: {published}")

        # Последние записи
        if total_content > 0:
            print("\nПоследние записи:")
            result = await session.execute(
                select(Content)
                .order_by(Content.created_at.desc())
                .limit(5)
            )
            contents = result.scalars().all()

            for i, content in enumerate(contents, 1):
                print(f"\n  {i}. {content.title[:60]}...")
                print(f"     URL: {content.url}")
                print(f"     Статус: {content.status.value}")
                print(f"     Создан: {content.created_at.strftime('%Y-%m-%d %H:%M:%S')}")

    # 7. Следующие шаги
    print("\n" + "=" * 70)
    print("✅ ТЕСТ ЗАВЕРШЁН")
    print("=" * 70)

    if pending > 0:
        print(f"\n📬 У вас {pending} контента на модерации!")
        print("\n🎯 ЧТО ДЕЛАТЬ ДАЛЬШЕ:")
        print("  1. Проверьте Telegram - должны быть сообщения с кнопками ✅/❌")
        print("  2. Нажмите '✅ Одобрить' на любом сообщении")
        print("  3. Выберите тему для публикации")
        print("  4. Контент будет опубликован!")
    else:
        print("\n⚠️ НОВЫЙ КОНТЕНТ НЕ НАЙДЕН")
        print("\n🔍 ВОЗМОЖНЫЕ ПРИЧИНЫ:")
        print("  1. На канале нет новых видео")
        print("  2. Все видео уже были спарсены ранее")
        print("  3. Проблема с доступом к YouTube")
        print("\n💡 ЧТО ПОПРОБОВАТЬ:")
        print("  1. Добавьте другой канал: /add_source")
        print("  2. Проверьте что канал существует и публичный")
        print("  3. Проверьте интернет-соединение")

    print("\n📝 ДОПОЛНИТЕЛЬНЫЕ КОМАНДЫ:")
    print("  python check_database.py  - просмотр БД")
    print("  python src/main.py        - запуск бота")
    print()

    await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(test_parsing())
    except KeyboardInterrupt:
        print("\n\n⚠️ Тест прерван пользователем (Ctrl+C)")
    except Exception as e:
        print(f"\n\n❌ КРИТИЧЕСКАЯ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()