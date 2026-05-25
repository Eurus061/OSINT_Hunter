import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import String, Text, Integer, DateTime, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(256))
    status: Mapped[str] = mapped_column(String(32), default="pending")
    params_json: Mapped[Optional[str]] = mapped_column(Text)
    total_items: Mapped[int] = mapped_column(Integer, default=0)
    new_items: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    items: Mapped[list["IntelItem"]] = relationship(back_populates="task")


class IntelItem(Base):
    __tablename__ = "intel_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    uid: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    title: Mapped[str] = mapped_column(Text)
    summary: Mapped[Optional[str]] = mapped_column(Text)
    content: Mapped[str] = mapped_column(Text)
    content_zh: Mapped[Optional[str]] = mapped_column(Text)
    source_name: Mapped[str] = mapped_column(String(128), index=True)
    source_url: Mapped[str] = mapped_column(Text)
    language: Mapped[str] = mapped_column(String(8), default="en")
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    confidence: Mapped[str] = mapped_column(String(16), default="medium")
    severity: Mapped[str] = mapped_column(String(16), default="unknown")
    attack_type: Mapped[Optional[str]] = mapped_column(String(32))
    cross_source_count: Mapped[int] = mapped_column(Integer, default=1)
    tags_json: Mapped[Optional[str]] = mapped_column(Text)
    actors_json: Mapped[Optional[str]] = mapped_column(Text)
    ttps_json: Mapped[Optional[str]] = mapped_column(Text)
    raw_meta_json: Mapped[Optional[str]] = mapped_column(Text)
    task_id: Mapped[Optional[str]] = mapped_column(ForeignKey("tasks.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    task: Mapped[Optional["Task"]] = relationship(back_populates="items")
    iocs: Mapped[list["IOC"]] = relationship(back_populates="intel", cascade="all, delete-orphan")


class CrawlSchedule(Base):
    __tablename__ = "crawl_schedules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(128))
    enabled: Mapped[bool] = mapped_column(default=True)
    keywords_json: Mapped[str] = mapped_column(Text)  # JSON array of keywords
    time_range: Mapped[str] = mapped_column(String(8), default="24h")
    target_type: Mapped[str] = mapped_column(String(8), default="all")
    interval_minutes: Mapped[int] = mapped_column(Integer, default=120)
    sources_json: Mapped[Optional[str]] = mapped_column(Text)  # null = all sources
    last_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    last_new_items: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))


class BriefingSchedule(Base):
    __tablename__ = "briefing_schedules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(128))
    enabled: Mapped[bool] = mapped_column(default=True)
    push_time: Mapped[str] = mapped_column(String(5), default="09:00")
    feishu_webhook_url: Mapped[Optional[str]] = mapped_column(Text)
    last_sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))


class IOC(Base):
    __tablename__ = "iocs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    intel_id: Mapped[str] = mapped_column(ForeignKey("intel_items.id"), index=True)
    ioc_type: Mapped[str] = mapped_column(String(32))
    value: Mapped[str] = mapped_column(Text, index=True)
    context: Mapped[Optional[str]] = mapped_column(Text)
    confidence: Mapped[str] = mapped_column(String(16), default="medium")
    occurrence_count: Mapped[int] = mapped_column(Integer, default=1)
    first_seen: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    intel: Mapped["IntelItem"] = relationship(back_populates="iocs")


async def init_db():
    from app.database.engine import engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

        # ── 增量列迁移 ──
        col_migrations = [
            ("iocs", "occurrence_count", "INTEGER DEFAULT 1"),
        ]
        for table, col, col_def in col_migrations:
            try:
                await conn.exec_driver_sql(
                    f"ALTER TABLE {table} ADD COLUMN {col} {col_def}"
                )
            except Exception:
                pass

        # ── FTS5 ──
        try:
            await conn.exec_driver_sql("""
                CREATE VIRTUAL TABLE IF NOT EXISTS intel_fts USING fts5(
                    title, summary, content, content_zh,
                    content='intel_items', content_rowid='rowid'
                );
                CREATE TRIGGER IF NOT EXISTS intel_fts_ai AFTER INSERT ON intel_items BEGIN
                    INSERT INTO intel_fts(rowid, title, summary, content, content_zh)
                    VALUES (new.rowid, new.title, new.summary, new.content, new.content_zh);
                END;
                CREATE TRIGGER IF NOT EXISTS intel_fts_ad AFTER DELETE ON intel_items BEGIN
                    INSERT INTO intel_fts(intel_fts, rowid, title, summary, content, content_zh)
                    VALUES ('delete', old.rowid, old.title, old.summary, old.content, old.content_zh);
                END;
                CREATE TRIGGER IF NOT EXISTS intel_fts_au AFTER UPDATE ON intel_items BEGIN
                    INSERT INTO intel_fts(intel_fts, rowid, title, summary, content, content_zh)
                    VALUES ('delete', old.rowid, old.title, old.summary, old.content, old.content_zh);
                    INSERT INTO intel_fts(rowid, title, summary, content, content_zh)
                    VALUES (new.rowid, new.title, new.summary, new.content, new.content_zh);
                END;
            """)
        except Exception:
            pass
