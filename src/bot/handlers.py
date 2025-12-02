import os
import sys
from pathlib import Path

# Добавляем корень проекта в PYTHONPATH
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from src.database.connection import AsyncSessionLocal
from src.database.models import SourceType, ContentStatus
from src.database.crud import SourceCRUD, ContentCRUD, TopicCRUD
from src.utils.logger import logger
from config.config import settings


def find_video_file(video_path: str) -> tuple[bool, str]:
    """
    Поиск видео файла по разным вариантам пути

    Returns:
        (найден ли файл, абсолютный путь к файлу)
    """
    if not video_path:
        return False, ""

    import os

    # Варианты путей для проверки
    paths_to_try = [
        video_path,  # Как есть
        video_path[4:] if video_path.startswith('src/') else video_path,  # Без src/
        os.path.join('..', video_path[4:] if video_path.startswith('src/') else video_path),  # Из родительской
        os.path.join('src', video_path[4:] if video_path.startswith('src/') else video_path),  # Добавить src/
    ]

    for path in paths_to_try:
        if os.path.exists(path):
            abs_path = os.path.abspath(path)
            logger.info(f"✅ Файл найден: {abs_path}")
            return True, abs_path

    logger.error(f"❌ Файл не найден, пробовали:")
    for path in paths_to_try:
        logger.error(f"   - {path}")

    return False, ""

router = Router()


# ============================================================================
# FSM States
# ============================================================================

class AddSourceStates(StatesGroup):
    """Состояния для добавления источника"""
    waiting_for_type = State()
    waiting_for_url = State()
    waiting_for_name = State()
    waiting_for_keywords = State()


class AddTopicStates(StatesGroup):
    """Состояния для добавления темы"""
    waiting_for_name = State()
    waiting_for_telegram_id = State()


class EditDescriptionStates(StatesGroup):
    """Состояния для редактирования описания"""
    waiting_for_description = State()


# ============================================================================
# Основные команды
# ============================================================================

