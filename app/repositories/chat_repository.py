import asyncio

from uuid import uuid4
from datetime import datetime, timezone

from app.schemas.chat_schema import (
    ChatSession,
    ChatMessage
)


class ChatRepository:

    def __init__(self):

        self.sessions = {}

        self.locks = {}


    # Create session
    def create_session(
        self,
        title,
        assistant_type
    ):

        session_id = str(uuid4())

        now = datetime.now(timezone.utc)

        session = ChatSession(
            session_id=session_id,
            title=title,
            assistant_type=assistant_type,
            created_at=now,
            updated_at=now
        )

        self.sessions[session_id] = session

        self.locks[session_id] = asyncio.Lock()

        return session


    # Get a single session
    def get_session(self, session_id):

        session = self.sessions.get(session_id)

        if session is None:

            raise KeyError("Session not found")

        return session


    # Get all sessions
    def get_sessions(self):

        return sorted(
            self.sessions.values(),
            key=lambda session: session.updated_at,
            reverse=True
        )


    # Get session lock
    def get_lock(self, session_id):

        self.get_session(session_id)

        return self.locks[session_id]


    # Save a completed conversation turn
    def save_turn(
        self,
        session_id,
        question,
        answer
    ):

        session = self.get_session(session_id)

        now = datetime.now(timezone.utc)

        session.messages.extend([
            ChatMessage(
                role="user",
                content=question,
                created_at=now
            ),
            ChatMessage(
                role="model",
                content=answer,
                created_at=now
            )
        ])

        session.updated_at = now

        return session


    # Clear history
    def clear_history(self, session_id):

        session = self.get_session(session_id)

        session.messages.clear()

        session.updated_at = datetime.now(
            timezone.utc
        )

        return session


    # Delete session
    def delete_session(self, session_id):

        self.get_session(session_id)

        del self.sessions[session_id]

        del self.locks[session_id]


chat_repository = ChatRepository()