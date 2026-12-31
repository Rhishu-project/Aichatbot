import json
import logging

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import StreamingResponse
from google.genai import errors
from app.core.security import get_current_user

from app.schemas.chat_schema import (
    CreateSessionRequest,
    SendMessageRequest,
    UpdateSessionRequest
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

async def require_session(user_id, session_id):
    try:
        return await chat_repository.get_session(
            user_id,
            session_id
        )

    except KeyError:
        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )

# 1. Create new session
@router.post("/sessions", status_code=201)
async def create_session(
    request: CreateSessionRequest,
    user=Depends(get_current_user)
):

    session = await chat_repository.create_session(
        user["id"],
        request.title,
        request.assistant_type
    )

    return {
        "message": "Session created",
        "data": session
    }


# 2. Get all sessions
@router.get("/sessions")
async def get_sessions(user=Depends(get_current_user)):

    sessions =await chat_repository.get_sessions(user["id"])

    return {
        "total": len(sessions),
        "data": sessions
    }


# 3. Get conversation history
@router.get("/sessions/{session_id}/history")
async def get_history(session_id: str,
    limit: int = Query(50, ge=1, le=100),
    skip: int = Query(0, ge=0), 
    user=Depends(get_current_user)
    ):

    try:
        await require_session(
            user["id"],
            session_id
        )
        history = await chat_repository.get_history(
            user["id"],
            session_id,
            limit,
            skip
        )

        return {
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
    request: SendMessageRequest,
    user=Depends(get_current_user)
):

    try:

        return await chatbot_service.send_message(
            user["id"],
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

@router.post("/sessions/{session_id}/stream")
async def stream_message(
    session_id: str,
    request: SendMessageRequest,
    user=Depends(get_current_user)
):

    await require_session(
        user["id"],
        session_id
    )

    async def event_stream():

        try:

            async for chunk in (
                chatbot_service.stream_message(
                    user["id"],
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

            logger.error("Chat stream failed")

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


@router.patch("/sessions/{session_id}")
async def rename_session(
    session_id: str,
    request: UpdateSessionRequest,
    user=Depends(get_current_user)
):

    await require_session(
        user["id"],
        session_id
    )

    async with chat_repository.get_lock(session_id):

        await require_session(
            user["id"],
            session_id
        )

        session = await chat_repository.rename_session(
            user["id"],
            session_id,
            request.title
        )

    return {
        "data": session
    }


@router.delete("/sessions/{session_id}/history")
async def clear_history(
    session_id: str,
    user=Depends(get_current_user)
):

    await require_session(
        user["id"],
        session_id
    )

    async with chat_repository.get_lock(session_id):

        await require_session(
            user["id"],
            session_id
        )

        await chat_repository.clear_history(
            user["id"],
            session_id
        )

    return {
        "message": "History cleared"
    }


@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    user=Depends(get_current_user)
):

    await require_session(
        user["id"],
        session_id
    )

    async with chat_repository.get_lock(session_id):

        await require_session(
            user["id"],
            session_id
        )

        await chat_repository.delete_session(
            user["id"],
            session_id
        )

    return {
        "message": "Session deleted"
    }