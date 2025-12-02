"""
Получить ID группы
"""
import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from config.config import settings


async def get_ids():
    bot = Bot(token=settings.BOT_TOKEN)
    dp = Dispatcher()

    @dp.message(F.chat.type.in_({"group", "supergroup"}))
    async def get_group_id(message: Message):
        await message.answer(
            f"📊 Информация о группе:\n\n"
            f"ID группы: <code>{message.chat.id}</code>\n"
            f"Название: {message.chat.title}\n"
            f"Тип: {message.chat.type}"
        )
        print(f"\n✅ GROUP_ID: {message.chat.id}")
        print(f"Название: {message.chat.title}\n")

    print("🤖 Бот запущен!")
    print("📝 Инструкция:")
    print("  1. Добавь бота в группу https://t.me/volandemor_chat")
    print("  2. Отправь любое сообщение в группе")
    print("  3. Скопируй ID группы\n")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(get_ids())