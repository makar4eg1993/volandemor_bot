"""
Клавиатуры для бота
"""
from typing import List
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from src.database.models import Source, Topic, Content


def get_moderation_keyboard(content_id: int) -> InlineKeyboardMarkup:
    """
    Клавиатура для модерации контента

    Args:
        content_id: ID контента

    Returns:
        Клавиатура с кнопками модерации
    """
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="✅ Одобрить",
                callback_data=f"approve:{content_id}"
            ),
            InlineKeyboardButton(
                text="❌ Отклонить",
                callback_data=f"reject:{content_id}"
            )
        ]
    ])
    return keyboard


def get_topic_selection_keyboard(content_id: int, topics: List[Topic]) -> InlineKeyboardMarkup:
    """
    Клавиатура для выбора темы публикации

    Args:
        content_id: ID контента
        topics: Список тем

    Returns:
        Клавиатура с темами
    """
    buttons = []

    for topic in topics:
        buttons.append([
            InlineKeyboardButton(
                text=f"📁 {topic.name}",
                callback_data=f"publish:{content_id}:{topic.id}"
            )
        ])

    # Кнопка "Назад"
    buttons.append([
        InlineKeyboardButton(
            text="« Назад",
            callback_data="back_to_moderation"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_sources_keyboard(sources: List[Source]) -> InlineKeyboardMarkup:
    """
    Клавиатура для управления источниками

    Args:
        sources: Список источников

    Returns:
        Клавиатура с источниками
    """
    buttons = []

    for source in sources:
        status_icon = "✅" if source.is_active else "❌"
        buttons.append([
            InlineKeyboardButton(
                text=f"{status_icon} {source.name}",
                callback_data=f"source:{source.id}"
            )
        ])

    # Кнопка добавления нового источника
    buttons.append([
        InlineKeyboardButton(
            text="➕ Добавить источник",
            callback_data="add_source"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_topics_keyboard(topics: List[Topic]) -> InlineKeyboardMarkup:
    """
    Клавиатура для управления темами

    Args:
        topics: Список тем

    Returns:
        Клавиатура с темами
    """
    buttons = []

    for topic in topics:
        status_icon = "✅" if topic.is_active else "❌"
        buttons.append([
            InlineKeyboardButton(
                text=f"{status_icon} {topic.name}",
                callback_data=f"topic:{topic.id}"
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_source_actions_keyboard(source_id: int, is_active: bool) -> InlineKeyboardMarkup:
    """
    Клавиатура действий с источником

    Args:
        source_id: ID источника
        is_active: Активен ли источник

    Returns:
        Клавиатура с действиями
    """
    toggle_text = "❌ Деактивировать" if is_active else "✅ Активировать"

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text=toggle_text,
                callback_data=f"toggle_source:{source_id}"
            )
        ],
        [
            InlineKeyboardButton(
                text="✏️ Редактировать",
                callback_data=f"edit_source:{source_id}"
            )
        ],
        [
            InlineKeyboardButton(
                text="🗑 Удалить",
                callback_data=f"delete_source:{source_id}"
            )
        ],
        [
            InlineKeyboardButton(
                text="« Назад",
                callback_data="back_to_sources"
            )
        ]
    ])

    return keyboard


def get_topic_actions_keyboard(topic_id: int, is_active: bool) -> InlineKeyboardMarkup:
    """
    Клавиатура действий с темой

    Args:
        topic_id: ID темы
        is_active: Активна ли тема

    Returns:
        Клавиатура с действиями
    """
    toggle_text = "❌ Деактивировать" if is_active else "✅ Активировать"

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text=toggle_text,
                callback_data=f"toggle_topic:{topic_id}"
            )
        ],
        [
            InlineKeyboardButton(
                text="« Назад",
                callback_data="back_to_topics"
            )
        ]
    ])

    return keyboard