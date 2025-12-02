"""
Тест отправки модерации
"""
import asyncio
from aiogram import Bot
from src.database.connection import init_db, AsyncSessionLocal
from src.database.crud import ContentCRUD
from src.bot.moderation import send_moderation_message
from config.config import settings


async def test_moderation():
    print("🧪 ТЕСТ МОДЕРАЦИИ\n")

    await init_db()
    bot = Bot(token=settings.BOT_TOKEN)

    print(f"BOT_TOKEN: {settings.BOT_TOKEN[:15]}...")
    print(f"MODERATOR_IDS: {settings.MODERATOR_IDS}")
    print(f"Список ID: {settings.moderator_ids_list}\n")

    # Получаем контент на модерации
    async with AsyncSessionLocal() as session:
        pending = await ContentCRUD.get_pending(session, limit=5)

        print(f"📊 Контента на модерации: {len(pending)}\n")

        if not pending:
            print("❌ Нет контента на модерации!")
            print("\nСоздай тестовый контент:")
            print("  python test_parsing.py")
            await bot.session.close()
            return

        # Берём первый контент
        content = pending[0]
        print(f"Тестовый контент:")
        print(f"  ID: {content.id}")
        print(f"  Заголовок: {content.title[:50]}...")
        print(f"  URL: {content.url}\n")

        # Пробуем отправить
        for moderator_id in settings.moderator_ids_list:
            print(f"📤 Отправка модератору {moderator_id}...")

            try:
                await send_moderation_message(
                    bot=bot,
                    moderator_id=moderator_id,
                    content=content
                )
                print(f"✅ Отправлено модератору {moderator_id}")

            except Exception as e:
                print(f"❌ Ошибка: {e}")
                import traceback
                traceback.print_exc()

    await bot.session.close()
    print("\n✅ Тест завершён")


if __name__ == "__main__":
    asyncio.run(test_moderation())