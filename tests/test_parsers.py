"""
Пример тестов для парсеров
"""
import pytest
from src.parsers.base_parser import ParsedContent
from src.parsers.youtube_parser import YouTubeParser


class TestBaseParser:
    """Тесты базового парсера"""
    
    def test_filter_by_keywords(self):
        """Тест фильтрации по ключевым словам"""
        parser = YouTubeParser("https://youtube.com", "python,coding")
        
        assert parser._filter_by_keywords("Learn Python programming") == True
        assert parser._filter_by_keywords("Cooking recipes") == False
        assert parser._filter_by_keywords("Advanced coding techniques") == True
    
    def test_filter_without_keywords(self):
        """Тест фильтрации без ключевых слов"""
        parser = YouTubeParser("https://youtube.com")
        
        assert parser._filter_by_keywords("Any text here") == True
    
    def test_clean_text(self):
        """Тест очистки текста"""
        parser = YouTubeParser("https://youtube.com")
        
        long_text = "a" * 600
        cleaned = parser._clean_text(long_text, max_length=500)
        
        assert len(cleaned) <= 503  # 500 + "..."
        assert cleaned.endswith("...")


@pytest.mark.asyncio
async def test_youtube_parser():
    """Тест YouTube парсера"""
    # Этот тест требует реального API ключа и подключения к интернету
    # В реальных условиях используйте моки
    pass


# Для запуска тестов:
# pytest tests/test_parsers.py -v
