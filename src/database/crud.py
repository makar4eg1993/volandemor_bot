"""
CRUD операции для работы с базой данных
"""
from typing import List, Optional
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.models import Source, Content, Topic, ContentStatus


class SourceCRUD:
    """CRUD операции для источников"""

    @staticmethod
    async def create(session: AsyncSession, name: str, type: str, url: str, keywords: Optional[str] = None) -> Source:
        """Создание нового источника"""
        source = Source(
            name=name,
            type=type,
            url=url,
            keywords=keywords,
            is_active=True
        )

        session.add(source)
        await session.commit()
        await session.refresh(source)

        return source

    @staticmethod
    async def get_by_id(session: AsyncSession, source_id: int) -> Optional[Source]:
        """Получение источника по ID"""
        result = await session.execute(
            select(Source).where(Source.id == source_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_url(session: AsyncSession, url: str) -> Optional[Source]:
        """Получение источника по URL"""
        result = await session.execute(
            select(Source).where(Source.url == url)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_all(session: AsyncSession) -> List[Source]:
        """Получение всех источников"""
        result = await session.execute(select(Source))
        return list(result.scalars().all())

    @staticmethod
    async def get_active(session: AsyncSession) -> List[Source]:
        """Получение всех активных источников"""
        result = await session.execute(
            select(Source).where(Source.is_active == True)
        )
        return list(result.scalars().all())

    @staticmethod
    async def update(session: AsyncSession, source_id: int, **kwargs) -> Optional[Source]:
        """Обновление источника"""
        await session.execute(
            update(Source)
            .where(Source.id == source_id)
            .values(**kwargs)
        )
        await session.commit()

        return await SourceCRUD.get_by_id(session, source_id)

    @staticmethod
    async def delete(session: AsyncSession, source_id: int) -> bool:
        """Удаление источника"""
        source = await SourceCRUD.get_by_id(session, source_id)
        if source:
            await session.delete(source)
            await session.commit()
            return True
        return False


class ContentCRUD:
    """CRUD операции для контента"""

    @staticmethod
    async def create(
        session: AsyncSession,
        source_id: int,
        title: str,
        description: str,
        url: str,
        status: ContentStatus = ContentStatus.PENDING
    ) -> Content:
        """Создание нового контента"""
        content = Content(
            source_id=source_id,
            title=title,
            description=description,
            url=url,
            status=status
        )

        session.add(content)
        await session.commit()
        await session.refresh(content)

        return content

    @staticmethod
    async def get_by_id(session: AsyncSession, content_id: int) -> Optional[Content]:
        """Получение контента по ID"""
        result = await session.execute(
            select(Content).where(Content.id == content_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_url(session: AsyncSession, url: str) -> Optional[Content]:
        """Получение контента по URL"""
        result = await session.execute(
            select(Content).where(Content.url == url)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_status(session: AsyncSession, status: ContentStatus) -> List[Content]:
        """Получение контента по статусу"""
        result = await session.execute(
            select(Content).where(Content.status == status)
        )
        return list(result.scalars().all())

    @staticmethod
    async def update_status(
        session: AsyncSession,
        content_id: int,
        status: ContentStatus,
        topic_id: Optional[int] = None
    ) -> Optional[Content]:
        """Обновление статуса контента"""
        values = {'status': status}
        if topic_id is not None:
            values['topic_id'] = topic_id

        await session.execute(
            update(Content)
            .where(Content.id == content_id)
            .values(**values)
        )
        await session.commit()

        return await ContentCRUD.get_by_id(session, content_id)

    @staticmethod
    async def update_description(
        session: AsyncSession,
        content_id: int,
        description: str
    ) -> Optional[Content]:
        """Обновление описания контента"""
        await session.execute(
            update(Content)
            .where(Content.id == content_id)
            .values(description=description)
        )
        await session.commit()

        return await ContentCRUD.get_by_id(session, content_id)

    @staticmethod
    async def delete(session: AsyncSession, content_id: int) -> bool:
        """Удаление контента"""
        content = await ContentCRUD.get_by_id(session, content_id)
        if content:
            await session.delete(content)
            await session.commit()
            return True
        return False


class TopicCRUD:
    """CRUD операции для тем"""

    @staticmethod
    async def create(session: AsyncSession, telegram_topic_id: int, name: str) -> Topic:
        """
        Создание новой темы

        Args:
            session: Сессия БД
            telegram_topic_id: ID темы в Telegram
            name: Название темы

        Returns:
            Созданная тема
        """
        topic = Topic(
            telegram_topic_id=telegram_topic_id,
            name=name,
            is_active=True
        )

        session.add(topic)
        await session.commit()
        await session.refresh(topic)

        return topic

    @staticmethod
    async def get_by_id(session: AsyncSession, topic_id: int) -> Optional[Topic]:
        """Получение темы по ID"""
        result = await session.execute(
            select(Topic).where(Topic.id == topic_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_telegram_id(session: AsyncSession, telegram_topic_id: int) -> Optional[Topic]:
        """Получение темы по Telegram ID"""
        result = await session.execute(
            select(Topic).where(Topic.telegram_topic_id == telegram_topic_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_all(session: AsyncSession) -> List[Topic]:
        """Получение всех тем"""
        result = await session.execute(select(Topic))
        return list(result.scalars().all())

    @staticmethod
    async def get_active(session: AsyncSession) -> List[Topic]:
        """Получение всех активных тем"""
        result = await session.execute(
            select(Topic).where(Topic.is_active == True)
        )
        return list(result.scalars().all())

    @staticmethod
    async def update(session: AsyncSession, topic_id: int, **kwargs) -> Optional[Topic]:
        """Обновление темы"""
        await session.execute(
            update(Topic)
            .where(Topic.id == topic_id)
            .values(**kwargs)
        )
        await session.commit()

        return await TopicCRUD.get_by_id(session, topic_id)

    @staticmethod
    async def delete(session: AsyncSession, topic_id: int) -> bool:
        """Удаление темы"""
        topic = await TopicCRUD.get_by_id(session, topic_id)
        if topic:
            await session.delete(topic)
            await session.commit()
            return True
        return False