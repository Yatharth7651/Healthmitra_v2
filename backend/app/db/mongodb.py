import certifi
import logging
from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

logger = logging.getLogger(__name__)


class Database:
    client: AsyncIOMotorClient = None
    db = None


db_instance = Database()


async def connect_to_mongo():
    logger.info("Connecting to MongoDB...")
    client_kwargs = {
        "serverSelectionTimeoutMS": 10000,
        "connectTimeoutMS": 10000,
        "socketTimeoutMS": 15000,
    }

    uri_lower = settings.MONGODB_URI.lower()
    if "mongodb+srv://" in uri_lower or "tls=true" in uri_lower or "ssl=true" in uri_lower:
        try:
            client_kwargs["tlsCAFile"] = certifi.where()
        except Exception as e:
            logger.warning(f"Could not load certifi CA file: {e}")

    db_instance.client = AsyncIOMotorClient(settings.MONGODB_URI, **client_kwargs)
    db_instance.db = db_instance.client[settings.MONGODB_DB_NAME]
    await db_instance.client.admin.command("ping")

    # Core indexes
    await db_instance.db["users"].create_index("email", unique=True)
    await db_instance.db["patients"].create_index("user_id", unique=True)
    await db_instance.db["patients"].create_index("asha_id")
    await db_instance.db["audit_logs"].create_index("timestamp")
    await db_instance.db["revoked_tokens"].create_index("token_hash", unique=True)
    await db_instance.db["revoked_tokens"].create_index("expires_at", expireAfterSeconds=0)

    # Merged feature indexes (triage history, report history, chat sessions, claims)
    await db_instance.db["triage_records"].create_index([("user_id", 1), ("created_at", -1)])
    await db_instance.db["reports"].create_index([("user_id", 1), ("created_at", -1)])
    await db_instance.db["chat_sessions"].create_index([("user_id", 1), ("updated_at", -1)])
    await db_instance.db["chat_sessions"].create_index([("user_id", 1), ("session_id", 1)], unique=True)
    await db_instance.db["scheme_claims"].create_index([("user_id", 1), ("created_at", -1)])

    logger.info("Connected to MongoDB and ensured indexes.")


async def close_mongo_connection():
    logger.info("Closing MongoDB connection...")
    if db_instance.client:
        db_instance.client.close()
    db_instance.client = None
    db_instance.db = None
    logger.info("MongoDB connection closed.")


def get_database():
    return db_instance.db
