"""
Синхронизация тем из группы Telegram
"""
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command

from src.database.connection import AsyncSessionLocal
from src.database.crud import TopicCRUD
from src.utils.logger import logger
from config.config import settings

router = Router()


@router.message(F.forum_topic_created)
async def on_topic_created(message: Message):
    """
    Автоматическое добавление темы при создании в группе
    """

    # Проверяем что это наша группа
    if str(message.chat.id) != str(settings.GROUP_ID):
        return

    try:
        topic_id = message.message_thread_id
        topic_name = message.forum_topic_created.name

        logger.info(f"Обнаружена новая тема: {topic_name} (ID: {topic_id})")

        async with AsyncSessionLocal() as session:
            # Проверяем, не добавлена ли уже
            existing = await TopicCRUD.get_by_telegram_id(session, topic_id)

            if existing:
                logger.info(f"Тема {topic_name} уже в базе данных")
                return

            # Создаём новую тему
            topic = await TopicCRUD.create(
                session=session,
                telegram_topic_id=topic_id,
                name=topic_name
            )

            # Уведомляем модераторов в ЛС
            for moderator_id in settings.moderator_ids_list:
                try:
                    await message.bot.send_message(
                        moderator_id,
                        f"✅ <b>Новая тема добавлена!</b>\n\n"
                        f"📁 {topic.name}\n"
                        f"🆔 ID: {topic.telegram_topic_id}\n"
                        f"📂 Группа: {settings.GROUP_ID}\n\n"
                        f"Теперь в неё можно публиковать контент!"
                    )
                except Exception as e:
                    logger.error(f"Ошибка уведомления модератора {moderator_id}: {e}")

            logger.info(f"Тема добавлена автоматически: {topic.name} (ID: {topic_id})")

    except Exception as e:
        logger.error(f"Ошибка при автоматическом добавлении темы: {e}")
        import traceback
        traceback.print_exc()


@router.message(F.forum_topic_edited)
async def on_topic_edited(message: Message):
    """
    Обновление названия темы при редактировании
    """

    # Проверяем что это наша группа
    if str(message.chat.id) != str(settings.GROUP_ID):
        return

    try:
        topic_id = message.message_thread_id
        new_name = message.forum_topic_edited.name

        logger.info(f"Тема {topic_id} переименована в: {new_name}")

        async with AsyncSessionLocal() as session:
            # Ищем тему
            topic = await TopicCRUD.get_by_telegram_id(session, topic_id)

            if not topic:
                logger.warning(f"Тема {topic_id} не найдена в БД")
                return

            old_name = topic.name

            # Обновляем название
            await TopicCRUD.update(
                session=session,
                topic_id=topic.id,
                name=new_name
            )

            # Уведомляем модераторов в ЛС
            for moderator_id in settings.moderator_ids_list:
                try:
                    await message.bot.send_message(
                        moderator_id,
                        f"✏️ <b>Тема переименована!</b>\n\n"
                        f"Было: {old_name}\n"
                        f"Стало: {new_name}\n"
                        f"🆔 ID: {topic_id}"
                    )
                except Exception as e:
                    logger.error(f"Ошибка уведомления модератора {moderator_id}: {e}")

            logger.info(f"Тема обновлена: {old_name} → {new_name}")

    except Exception as e:
        logger.error(f"Ошибка при обновлении темы: {e}")
        import traceback
        traceback.print_exc()


@router.message(F.forum_topic_closed)
async def on_topic_closed(message: Message):
    """
    Деактивация темы при закрытии
    """

    # Проверяем что это наша группа
    if str(message.chat.id) != str(settings.GROUP_ID):
        return

    try:
        topic_id = message.message_thread_id

        logger.info(f"Тема {topic_id} закрыта")

        async with AsyncSessionLocal() as session:
            topic = await TopicCRUD.get_by_telegram_id(session, topic_id)

            if not topic:
                logger.warning(f"Тема {topic_id} не найдена в БД")
                return

            # Деактивируем
            await TopicCRUD.update(
                session=session,
                topic_id=topic.id,
                is_active=False
            )

            # Уведомляем модераторов в ЛС
            for moderator_id in settings.moderator_ids_list:
                try:
                    await message.bot.send_message(
                        moderator_id,
                        f"🔒 <b>Тема закрыта!</b>\n\n"
                        f"📁 {topic.name}\n"
                        f"🆔 ID: {topic_id}\n\n"
                        f"Тема деактивирована в базе данных."
                    )
                except Exception as e:
                    logger.error(f"Ошибка уведомления модератора {moderator_id}: {e}")

            logger.info(f"Тема деактивирована: {topic.name}")

    except Exception as e:
        logger.error(f"Ошибка при закрытии темы: {e}")
        import traceback
        traceback.print_exc()


@router.message(F.forum_topic_reopened)
async def on_topic_reopened(message: Message):
    """
    Активация темы при открытии
    """

    # Проверяем что это наша группа
    if str(message.chat.id) != str(settings.GROUP_ID):
        return

    try:
        topic_id = message.message_thread_id

        logger.info(f"Тема {topic_id} открыта")

        async with AsyncSessionLocal() as session:
            topic = await TopicCRUD.get_by_telegram_id(session, topic_id)

            if not topic:
                logger.warning(f"Тема {topic_id} не найдена в БД")
                return

            # Активируем
            await TopicCRUD.update(
                session=session,
                topic_id=topic.id,
                is_active=True
            )

            # Уведомляем модераторов в ЛС
            for moderator_id in settings.moderator_ids_list:
                try:
                    await message.bot.send_message(
                        moderator_id,
                        f"🔓 <b>Тема открыта!</b>\n\n"
                        f"📁 {topic.name}\n"
                        f"🆔 ID: {topic_id}\n\n"
                        f"Тема снова активна в базе данных."
                    )
                except Exception as e:
                    logger.error(f"Ошибка уведомления модератора {moderator_id}: {e}")

            logger.info(f"Тема активирована: {topic.name}")

    except Exception as e:
        logger.error(f"Ошибка при открытии темы: {e}")
        import traceback
        traceback.print_exc()


@router.message(Command("sync_topics"))
async def cmd_sync_topics(message: Message):
    """
    Ручная синхронизация тем (для модераторов)
    """

    # Проверка прав модератора
    if message.from_user.id not in settings.moderator_ids_list:
        await message.answer("❌ Доступно только модераторам")
        return

    await message.answer(
        "ℹ️ <b>Автоматическая синхронизация включена!</b>\n\n"
        "✅ Темы добавляются автоматически при создании в группе\n"
        "✅ Названия обновляются при редактировании\n"
        "✅ Статус меняется при закрытии/открытии\n\n"
        "Все уведомления приходят вам в личные сообщения!\n\n"
        "Просто создайте новую тему в группе - она автоматически добавится в базу данных."
    )