@router.message(Command("start"))
async def cmd_start(message: Message):
    """Обработка команды /start"""

    # Проверка прав модератора
    if message.from_user.id not in settings.moderator_ids_list:
        await message.answer(
            "👋 Привет! Это бот для модерации контента.\n\n"
            "❌ У вас нет прав для использования этого бота."
        )
        return

    await message.answer(
        "👋 <b>Добро пожаловать!</b>\n\n"
        "🤖 Бот для автоматического парсинга и модерации контента.\n\n"
        "📋 <b>Доступные команды:</b>\n\n"
        "<b>Источники:</b>\n"
        "/add_source - Добавить источник\n"
        "/sources - Список источников\n\n"
        "<b>Темы:</b>\n"
        "/add_topic - Добавить тему\n"
        "/topics - Список тем\n\n"
        "<b>Контент:</b>\n"
        "/pending - Контент на модерации\n\n"
        "/help - Справка"
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Обработка команды /help"""

    await message.answer(
        "📖 <b>Справка по командам</b>\n\n"
        
        "<b>Управление источниками:</b>\n"
        "/add_source - Добавить новый источник (YouTube, Instagram, TikTok)\n"
        "/sources - Показать все источники и управлять ими\n\n"
        
        "<b>Управление темами:</b>\n"
        "/add_topic - Добавить новую тему вручную\n"
        "/topics - Список всех тем\n\n"
        
        "<b>Модерация контента:</b>\n"
        "/pending - Показать контент, ожидающий модерации\n\n"
        
        "<b>Процесс работы:</b>\n"
        "1. Добавьте источники контента\n"
        "2. Создайте темы в группе (добавляются автоматически)\n"
        "3. Бот автоматически парсит контент\n"
        "4. Модерируйте полученный контент\n"
        "5. Публикуйте в канал и группу\n\n"
        
        "❓ Если нужна помощь - напишите разработчику"
    )


# ============================================================================
# Источники
# ============================================================================

@router.message(Command("add_source"))
async def cmd_add_source(message: Message, state: FSMContext):
    """Начало добавления источника"""

    # Проверка прав модератора
    if message.from_user.id not in settings.moderator_ids_list:
        await message.answer("❌ Доступно только модераторам")
        return

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📺 YouTube", callback_data="source_type:youtube")],
        [InlineKeyboardButton(text="📷 Instagram", callback_data="source_type:instagram")],
        [InlineKeyboardButton(text="🎵 TikTok", callback_data="source_type:tiktok")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="source_type:cancel")]
    ])

    await message.answer(
        "📝 <b>Добавление источника</b>\n\n"
        "Выберите тип источника:",
        reply_markup=keyboard
    )

    await state.set_state(AddSourceStates.waiting_for_type)


@router.callback_query(F.data.startswith("source_type:"))
async def process_source_type(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора типа источника"""

    source_type = callback.data.split(":")[1]

    if source_type == "cancel":
        await state.clear()
        await callback.message.edit_text("❌ Отменено")
        await callback.answer()
        return

    await state.update_data(type=source_type)

    if source_type == "youtube":
        example = "https://www.youtube.com/@channelname"
        description = "YouTube канала"
    elif source_type == "instagram":
        example = "https://www.instagram.com/username"
        description = "Instagram профиля"
    elif source_type == "tiktok":
        example = "https://www.tiktok.com/@username"
        description = "TikTok профиля"
    else:
        await callback.message.edit_text("❌ Неизвестный тип источника")
        await state.clear()
        await callback.answer()
        return

    await callback.message.edit_text(
        f"📝 Введите URL {description}:\n\n"
        f"Например: <code>{example}</code>"
    )

    await state.set_state(AddSourceStates.waiting_for_url)
    await callback.answer()


@router.message(AddSourceStates.waiting_for_url)
async def process_source_url(message: Message, state: FSMContext):
    """Обработка URL источника"""

    url = message.text.strip()

    # Базовая валидация URL
    if not url.startswith("http"):
        await message.answer("❌ URL должен начинаться с http:// или https://")
        return

    # Проверка на дубликаты
    async with AsyncSessionLocal() as session:
        existing = await SourceCRUD.get_by_url(session, url)
        if existing:
            await message.answer(
                f"❌ Этот источник уже добавлен!\n\n"
                f"📝 {existing.name}\n"
                f"🔗 {existing.url}"
            )
            await state.clear()
            return

    await state.update_data(url=url)

    await message.answer(
        "📝 Введите название источника:\n\n"
        "Например: <code>Канал про технологии</code>"
    )

    await state.set_state(AddSourceStates.waiting_for_name)


@router.message(AddSourceStates.waiting_for_name)
async def process_source_name(message: Message, state: FSMContext):
    """Обработка названия источника"""

    name = message.text.strip()

    if len(name) < 3:
        await message.answer("❌ Название должно содержать минимум 3 символа")
        return

    await state.update_data(name=name)

    # Спрашиваем про ключевые слова с возможностью пропустить
    await message.answer(
        "📝 Хотите добавить фильтр по ключевым словам?\n\n"
        "🔹 Если ДА - введите ключевые слова через запятую:\n"
        "   Например: <code>обзор, новости, технологии</code>\n\n"
        "🔹 Если НЕТ (парсить ВСЁ) - отправьте:\n"
        "   <code>-</code>"
    )

    await state.set_state(AddSourceStates.waiting_for_keywords)


@router.message(AddSourceStates.waiting_for_keywords)
async def process_source_keywords(message: Message, state: FSMContext):
    """Обработка ключевых слов"""

    keywords_input = message.text.strip()

    # Если пользователь ввёл "-", то ключевых слов нет
    keywords = None if keywords_input == "-" else keywords_input

    await state.update_data(keywords=keywords)

    # Получаем все данные
    data = await state.get_data()

    # Сохраняем в БД
    try:
        async with AsyncSessionLocal() as session:
            source = await SourceCRUD.create(
                session=session,
                name=data['name'],
                type=data['type'],
                url=data['url'],
                keywords=keywords
            )

            await message.answer(
                f"✅ <b>Источник добавлен!</b>\n\n"
                f"📝 Название: {source.name}\n"
                f"🔗 URL: {source.url}\n"
                f"📁 Тип: {source.type.value}\n"
                f"🔑 Ключевые слова: {source.keywords or 'Нет (парсится всё)'}\n\n"
                f"⏳ Парсинг начнётся автоматически"
            )

            logger.info(f"Добавлен новый источник: {source.name} ({source.url})")

    except Exception as e:
        logger.error(f"Ошибка добавления источника: {e}")
        await message.answer(f"❌ Ошибка: {e}")

    await state.clear()


@router.message(Command("sources"))
async def cmd_sources(message: Message):
    """Список источников"""

    # Проверка прав модератора
    if message.from_user.id not in settings.moderator_ids_list:
        await message.answer("❌ Доступно только модераторам")
        return

    async with AsyncSessionLocal() as session:
        sources = await SourceCRUD.get_all(session)

        if not sources:
            await message.answer(
                "📝 У вас пока нет источников\n\n"
                "Добавьте первый источник: /add_source"
            )
            return

        text = "📋 <b>Список источников:</b>\n\n"

        for source in sources:
            status = "✅" if source.is_active else "❌"
            keywords_text = f"\n🔑 Фильтры: {source.keywords}" if source.keywords else ""

            text += (
                f"{status} <b>{source.name}</b>\n"
                f"🔗 {source.url}\n"
                f"📁 Тип: {source.type.value}"
                f"{keywords_text}\n"
                f"🆔 ID: {source.id}\n\n"
            )

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="➕ Добавить источник", callback_data="add_source")],
            [InlineKeyboardButton(text="🗑 Удалить источник", callback_data="delete_source")]
        ])

        await message.answer(text, reply_markup=keyboard)


