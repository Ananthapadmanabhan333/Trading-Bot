# Make app a package
from app.config import settings
from app.database import get_db, get_redis, get_mongo_db

__all__ = ["settings", "get_db", "get_redis", "get_mongo_db"]
