import json
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Column, DateTime, String, Text, select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from core.config import get_settings


class Base(DeclarativeBase):
    pass


class Job(Base):
    __tablename__ = "jobs"
    id = Column(String, primary_key=True)
    ticker = Column(String, nullable=False)
    query = Column(String, nullable=True)
    status = Column(String, nullable=False, default="pending")
    error = Column(String, nullable=True)
    created_at = Column(DateTime)
    updated_at = Column(DateTime)


class Result(Base):
    __tablename__ = "results"
    job_id = Column(String, primary_key=True)
    data = Column(Text, nullable=False)
    created_at = Column(DateTime)


class AsyncStorage:
    def __init__(self):
        settings = get_settings()
        self._engine = create_async_engine(settings.db_url)
        self._session_factory = sessionmaker(
            self._engine, class_=AsyncSession, expire_on_commit=False
        )

    async def init_db(self) -> None:
        async with self._engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def create_job(self, job_id: str, ticker: str, query: str) -> None:
        now = datetime.now(timezone.utc)
        async with self._session_factory() as session:
            session.add(
                Job(
                    id=job_id,
                    ticker=ticker,
                    query=query,
                    status="pending",
                    created_at=now,
                    updated_at=now,
                )
            )
            await session.commit()

    async def set_status(
        self, job_id: str, status: str, error: Optional[str] = None
    ) -> None:
        async with self._session_factory() as session:
            job = await session.get(Job, job_id)
            if job is not None:
                job.status = status
                job.error = error
                job.updated_at = datetime.now(timezone.utc)
                await session.commit()

    async def save_result(self, job_id: str, data: dict) -> None:
        async with self._session_factory() as session:
            session.add(
                Result(
                    job_id=job_id,
                    data=json.dumps(data, default=str),
                    created_at=datetime.now(timezone.utc),
                )
            )
            await session.commit()

    async def get_job(self, job_id: str) -> Optional[dict]:
        async with self._session_factory() as session:
            job = await session.get(Job, job_id)
            if job is None:
                return None
            return {
                "id": job.id,
                "ticker": job.ticker,
                "query": job.query,
                "status": job.status,
                "error": job.error,
                "created_at": job.created_at,
                "updated_at": job.updated_at,
            }

    async def get_result(self, job_id: str) -> Optional[dict]:
        async with self._session_factory() as session:
            row = await session.get(Result, job_id)
            if row is None:
                return None
            return json.loads(row.data)

    async def get_history(
        self, limit: int = 20, status: Optional[str] = None
    ) -> list[dict]:
        async with self._session_factory() as session:
            stmt = select(Job).order_by(Job.created_at.desc()).limit(limit)
            if status is not None:
                stmt = stmt.where(Job.status == status)
            rows = await session.execute(stmt)
            return [
                {
                    "id": j.id,
                    "ticker": j.ticker,
                    "query": j.query,
                    "status": j.status,
                    "error": j.error,
                    "created_at": j.created_at,
                    "updated_at": j.updated_at,
                }
                for j in rows.scalars().all()
            ]


storage = AsyncStorage()
