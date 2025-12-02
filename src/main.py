"""
Главный файл запуска бота
"""
import sys
from pathlib import Path

# Добавляем корень проекта в PYTHONPATH
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import asyncio
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config.config import settings
from src.database.connection import init_db
from src.bot import handlers, topics_sync
from src.utils.logger import logger


async def on_startup(bot: Bot):
    """Действия при запуске бота"""
    logger.info("Инициализация базы данных...")
    await init_db()

    # Получаем информацию о боте
    bot_info = await bot.get_me()
    logger.info(f"Бот запущен: @{bot_info.username}")

    # Отправляем уведомление модераторам
    for moderator_id in settings.moderator_ids_list:
        try:
            await bot.send_message(
                moderator_id,
                "🤖 <b>Бот запущен!</b>\n\n"
                "Система парсинга и модерации контента готова к работе.\n"
                "/help"
            )
        except Exception as e:
            logger.error(f"Не удалось уведомить модератора {moderator_id}: {e}")

    logger.info("Бот успешно запущен!")


async def main():
    """Главная функция"""
    logger.info("=" * 60)
    logger.info("Запуск бота для модерации контента")
    logger.info("=" * 60)

    # Создаём бота и диспетчер
    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML
        )
    )

    dp = Dispatcher()

    # Регистрируем роутеры
    dp.include_router(handlers.router)
    dp.include_router(topics_sync.router)

    # Регистрируем startup
    dp.startup.register(on_startup)

    # Запускаем бота
    try:
        logger.info("Запуск polling...")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()
        logger.info("Бот остановлен")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Получен сигнал остановки (Ctrl+C)")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()