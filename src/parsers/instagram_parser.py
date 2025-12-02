"""
Парсер Instagram
"""
import instaloader
from typing import List, Optional
from src.parsers.base_parser import BaseParser, ParsedContent
from src.utils.logger import logger


class InstagramParser(BaseParser):
    """Парсер для Instagram профилей"""
    
    def __init__(self, source_url: str, keywords: Optional[str] = None):
        super().__init__(source_url, keywords)
        self.loader = instaloader.Instaloader(
            download_videos=False,
            download_video_thumbnails=False,
            download_geotags=False,
            download_comments=False,
            save_metadata=False,
            compress_json=False,
        )
    
    async def parse(self, max_items: int = 5) -> List[ParsedContent]:
        """
        Парсинг постов из Instagram профиля
        
        Args:
            max_items: Максимальное количество постов
            
        Returns:
            Список спарсенных постов
        """
        try:
            # Извлекаем username из URL
            username = self._extract_username(self.source_url)
            if not username:
                logger.error(f"Не удалось извлечь username из {self.source_url}")
                return []
            
            # Получаем профиль
            profile = instaloader.Profile.from_username(
                self.loader.context, 
                username
            )
            
            parsed_content = []
            
            # Перебираем посты
            for post in profile.get_posts():
                if len(parsed_content) >= max_items:
                    break
                
                caption = post.caption or ""
                
                # Фильтрация по ключевым словам
                if not self._filter_by_keywords(caption):
                    continue
                
                # Определяем тип медиа
                media_type = 'video' if post.is_video else 'photo'
                media_url = post.video_url if post.is_video else post.url
                
                content = ParsedContent(
                    title=self._clean_text(caption, 200) or f"Пост от @{username}",
                    url=f"https://instagram.com/p/{post.shortcode}",
                    description=self._clean_text(caption, 500),
                    media_url=media_url,
                    media_type=media_type,
                    thumbnail_url=post.url if post.is_video else None,
                )
                
                parsed_content.append(content)
                logger.info(f"Спарсен пост: {post.shortcode}")
            
            return parsed_content
            
        except Exception as e:
            logger.error(f"Ошибка при парсинге Instagram: {e}")
            return []
    
    def _extract_username(self, url: str) -> Optional[str]:
        """
        Извлечь username из URL Instagram
        
        Args:
            url: URL профиля Instagram
            
        Returns:
            Username или None
        """
        # Примеры URL:
        # https://instagram.com/username
        # https://www.instagram.com/username/
        parts = url.rstrip('/').split('/')
        
        for i, part in enumerate(parts):
            if part in ['instagram.com', 'www.instagram.com'] and i + 1 < len(parts):
                return parts[i + 1]
        
        return None
