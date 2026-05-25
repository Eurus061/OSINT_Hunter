import asyncio
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.database.models import Base
from app.database.engine import get_db
from app.state import make_initial_state

# 使用内存 SQLite 进行测试
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
def sample_state():
    """空初始状态 fixture，用于测空数据路径"""
    return make_initial_state(keywords=["test"])

@pytest_asyncio.fixture(scope="session")
async def db_engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()

@pytest_asyncio.fixture
async def db_session_factory(db_engine, monkeypatch):
    """提供一个干净的数据库会话工厂，并在测试结束后回滚"""
    connection = await db_engine.connect()
    trans = await connection.begin()
    
    Session = async_sessionmaker(
        bind=connection,
        expire_on_commit=False,
        class_=AsyncSession
    )
    
    # 模拟 app.database.engine.AsyncSessionLocal 以便各处使用测试库
    monkeypatch.setattr("app.database.engine.AsyncSessionLocal", Session)
    monkeypatch.setattr("app.main.AsyncSessionLocal", Session)
    monkeypatch.setattr("app.database.crud.AsyncSessionLocal", Session)
    
    yield Session
    
    await trans.rollback()
    await connection.close()
