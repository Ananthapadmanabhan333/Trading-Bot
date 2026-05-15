"""
Database connection and session management
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from redis import asyncio as aioredis
from motor.motor_asyncio import AsyncIOMotorClient
import logging

from app.config import settings

logger = logging.getLogger(__name__)

# SQLAlchemy Base
Base = declarative_base()

# Database engine (TimescaleDB/PostgreSQL)
engine = create_async_engine(
    settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://"),
    pool_size=settings.DATABASE_POOL_SIZE,
    max_overflow=settings.DATABASE_MAX_OVERFLOW,
    echo=settings.ENV == "development"
)

# Session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# Redis client
redis_client = None

# MongoDB client
mongo_client = None
mongo_db = None


async def init_db():
    """Initialize database connections"""
    global redis_client, mongo_client, mongo_db
    
    # Initialize TimescaleDB
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("✅ TimescaleDB initialized")
    
    # Initialize Redis
    redis_client = await aioredis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True
    )
    await redis_client.ping()
    logger.info("✅ Redis connected")
    
    # Initialize MongoDB
    mongo_client = AsyncIOMotorClient(settings.MONGODB_URL)
    mongo_db = mongo_client[settings.MONGODB_DB_NAME]
    logger.info("✅ MongoDB connected")


async def close_db():
    """Close database connections"""
    global redis_client, mongo_client
    
    if redis_client:
        await redis_client.close()
        logger.info("✅ Redis connection closed")
    
    if mongo_client:
        mongo_client.close()
        logger.info("✅ MongoDB connection closed")
    
    await engine.dispose()
    logger.info("✅ Database engine disposed")


async def get_db():
    """Dependency to get database session"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


def get_redis():
    """Get Redis client"""
    return redis_client


def get_mongo_db():
    """Get MongoDB database"""
    return mongo_db
