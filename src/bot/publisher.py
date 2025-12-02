"""
Модуль публикации контента
"""
from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from src.database.models import Content
from src.utils.logger import logger
from config.config import settings


async def publish_to_channel_and_group(bot: Bot, content: Content) -> tuple[int, int]:
    """
    Опубликовать контент в канал и группу
    
    Args:
        bot: Экземпляр бота
        content: Контент для публикации
        
    Returns:
        Tuple (channel_message_id, group_message_id)
    """
    try:
        # Сначала публикуем в группу (в определенную тему)
        group_message_id = await publish_to_group(bot, content)
        
        # Затем публикуем в канал с кнопкой перехода в группу
        channel_message_id = await publish_to_channel(bot, content, group_message_id)
        
        logger.info(f"Контент {content.id} опубликован: канал={channel_message_id}, группа={group_message_id}")
        
        return channel_message_id, group_message_id
        
    except Exception as e:
        logger.error(f"Ошибка при публикации контента {content.id}: {e}")
        raise


async def publish_to_group(bot: Bot, content: Content) -> int:
    """
    Опубликовать контент в группу (в определенную тему)
    
    Args:
        bot: Экземпляр бота
        content: Контент для публикации
        
    Returns:
        ID сообщения в группе
    """
    # Формируем текст
    text = f"<b>{content.title}</b>\n\n"
    
    if content.description:
        text += f"{content.description}\n\n"
    
    text += f"🔗 <a href='{content.url}'>Перейти к источнику</a>"
    
    try:
        if content.media_url and content.media_type:
            # Публикуем с медиа
            if content.media_type == 'photo':
                message = await bot.send_photo(
                    chat_id=settings.GROUP_ID,
                    photo=content.media_url,
                    caption=text,
                    parse_mode='HTML',
                    message_thread_id=content.topic.telegram_topic_id if content.topic else None,
                )
            elif content.media_type == 'video':
                message = await bot.send_video(
                    chat_id=settings.GROUP_ID,
                    video=content.media_url,
                    caption=text,
                    parse_mode='HTML',
                    message_thread_id=content.topic.telegram_topic_id if content.topic else None,
                )
            else:
                # Неизвестный тип медиа, публикуем как текст
                message = await bot.send_message(
                    chat_id=settings.GROUP_ID,
                    text=text,
                    parse_mode='HTML',
                    disable_web_page_preview=False,
                    message_thread_id=content.topic.telegram_topic_id if content.topic else None,
                )
        else:
            # Публикуем только текст
            message = await bot.send_message(
                chat_id=settings.GROUP_ID,
                text=text,
                parse_mode='HTML',
                disable_web_page_preview=False,
                message_thread_id=content.topic.telegram_topic_id if content.topic else None,
            )
        
        return message.message_id
        
    except Exception as e:
        logger.error(f"Ошибка при публикации в группу: {e}")
        raise


async def publish_to_channel(bot: Bot, content: Content, group_message_id: int) -> int:
    """
    Опубликовать контент в канал с кнопкой перехода в группу
    
    Args:
        bot: Экземпляр бота
        content: Контент для публикации
        group_message_id: ID сообщения в группе
        
    Returns:
        ID сообщения в канале
    """
    # Формируем текст
    text = f"<b>{content.title}</b>\n\n"
    
    if content.description:
        # Ограничиваем описание для канала
        desc = content.description[:300]
        if len(content.description) > 300:
            desc += "..."
        text += f"{desc}\n\n"
    
    text += f"🔗 <a href='{content.url}'>Перейти к источнику</a>"
    
    # Создаём кнопку для перехода в обсуждение в группе
    # Формат ссылки: https://t.me/c/{group_id_without_prefix}/{message_id}?thread={topic_id}
    group_id = settings.GROUP_ID.replace("-100", "")
    
    if content.topic:
        discussion_url = f"https://t.me/c/{group_id}/{group_message_id}?thread={content.topic.telegram_topic_id}"
    else:
        discussion_url = f"https://t.me/c/{group_id}/{group_message_id}"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Обсудить", url=discussion_url)]
    ])
    
    try:
        if content.media_url and content.media_type:
            # Публикуем с медиа
            if content.media_type == 'photo':
                message = await bot.send_photo(
                    chat_id=settings.CHANNEL_ID,
                    photo=content.media_url,
                    caption=text,
                    parse_mode='HTML',
                    reply_markup=keyboard,
                )
            elif content.media_type == 'video':
                message = await bot.send_video(
                    chat_id=settings.CHANNEL_ID,
                    video=content.media_url,
                    caption=text,
                    parse_mode='HTML',
                    reply_markup=keyboard,
                )
            else:
                message = await bot.send_message(
                    chat_id=settings.CHANNEL_ID,
                    text=text,
                    parse_mode='HTML',
                    reply_markup=keyboard,
                    disable_web_page_preview=False,
                )
        else:
            # Публикуем только текст
            message = await bot.send_message(
                chat_id=settings.CHANNEL_ID,
                text=text,
                parse_mode='HTML',
                reply_markup=keyboard,
                disable_web_page_preview=False,
            )
        
        return message.message_id
        
    except Exception as e:
        logger.error(f"Ошибка при публикации в канал: {e}")
        raise
