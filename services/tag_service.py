from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional

from models.models import Tag
from schemas.schemas import TagCreate, TagUpdate
from services.device_service import get_device_by_id
from loglib import logger


async def tag_create(db: AsyncSession, tag_data: TagCreate) -> Tag:
    """Создать описание тега у устройства"""
    device = await get_device_by_id(db, tag_data.device_id)
    if not device:
        raise ValueError(f"Устройство с id={tag_data.device_id} не найдено")

    exist_tag = await get_tag_by_name(db, tag_data.name, tag_data.device_id)
    if exist_tag:
        raise ValueError(
            f"Тег '{tag_data.name}' уже существует у устройства '{device.name}'")

    db_tag = Tag(
        device_id=tag_data.device_id,
        name=tag_data.name,
        description=tag_data.description,
        unit=tag_data.unit,
        is_active=1 if tag_data.is_active else 0
    )

    db.add(db_tag)
    await db.commit()
    await db.refresh(db_tag)
    return db_tag


async def get_tags(db: AsyncSession, tag_active: bool = False,
                   device_id: Optional[int] = None) -> List[Tag]:
    """Получить список тегов, опционально по устройству"""
    query = select(Tag)

    if tag_active:
        query = query.where(Tag.is_active == 1)
    if device_id is not None:
        query = query.where(Tag.device_id == device_id)

    result = await db.execute(query)
    return list(result.scalars().all())


async def get_device_tags(db: AsyncSession, device_id: int) -> List[Tag]:
    """Получить список тегов конкретного устройства"""
    result = await db.execute(
        select(Tag)
        .where(Tag.device_id == device_id)
        .order_by(Tag.name)
    )
    return list(result.scalars().all())


async def get_tag_by_id(db: AsyncSession, tag_id: int) -> Optional[Tag]:
    """Получить тег по ID"""
    result = await db.execute(
        select(Tag).where(Tag.id == tag_id)
    )
    return result.scalar_one_or_none()


async def get_tag_by_name(db: AsyncSession, name: str,
                          device_id: Optional[int] = None) -> Optional[Tag]:
    """Получить тег по имени (опционально в рамках устройства)"""
    query = select(Tag).where(Tag.name == name)
    if device_id is not None:
        query = query.where(Tag.device_id == device_id)
    result = await db.execute(query)
    return result.scalar_one_or_none()


async def tag_update(db: AsyncSession, tag_id: int, tag_data: TagUpdate) -> Optional[Tag]:
    """Обновить описание тега"""
    tag = await get_tag_by_id(db, tag_id)
    if not tag:
        return None

    updates = tag_data.model_dump(exclude_unset=True)
    if "name" in updates and updates["name"] != tag.name:
        exist_tag = await get_tag_by_name(db, updates["name"], tag.device_id)
        if exist_tag:
            raise ValueError(
                f"Тег '{updates['name']}' уже существует у этого устройства")

    for field, value in updates.items():
        if field == "is_active":
            value = 1 if value else 0
        setattr(tag, field, value)

    await db.commit()
    await db.refresh(tag)
    return tag


async def delete_tag(db: AsyncSession, tag_id: int) -> bool:
    """Удалить тег"""
    tag = await get_tag_by_id(db, tag_id)
    if not tag:
        return False

    await db.delete(tag)
    await db.commit()
    return True