@router.callback_query(F.data == "add_source")
async def callback_add_source(callback: CallbackQuery, state: FSMContext):
    """Обработка кнопки 'Добавить источник'"""
    await callback.answer()

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📺 YouTube", callback_data="source_type:youtube")],
        [InlineKeyboardButton(text="📷 Instagram", callback_data="source_type:instagram")],
        [InlineKeyboardButton(text="🎵 TikTok", callback_data="source_type:tiktok")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="source_type:cancel")]
    ])

    await callback.message.answer(
        "📝 <b>Добавление источника</b>\n\n"
        "Выберите тип источника:",
        reply_markup=keyboard
    )

    await state.set_state(AddSourceStates.waiting_for_type)


@router.callback_query(F.data == "delete_source")
async def process_delete_source_request(callback: CallbackQuery):
    """Запрос на удаление источника"""

    async with AsyncSessionLocal() as session:
        sources = await SourceCRUD.get_all(session)

        if not sources:
            await callback.answer("Нет источников для удаления", show_alert=True)
            return

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"🗑 {s.name}", callback_data=f"delete_source:{s.id}")]
            for s in sources
        ] + [[InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_delete")]])

        await callback.message.edit_text(
            "🗑 <b>Выберите источник для удаления:</b>",
            reply_markup=keyboard
        )

    await callback.answer()


@router.callback_query(F.data.startswith("delete_source:"))
async def process_delete_source(callback: CallbackQuery):
    """Удаление источника"""

    source_id = int(callback.data.split(":")[1])

    async with AsyncSessionLocal() as session:
        source = await SourceCRUD.get_by_id(session, source_id)

        if not source:
            await callback.answer("Источник не найден", show_alert=True)
            return

        await SourceCRUD.delete(session, source_id)

        await callback.message.edit_text(
            f"✅ Источник удалён:\n\n"
            f"📝 {source.name}\n"
            f"🔗 {source.url}"
        )

        logger.info(f"Источник удалён: {source.name}")

    await callback.answer()


# ============================================================================
# Темы
# ============================================================================

@router.message(Command("add_topic"))
async def cmd_add_topic(message: Message, state: FSMContext):
    """Добавление новой темы"""

    # Проверка прав модератора
    if message.from_user.id not in settings.moderator_ids_list:
        await message.answer("❌ Доступно только модераторам")
        return

    await message.answer(
        "📝 Введите название темы:\n\n"
        "Например: <code>Технологии</code>"
    )

    await state.set_state(AddTopicStates.waiting_for_name)


@router.message(AddTopicStates.waiting_for_name)
async def process_topic_name(message: Message, state: FSMContext):
    """Обработка названия темы"""

    name = message.text.strip()

    if len(name) < 2:
        await message.answer("❌ Название должно содержать минимум 2 символа")
        return

    await state.update_data(name=name)

    await message.answer(
        "🆔 Введите ID темы из группы:\n\n"
        "Как узнать ID:\n"
        "1. Откройте тему в группе\n"
        "2. Перешлите любое сообщение из темы боту @userinfobot\n"
        "3. В ответе найдите <code>message_thread_id</code>\n\n"
        "Введите это число:"
    )

    await state.set_state(AddTopicStates.waiting_for_telegram_id)


@router.message(AddTopicStates.waiting_for_telegram_id)
async def process_topic_telegram_id(message: Message, state: FSMContext):
    """Обработка Telegram ID темы"""

    try:
        telegram_topic_id = int(message.text.strip())
    except ValueError:
        await message.answer("❌ ID должен быть числом")
        return

    # Получаем данные
    data = await state.get_data()
    name = data['name']

    # Сохраняем в БД
    try:
        async with AsyncSessionLocal() as session:
            # Проверка на дубликаты
            existing = await TopicCRUD.get_by_telegram_id(session, telegram_topic_id)
            if existing:
                await message.answer(
                    f"❌ Тема с таким ID уже существует!\n\n"
                    f"📁 {existing.name}\n"
                    f"🆔 ID: {existing.telegram_topic_id}"
                )
                await state.clear()
                return

            # Создаём тему
            topic = await TopicCRUD.create(
                session=session,
                telegram_topic_id=telegram_topic_id,
                name=name
            )

            await message.answer(
                f"✅ <b>Тема добавлена!</b>\n\n"
                f"📁 Название: {topic.name}\n"
                f"🆔 Telegram ID: {topic.telegram_topic_id}\n\n"
                f"Теперь в неё можно публиковать контент!"
            )

            logger.info(f"Добавлена новая тема: {topic.name} (ID: {telegram_topic_id})")

    except Exception as e:
        logger.error(f"Ошибка добавления темы: {e}")
        import traceback
        traceback.print_exc()
        await message.answer(f"❌ Ошибка: {e}")

    await state.clear()


@router.message(Command("topics"))
async def cmd_topics(message: Message):
    """Список тем"""

    # Проверка прав модератора
    if message.from_user.id not in settings.moderator_ids_list:
        await message.answer("❌ Доступно только модераторам")
        return

    async with AsyncSessionLocal() as session:
        topics = await TopicCRUD.get_all(session)

        if not topics:
            await message.answer(
                "📝 У вас пока нет тем\n\n"
                "Создайте тему в группе - она добавится автоматически!\n"
                "Или добавьте вручную: /add_topic"
            )
            return

        text = "📋 <b>Список тем:</b>\n\n"

        for topic in topics:
            status = "✅" if topic.is_active else "❌"

            text += (
                f"{status} <b>{topic.name}</b>\n"
                f"🆔 Telegram ID: {topic.telegram_topic_id}\n"
                f"🔢 DB ID: {topic.id}\n\n"
            )

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="➕ Добавить тему", callback_data="add_topic_btn")],
            [InlineKeyboardButton(text="🗑 Удалить тему", callback_data="delete_topic")]
        ])

        await message.answer(text, reply_markup=keyboard)


