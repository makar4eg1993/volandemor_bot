"""
Планировщик парсинга контента
"""
from typing import List, Dict
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot
from sqlalchemy import select
import asyncio

from src.database.connection import AsyncSessionLocal
from src.database.models import Source, Content, SourceType, ContentStatus
from src.database.crud import SourceCRUD, ContentCRUD
from src.parsers.youtube_parser import YouTubeParser
from src.utils.logger import logger
from config.config import settings


class ContentScheduler:
    """Планировщик автоматического парсинга контента"""

    def __init__(self, bot: Bot):
        """
        Инициализация планировщика

        Args:
            bot: Экземпляр бота
        """
        self.bot = bot
        self.scheduler = AsyncIOScheduler()
        self._parsing_task = None
        self._event_loop = None

    def set_event_loop(self, loop):
        """
        Установить event loop для создания фоновых задач

        Args:
            loop: Event loop
        """
        self._event_loop = loop

    def start(self):
        """Запуск планировщика"""
        self.scheduler.add_job(
            self._schedule_parse_job,
            'interval',
            minutes=settings.PARSE_INTERVAL_MINUTES,
            id='parse_sources',
            replace_existing=True
        )

        self.scheduler.start()
        logger.info(f"Планировщик запущен. Парсинг каждые {settings.PARSE_INTERVAL_MINUTES} минут")

    def stop(self):
        """Остановка планировщика"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Планировщик остановлен")

    def _schedule_parse_job(self):
        """
        Создать фоновую задачу парсинга (вызывается планировщиком)
        """
        # Проверяем, не выполняется ли уже парсинг
        if self._parsing_task and not self._parsing_task.done():
            logger.warning("Парсинг уже выполняется, пропускаем...")
            return

        # Создаём фоновую задачу в event loop
        if self._event_loop:
            self._parsing_task = asyncio.run_coroutine_threadsafe(
                self.parse_all_sources(),
                self._event_loop
            )
            logger.info("Запущен фоновый парсинг")
        else:
            logger.error("Event loop не установлен! Невозможно запустить парсинг")

    async def parse_all_sources(self):
        """Парсинг всех активных источников"""
        try:
            logger.info("Начало парсинга всех источников...")

            async with AsyncSessionLocal() as session:
                sources = await SourceCRUD.get_active(session)

                if not sources:
                    logger.info("Нет активных источников для парсинга")
                    return

                logger.info(f"Найдено {len(sources)} активных источников")

                # Парсим каждый источник параллельно
                tasks = [self._parse_source(source) for source in sources]
                await asyncio.gather(*tasks, return_exceptions=True)

            logger.info("Парсинг всех источников завершён")

        except Exception as e:
            logger.error(f"Ошибка при парсинге источников: {e}")
            import traceback
            traceback.print_exc()

    async def _parse_source(self, source: Source):
        """
        Парсинг одного источника

        Args:
            source: Источник контента
        """
        try:
            logger.info(f"Парсинг источника: {source.name} ({source.type.value})")

            # Создаём парсер в зависимости от типа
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

            # Парсим контент (может занять время)
            results = await parser.parse()

            if not results:
                logger.info(f"Источник {source.name}: новый контент не найден")
                return

            # Фильтруем по ключевым словам (если указаны)
            if source.keywords:
                results = self._filter_by_keywords(results, source.keywords)

                if not results:
                    logger.info(f"Источник {source.name}: после фильтрации контент не найден")
                    return

            logger.info(f"Источник {source.name}: найдено {len(results)} новых элементов")

            # Сохраняем контент
            await self._save_content(results, source)

        except Exception as e:
            logger.error(f"Ошибка при парсинге источника {source.id}: {e}")
            import traceback
            traceback.print_exc()

    def _filter_by_keywords(self, results: List[Dict], keywords: str) -> List[Dict]:
        """
        Фильтрация результатов по ключевым словам

        Args:
            results: Список контента
            keywords: Ключевые слова через запятую

        Returns:
            Отфильтрованный список
        """
        if not keywords:
            return results

        keywords_list = [k.strip().lower() for k in keywords.split(',')]

        filtered = []
        for item in results:
            title = item.get('title', '').lower()
            description = item.get('description', '').lower()

            for keyword in keywords_list:
                if keyword in title or keyword in description:
                    filtered.append(item)
                    break

        logger.info(f"Фильтрация по ключевым словам: было {len(results)}, осталось {len(filtered)}")
        return filtered

    async def _save_content(self, results: List[Dict], source: Source):
        """
        Сохранение контента в базу данных и отправка на модерацию

        Args:
            results: Список контента для сохранения
            source: Источник контента
        """
        try:
            async with AsyncSessionLocal() as session:
                new_content_count = 0

                for item in results:
                    existing = await ContentCRUD.get_by_url(session, item['url'])

                    if existing:
                        logger.debug(f"Контент уже существует: {item['url']}")
                        continue

                    content = await ContentCRUD.create(
                        session=session,
                        source_id=source.id,
                        title=item['title'],
                        description=item.get('description', ''),
                        url=item['url'],
                        status=ContentStatus.PENDING
                    )

                    new_content_count += 1

                    # Отправляем на модерацию
                    await self._send_to_moderation(content)

                logger.info(f"Сохранено {new_content_count} новых записей из источника {source.name}")

        except Exception as e:
            logger.error(f"Ошибка при сохранении контента: {e}")
            import traceback
            traceback.print_exc()

    async def _send_to_moderation(self, content: Content):
        """
        Отправка контента модераторам на проверку

        Args:
            content: Контент для модерации
        """
        try:
            from src.bot.moderation import send_moderation_message

            for moderator_id in settings.moderator_ids_list:
                try:
                    await send_moderation_message(
                        bot=self.bot,
                        moderator_id=moderator_id,
                        content=content
                    )
                except Exception as e:
                    logger.error(f"Ошибка отправки модератору {moderator_id}: {e}")

        except Exception as e:
            logger.error(f"Ошибка при отправке на модерацию: {e}")