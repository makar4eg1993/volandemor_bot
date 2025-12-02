# 🚫 Ограничения Telegram Bot API

## 📋 Оглавление
1. [Rate Limits (Частота запросов)](#rate-limits)
2. [Размеры файлов и медиа](#размеры-файлов)
3. [Текстовые ограничения](#текстовые-ограничения)
4. [Группы и каналы](#группы-и-каналы)
5. [Боты](#боты)
6. [Темы (Topics)](#темы-topics)
7. [Webhook](#webhook)
8. [Как обойти ограничения](#как-обойти-ограничения)

---

## ⚡ Rate Limits (Частота запросов)

### 🔴 КРИТИЧЕСКИЕ ЛИМИТЫ

#### 1. Глобальный лимит бота
```
30 сообщений в секунду на всех пользователей
```

**Что это значит:**
- Твой бот может отправить максимум 30 сообщений/сек ВСЕГО
- Это суммарно на всех пользователей
- При превышении: `429 Too Many Requests`

**Пример:**
```python
# ❌ ПЛОХО - упрёшься в лимит
for user_id in users:  # 1000 пользователей
    await bot.send_message(user_id, "Привет")
    # Отправит только 30/сек → займёт 33 секунды

# ✅ ХОРОШО - с задержкой
for user_id in users:
    await bot.send_message(user_id, "Привет")
    await asyncio.sleep(0.04)  # 25 сообщений/сек (безопасно)
```

#### 2. Лимит на один чат
```
20 сообщений в минуту в ОДИН чат/группу/канал
```

**Что это значит:**
- Можешь отправить максимум 20 сообщений за минуту в ОДИН чат
- При превышении: `429 Too Many Requests`
- Telegram банит на N секунд

**Пример:**
```python
# ❌ ПЛОХО - забанят
for i in range(30):
    await bot.send_message(chat_id, f"Сообщение {i}")
    # После 20-го получишь 429 ошибку

# ✅ ХОРОШО - с задержкой
for i in range(30):
    await bot.send_message(chat_id, f"Сообщение {i}")
    await asyncio.sleep(3)  # 20 сообщений/мин = 1 сообщение/3сек
```

#### 3. Лимит на группу (особый случай)
```
1 сообщение в секунду в ОДНУ группу (не официальный, но существует)
```

**Примечание:** Это неофициальный лимит, но многие боты его встречают.

#### 4. Flood Wait
```
Если превысил лимиты → бан на X секунд
X может быть от 10 секунд до нескольких часов
```

**Пример ошибки:**
```python
aiogram.exceptions.TelegramRetryAfter: 
Flood control exceeded. Retry in 65 seconds
```

---

## 📦 Размеры файлов и медиа

### Отправка файлов

| Тип файла | Максимальный размер |
|-----------|---------------------|
| **Фото** | 10 MB |
| **Видео** | 50 MB |
| **Аудио** | 50 MB |
| **Документ** | 50 MB |
| **Голосовое** | 50 MB |
| **Видеосообщение** | 50 MB |

### Через Bot API Upload

```
Максимум: 50 MB на файл
```

### Через URL (рекомендуется для больших файлов)

```python
# ❌ ПЛОХО - загружать файл на сервер, потом отправлять
with open('video.mp4', 'rb') as video:
    await bot.send_video(chat_id, video)  # Если > 50MB → ошибка

# ✅ ХОРОШО - отправить по URL
await bot.send_video(
    chat_id, 
    video='https://example.com/video.mp4'  # Telegram сам скачает
)
```

### Download файлов из Telegram

```
Максимум: 20 MB через getFile API
```

**Обход:** Используй MTProto API (не Bot API) для файлов > 20MB

---

## 📝 Текстовые ограничения

### Длина сообщений

| Тип | Максимум |
|-----|----------|
| **Обычное сообщение** | 4096 символов |
| **Caption (подпись к медиа)** | 1024 символа |
| **Inline query result** | 512 символов |
| **Callback data** | 64 байта |

**Пример:**
```python
# ❌ ПЛОХО - текст > 4096
long_text = "a" * 5000
await bot.send_message(chat_id, long_text)  # Ошибка!

# ✅ ХОРОШО - разбить на части
def split_text(text, max_length=4096):
    return [text[i:i+max_length] for i in range(0, len(text), max_length)]

for chunk in split_text(long_text):
    await bot.send_message(chat_id, chunk)
```

### Количество entities (форматирование)

```
Максимум: 100 entities в одном сообщении
```

**Entity** = жирный текст, ссылка, код и т.д.

```python
# ❌ ПЛОХО - слишком много форматирования
text = ""
for i in range(150):
    text += f"<b>Текст {i}</b> "  # 150 entities
await bot.send_message(chat_id, text, parse_mode='HTML')  # Ошибка!

# ✅ ХОРОШО - ограничить форматирование
text = ""
for i in range(80):  # < 100
    text += f"<b>Текст {i}</b> "
```

### Inline кнопки

```
Максимум: 8 кнопок в ряду
Максимум: 100 кнопок всего
```

```python
# ❌ ПЛОХО
keyboard = []
for i in range(150):  # Слишком много
    keyboard.append([InlineKeyboardButton(text=f"Btn {i}", callback_data=str(i))])

# ✅ ХОРОШО
keyboard = []
for i in range(90):  # < 100
    keyboard.append([InlineKeyboardButton(text=f"Btn {i}", callback_data=str(i))])
```

---

## 👥 Группы и каналы

### Участники

| Тип | Максимум |
|-----|----------|
| **Обычная группа** | 200 участников |
| **Супергруппа** | 200,000 участников |
| **Канал** | Неограниченно (миллионы) |

### Администраторы

```
Максимум: 50 администраторов в группе/канале
```

### Темы (Topics)

```
Максимум: Не документировано официально
Практически: ~100-200 тем работают нормально
```

**Примечание:** Telegram не публикует точный лимит для тем.

### Пины

```
Максимум: 1 закрепленное сообщение в обычной группе
Максимум: Неограниченно в супергруппе (но показываются только последние)
```

---

## 🤖 Боты

### Username бота

```
Длина: 5-32 символа
Должен заканчиваться на "bot"
Пример: crypto_news_bot
```

### Команды

```
Максимум: 100 команд у бота
Длина команды: 1-32 символа
```

### setMyCommands

```
Можно установить разные команды для разных:
- Языков
- Типов чатов (приват, группа)
- Конкретных чатов
```

### Inline режим

```
Максимум результатов: 50 за запрос
```

### Webhook

```
Максимум подключений: 1 webhook URL на бота
Порт: 443, 80, 88, 8443
Обязательно: HTTPS (не HTTP!)
```

---

## 📂 Темы (Topics) - Специфичные лимиты

### Для твоего проекта ВАЖНО:

```
Максимум тем: ~100-200 (неофициально)
Название темы: до 128 символов
Иконка темы: эмодзи или пользовательская

Публикация в тему:
- message_thread_id обязателен
- Права бота: "Manage topics"
```

**Пример:**
```python
# Публикация в тему
await bot.send_message(
    chat_id=-1001234567890,
    text="Привет",
    message_thread_id=5  # ID темы!
)
```

---

## 🌐 Webhook специфичные лимиты

### Размер запроса

```
Максимум: 10 MB на один update
```

### Timeout

```
Telegram ждёт ответ: 60 секунд
Если дольше → повторит запрос
```

### Retries

```
Если webhook не отвечает:
- Telegram повторяет запрос до 8 раз
- С экспоненциальной задержкой
```

**Важно:** Обрабатывай updates быстро (<10 сек)

---

## 💾 База данных и хранение

### Bot API сервер

```
Файлы на Bot API сервере хранятся ограниченное время
Рекомендуется скачивать важные файлы сразу
```

### getFile

```
Максимум: 20 MB можно скачать через getFile
Для больших файлов: используй MTProto
```

---

## 🚨 Когда упрёшься в лимиты в твоём проекте

### Сценарий 1: Массовая рассылка модераторам

```python
# Проблема: 10 модераторов × 10 постов/мин = 100 сообщений/мин
# Лимит: 30 сообщений/сек = 1800 сообщений/мин

# ✅ Не упрёшься - всё ОК
```

### Сценарий 2: Публикация в канал

```python
# Проблема: 30 постов за минуту в один канал
# Лимит: 20 сообщений/мин в один чат

# ❌ УПРЁШЬСЯ!

# Решение: Очередь публикации
async def publish_queue():
    for content in pending_contents:
        await publish(content)
        await asyncio.sleep(3)  # 20 постов/мин
```

### Сценарий 3: Много источников

```python
# Проблема: 100 источников × 5 постов = 500 постов
# Парсинг каждые 30 мин = 500 постов / 30 мин = ~17 постов/мин

# ✅ Не упрёшься - всё ОК
```

### Сценарий 4: Создание 200 тем

```python
# Проблема: Создать 200 тем в группе
# Лимит: ~100-200 тем (неофициально)

# ⚠️ МОЖЕТ УПЕРЕТЬСЯ

# Решение: Группировать контент логически
# Вместо 200 тем → 20 широких тем
```

---

## 🛡️ Как обойти ограничения

### 1. Rate Limiting (защита от flood)

```python
from asyncio import Semaphore, sleep

# Глобальный семафор
rate_limiter = Semaphore(25)  # 25 сообщений/сек

async def send_with_rate_limit(bot, chat_id, text):
    async with rate_limiter:
        await bot.send_message(chat_id, text)
        await sleep(0.04)  # 40ms задержка
```

### 2. Retry при 429 ошибке

```python
from aiogram.exceptions import TelegramRetryAfter

async def send_with_retry(bot, chat_id, text, max_retries=3):
    for attempt in range(max_retries):
        try:
            return await bot.send_message(chat_id, text)
        except TelegramRetryAfter as e:
            logger.warning(f"Flood wait {e.retry_after}s")
            await asyncio.sleep(e.retry_after)
        except Exception as e:
            logger.error(f"Error: {e}")
            if attempt == max_retries - 1:
                raise
            await asyncio.sleep(2 ** attempt)
```

### 3. Очередь сообщений

```python
from asyncio import Queue

message_queue = Queue()

async def queue_worker(bot):
    """Обработчик очереди с соблюдением лимитов"""
    while True:
        chat_id, text = await message_queue.get()
        try:
            await bot.send_message(chat_id, text)
            await asyncio.sleep(0.05)  # 20 сообщений/сек
        except Exception as e:
            logger.error(f"Error: {e}")
        finally:
            message_queue.task_done()

# Добавление в очередь
await message_queue.put((chat_id, text))
```

### 4. Батчинг (группировка)

```python
# Вместо отправки 100 сообщений
# Группируй в один альбом/карусель

media_group = [
    InputMediaPhoto(media=url1, caption="Пост 1"),
    InputMediaPhoto(media=url2, caption="Пост 2"),
    InputMediaPhoto(media=url3, caption="Пост 3"),
]

await bot.send_media_group(chat_id, media_group)
# Считается как 1 запрос вместо 3!
```

### 5. Кэширование file_id

```python
# ❌ ПЛОХО - загружать файл каждый раз
for user in users:
    await bot.send_photo(user, photo=open('image.jpg', 'rb'))

# ✅ ХОРОШО - использовать file_id
message = await bot.send_photo(first_user, photo=open('image.jpg', 'rb'))
file_id = message.photo[-1].file_id

for user in users:
    await bot.send_photo(user, photo=file_id)  # Мгновенно!
```

### 6. Разбиение длинных текстов

```python
def smart_split(text, max_length=4096):
    """Разбить текст по предложениям"""
    if len(text) <= max_length:
        return [text]
    
    sentences = text.split('. ')
    chunks = []
    current_chunk = ""
    
    for sentence in sentences:
        if len(current_chunk) + len(sentence) < max_length:
            current_chunk += sentence + ". "
        else:
            chunks.append(current_chunk.strip())
            current_chunk = sentence + ". "
    
    if current_chunk:
        chunks.append(current_chunk.strip())
    
    return chunks
```

---

## ⚠️ Специфичные проблемы для твоего проекта

### Проблема 1: Спам в канал

```
Симптом: Публикуешь 50 постов за 2 минуты
Лимит: 20 сообщений/мин в канал
Результат: 429 Too Many Requests

Решение:
- Очередь публикации
- Публиковать максимум 15-18 постов/мин
- Остальное в очередь
```

### Проблема 2: Много модераторов

```
Симптом: 20 модераторов × 10 постов/мин = 200 сообщений/мин
Лимит: 30 сообщений/сек = 1800/мин
Результат: Всё ОК ✅

Но если 100 модераторов:
100 × 10 = 1000 сообщений/мин = OK ✅
Но если шлёшь с задержкой 0 → может словить флуд
```

### Проблема 3: Парсинг + отправка

```
Симптом: Спарсил 100 постов → отправил всем сразу
Результат: Flood control

Решение:
1. Парсить → сохранить в БД
2. Отправлять модераторам порционно (по 20/мин)
3. Публиковать в канал порционно (по 15/мин)
```

### Проблема 4: Большие видео

```
Симптом: Видео с YouTube > 50MB
Лимит: 50 MB на файл
Результат: Не отправить

Решение:
1. Отправлять ссылку на видео (не сам файл)
2. Отправлять thumbnail (превью)
3. Кнопка "Смотреть на YouTube"
```

---

## 📊 Рекомендации для масштабирования

### Малый проект (1-5 ботов)
```
✅ Polling
✅ SQLite
✅ Без очередей
✅ Простые retry
```

### Средний проект (5-20 ботов)
```
✅ Webhook
✅ PostgreSQL
✅ Простая очередь (asyncio.Queue)
✅ Rate limiting
```

### Большой проект (20+ ботов)
```
✅ Webhook
✅ PostgreSQL + Redis
✅ Celery/RQ для очередей
✅ Продвинутый rate limiting
✅ Мониторинг (Prometheus)
```

---

## 🔍 Мониторинг лимитов

```python
import time
from collections import deque

class RateLimitMonitor:
    def __init__(self, window=60):
        self.window = window  # секунд
        self.requests = deque()
    
    def add_request(self):
        now = time.time()
        self.requests.append(now)
        
        # Удаляем старые
        while self.requests and self.requests[0] < now - self.window:
            self.requests.popleft()
    
    def get_rate(self):
        """Запросов в минуту"""
        return len(self.requests)
    
    def can_send(self, limit=20):
        """Можно ли отправить?"""
        return self.get_rate() < limit

# Использование
monitor = RateLimitMonitor()

async def safe_send(bot, chat_id, text):
    if not monitor.can_send(limit=18):  # Безопасный лимит
        await asyncio.sleep(3)
    
    monitor.add_request()
    await bot.send_message(chat_id, text)
```

---

## 🎯 Итоги для твоего проекта

### ✅ Скорее всего НЕ упрёшься в:
- Глобальный лимит (30 сообщений/сек) - слишком много для начала
- Размер файлов - отправляешь ссылки, а не сами файлы
- Количество участников - обычные группы/каналы

### ⚠️ Может упереться в:
- **20 сообщений/мин в канал** - если много контента
- **Количество тем** - если создашь 200+ тем
- **Flood control** - если отправляешь без задержек

### ✅ Решение:
1. Добавь очередь публикации
2. Публикуй максимум 15-18 постов/мин
3. Используй retry при 429
4. Не создавай больше 50-100 тем

---

## 📚 Официальная документация

- [Bot API Limits](https://core.telegram.org/bots/faq#broadcasting-to-users)
- [API Methods](https://core.telegram.org/bots/api)
- [MTProto для больших файлов](https://core.telegram.org/api/files)

---

**Главное:** Начни с простого, добавляй защиту от лимитов постепенно! 🚀
