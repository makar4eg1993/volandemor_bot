"""
Парсер YouTube каналов - ИСПРАВЛЕННАЯ ВЕРСИЯ
"""
import yt_dlp
from typing import List, Dict, Optional
from datetime import datetime
from src.utils.logger import logger


class YouTubeParser:
    """Парсер для YouTube каналов"""

    def __init__(self, source_url: str):
        """
        Инициализация парсера

        Args:
            source_url: URL YouTube канала
        """
        self.source_url = source_url

    async def parse(self) -> List[Dict]:
        """
        Парсинг канала YouTube

        Returns:
            Список словарей с информацией о видео
        """
        try:
            logger.info(f"Парсинг YouTube канала: {self.source_url}")

            # Получаем список видео с канала
            video_ids = await self._get_channel_videos()

            if not video_ids:
                logger.warning(f"Канал {self.source_url}: видео не найдены")
                return []

            logger.info(f"Канал {self.source_url}: найдено {len(video_ids)} видео")

            # Получаем информацию о каждом видео
            results = []
            for video_id in video_ids[:5]:  # Берём только 5 последних
                try:
                    video_info = await self._get_video_info(video_id)
                    if video_info:
                        results.append(video_info)
                except Exception as e:
                    logger.error(f"Ошибка при обработке видео {video_id}: {e}")
                    continue

            logger.info(f"Канал {self.source_url}: обработано {len(results)} видео")
            return results

        except Exception as e:
            logger.error(f"Ошибка при парсинге канала {self.source_url}: {e}")
            return []

    async def _get_channel_videos(self) -> List[str]:
        """
        Получить список ID видео с канала

        Returns:
            Список ID видео
        """
        try:
            # Формируем URL на страницу с видео
            if '@' in self.source_url:
                videos_url = f"{self.source_url.rstrip('/')}/videos"
            elif '/channel/' in self.source_url:
                videos_url = f"{self.source_url.rstrip('/')}/videos"
            else:
                videos_url = self.source_url

            logger.info(f"Получение видео из: {videos_url}")

            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': 'in_playlist',
                'playlistend': 10,
                'ignoreerrors': True,
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(videos_url, download=False)

                # Проверяем наличие entries
                if not info or 'entries' not in info:
                    logger.error(f"Не удалось получить entries для {videos_url}")
                    return []

                # Собираем ID видео
                video_ids = []
                for entry in info['entries']:
                    if entry is None:
                        continue

                    video_id = entry.get('id', '')

                    # Фильтруем: только настоящие ID видео (11 символов)
                    if video_id and len(video_id) == 11:
                        video_ids.append(video_id)
                        logger.debug(f"Найдено видео: {video_id}")
                    elif video_id:
                        logger.debug(f"Пропуск ID (не видео): {video_id} (длина: {len(video_id)})")

                logger.info(f"Извлечено {len(video_ids)} ID видео")
                return video_ids

        except Exception as e:
            logger.error(f"Ошибка при получении списка видео: {e}")
            import traceback
            traceback.print_exc()
            return []

    async def _get_video_info(self, video_id: str) -> Optional[Dict]:
        """
        Получить полную информацию о видео

        Args:
            video_id: ID видео (11 символов)

        Returns:
            Словарь с информацией о видео
        """
        try:
            video_url = f"https://www.youtube.com/watch?v={video_id}"

            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'ignoreerrors': True,
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(video_url, download=False)

                if not info:
                    logger.warning(f"Не удалось получить информацию о видео {video_id}")
                    return None

                return {
                    'title': info.get('title', 'Без названия'),
                    'description': info.get('description', '')[:500],
                    'url': video_url,
                    'thumbnail_url': info.get('thumbnail', ''),
                    'published_date': info.get('upload_date', ''),
                    'duration': info.get('duration', 0),
                    'view_count': info.get('view_count', 0),
                }

        except Exception as e:
            logger.error(f"Ошибка при получении информации о видео {video_id}: {e}")
            return None