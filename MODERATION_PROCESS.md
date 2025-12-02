# 🔍 Процесс модерации - Детальное объяснение

## 📱 Что видит модератор

### 1. Получение контента на модерацию

Когда бот парсит новый контент, модератор получает сообщение:

```
🔔 Новый контент на модерацию

📝 Заголовок: 10 трендов в криптовалютах 2025

📄 Описание:
В этом видео мы рассмотрим главные тренды 
криптовалютного рынка в 2025 году...

🔗 Ссылка: https://youtube.com/watch?v=abc123

📊 Источник: Crypto News Channel

[Фото/Видео прикреплено]

┌─────────────────────────────┐
│  ✅ Одобрить  │  ❌ Отклонить │
└─────────────────────────────┘
```

---

## 🎯 Сценарий 1: Одобрение контента

### Шаг 1: Модератор нажимает "✅ Одобрить"

```python
# handlers.py - process_approve()

@router.callback_query(F.data.startswith("approve:"))
async def process_approve(callback: CallbackQuery, session: AsyncSession):
    content_id = int(callback.data.split(":")[1])  # Достаём ID контента
    
    # Получаем контент из БД
    content = await ContentCRUD.get_by_id(session, content_id)
    
    # Получаем список тем группы
    topics = await TopicCRUD.get_all(session)
    
    # Показываем клавиатуру выбора темы
    await callback.message.edit_reply_markup(
        reply_markup=get_topics_keyboard(content_id, topics)
    )
```

### Шаг 2: Модератор видит список тем

```
📁 Технологии
📁 Новости
📁 Обзоры
📁 Криптовалюты
📁 Образование

⬅️ Назад
```

### Шаг 3: Модератор выбирает тему "Криптовалюты"

```python
# handlers.py - process_topic_selection()

@router.callback_query(F.data.startswith("topic:"))
async def process_topic_selection(callback: CallbackQuery, session: AsyncSession):
    parts = callback.data.split(":")
    content_id = int(parts[1])
    topic_id = int(parts[2])
    
    # 1. ОДОБРЯЕМ КОНТЕНТ В БД
    content = await ContentCRUD.approve(
        session=session,
        content_id=content_id,
        moderator_id=callback.from_user.id,
        topic_id=topic_id
    )
    
    # В БД обновляются поля:
    # - status = APPROVED
    # - topic_id = 4 (Криптовалюты)
    # - moderated_by = 123456789
    # - moderated_at = 2025-10-29 20:30:00
    
    # 2. ПУБЛИКУЕМ В КАНАЛ И ГРУППУ
    channel_msg_id, group_msg_id = await publish_to_channel_and_group(
        bot, 
        content
    )
    
    # 3. ОТМЕЧАЕМ КАК ОПУБЛИКОВАННОЕ
    await ContentCRUD.mark_published(
        session=session,
        content_id=content_id,
        channel_message_id=channel_msg_id,
        group_message_id=group_msg_id
    )
    
    # В БД обновляются:
    # - status = PUBLISHED
    # - channel_message_id = 12345
    # - group_message_id = 67890
    # - published_at = 2025-10-29 20:30:05
    
    # 4. УВЕДОМЛЯЕМ МОДЕРАТОРА
    await callback.message.edit_text(
        "✅ Контент одобрен и опубликован!\n\n"
        f"📝 {content.title}\n"
        f"📁 Тема: Криптовалюты"
    )
```

---

## ❌ Сценарий 2: Отклонение контента

### Модератор нажимает "❌ Отклонить"

