"""Tier 2 Memory - PostgreSQL-based session storage.

Provides persistent session memory with ACID guarantees.
"""

import json
from datetime import datetime
from typing import Any, Optional

import sqlalchemy as sa
from sqlalchemy import Column, String, DateTime, JSON, Integer, Text, ForeignKeyConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import declarative_base, sessionmaker
import structlog

from ai_os.core.exceptions import MemoryIsolationError
from ai_os.observability.metrics import MEMORY_OPERATIONS, MEMORY_LATENCY, timed

logger = structlog.get_logger()

Base = declarative_base()


class SessionMemoryRecord(Base):
    """SQLAlchemy model for session memory."""
    __tablename__ = 'session_memory'

    session_id = Column(UUID(as_uuid=True), primary_key=True)
    namespace = Column(String(100), primary_key=True)
    key = Column(String(255), primary_key=True)
    value = Column(JSONB, nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


class AuditLogRecord(Base):
    """SQLAlchemy model for audit log."""
    __tablename__ = 'audit_log'

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime(timezone=True), default=datetime.utcnow)
    session_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    user_id = Column(String(255), nullable=True)
    action_type = Column(String(100), nullable=False, index=True)
    action_details = Column(JSONB, default={})
    risk_score = Column(Integer, nullable=True)
    verdict = Column(String(50), nullable=True)
    duration_ms = Column(Integer, nullable=True)


class Tier2Memory:
    """PostgreSQL-based session memory.

    Provides persistent storage with ACID guarantees for session data.
    """

    def __init__(self, session_factory: sessionmaker):
        """Initialize Tier 2 memory.

        Args:
            session_factory: SQLAlchemy async session factory
        """
        self.session_factory = session_factory

    @timed(MEMORY_LATENCY, labels={"tier": "session", "operation": "get"})
    async def get(
        self,
        session_id: str,
        namespace: str,
        key: str
    ) -> Optional[Any]:
        """Get a value from session memory.

        Args:
            session_id: Session ID
            namespace: Key namespace
            key: The key

        Returns:
            The stored value or None
        """
        async with self.session_factory() as session:
            result = await session.execute(
                sa.select(SessionMemoryRecord.value).where(
                    SessionMemoryRecord.session_id == session_id,
                    SessionMemoryRecord.namespace == namespace,
                    SessionMemoryRecord.key == key
                )
            )
            row = result.scalar_one_or_none()

            if row is None:
                MEMORY_OPERATIONS.labels(
                    tier="session",
                    operation="get",
                    result="miss"
                ).inc()
                return None

            MEMORY_OPERATIONS.labels(
                tier="session",
                operation="get",
                result="hit"
            ).inc()

            return row

    @timed(MEMORY_LATENCY, labels={"tier": "session", "operation": "set"})
    async def set(
        self,
        session_id: str,
        namespace: str,
        key: str,
        value: Any
    ) -> None:
        """Set a value in session memory.

        Args:
            session_id: Session ID
            namespace: Key namespace
            key: The key
            value: Value to store
        """
        async with self.session_factory() as session:
            # Try to update first
            result = await session.execute(
                sa.update(SessionMemoryRecord)
                .where(
                    SessionMemoryRecord.session_id == session_id,
                    SessionMemoryRecord.namespace == namespace,
                    SessionMemoryRecord.key == key
                )
                .values(
                    value=value,
                    updated_at=datetime.utcnow()
                )
            )

            # If no row updated, insert
            if result.rowcount == 0:
                record = SessionMemoryRecord(
                    session_id=session_id,
                    namespace=namespace,
                    key=key,
                    value=value
                )
                session.add(record)

            await session.commit()

            MEMORY_OPERATIONS.labels(
                tier="session",
                operation="set",
                result="success"
            ).inc()

            logger.debug(
                "Tier 2 value set",
                session_id=session_id,
                namespace=namespace,
                key=key
            )

    @timed(MEMORY_LATENCY, labels={"tier": "session", "operation": "delete"})
    async def delete(
        self,
        session_id: str,
        namespace: str,
        key: str
    ) -> bool:
        """Delete a value from session memory.

        Args:
            session_id: Session ID
            namespace: Key namespace
            key: The key

        Returns:
            True if deleted, False if not found
        """
        async with self.session_factory() as session:
            result = await session.execute(
                sa.delete(SessionMemoryRecord).where(
                    SessionMemoryRecord.session_id == session_id,
                    SessionMemoryRecord.namespace == namespace,
                    SessionMemoryRecord.key == key
                )
            )
            await session.commit()

            deleted = result.rowcount > 0

            MEMORY_OPERATIONS.labels(
                tier="session",
                operation="delete",
                result="success" if deleted else "not_found"
            ).inc()

            return deleted

    async def list_keys(
        self,
        session_id: str,
        namespace: Optional[str] = None
    ) -> list[str]:
        """List keys in session memory.

        Args:
            session_id: Session ID
            namespace: Optional namespace filter

        Returns:
            List of keys
        """
        async with self.session_factory() as session:
            query = sa.select(
                SessionMemoryRecord.namespace,
                SessionMemoryRecord.key
            ).where(
                SessionMemoryRecord.session_id == session_id
            )

            if namespace:
                query = query.where(SessionMemoryRecord.namespace == namespace)

            result = await session.execute(query)
            rows = result.all()

            return [f"{row.namespace}:{row.key}" for row in rows]

    async def clear_session(self, session_id: str) -> int:
        """Clear all data for a session.

        Args:
            session_id: Session ID

        Returns:
            Number of records deleted
        """
        async with self.session_factory() as session:
            result = await session.execute(
                sa.delete(SessionMemoryRecord).where(
                    SessionMemoryRecord.session_id == session_id
                )
            )
            await session.commit()

            count = result.rowcount
            logger.info("Cleared session from Tier 2", session_id=session_id, records_deleted=count)
            return count

    async def log_audit_event(
        self,
        session_id: Optional[str],
        user_id: Optional[str],
        action_type: str,
        action_details: dict,
        risk_score: Optional[int] = None,
        verdict: Optional[str] = None,
        duration_ms: Optional[int] = None
    ) -> None:
        """Log an audit event.

        Args:
            session_id: Session ID
            user_id: User ID
            action_type: Type of action
            action_details: Action details
            risk_score: Optional risk score
            verdict: Optional verdict
            duration_ms: Optional duration
        """
        async with self.session_factory() as session:
            record = AuditLogRecord(
                session_id=session_id,
                user_id=user_id,
                action_type=action_type,
                action_details=action_details,
                risk_score=risk_score,
                verdict=verdict,
                duration_ms=duration_ms
            )
            session.add(record)
            await session.commit()

            logger.debug(
                "Audit event logged",
                session_id=session_id,
                action_type=action_type
            )
