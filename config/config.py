"""
Конфигурация приложения
"""
from pydantic_settings import BaseSettings
from typing import List
import os
from pathlib import Path


# Находим корневую директорию проекта
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"

print(f"[DEBUG] Ищу .env файл в: {ENV_FILE}")
print(f"[DEBUG] .env существует: {ENV_FILE.exists()}")


class Settings(BaseSettings):
    """Настройки приложения"""

    # Telegram Bot
    BOT_TOKEN: str

    # Канал для публикации
    CHANNEL_ID: str

    # Группа-архив с темами (без обсуждений)
    GROUP_ID: str

    # Модераторы
    MODERATOR_IDS: str = ""

    @property
    def moderator_ids_list(self) -> List[int]:
        """Список ID модераторов"""
        if not self.MODERATOR_IDS:
            return []
        return [int(x.strip()) for x in self.MODERATOR_IDS.split(",")]

    # База данных
    DATABASE_URL: str = "sqlite+aiosqlite:///./src/data/bot.db"

    # Парсинг
    PARSE_INTERVAL_MINUTES: int = 30

    # Логирование
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/bot.log"

    class Config:
        env_file = str(ENV_FILE)
        env_file_encoding = "utf-8"
        extra = "ignore"


# Создаём экземпляр настроек
try:
    settings = Settings()
    print("[DEBUG] ✅ Настройки загружены успешно!")
    print(f"[DEBUG] BOT_TOKEN начинается с: {settings.BOT_TOKEN[:15]}...")
except Exception as e:
    print(f"[ERROR] ❌ Ошибка загрузки настроек: {e}")
    raise


# Отладочный вывод
if __name__ == "__main__":
    print("\n🔧 Конфигурация загружена:")
    print(f"BOT_TOKEN: {settings.BOT_TOKEN[:20]}...")
    print(f"CHANNEL_ID: {settings.CHANNEL_ID}")
    print(f"GROUP_ID: {settings.GROUP_ID}")
    print(f"MODERATOR_IDS: {settings.moderator_ids_list}")
    print(f"DATABASE_URL: {settings.DATABASE_URL}")
    print(f"PARSE_INTERVAL: {settings.PARSE_INTERVAL_MINUTES} минут")
