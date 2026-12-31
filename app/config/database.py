import os

from dotenv import load_dotenv
from pymongo import AsyncMongoClient

load_dotenv()

mongo_client = AsyncMongoClient(
    os.getenv(
        "MONGO_URI",
        "mongodb://localhost:27017"
    ),
    serverSelectionTimeoutMS=5000,
    tz_aware=True
)

db = mongo_client[
    os.getenv("MONGO_DB", "ai_assistant")
]

users_collection = db["users"]

sessions_collection = db["chat_sessions"]

messages_collection = db["chat_messages"]


async def connect_database():

    await mongo_client.admin.command("ping")

    await users_collection.create_index(
        "email",
        unique=True
    )

    await sessions_collection.create_index([
        ("user_id", 1),
        ("updated_at", -1)
    ])

    await messages_collection.create_index([
        ("user_id", 1),
        ("session_id", 1),
        ("created_at", -1),
        ("_id", -1)
    ])

    print("MongoDB connected successfully")


async def close_database():

    await mongo_client.close()