@router.callback_query(F.data == "add_topic_btn")
async def callback_add_topic(callback: CallbackQuery, state: FSMContext):
    """Обработка кнопки 'Добавить тему'"""
    await callback.answer()

    await callback.message.answer(
        "📝 Введите название темы:\n\n"
        "Например: <code>Технологии</code>"
    )

    await state.set_state(AddTopicStates.waiting_for_name)


@router.callback_query(F.data == "delete_topic")
async def process_delete_topic_request(callback: CallbackQuery):
    """Запрос на удаление темы"""

    async with AsyncSessionLocal() as session:
        topics = await TopicCRUD.get_all(session)

        if not topics:
            await callback.answer("Нет тем для удаления", show_alert=True)
            return

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"🗑 {t.name}", callback_data=f"delete_topic:{t.id}")]
            for t in topics
        ] + [[InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_delete")]])

        await callback.message.edit_text(
            "🗑 <b>Выберите тему для удаления:</b>",
            reply_markup=keyboard
        )

    await callback.answer()


@router.callback_query(F.data.startswith("delete_topic:"))
async def process_delete_topic(callback: CallbackQuery):
    """Удаление темы"""

    topic_id = int(callback.data.split(":")[1])

    async with AsyncSessionLocal() as session:
        topic = await TopicCRUD.get_by_id(session, topic_id)

        if not topic:
            await callback.answer("Тема не найдена", show_alert=True)
            return

        await TopicCRUD.delete(session, topic_id)

        await callback.message.edit_text(
            f"✅ Тема удалена:\n\n"
            f"📁 {topic.name}\n"
            f"🆔 ID: {topic.telegram_topic_id}"
        )

        logger.info(f"Тема удалена: {topic.name}")

    await callback.answer()


@router.callback_query(F.data == "cancel_delete")
async def process_cancel_delete(callback: CallbackQuery):
    """Отмена удаления"""
    await callback.message.edit_text("❌ Отменено")
    await callback.answer()


# ============================================================================
# Модерация контента
# ============================================================================

@router.message(Command("pending"))
async def cmd_pending(message: Message):
    """Показать контент на модерации"""

    # Проверка прав модератора
    if message.from_user.id not in settings.moderator_ids_list:
        await message.answer("❌ Доступно только модераторам")
        return

    async with AsyncSessionLocal() as session:
        pending_content = await ContentCRUD.get_by_status(session, ContentStatus.PENDING)

        if not pending_content:
            await message.answer("✅ Нет контента на модерации")
            return

        await message.answer(
            f"📝 <b>Контент на модерации: {len(pending_content)}</b>\n\n"
            f"Контент будет отправлен автоматически при поступлении"
        )


@router.callback_query(F.data.startswith("approve:"))
async def process_approve(callback: CallbackQuery):
    """Одобрение контента"""

    content_id = int(callback.data.split(":")[1])

    async with AsyncSessionLocal() as session:
        content = await ContentCRUD.get_by_id(session, content_id)

        if not content:
            await callback.answer("Контент не найден", show_alert=True)
            return

        # Получаем список тем
        topics = await TopicCRUD.get_active(session)

        if not topics:
            await callback.answer(
                "❌ Нет активных тем!\n\nДобавьте темы командой /add_topic",
                show_alert=True
            )
            return

        # Показываем выбор темы
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=topic.name, callback_data=f"publish:{content_id}:{topic.id}")]
            for topic in topics
        ] + [[InlineKeyboardButton(text="❌ Отмена", callback_data=f"cancel_approve:{content_id}")]])

        text = (
            f"📝 <b>Выберите тему для публикации:</b>\n\n"
            f"<b>{content.title}</b>"
        )

        # Проверяем тип сообщения
        if callback.message.video:
            # Если это видео - редактируем caption
            await callback.message.edit_caption(
                caption=text,
                reply_markup=keyboard
            )
        elif callback.message.photo:
            # Если это фото - редактируем caption
            await callback.message.edit_caption(
                caption=text,
                reply_markup=keyboard
            )
        else:
            # Если это текст - редактируем text
            await callback.message.edit_text(
                text=text,
                reply_markup=keyboard
            )

    await callback.answer()


