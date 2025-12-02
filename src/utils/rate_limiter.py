# 🛡️ Защита от лимитов - Практическая реализация

"""
Готовые решения для защиты от Telegram rate limits
"""

import asyncio
import time
from collections import deque
from typing import Callable, Any
from functools import wraps
import logging

from aiogram import Bot
from aiogram.exceptions import TelegramRetryAfter, TelegramAPIError

logger = logging.getLogger(__name__)


# ============================================
# 1. Rate Limiter
# ============================================

class RateLimiter:
    """
    Защита от превышения лимитов отправки
    
    Лимиты Telegram:
    - 30 сообщений/сек глобально
    - 20 сообщений/мин в один чат
    """
    
    def __init__(self, rate: int = 25, per: int = 1):
        """
        Args:
            rate: Количество запросов
            per: За период (секунд)
        """
        self.rate = rate
        self.per = per
        self.allowance = rate
        self.last_check = time.time()
        self.lock = asyncio.Lock()
    
    async def acquire(self):
        """Получить разрешение на отправку"""
        async with self.lock:
            current = time.time()
            time_passed = current - self.last_check
            self.last_check = current
            
            # Восстанавливаем allowance
            self.allowance += time_passed * (self.rate / self.per)
            
            if self.allowance > self.rate:
                self.allowance = self.rate
            
            # Если allowance < 1, ждём
            if self.allowance < 1.0:
                sleep_time = (1.0 - self.allowance) * (self.per / self.rate)
                await asyncio.sleep(sleep_time)
                self.allowance = 0.0
            else:
                self.allowance -= 1.0


# Глобальный rate limiter
global_limiter = RateLimiter(rate=25, per=1)  # 25 сообщений/сек


# ============================================
# 2. Per-Chat Rate Limiter
# ============================================

class PerChatRateLimiter:
    """Отдельный лимит для каждого чата"""
    
    def __init__(self, window: int = 60, max_requests: int = 18):
        """
        Args:
            window: Окно времени (секунд)
            max_requests: Максимум запросов за окно
        """
        self.window = window
        self.max_requests = max_requests
        self.chats = {}  # {chat_id: deque of timestamps}
        self.lock = asyncio.Lock()
    
    async def can_send(self, chat_id: int) -> bool:
        """Проверить, можно ли отправить"""
        async with self.lock:
            now = time.time()
            
            if chat_id not in self.chats:
                self.chats[chat_id] = deque()
            
            requests = self.chats[chat_id]
            
            # Удаляем старые запросы
            while requests and requests[0] < now - self.window:
                requests.popleft()
            
            return len(requests) < self.max_requests
    
    async def add_request(self, chat_id: int):
        """Зарегистрировать запрос"""
        async with self.lock:
            if chat_id not in self.chats:
                self.chats[chat_id] = deque()
            
            self.chats[chat_id].append(time.time())
    
    async def wait_if_needed(self, chat_id: int):
        """Подождать если нужно"""
        while not await self.can_send(chat_id):
            await asyncio.sleep(1)
        
        await self.add_request(chat_id)


# Глобальный per-chat limiter
chat_limiter = PerChatRateLimiter(window=60, max_requests=18)


# ============================================
# 3. Retry Decorator
# ============================================

