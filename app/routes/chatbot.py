import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from google.genai import errors

from app.schemas.chat_schema import (
    CreateSessionRequest,
    SendMessageRequest
)

from app.services.chatbot_service import (
    chatbot_service
)

from app.repositories.chat_repository import (
    chat_repository
)


router = APIRouter(
    prefix="/api/chatbot",
    tags=["AI Chatbot"]
)

logger = logging.getLogger(__name__)


# 1. Create new session
@router.post("/sessions", status_code=201)
async def create_session(
    request: CreateSessionRequest
):

    session = chatbot_service.create_session(
        request.title,
        request.assistant_type
    )

    return {
        "message": "Session created successfully",
        "data": session.model_dump()
    }


# 2. Get all sessions
@router.get("/sessions")
async def get_sessions():

    sessions = chatbot_service.get_sessions()

    return {
        "total": len(sessions),
        "data": [
            session.model_dump(
                exclude={"messages"}
            )
            for session in sessions
        ]
    }


# 3. Get conversation history
@router.get("/sessions/{session_id}/history")
async def get_history(session_id: str):

    try:

        history = chatbot_service.get_history(
            session_id
        )

        return {
            "session_id": session_id,
            "total_messages": len(history),
            "data": history
        }

    except KeyError:

        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )


# 4. Send message
@router.post("/sessions/{session_id}/message")
async def send_message(
    session_id: str,
    request: SendMessageRequest
):

    try:

        return await chatbot_service.send_message(
            session_id,
            request.message
        )

    except KeyError:

        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )

    except errors.APIError as error:

        logger.warning(
            "Gemini API error: %s",
            error.code
        )

        raise HTTPException(
            status_code=(
                429 if error.code == 429 else 502
            ),
            detail="Gemini API request failed"
        )

    except ValueError:

        raise HTTPException(
            status_code=502,
            detail="Invalid AI response"
        )


# 5. Stream message
@router.post("/sessions/{session_id}/stream")
async def stream_message(
    session_id: str,
    request: SendMessageRequest
):

    try:

        chat_repository.get_session(
            session_id
        )

    except KeyError:

        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )

    async def event_stream():

        import json

        try:

            async for chunk in (
                chatbot_service.stream_message(
                    session_id,
                    request.message
                )
            ):

                data = json.dumps({
                    "text": chunk
                })

                yield (
                    f"event: message\n"
                    f"data: {data}\n\n"
                )

            yield (
                "event: done\n"
                "data: {}\n\n"
            )

        except Exception:

            logger.error(
                "Chat streaming failed"
            )

            yield (
                "event: error\n"
                'data: {"message":"Stream failed"}\n\n'
            )

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )


# 6. Clear conversation history
@router.delete("/sessions/{session_id}/history")
async def clear_history(session_id: str):

    try:

        await chatbot_service.clear_history(
            session_id
        )

        return {
            "message": "History cleared successfully"
        }

    except KeyError:

        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )


# 7. Delete session
@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):

    try:

        await chatbot_service.delete_session(
            session_id
        )

        return {
            "message": "Session deleted successfully"
        }

    except KeyError:

        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )