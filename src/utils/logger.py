"""
Модуль логирования
"""
import sys
from pathlib import Path
from loguru import logger as loguru_logger
from config.config import settings


def setup_logger():
    """Настройка логгера"""
    # Удаляем стандартный обработчик
    loguru_logger.remove()
    
    # Добавляем вывод в консоль
    loguru_logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=settings.LOG_LEVEL,
        colorize=True,
    )
    
    # Создаём директорию для логов если её нет
    log_path = Path(settings.LOG_FILE)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Добавляем запись в файл
    loguru_logger.add(
        settings.LOG_FILE,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level=settings.LOG_LEVEL,
        rotation="10 MB",  # Ротация при достижении 10 МБ
        retention="30 days",  # Хранить логи 30 дней
        compression="zip",  # Сжимать старые логи
    )
    
    return loguru_logger


# Создаём глобальный логгер
logger = setup_logger()
