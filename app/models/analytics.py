from datetime import datetime
from sqlalchemy import String, select, DateTime, desc, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column
from database.session import Base


class Record(Base):
    id: Mapped[int] = mapped_column(primary_key=True)
    enter_page: Mapped[str] = mapped_column(String, nullable=False)
    order_page_roistat: Mapped[str] = mapped_column(String, nullable=True)
    order_page_metrika: Mapped[str] = mapped_column(String, nullable=True)
    request: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    order_id: Mapped[str] = mapped_column(String, nullable=False)
    client_id: Mapped[int] = mapped_column(String, nullable=False)
    client_name: Mapped[str] = mapped_column(String, nullable=True)
    client_email: Mapped[str] = mapped_column(String, nullable=True)
    client_phone: Mapped[str] = mapped_column(String, nullable=True)
    # domain: Mapped[str] = mapped_column(String, nullable=False)
    url: Mapped[str] = mapped_column(String, nullable=True)
    creation_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    update_date: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    city: Mapped[str] = mapped_column(String, nullable=True)
    project_name: Mapped[str] = mapped_column(String, nullable=True)
    price: Mapped[int] = mapped_column(String, nullable=True)
    project: Mapped[int]
    @classmethod
    async def get_last(cls, database_session: AsyncSession):
        _stmt = select(cls).order_by(desc("update_date")).limit(1)
        _result = await database_session.execute(_stmt)
        return _result.scalar()

    @classmethod
    async def get_by(
        cls,
        database_session: AsyncSession,
        start_date: datetime = None,
        end_date: datetime = None,
        limit: int = 10000,
        offset: int = None,
        project: int = None
    ):
        _stmt = select(cls)

        # Фильтрация по диапазону дат
        if start_date and end_date:
            _stmt = _stmt.where(and_(cls.creation_date >= start_date, cls.creation_date <= end_date))
        elif start_date:
            _stmt = _stmt.where(cls.creation_date >= start_date)
        elif end_date:
            _stmt = _stmt.where(cls.creation_date <= end_date)

        # Установка лимита и смещения если они указаны
        if limit is not None:
            _stmt = _stmt.limit(limit)
        if offset is not None:
            _stmt = _stmt.offset(offset)
        if project is not None:
            _stmt = _stmt.filter(Record.project == project)
        _result = await database_session.execute(_stmt)
        return _result.scalars().all()
