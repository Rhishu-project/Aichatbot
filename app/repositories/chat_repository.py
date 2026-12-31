import asyncio

from uuid import uuid4
from datetime import datetime, timezone

from app.config.database import (
    sessions_collection,
    messages_collection
)


class ChatRepository:

    def __init__(self):

        self.locks = {}


    def get_lock(self, session_id):

        return self.locks.setdefault(
            session_id,
            asyncio.Lock()
        )


    async def create_session(
        self,
        user_id,
        title,
        assistant_type
    ):

        now = datetime.now(timezone.utc)

        session = {
            "_id": str(uuid4()),
            "user_id": user_id,
            "title": title,
            "assistant_type": assistant_type,
            "created_at": now,
            "updated_at": now
        }

        await sessions_collection.insert_one(
            session
        )

        return session


    async def get_session(
        self,
        user_id,
        session_id
    ):

        session = await sessions_collection.find_one({
            "_id": session_id,
            "user_id": user_id
        })

        if session is None:

            raise KeyError("Session not found")

        return session


    async def get_sessions(self, user_id):

        cursor = sessions_collection.find({
            "user_id": user_id
        }).sort([
            ("updated_at", -1),
            ("_id", -1)
        ])

        return await cursor.to_list(length=100)


    async def get_history(
        self,
        user_id,
        session_id,
        limit=50,
        skip=0
    ):

        await self.get_session(
            user_id,
            session_id
        )

        cursor = messages_collection.find({
            "user_id": user_id,
            "session_id": session_id
        }).sort([
            ("created_at", -1),
            ("_id", -1)
        ]).skip(skip).limit(limit)

        turns = await cursor.to_list(
            length=limit
        )

        history = []

        for turn in reversed(turns):

            for message in turn["messages"]:

                history.append({
                    **message,
                    "created_at": turn["created_at"]
                })

        return history


    async def save_turn(
        self,
        user_id,
        session_id,
        question,
        answer
    ):

        await self.get_session(
            user_id,
            session_id
        )

        now = datetime.now(timezone.utc)

        turn = {
            "_id": str(uuid4()),
            "user_id": user_id,
            "session_id": session_id,
            "messages": [
                {
                    "role": "user",
                    "content": question
                },
                {
                    "role": "model",
                    "content": answer
                }
            ],
            "created_at": now
        }

        await messages_collection.insert_one(
            turn
        )

        await sessions_collection.update_one(
            {
                "_id": session_id,
                "user_id": user_id
            },
            {
                "$set": {
                    "updated_at": now
                }
            }
        )

        return turn


    async def rename_session(
        self,
        user_id,
        session_id,
        title
    ):

        await self.get_session(
            user_id,
            session_id
        )

        await sessions_collection.update_one(
            {
                "_id": session_id,
                "user_id": user_id
            },
            {
                "$set": {
                    "title": title,
                    "updated_at": datetime.now(
                        timezone.utc
                    )
                }
            }
        )

        return await self.get_session(
            user_id,
            session_id
        )


    async def clear_history(
        self,
        user_id,
        session_id
    ):

        await self.get_session(
            user_id,
            session_id
        )

        await messages_collection.delete_many({
            "user_id": user_id,
            "session_id": session_id
        })


    async def delete_session(
        self,
        user_id,
        session_id
    ):

        await self.get_session(
            user_id,
            session_id
        )

        await messages_collection.delete_many({
            "user_id": user_id,
            "session_id": session_id
        })

        await sessions_collection.delete_one({
            "_id": session_id,
            "user_id": user_id
        })


chat_repository = ChatRepository()