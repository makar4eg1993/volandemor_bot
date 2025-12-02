"""
Отдельный сервис парсинга контента
Запускается независимо от бота
"""
import sys
from pathlib import Path

# Добавляем корень проекта в PYTHONPATH
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import asyncio
import os
from typing import List, Dict

from aiogram import Bot

from config.config import settings
from src.database.connection import init_db, AsyncSessionLocal
from src.database.models import SourceType, ContentStatus
from src.database.crud import SourceCRUD, ContentCRUD
from src.parsers.youtube_parser import YouTubeParser
from src.utils.logger import logger

# ... остальной код без изменений


async def send_to_moderation(bot: Bot, content):
    """Отправка контента на модерацию"""
    from src.bot.moderation import send_moderation_message

    for moderator_id in settings.moderator_ids_list:
        try:
            await send_moderation_message(
                bot=bot,
                moderator_id=moderator_id,
                content=content
            )
        except Exception as e:
            logger.error(f"Ошибка отправки модератору {moderator_id}: {e}")


async def parse_source(bot: Bot, source):
    """Парсинг одного источника"""
    try:
        logger.info(f"Парсинг источника: {source.name} ({source.type.value})")

        # Создаём парсер
        if source.type == SourceType.YOUTUBE:
            parser = YouTubeParser(source_url=source.url)
        elif source.type == SourceType.INSTAGRAM:
            from src.parsers.instagram_parser import InstagramParser
            parser = InstagramParser(source_url=source.url)
        elif source.type == SourceType.TIKTOK:
            from src.parsers.tiktok_parser import TikTokParser
            parser = TikTokParser(source_url=source.url)
        else:
            logger.error(f"Неизвестный тип источника: {source.type}")
            return

        # Парсим
        results = await parser.parse()

        if not results:
            logger.info(f"Источник {source.name}: новый контент не найден")
            return

        logger.info(f"Источник {source.name}: найдено {len(results)} новых элементов")

        # Список данных для отправки на модерацию
        content_for_moderation = []

        # Сохраняем каждый элемент
        for item in results:
            async with AsyncSessionLocal() as session:
                # Проверяем дубликаты
                existing = await ContentCRUD.get_by_url(session, item['url'])
                if existing:
                    logger.debug(f"Контент уже существует: {item['url']}")
                    continue

                # Создаём контент БЕЗ video_path
                content = await ContentCRUD.create(
                    session=session,
                    source_id=source.id,
                    title=item['title'],
                    description=item.get('description', ''),
                    url=item['url'],
                    status=ContentStatus.PENDING
                )

                # Если есть video_path - обновляем отдельно
                if 'video_path' in item and item['video_path']:
                    # Нормализуем путь (всегда используем /)
                    video_path = str(item['video_path']).replace('\\', '/')

                    logger.info(f"💾 Сохраняю video_path для ID={content.id}")
                    logger.info(f"   Путь: {video_path}")

                    # Проверяем что файл существует (пробуем оба варианта)
                    file_exists = False

                    # Вариант 1: с /
                    if os.path.exists(video_path):
                        file_exists = True
                        logger.info(f"   ✅ Файл найден (Unix стиль): {video_path}")
                    # Вариант 2: с \
                    else:
                        video_path_windows = video_path.replace('/', '\\')
                        if os.path.exists(video_path_windows):
                            file_exists = True
                            video_path = video_path_windows
                            logger.info(f"   ✅ Файл найден (Windows стиль): {video_path}")

                    if file_exists:
                        content.video_path = video_path
                        session.add(content)
                        await session.commit()
                        await session.refresh(content)

                        size = os.path.getsize(video_path) / (1024 * 1024)
                        logger.info(f"   ✅ Сохранено в БД: {size:.2f} MB")
                        logger.info(f"   ✅ Проверка: content.video_path = {content.video_path}")
                    else:
                        logger.error(f"   ❌ ФАЙЛ НЕ СУЩЕСТВУЕТ: {video_path}")

                # Загружаем связанные данные ДО закрытия сессии
                await session.refresh(content, ['source'])  # Загружаем source

                # Создаём словарь с данными для отправки (без SQLAlchemy объектов)
                content_data = {
                    'id': content.id,
                    'title': content.title,
                    'description': content.description,
                    'url': content.url,
                    'video_path': content.video_path,
                    'source_name': content.source.name
                }

                content_for_moderation.append(content_data)

        # ОТПРАВЛЯЕМ НА МОДЕРАЦИЮ после закрытия всех сессий БД
        for content_data in content_for_moderation:
            try:
                await send_to_moderation_dict(bot, content_data)
                logger.info(f"✅ Контент отправлен на модерацию: {content_data['title'][:50]}...")
            except Exception as e:
                logger.error(f"Ошибка отправки на модерацию: {e}")

    except Exception as e:
        logger.error(f"Ошибка парсинга {source.name}: {e}")
        import traceback
        traceback.print_exc()


async def send_to_moderation_dict(bot: Bot, content_data: dict):
    """Отправка контента на модерацию (из словаря)"""
    from src.bot.moderation import send_moderation_message_dict

    for moderator_id in settings.moderator_ids_list:
        try:
            await send_moderation_message_dict(
                bot=bot,
                moderator_id=moderator_id,
                content_data=content_data
            )
        except Exception as e:
            logger.error(f"Ошибка отправки модератору {moderator_id}: {e}")


async def parse_all_sources(bot: Bot):
    """Парсинг всех активных источников"""
    try:
        logger.info("=" * 60)
        logger.info("Начало цикла парсинга")
        logger.info("=" * 60)

        async with AsyncSessionLocal() as session:
            sources = await SourceCRUD.get_active(session)

            if not sources:
                logger.info("Нет активных источников")
                return

            logger.info(f"Найдено {len(sources)} активных источников")

            # Парсим параллельно
            tasks = [parse_source(bot, source) for source in sources]
            await asyncio.gather(*tasks, return_exceptions=True)

        logger.info("Цикл парсинга завершён")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"Ошибка при парсинге: {e}")
        import traceback
        traceback.print_exc()


async def main():
    """Главная функция парсера"""
    logger.info("🚀 Запуск сервиса парсинга")
    logger.info(f"Интервал: {settings.PARSE_INTERVAL_MINUTES} минут")
    logger.info("=" * 60)

    # Инициализация
    await init_db()
    bot = Bot(token=settings.BOT_TOKEN)

    try:
        while True:
            # Парсим
            await parse_all_sources(bot)

            # Ждём следующего цикла
            logger.info(f"⏳ Следующий парсинг через {settings.PARSE_INTERVAL_MINUTES} минут...")
            await asyncio.sleep(settings.PARSE_INTERVAL_MINUTES * 60)

    except KeyboardInterrupt:
        logger.info("Сервис парсинга остановлен (Ctrl+C)")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nСервис остановлен")
    except Exception as e:
        print(f"Ошибка: {e}")
        sys.exit(1)