```python
# handlers.py - process_reject()

@router.callback_query(F.data.startswith("reject:"))
async def process_reject(callback: CallbackQuery, session: AsyncSession):
    content_id = int(callback.data.split(":")[1])
    
    # ОТКЛОНЯЕМ КОНТЕНТ
    content = await ContentCRUD.reject(
        session=session,
        content_id=content_id,
        moderator_id=callback.from_user.id,
        reason="Отклонено модератором"
    )
    
    # В БД обновляются:
    # - status = REJECTED
    # - moderated_by = 123456789
    # - moderated_at = 2025-10-29 20:30:00
    # - rejection_reason = "Отклонено модератором"
    
    await callback.message.edit_text(
        f"❌ Контент отклонён\n\n"
        f"📝 {content.title}"
    )
```

---

## 📤 Что происходит при публикации

### Шаг 1: Публикация в ГРУППУ (в тему)

```python
# publisher.py - publish_to_group()

async def publish_to_group(bot: Bot, content: Content) -> int:
    # Формируем текст
    text = f"<b>{content.title}</b>\n\n"
    text += f"{content.description}\n\n"
    text += f"🔗 <a href='{content.url}'>Перейти к источнику</a>"
    
    # Публикуем В КОНКРЕТНУЮ ТЕМУ ГРУППЫ
    message = await bot.send_photo(
        chat_id=settings.GROUP_ID,              # -1001234567890
        photo=content.media_url,                # Фото/видео
        caption=text,
        message_thread_id=content.topic.telegram_topic_id,  # ID темы!
    )
    
    return message.message_id  # Возвращаем ID сообщения
```

Результат в группе:
```
Группа "Crypto Community"
├── 📁 Общая тема
├── 📁 Технологии
├── 📁 Новости
└── 📁 Криптовалюты ← СЮДА ПУБЛИКУЕТСЯ
    └── [Новое сообщение]
        10 трендов в криптовалютах 2025
        
        [Фото]
        
        В этом видео мы рассмотрим...
        
        🔗 Перейти к источнику
```

### Шаг 2: Публикация в КАНАЛ (с кнопкой)

```python
# publisher.py - publish_to_channel()

async def publish_to_channel(bot: Bot, content: Content, group_message_id: int):
    # Формируем ссылку на обсуждение в группе
    group_id = settings.GROUP_ID.replace("-100", "")  # 1234567890
    
    # Ссылка: https://t.me/c/1234567890/67890?thread=5
    # где 67890 - ID сообщения, 5 - ID темы
    discussion_url = f"https://t.me/c/{group_id}/{group_message_id}?thread={content.topic.telegram_topic_id}"
    
    # Создаём кнопку
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Обсудить", url=discussion_url)]
    ])
    
    # Публикуем в канал
    message = await bot.send_photo(
        chat_id=settings.CHANNEL_ID,  # @crypto_news_channel
        photo=content.media_url,
        caption=text,
        reply_markup=keyboard  # ← КНОПКА!
    )
    
    return message.message_id
```

Результат в канале:
```
Канал @crypto_news_channel

[Фото]

10 трендов в криптовалютах 2025

В этом видео мы рассмотрим главные 
тренды криптовалютного рынка...

🔗 Перейти к источнику

┌─────────────┐
│ 💬 Обсудить │  ← КНОПКА ВЕДЁТ В ТЕМУ ГРУППЫ
└─────────────┘
```

---

## 🗄️ Что сохраняется в базе данных

### Таблица `contents`

```sql
id: 42
source_id: 5
topic_id: 4
title: "10 трендов в криптовалютах 2025"
description: "В этом видео мы рассмотрим..."
url: "https://youtube.com/watch?v=abc123"
media_url: "https://i.ytimg.com/vi/abc123/maxresdefault.jpg"
media_type: "photo"

-- Статус контента
status: "PUBLISHED"  -- PENDING → APPROVED → PUBLISHED

-- Модерация
moderation_message_id: 54321
moderated_by: 123456789  -- Telegram ID модератора
moderated_at: 2025-10-29 20:30:00
rejection_reason: NULL

-- Публикация
channel_message_id: 12345
group_message_id: 67890
published_at: 2025-10-29 20:30:05

-- Даты
parsed_at: 2025-10-29 20:00:00
created_at: 2025-10-29 20:00:00
```

