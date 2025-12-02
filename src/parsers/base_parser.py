"""
Базовый класс для парсеров
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from dataclasses import dataclass


@dataclass
class ParsedContent:
    """Структура спарсенного контента"""
    title: str
    url: str
    description: Optional[str] = None
    media_url: Optional[str] = None
    media_type: Optional[str] = None  # 'photo' или 'video'
    thumbnail_url: Optional[str] = None


class BaseParser(ABC):
    """Базовый класс для всех парсеров"""
    
    def __init__(self, source_url: str, keywords: Optional[str] = None):
        self.source_url = source_url
        self.keywords = keywords.split(",") if keywords else []
    
    @abstractmethod
    async def parse(self, max_items: int = 5) -> List[ParsedContent]:
        """
        Парсинг контента из источника
        
        Args:
            max_items: Максимальное количество элементов для парсинга
            
        Returns:
            Список спарсенного контента
        """
        pass
    
    def _filter_by_keywords(self, text: str) -> bool:
        """
        Проверка, содержит ли текст ключевые слова
        
        Args:
            text: Текст для проверки
            
        Returns:
            True если текст содержит хотя бы одно ключевое слово
        """
        if not self.keywords:
            return True
        
        text_lower = text.lower()
        return any(keyword.lower().strip() in text_lower for keyword in self.keywords)
    
    @staticmethod
    def _clean_text(text: str, max_length: int = 500) -> str:
        """
        Очистка и обрезка текста
        
        Args:
            text: Исходный текст
            max_length: Максимальная длина
            
        Returns:
            Очищенный текст
        """
        if not text:
            return ""
        
        text = text.strip()
        if len(text) > max_length:
            text = text[:max_length] + "..."
        
        return text
