"""
Модуль отправки контента на модерацию
"""
import os
from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile

from src.utils.logger import logger


def find_video_file(video_path: str) -> tuple[bool, str]:
    """
    Поиск видео файла по разным вариантам пути

    Returns:
        (найден ли файл, абсолютный путь к файлу)
    """
    if not video_path:
        return False, ""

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
            return True, abs_path

    return False, ""


async def send_moderation_message_dict(bot: Bot, moderator_id: int, content_data: dict):
    """
    Отправка контента на модерацию (из словаря)

    Args:
        bot: Экземпляр бота
        moderator_id: ID модератора
        content_data: Словарь с данными контента
    """

    # Кнопки для модерации
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Одобрить", callback_data=f"approve:{content_data['id']}"),
            InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject:{content_data['id']}")
        ],
        [
            InlineKeyboardButton(text="✏️ Редактировать", callback_data=f"edit:{content_data['id']}")
        ]
    ])

    # Формируем текст
    text = (
        f"<b>Новый контент на модерацию</b>\n\n"
        f"<b>Заголовок:</b> {content_data['title']}\n"
        f"<b>Описание:</b> {content_data['description'] or 'Нет'}\n"
        f"<b>Источник:</b> {content_data['source_name']}\n"
        f"<b>URL:</b> {content_data['url']}"
    )

    try:
        # Проверяем наличие локального видео
        if content_data.get('video_path'):
            video_exists, video_path_abs = find_video_file(content_data['video_path'])

            if video_exists:
                # Отправляем видео с подписью
                video_file = FSInputFile(video_path_abs)
                await bot.send_video(
                    chat_id=moderator_id,
                    video=video_file,
                    caption=text,
                    reply_markup=keyboard,
                    parse_mode='HTML'
                )
                logger.info(f"Видео отправлено на модерацию: {video_path_abs}")
                return
            else:
                logger.warning(f"Видео не найдено для контента {content_data['id']}: {content_data['video_path']}")

        # Если видео нет или не найдено - отправляем текстом
        await bot.send_message(
            chat_id=moderator_id,
            text=text,
            reply_markup=keyboard,
            disable_web_page_preview=False,
            parse_mode='HTML'
        )

        logger.info(f"Контент отправлен на модерацию (текст): {content_data['id']}")

    except Exception as e:
        logger.error(f"Ошибка отправки контента на модерацию: {e}")
        import traceback
        traceback.print_exc()


async def send_moderation_message(bot: Bot, moderator_id: int, content):
    """
    Отправка контента на модерацию

    Args:
        bot: Экземпляр бота
        moderator_id: ID модератора
        content: Объект контента из БД
    """

    # Кнопки для модерации
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Одобрить", callback_data=f"approve:{content.id}"),
            InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject:{content.id}")
        ],
        [
            InlineKeyboardButton(text="✏️ Редактировать", callback_data=f"edit:{content.id}")
        ]
    ])

    # Формируем текст
    text = (
        f"<b>Новый контент на модерацию</b>\n\n"
        f"<b>Заголовок:</b> {content.title}\n"
        f"<b>Описание:</b> {content.description or 'Нет'}\n"
        f"<b>Источник:</b> {content.source.name}\n"
        f"<b>URL:</b> {content.url}"
    )

    try:
        # Проверяем наличие локального видео
        if content.video_path:
            video_exists, video_path_abs = find_video_file(content.video_path)

            if video_exists:
                # Отправляем видео с подписью
                video_file = FSInputFile(video_path_abs)
                await bot.send_video(
                    chat_id=moderator_id,
                    video=video_file,
                    caption=text,
                    reply_markup=keyboard,
                    parse_mode='HTML'
                )
                logger.info(f"Видео отправлено на модерацию: {video_path_abs}")
                return
            else:
                logger.warning(f"Видео не найдено для контента {content.id}: {content.video_path}")

        # Если видео нет или не найдено - отправляем текстом
        await bot.send_message(
            chat_id=moderator_id,
            text=text,
            reply_markup=keyboard,
            disable_web_page_preview=False,
            parse_mode='HTML'
        )

        logger.info(f"Контент отправлен на модерацию (текст): {content.id}")

    except Exception as e:
        logger.error(f"Ошибка отправки контента на модерацию: {e}")
        import traceback
        traceback.print_exc()