---

## 🔄 Жизненный цикл статуса

```python
class ContentStatus(str, Enum):
    PENDING = "pending"      # ← Только спарсили
    APPROVED = "approved"    # ← Модератор одобрил
    REJECTED = "rejected"    # ← Модератор отклонил
    PUBLISHED = "published"  # ← Опубликовано в канал/группу
```

### Переходы статусов:

```
PENDING
  ├─→ APPROVED → PUBLISHED  (одобрено → опубликовано)
  └─→ REJECTED               (отклонено)

⚠️ Из REJECTED статус не меняется (финальный)
⚠️ Из PUBLISHED статус не меняется (финальный)
```

---

## 👥 Множественные модераторы

### Что если модераторов несколько?

```python
# config.py
MODERATOR_IDS = "111222333,444555666,777888999"
```

### Отправка всем модераторам:

```python
# moderation.py - send_for_moderation()

for moderator_id in settings.moderator_ids_list:
    try:
        await bot.send_photo(
            chat_id=moderator_id,  # Каждому модератору
            photo=content.media_url,
            caption=text,
            reply_markup=keyboard
        )
    except Exception as e:
        logger.error(f"Ошибка отправки модератору {moderator_id}: {e}")
        continue
```

### Кто первый, тот и одобрил:

```python
# Если модератор А нажал "✅ Одобрить"
content.status = "APPROVED"
content.moderated_by = 111222333  # ID модератора А

# Если модератор Б потом попытается одобрить
if content.status != "PENDING":
    await callback.answer("Контент уже обработан!", show_alert=True)
    return
```

---

## 🎨 Кастомизация модерации

### Добавить причину отклонения:

```python
@router.callback_query(F.data.startswith("reject:"))
async def process_reject(callback: CallbackQuery, state: FSMContext):
    content_id = int(callback.data.split(":")[1])
    
    # Сохраняем ID в состояние
    await state.update_data(content_id=content_id)
    
    # Просим ввести причину
    await callback.message.answer(
        "❓ Укажите причину отклонения:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Низкое качество", callback_data="reason:quality")],
            [InlineKeyboardButton(text="Неподходящий контент", callback_data="reason:content")],
            [InlineKeyboardButton(text="Дубликат", callback_data="reason:duplicate")],
            [InlineKeyboardButton(text="Другое (написать)", callback_data="reason:custom")],
        ])
    )

@router.callback_query(F.data.startswith("reason:"))
async def process_rejection_reason(callback: CallbackQuery, state: FSMContext):
    reason = callback.data.split(":")[1]
    data = await state.get_data()
    
    await ContentCRUD.reject(
        session=session,
        content_id=data['content_id'],
        moderator_id=callback.from_user.id,
        reason=f"Причина: {reason}"
    )
```

### Добавить предпросмотр перед публикацией:

```python
@router.callback_query(F.data.startswith("topic:"))
async def process_topic_selection(callback: CallbackQuery):
    # ... одобряем ...
    
    # Показываем предпросмотр
    preview_text = f"""
✅ Контент будет опубликован:

📝 {content.title}
📁 Тема: {content.topic.name}
📢 Канал: {settings.CHANNEL_ID}
👥 Группа: {settings.GROUP_ID}

Подтвердить публикацию?
    """
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Опубликовать", callback_data=f"confirm_publish:{content.id}")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data=f"cancel_publish:{content.id}")],
    ])
    
    await callback.message.edit_text(preview_text, reply_markup=keyboard)
```

### Уведомления о модерации:

```python
# После публикации уведомить всех модераторов
for mod_id in settings.moderator_ids_list:
    await bot.send_message(
        chat_id=mod_id,
        text=f"✅ Модератор @{callback.from_user.username} опубликовал:\n"
             f"📝 {content.title}\n"
             f"📁 {content.topic.name}"
    )
```