@router.callback_query(F.data.startswith("reject:"))
async def process_reject(callback: CallbackQuery):
    """Отклонение контента"""

    content_id = int(callback.data.split(":")[1])

    async with AsyncSessionLocal() as session:
        content = await ContentCRUD.get_by_id(session, content_id)

        if not content:
            await callback.answer("Контент не найден", show_alert=True)
            return

        await ContentCRUD.update_status(session, content_id, ContentStatus.REJECTED)

        text = (
            f"❌ <b>Контент отклонён</b>\n\n"
            f"{content.title}"
        )

        # Проверяем тип сообщения
        if callback.message.video:
            await callback.message.edit_caption(caption=text)
        elif callback.message.photo:
            await callback.message.edit_caption(caption=text)
        else:
            await callback.message.edit_text(text=text)

        logger.info(f"Контент отклонён: {content.title}")

    await callback.answer()


@router.callback_query(F.data.startswith("edit:"))
async def process_edit_request(callback: CallbackQuery, state: FSMContext):
    """Запрос на редактирование описания"""

    content_id = int(callback.data.split(":")[1])

    async with AsyncSessionLocal() as session:
        content = await ContentCRUD.get_by_id(session, content_id)

        if not content:
            await callback.answer("Контент не найден", show_alert=True)
            return

        await state.update_data(content_id=content_id)

        text = (
            f"✏️ <b>Редактирование описания</b>\n\n"
            f"<b>Текущее описание:</b>\n{content.description}\n\n"
            f"Введите новое описание:"
        )

        # Проверяем тип сообщения
        if callback.message.video:
            await callback.message.edit_caption(caption=text)
        elif callback.message.photo:
            await callback.message.edit_caption(caption=text)
        else:
            await callback.message.edit_text(text=text)

        await state.set_state(EditDescriptionStates.waiting_for_description)

    await callback.answer()


