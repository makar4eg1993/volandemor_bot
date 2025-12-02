"""
Парсер TikTok профилей с загрузкой видео
"""
import os
import re
import asyncio
import aiofiles
from typing import List, Dict
from pathlib import Path
import yt_dlp

from src.utils.logger import logger


class TikTokParser:
    """Парсер для TikTok профилей"""

    def __init__(self, source_url: str):
        """
        Инициализация парсера

        Args:
            source_url: URL TikTok профиля
        """
        self.source_url = source_url
        self.username = self._extract_username(source_url)

        # Директория для загрузки видео
        self.download_dir = Path("src/data/videos/tiktok")
        self.download_dir.mkdir(parents=True, exist_ok=True)

    def _extract_username(self, url: str) -> str:
        """Извлечение username из URL"""
        if '@' in url:
            username = url.split('@')[-1].split('/')[0].split('?')[0]
            return username
        return url

    async def parse(self) -> List[Dict]:
        """
        Парсинг последних 5 видео из профиля

        Returns:
            Список с данными видео и путями к скачанным файлам
        """
        try:
            logger.info(f"Парсинг TikTok профиля: @{self.username}")

            # Получаем список видео
            videos = await self._get_user_videos()

            if not videos:
                logger.warning(f"TikTok @{self.username}: видео не найдены")
                return []

            logger.info(f"TikTok @{self.username}: найдено {len(videos)} видео")

            # Обрабатываем первые 5
            results = []
            for video in videos[:5]:
                video_data = await self._process_video(video)
                if video_data:
                    results.append(video_data)
                    logger.info(f"  ✅ Обработано: {video_data['title'][:50]}...")
                    logger.info(f"     video_path: {video_data.get('video_path', 'НЕТ')}")

            logger.info(f"TikTok @{self.username}: обработано {len(results)} видео")

            # ПРОВЕРКА перед возвратом
            for r in results:
                if not r.get('video_path'):
                    logger.error(f"❌ ОШИБКА: video_path отсутствует для {r['title']}")

            return results

        except Exception as e:
            logger.error(f"Ошибка парсинга TikTok @{self.username}: {e}")
            import traceback
            traceback.print_exc()
            return []

    async def _get_user_videos(self) -> List[Dict]:
        """Получение списка видео пользователя"""
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': True,
                'playlistend': 10,
            }

            loop = asyncio.get_event_loop()
            videos = await loop.run_in_executor(
                None,
                self._extract_playlist_info,
                self.source_url,
                ydl_opts
            )

            return videos or []

        except Exception as e:
            logger.error(f"Ошибка получения списка видео: {e}")
            return []

    def _extract_playlist_info(self, url: str, opts: dict) -> List[Dict]:
        """Извлечение информации о плейлисте"""
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)

                if 'entries' in info:
                    return list(info['entries'])
                else:
                    return [info]
        except Exception as e:
            logger.error(f"Ошибка извлечения информации: {e}")
            return []

    async def _process_video(self, video_info: Dict) -> Dict:
        """Обработка одного видео"""
        try:
            video_id = video_info.get('id')
            video_url = video_info.get('url') or video_info.get('webpage_url')

            if not video_url:
                logger.error("Не удалось получить URL видео")
                return None

            logger.info(f"Обработка видео: {video_url}")

            # Скачиваем видео
            video_path = await self._download_video(video_url, video_id)

            if not video_path:
                logger.error(f"❌ Не удалось скачать видео: {video_url}")
                return None

            # ПРОВЕРКА: файл существует?
            if not os.path.exists(str(video_path)):
                logger.error(f"❌ Файл не существует после загрузки: {video_path}")
                return None

            # Получаем заголовок и описание
            title = video_info.get('title', f'TikTok {video_id}')
            description = video_info.get('description', '')

            if len(description) > 500:
                description = description[:497] + '...'

            # Нормализуем путь (всегда используем /)
            normalized_path = str(video_path).replace('\\', '/')

            result = {
                'title': title,
                'description': description,
                'url': video_url,
                'video_path': normalized_path,  # ← Нормализованный путь
                'thumbnail_url': video_info.get('thumbnail', '')
            }

            # ФИНАЛЬНАЯ ПРОВЕРКА
            logger.info(f"✅ Создан результат с video_path: {result['video_path']}")
            logger.info(f"   Файл существует: {os.path.exists(result['video_path'])}")

            return result

        except Exception as e:
            logger.error(f"Ошибка обработки видео: {e}")
            import traceback
            traceback.print_exc()
            return None

    async def _download_video(self, video_url: str, video_id: str) -> Path:
        """Загрузка видео"""
        try:
            # Имя файла
            output_file = self.download_dir / f"{self.username}_{video_id}.mp4"

            # Проверяем, не скачано ли уже
            if output_file.exists():
                logger.info(f"Видео уже скачано: {output_file}")
                return output_file

            logger.info(f"Начинаю скачивание: {video_url}")
            logger.info(f"Путь сохранения: {output_file}")

            # Создаем директорию если не существует
            output_file.parent.mkdir(parents=True, exist_ok=True)

            # Опции для загрузки
            ydl_opts = {
                'format': 'best',
                'outtmpl': str(output_file),
                'quiet': False,
                'no_warnings': False,
            }

            # Запускаем загрузку
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                self._download_with_ydl,
                video_url,
                ydl_opts
            )

            # ПРОВЕРКА после загрузки
            if output_file.exists():
                size = output_file.stat().st_size / (1024 * 1024)
                logger.info(f"✅ Видео скачано: {output_file} ({size:.2f} MB)")
                return output_file
            else:
                logger.error(f"❌ Файл не создан после загрузки: {output_file}")
                return None

        except Exception as e:
            logger.error(f"Ошибка загрузки видео {video_url}: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _download_with_ydl(self, url: str, opts: dict):
        """Загрузка видео через yt-dlp"""
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
        except Exception as e:
            logger.error(f"Ошибка yt-dlp: {e}")
            raise