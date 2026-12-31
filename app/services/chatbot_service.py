import os
import time
import random
import asyncio

from google.genai import types, errors

from app.services.gemini_service import (
    client,
    MODEL
)

from app.repositories.chat_repository import (
    chat_repository
)

from app.prompts.chatbot_prompts import (
    get_system_instruction
)


MAX_HISTORY = max(
    2,
    int(os.getenv(
        "CHAT_MAX_HISTORY_MESSAGES",
        "20"
    ))
)

# Keep complete user/model message pairs
MAX_HISTORY -= MAX_HISTORY % 2


class ChatbotService:

    def __init__(self):

        self.repository = chat_repository

        self.model = MODEL


    # Create session
    def create_session(
        self,
        title,
        assistant_type
    ):

        return self.repository.create_session(
            title,
            assistant_type
        )


    # Get session list
    def get_sessions(self):

        return self.repository.get_sessions()


    # Get conversation history
    def get_history(self, session_id):

        session = self.repository.get_session(
            session_id
        )

        return session.messages


    # Prepare Gemini conversation context
    def prepare_contents(
        self,
        session,
        question
    ):

        contents = []

        recent_messages = (
            session.messages[-MAX_HISTORY:]
        )

        for message in recent_messages:

            contents.append(
                types.Content(
                    role=message.role,
                    parts=[
                        types.Part.from_text(
                            text=message.content
                        )
                    ]
                )
            )

        # Add current user message
        contents.append(
            types.Content(
                role="user",
                parts=[
                    types.Part.from_text(
                        text=question
                    )
                ]
            )
        )

        return contents


    # Prepare Gemini configuration
    def prepare_config(self, session):

        return types.GenerateContentConfig(
            system_instruction=(
                get_system_instruction(
                    session.assistant_type
                )
            ),
            temperature=float(
                os.getenv(
                    "GEMINI_TEMPERATURE",
                    "0.7"
                )
            ),
            max_output_tokens=int(
                os.getenv(
                    "GEMINI_MAX_TOKENS",
                    "2048"
                )
            )
        )


    # Gemini generation with retry
    async def generate_with_retry(
        self,
        contents,
        config
    ):

        max_attempts = 5

        for attempt in range(max_attempts):

            try:

                return await (
                    client.aio.models.generate_content(
                        model=self.model,
                        contents=contents,
                        config=config
                    )
                )

            except errors.APIError as error:

                if error.code not in (
                    429, 500, 502, 503, 504
                ):
                    raise

                if attempt == max_attempts - 1:
                    raise

                delay = 2 ** attempt

                jitter = random.uniform(
                    0,
                    0.5
                )

                await asyncio.sleep(
                    delay + jitter
                )


    # Send normal chatbot message
    async def send_message(
        self,
        session_id,
        question
    ):

        lock = self.repository.get_lock(
            session_id
        )

        async with lock:

            start_time = time.perf_counter()

            session = self.repository.get_session(
                session_id
            )

            contents = self.prepare_contents(
                session,
                question
            )

            config = self.prepare_config(
                session
            )

            response = await self.generate_with_retry(
                contents,
                config
            )

            answer = response.text

            if not answer:

                raise ValueError(
                    "Gemini returned no text"
                )

            # Save only after successful generation
            self.repository.save_turn(
                session_id,
                question,
                answer
            )

            usage = response.usage_metadata

            return {
                "session_id": session_id,
                "answer": answer,
                "model": self.model,
                "response_time": round(
                    time.perf_counter() - start_time,
                    3
                ),
                "usage": {
                    "input_tokens": (
                        usage.prompt_token_count or 0
                        if usage else 0
                    ),
                    "output_tokens": (
                        usage.candidates_token_count or 0
                        if usage else 0
                    ),
                    "thinking_tokens": (
                        usage.thoughts_token_count or 0
                        if usage else 0
                    ),
                    "total_tokens": (
                        usage.total_token_count or 0
                        if usage else 0
                    )
                }
            }


    # Streaming chatbot with memory
    async def stream_message(
        self,
        session_id,
        question
    ):

        lock = self.repository.get_lock(
            session_id
        )

        async with lock:

            session = self.repository.get_session(
                session_id
            )

            contents = self.prepare_contents(
                session,
                question
            )

            config = self.prepare_config(
                session
            )

            stream = await (
                client.aio.models.generate_content_stream(
                    model=self.model,
                    contents=contents,
                    config=config
                )
            )

            answer_parts = []

            async for chunk in stream:

                if chunk.text:

                    answer_parts.append(
                        chunk.text
                    )

                    yield chunk.text

            complete_answer = "".join(
                answer_parts
            )

            if not complete_answer:

                raise ValueError(
                    "No text returned by Gemini"
                )

            # Save complete streamed response
            self.repository.save_turn(
                session_id,
                question,
                complete_answer
            )


    # Clear conversation history
    async def clear_history(self, session_id):

        lock = self.repository.get_lock(
            session_id
        )

        async with lock:

            return self.repository.clear_history(
                session_id
            )


    # Delete conversation
    async def delete_session(self, session_id):

        lock = self.repository.get_lock(
            session_id
        )

        async with lock:

            self.repository.delete_session(
                session_id
            )


chatbot_service = ChatbotService()