@router.message(EditDescriptionStates.waiting_for_description)
async def process_new_description(message: Message, state: FSMContext):
    """Обработка нового описания"""

    new_description = message.text.strip()
    data = await state.get_data()
    content_id = data['content_id']

    async with AsyncSessionLocal() as session:
        content = await ContentCRUD.update_description(session, content_id, new_description)

        if not content:
            await message.answer("❌ Контент не найден")
            await state.clear()
            return

        # Загружаем связанные данные ДО закрытия сессии
        await session.refresh(content, ['source'])

        # Создаём словарь с данными (без SQLAlchemy объектов)
        content_data = {
            'id': content.id,
            'title': content.title,
            'description': content.description,
            'url': content.url,
            'video_path': content.video_path,
            'source_name': content.source.name
        }

    # Отправляем обновлённое сообщение с кнопками (после закрытия сессии)
    from src.bot.moderation import send_moderation_message_dict

    await send_moderation_message_dict(
        bot=message.bot,
        moderator_id=message.from_user.id,
        content_data=content_data
    )

    await message.answer("✅ Описание обновлено!")
    logger.info(f"Описание обновлено для контента {content_id}")

    await state.clear()


@router.callback_query(F.data.startswith("cancel_approve:"))
async def process_cancel_approve(callback: CallbackQuery):
    """Отмена одобрения"""

    text = "❌ Отменено"

    # Проверяем тип сообщения
    if callback.message.video:
        await callback.message.edit_caption(caption=text)
    elif callback.message.photo:
        await callback.message.edit_caption(caption=text)
    else:
        await callback.message.edit_text(text=text)

    await callback.answer()