def retry_on_flood(max_retries: int = 3):
    """
    Декоратор для автоматического retry при flood control
    
    Usage:
        @retry_on_flood(max_retries=3)
        async def send_message(...):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                
                except TelegramRetryAfter as e:
                    if attempt == max_retries - 1:
                        raise
                    
                    logger.warning(
                        f"Flood control hit. Waiting {e.retry_after}s "
                        f"(attempt {attempt + 1}/{max_retries})"
                    )
                    await asyncio.sleep(e.retry_after)
                
                except TelegramAPIError as e:
                    if "Too Many Requests" in str(e):
                        if attempt == max_retries - 1:
                            raise
                        
                        wait_time = 2 ** attempt
                        logger.warning(f"Rate limit hit. Waiting {wait_time}s")
                        await asyncio.sleep(wait_time)
                    else:
                        raise
            
            raise Exception(f"Failed after {max_retries} retries")
        
        return wrapper
    return decorator


# ============================================
# 4. Safe Send Functions
# ============================================

@retry_on_flood(max_retries=3)
async def safe_send_message(
    bot: Bot,
    chat_id: int,
    text: str,
    **kwargs
):
    """
    Безопасная отправка сообщения с соблюдением лимитов
    
    Usage:
        await safe_send_message(bot, chat_id, "Hello")
    """
    # Глобальный лимит
    await global_limiter.acquire()
    
    # Per-chat лимит
    await chat_limiter.wait_if_needed(chat_id)
    
    return await bot.send_message(chat_id, text, **kwargs)


@retry_on_flood(max_retries=3)
async def safe_send_photo(
    bot: Bot,
    chat_id: int,
    photo: Any,
    **kwargs
):
    """Безопасная отправка фото"""
    await global_limiter.acquire()
    await chat_limiter.wait_if_needed(chat_id)
    
    return await bot.send_photo(chat_id, photo, **kwargs)


@retry_on_flood(max_retries=3)
async def safe_send_video(
    bot: Bot,
    chat_id: int,
    video: Any,
    **kwargs
):
    """Безопасная отправка видео"""
    await global_limiter.acquire()
    await chat_limiter.wait_if_needed(chat_id)
    
    return await bot.send_video(chat_id, video, **kwargs)


# ============================================
# 5. Message Queue
# ============================================

class MessageQueue:
    """
    Очередь сообщений с соблюдением лимитов
    
    Usage:
        queue = MessageQueue()
        await queue.start()
        
        await queue.send_message(bot, chat_id, "Hello")
    """
    
    def __init__(self, workers: int = 3):
        self.queue = asyncio.Queue()
        self.workers = workers
        self.running = False
    
    async def start(self):
        """Запустить обработчики"""
        self.running = True
        tasks = [
            asyncio.create_task(self._worker(i))
            for i in range(self.workers)
        ]
        await asyncio.gather(*tasks)
    
    async def stop(self):
        """Остановить обработчики"""
        self.running = False
        await self.queue.join()
    
    async def _worker(self, worker_id: int):
        """Обработчик очереди"""
        logger.info(f"Queue worker {worker_id} started")
        
        while self.running:
            try:
                # Получаем задачу (с таймаутом)
                task = await asyncio.wait_for(
                    self.queue.get(),
                    timeout=1.0
                )
                
                func, args, kwargs = task
                
                try:
                    await func(*args, **kwargs)
                except Exception as e:
                    logger.error(f"Error in queue: {e}")
                finally:
                    self.queue.task_done()
            
            except asyncio.TimeoutError:
                continue
    
    async def send_message(self, bot: Bot, chat_id: int, text: str, **kwargs):
        """Добавить сообщение в очередь"""
        await self.queue.put((
            safe_send_message,
            (bot, chat_id, text),
            kwargs
        ))
    
    async def send_photo(self, bot: Bot, chat_id: int, photo: Any, **kwargs):
        """Добавить фото в очередь"""
        await self.queue.put((
            safe_send_photo,
            (bot, chat_id, photo),
            kwargs
        ))


# ============================================
# 6. Bulk Sender (массовая рассылка)
# ============================================

async def bulk_send(
    bot: Bot,
    user_ids: list[int],
    text: str,
    delay: float = 0.05,
    **kwargs
):
    """
    Массовая рассылка с соблюдением лимитов
    
    Args:
        bot: Бот
        user_ids: Список ID пользователей
        text: Текст сообщения
        delay: Задержка между отправками (секунды)
        **kwargs: Дополнительные параметры для send_message
    
    Returns:
        (success_count, failed_count, failed_ids)
    """
    success = 0
    failed = 0
    failed_ids = []
    
    for user_id in user_ids:
        try:
            await safe_send_message(bot, user_id, text, **kwargs)
            success += 1
            
            # Задержка между отправками
            await asyncio.sleep(delay)
        
        except Exception as e:
            logger.error(f"Failed to send to {user_id}: {e}")
            failed += 1
            failed_ids.append(user_id)
    
    return success, failed, failed_ids


# ============================================
# 7. Split Long Text
# ============================================

def split_text(text: str, max_length: int = 4096) -> list[str]:
    """
    Разбить длинный текст на части
    
    Умная разбивка по предложениям
    """
    if len(text) <= max_length:
        return [text]
    
    chunks = []
    current_chunk = ""
    
    # Разбиваем по предложениям
    sentences = text.replace('\n', '. ').split('. ')
    
    for sentence in sentences:
        sentence = sentence.strip() + '. '
        
        if len(current_chunk) + len(sentence) <= max_length:
            current_chunk += sentence
        else:
            if current_chunk:
                chunks.append(current_chunk.strip())
            
            # Если одно предложение > max_length
            if len(sentence) > max_length:
                # Разбиваем по словам
                words = sentence.split()
                current_chunk = ""
                
                for word in words:
                    if len(current_chunk) + len(word) + 1 <= max_length:
                        current_chunk += word + " "
                    else:
                        chunks.append(current_chunk.strip())
                        current_chunk = word + " "
            else:
                current_chunk = sentence
    
    if current_chunk:
        chunks.append(current_chunk.strip())
    
    return chunks


async def send_long_message(bot: Bot, chat_id: int, text: str, **kwargs):
    """Отправить длинное сообщение (разбить если нужно)"""
    chunks = split_text(text)
    
    for chunk in chunks:
        await safe_send_message(bot, chat_id, chunk, **kwargs)
        await asyncio.sleep(0.5)  # Задержка между частями


# ============================================
# 8. Monitoring
# ============================================

class RateLimitMonitor:
    """Мониторинг rate limits"""
    
    def __init__(self):
        self.stats = {
            'total_requests': 0,
            'successful': 0,
            'failed': 0,
            'retries': 0,
            'flood_waits': 0,
        }
        self.start_time = time.time()
    
    def record_request(self, success: bool = True, retry: bool = False):
        """Записать запрос"""
        self.stats['total_requests'] += 1
        
        if success:
            self.stats['successful'] += 1
        else:
            self.stats['failed'] += 1
        
        if retry:
            self.stats['retries'] += 1
    
    def record_flood_wait(self):
        """Записать flood wait"""
        self.stats['flood_waits'] += 1
    
    def get_stats(self) -> dict:
        """Получить статистику"""
        uptime = time.time() - self.start_time
        
        return {
            **self.stats,
            'uptime_seconds': uptime,
            'requests_per_minute': self.stats['total_requests'] / (uptime / 60),
            'success_rate': (
                self.stats['successful'] / self.stats['total_requests'] * 100
                if self.stats['total_requests'] > 0 else 0
            ),
        }
    
    def print_stats(self):
        """Вывести статистику"""
        stats = self.get_stats()
        
        print("\n" + "="*50)
        print("Rate Limit Monitor Stats")
        print("="*50)
        print(f"Total requests: {stats['total_requests']}")
        print(f"Successful: {stats['successful']}")
        print(f"Failed: {stats['failed']}")
        print(f"Retries: {stats['retries']}")
        print(f"Flood waits: {stats['flood_waits']}")
        print(f"Uptime: {stats['uptime_seconds']:.0f}s")
        print(f"Requests/min: {stats['requests_per_minute']:.1f}")
        print(f"Success rate: {stats['success_rate']:.1f}%")
        print("="*50 + "\n")


# Глобальный монитор
monitor = RateLimitMonitor()


# ============================================
# Пример использования
# ============================================

async def example_usage():
    """Примеры использования"""
    from aiogram import Bot
    
    bot = Bot(token="YOUR_TOKEN")
    
    # 1. Простая отправка с защитой
    await safe_send_message(bot, chat_id=123, text="Hello!")
    
    # 2. Массовая рассылка
    user_ids = [111, 222, 333, 444, 555]
    success, failed, failed_ids = await bulk_send(
        bot, user_ids, "Привет всем!"
    )
    print(f"Успешно: {success}, Ошибок: {failed}")
    
    # 3. Очередь сообщений
    queue = MessageQueue(workers=3)
    
    # Запускаем в фоне
    asyncio.create_task(queue.start())
    
    # Добавляем в очередь
    for i in range(100):
        await queue.send_message(bot, 123, f"Сообщение {i}")
    
    # Ждём завершения
    await queue.stop()
    
    # 4. Длинное сообщение
    long_text = "a" * 10000
    await send_long_message(bot, 123, long_text)
    
    # 5. Статистика
    monitor.print_stats()


if __name__ == "__main__":
    asyncio.run(example_usage())
