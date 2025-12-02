"""
Главный файл приложения (Webhook версия)
"""
import asyncio
import sys
from pathlib import Path

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

# Добавляем путь к проекту
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.config import settings
from src.database.connection import init_db, AsyncSessionLocal
from src.bot.handlers import router
from src.services.scheduler import ContentScheduler
from src.utils.logger import logger


# Настройки webhook
WEBHOOK_PATH = f"/bot/{settings.BOT_TOKEN}"
WEBHOOK_URL = f"{settings.WEBHOOK_BASE_URL}{WEBHOOK_PATH}"

# Веб-сервер настройки
WEBAPP_HOST = settings.WEBAPP_HOST
WEBAPP_PORT = settings.WEBAPP_PORT


async def on_startup(bot: Bot, scheduler: ContentScheduler):
    """Действия при запуске бота"""
    logger.info("Инициализация базы данных...")
    await init_db()
    
    logger.info("Запуск планировщика...")
    scheduler.start()
    
    # Устанавливаем webhook
    logger.info(f"Установка webhook: {WEBHOOK_URL}")
    await bot.set_webhook(
        url=WEBHOOK_URL,
        allowed_updates=["message", "callback_query"],
        drop_pending_updates=True,
    )
    
    # Уведомляем модераторов о запуске
    for moderator_id in settings.moderator_ids_list:
        try:
            await bot.send_message(
                chat_id=moderator_id,
                text="🤖 Бот запущен (Webhook режим) и готов к работе!",
            )
        except Exception as e:
            logger.error(f"Не удалось отправить уведомление модератору {moderator_id}: {e}")
    
    logger.info(f"Бот успешно запущен! Webhook: {WEBHOOK_URL}")


async def on_shutdown(bot: Bot, scheduler: ContentScheduler):
    """Действия при остановке бота"""
    logger.info("Остановка планировщика...")
    scheduler.stop()
    
    # Удаляем webhook
    logger.info("Удаление webhook...")
    await bot.delete_webhook(drop_pending_updates=True)
    
    # Уведомляем модераторов об остановке
    for moderator_id in settings.moderator_ids_list:
        try:
            await bot.send_message(
                chat_id=moderator_id,
                text="🛑 Бот остановлен.",
            )
        except Exception as e:
            logger.error(f"Не удалось отправить уведомление модератору {moderator_id}: {e}")
    
    logger.info("Бот остановлен")


def create_app() -> web.Application:
    """Создание веб-приложения"""
    # Проверяем наличие токена
    if not settings.BOT_TOKEN:
        logger.error("BOT_TOKEN не установлен! Проверьте .env файл")
        sys.exit(1)
    
    # Создаём бота и диспетчер
    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    # Регистрируем роутер
    dp.include_router(router)
    
    # Создаём планировщик
    scheduler = ContentScheduler(bot)
    
    # Middleware для передачи сессии БД в хэндлеры
    @dp.update.middleware()
    async def db_session_middleware(handler, event, data):
        async with AsyncSessionLocal() as session:
            data['session'] = session
            return await handler(event, data)
    
    # Регистрируем startup и shutdown
    dp.startup.register(lambda: on_startup(bot, scheduler))
    dp.shutdown.register(lambda: on_shutdown(bot, scheduler))
    
    # Создаём веб-приложение
    app = web.Application()
    
    # Настраиваем webhook handler
    webhook_requests_handler = SimpleRequestHandler(
        dispatcher=dp,
        bot=bot,
    )
    webhook_requests_handler.register(app, path=WEBHOOK_PATH)
    
    # Настраиваем приложение
    setup_application(app, dp, bot=bot)
    
    # Добавляем health check endpoint
    async def health_check(request):
        return web.Response(text="OK")
    
    app.router.add_get("/health", health_check)
    
    return app


def main():
    """Главная функция"""
    app = create_app()
    
    logger.info(f"Запуск веб-сервера на {WEBAPP_HOST}:{WEBAPP_PORT}")
    
    web.run_app(
        app,
        host=WEBAPP_HOST,
        port=WEBAPP_PORT,
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        logger.exception(f"Критическая ошибка: {e}")