---

## 📊 Статистика модерации

### Добавь команду /stats:

```python
@router.message(Command("stats"))
async def cmd_stats(message: Message, session: AsyncSession):
    # Подсчитываем статистику
    total = await session.execute(
        select(func.count(Content.id))
    )
    
    approved = await session.execute(
        select(func.count(Content.id))
        .where(Content.status == ContentStatus.APPROVED)
    )
    
    rejected = await session.execute(
        select(func.count(Content.id))
        .where(Content.status == ContentStatus.REJECTED)
    )
    
    pending = await session.execute(
        select(func.count(Content.id))
        .where(Content.status == ContentStatus.PENDING)
    )
    
    text = f"""
📊 <b>Статистика модерации</b>

📥 Всего контента: {total.scalar()}
⏳ На модерации: {pending.scalar()}
✅ Одобрено: {approved.scalar()}
❌ Отклонено: {rejected.scalar()}

Процент одобрения: {(approved.scalar() / total.scalar() * 100):.1f}%
    """
    
    await message.answer(text, parse_mode='HTML')
```

---

## 🚨 Обработка ошибок

### Что если публикация провалилась?

```python
try:
    channel_msg_id, group_msg_id = await publish_to_channel_and_group(bot, content)
    
except Exception as e:
    logger.error(f"Ошибка публикации: {e}")
    
    # Откатываем статус
    await ContentCRUD.update_status(
        session=session,
        content_id=content.id,
        status=ContentStatus.APPROVED  # Вернуть в одобренные
    )
    
    # Уведомляем модератора
    await callback.answer(
        "❌ Ошибка при публикации! Проверьте права бота.",
        show_alert=True
    )
```

---

## 🔐 Проверка прав модератора

```python
def is_moderator(user_id: int) -> bool:
    return user_id in settings.moderator_ids_list

@router.callback_query(F.data.startswith("approve:"))
async def process_approve(callback: CallbackQuery):
    # Проверяем права
    if not is_moderator(callback.from_user.id):
        await callback.answer(
            "❌ У вас нет прав модератора!",
            show_alert=True
        )
        return
    
    # Продолжаем обработку...
```

---

## 🎯 Расширенные возможности

### 1. Отложенная публикация:

```python
# Модератор выбирает время публикации
await bot.send_message(
    text="⏰ Когда опубликовать?\n"
         "1️⃣ Сейчас\n"
         "2️⃣ Через 1 час\n"
         "3️⃣ Завтра в 10:00"
)

# Сохраняем в БД scheduled_time
# Планировщик проверяет и публикует
```

### 2. Пакетная модерация:

```python
# Показать несколько контентов сразу
# Модератор выбирает несколько чекбоксами
# Одобрить все разом
```

### 3. AI предмодерация:

```python
# Перед отправкой модератору проверить:
# - Наличие мата (OpenAI Moderation API)
# - Качество контента (sentiment analysis)
# - Дубликаты (хэши)

if ai_score < 0.5:
    # Автоматически отклонить
    await ContentCRUD.reject(reason="AI: низкое качество")
else:
    # Отправить модератору
    await send_for_moderation(bot, content)
```

---

## 📝 Резюме процесса модерации

```
1. Парсер находит контент → сохраняет PENDING
                              ↓
2. Бот отправляет модераторам → показывает кнопки
                              ↓
3. Модератор нажимает ✅      → показывает темы
                              ↓
4. Модератор выбирает тему    → одобряет APPROVED
                              ↓
5. Бот публикует в группу     → сохраняет group_message_id
                              ↓
6. Бот публикует в канал      → ссылка на группу
                              ↓
7. Статус меняется PUBLISHED  → процесс завершён ✅
```

Отклонение:
```
Модератор нажимает ❌ → статус REJECTED → конец
```

---

Всё понятно? Что-то разобрать подробнее? 😊