@router.callback_query(F.data.startswith("publish:"))
async def publish_content(callback: CallbackQuery):
    """Публикация контента в канал и группу"""

    _, content_id, topic_id = callback.data.split(":")
    content_id = int(content_id)
    topic_id = int(topic_id)

    async with AsyncSessionLocal() as session:
        content = await ContentCRUD.get_by_id(session, content_id)
        topic = await TopicCRUD.get_by_id(session, topic_id)

        if not content or not topic:
            await callback.answer("❌ Ошибка: данные не найдены", show_alert=True)
            return

        try:
            from aiogram import Bot
            from aiogram.types import FSInputFile
            bot: Bot = callback.bot

            # Проверяем наличие локального видео
            has_video = False
            if content.video_path:
                has_video, video_path_abs = find_video_file(content.video_path)

                if has_video:
                    content.video_path = video_path_abs
                    size = os.path.getsize(content.video_path) / (1024 * 1024)
                    logger.info(f"   Размер: {size:.2f} MB")

            # ЛОГИ для отладки
            logger.info(f"=== ПУБЛИКАЦИЯ КОНТЕНТА ===")
            logger.info(f"ID: {content.id}")
            logger.info(f"Title: {content.title}")
            logger.info(f"URL: {content.url}")
            logger.info(f"video_path: {content.video_path}")
            logger.info(f"has_video: {has_video}")
            logger.info(f"===========================")

            # ШАГ 1: Публикуем в группу
            if has_video:
                # TikTok - загружаем видео файл (БЕЗ ссылки, БЕЗ превью)
                text_group = f"<b>{content.title}</b>"
                if content.description and content.description.strip():
                    text_group += f"\n\n{content.description}"

                logger.info("Загружаю видео в группу...")
                video_file = FSInputFile(content.video_path)
                group_message = await bot.send_video(
                    chat_id=settings.GROUP_ID,
                    video=video_file,
                    caption=text_group,
                    message_thread_id=topic.telegram_topic_id
                )
                logger.info("✅ Видео загружено в группу")
            else:
                # YouTube - отправляем ссылку с превью
                text_group = f"<b>{content.title}</b>"
                if content.description and content.description.strip():
                    text_group += f"\n\n{content.description}"
                text_group += f"\n\n{content.url}"

                logger.info("Отправляю ссылку в группу...")
                group_message = await bot.send_message(
                    chat_id=settings.GROUP_ID,
                    text=text_group,
                    message_thread_id=topic.telegram_topic_id,
                    disable_web_page_preview=False
                )
                logger.info("✅ Ссылка отправлена в группу")

            # Формируем ссылку на пост в теме группы
            if settings.GROUP_ID.startswith('@'):
                group_username = settings.GROUP_ID.replace('@', '')
                group_link = f"https://t.me/{group_username}/{group_message.message_id}?thread={topic.telegram_topic_id}"
            else:
                group_id_str = str(settings.GROUP_ID)[4:] if str(settings.GROUP_ID).startswith('-100') else str(settings.GROUP_ID)
                group_link = f"https://t.me/c/{group_id_str}/{group_message.message_id}?thread={topic.telegram_topic_id}"

            # ШАГ 2: Публикуем в КАНАЛ
            if has_video:
                # TikTok - загружаем видео (БЕЗ ссылки на TikTok)
                text_channel = f"<b>{content.title}</b>"
                if content.description and content.description.strip():
                    text_channel += f"\n\n{content.description}"
                text_channel += f"\n\n📂 <a href='{group_link}'>Тема: {topic.name}</a>"

                logger.info("Загружаю видео в канал...")
                video_file = FSInputFile(content.video_path)
                channel_message = await bot.send_video(
                    chat_id=settings.CHANNEL_ID,
                    video=video_file,
                    caption=text_channel
                )
                logger.info("✅ Видео загружено в канал")
            else:
                # YouTube - отправляем ссылку с превью
                text_channel = f"<b>{content.title}</b>"
                if content.description and content.description.strip():
                    text_channel += f"\n\n{content.description}"
                text_channel += f"\n\n{content.url}"
                text_channel += f"\n\n📂 <a href='{group_link}'>Тема: {topic.name}</a>"

                logger.info("Отправляю ссылку в канал...")
                channel_message = await bot.send_message(
                    chat_id=settings.CHANNEL_ID,
                    text=text_channel,
                    disable_web_page_preview=False
                )
                logger.info("✅ Ссылка отправлена в канал")

            # ШАГ 3: Обновляем пост в группе (добавляем ссылку на канал)
            channel_link = f"https://t.me/{settings.CHANNEL_ID.replace('@', '')}/{channel_message.message_id}"

            if has_video:
                # TikTok - редактируем caption видео (БЕЗ ссылки на TikTok)
                text_group_updated = f"<b>{content.title}</b>"
                if content.description and content.description.strip():
                    text_group_updated += f"\n\n{content.description}"
                text_group_updated += f"\n\n📢 <a href='{channel_link}'>Смотреть в канале</a>"

                await bot.edit_message_caption(
                    chat_id=settings.GROUP_ID,
                    message_id=group_message.message_id,
                    caption=text_group_updated
                )
            else:
                # YouTube - редактируем текст
                text_group_updated = f"<b>{content.title}</b>"
                if content.description and content.description.strip():
                    text_group_updated += f"\n\n{content.description}"
                text_group_updated += f"\n\n{content.url}"
                text_group_updated += f"\n\n📢 <a href='{channel_link}'>Смотреть в канале</a>"

                await bot.edit_message_text(
                    chat_id=settings.GROUP_ID,
                    message_id=group_message.message_id,
                    text=text_group_updated,
                    disable_web_page_preview=False
                )

            # Успешно опубликовано
            await ContentCRUD.update_status(
                session=session,
                content_id=content_id,
                status=ContentStatus.PUBLISHED,
                topic_id=topic_id
            )

            success_text = (
                f"✅ <b>Контент опубликован!</b>\n\n"
                f"📝 {content.title}\n"
                f"📁 Тема: {topic.name}\n\n"
                f"📢 Канал: {settings.CHANNEL_ID}\n"
                f"📂 Группа: {settings.GROUP_ID} (тема {topic.name})\n\n"
                f"🔗 <a href='{channel_link}'>Ссылка на пост в канале</a>"
            )

            # Проверяем тип сообщения для правильного редактирования
            if callback.message.video:
                await callback.message.edit_caption(caption=success_text)
            elif callback.message.photo:
                await callback.message.edit_caption(caption=success_text)
            else:
                await callback.message.edit_text(text=success_text)

            # Используй:
            try:
                await callback.answer("Контент опубликован!")
            except Exception:
                pass  # Игнорируем ошибку если callback устарел
            logger.info(f"✅ Контент {content_id} опубликован в канал и группу (тема: {topic.name})")

        except Exception as e:
            error_message = str(e)
            logger.error(f"Ошибка публикации контента {content_id}: {error_message}")
            import traceback
            traceback.print_exc()

            # Проверяем, не удалена ли тема
            if "thread not found" in error_message.lower() or "topic" in error_message.lower():
                logger.warning(f"Тема {topic.name} (ID: {topic.telegram_topic_id}) не существует, удаляем из БД")

                # Удаляем тему
                await TopicCRUD.delete(session, topic_id)
                await session.commit()

                error_text = (
                    f"⚠️ <b>Тема удалена</b>\n\n"
                    f"Тема '<b>{topic.name}</b>' больше не существует в группе и была удалена из базы данных.\n\n"
                    f"Выберите другую тему для публикации контента."
                )

                # Проверяем тип сообщения
                try:
                    if callback.message.video:
                        await callback.message.edit_caption(caption=error_text)
                    elif callback.message.photo:
                        await callback.message.edit_caption(caption=error_text)
                    else:
                        await callback.message.edit_text(text=error_text)
                except:
                    await callback.bot.send_message(
                        chat_id=callback.from_user.id,
                        text=error_text
                    )

                # Получаем оставшиеся темы
                async with AsyncSessionLocal() as new_session:
                    remaining_topics = await TopicCRUD.get_active(new_session)

                    if remaining_topics:
                        keyboard = InlineKeyboardMarkup(inline_keyboard=[
                            [InlineKeyboardButton(text=t.name, callback_data=f"publish:{content_id}:{t.id}")]
                            for t in remaining_topics
                        ] + [[InlineKeyboardButton(text="❌ Отмена", callback_data=f"cancel_approve:{content_id}")]])

                        await callback.bot.send_message(
                            chat_id=callback.from_user.id,
                            text=f"📝 Выберите другую тему для публикации:\n\n<b>{content.title}</b>",
                            reply_markup=keyboard
                        )
                    else:
                        await callback.bot.send_message(
                            chat_id=callback.from_user.id,
                            text="❌ Нет доступных тем. Создайте темы в группе."
                        )

                await callback.answer("Тема удалена из БД")

            else:
                # Другая ошибка
                await callback.answer(f"❌ Ошибка публикации: {error_message}", show_alert=True)