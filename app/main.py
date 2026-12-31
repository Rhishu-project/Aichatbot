from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from google.genai import errors
from app.routes.business_ai import router as business_ai_router

from app.services.gemini_service import (
    create_chat,
    generate_response,
    count_tokens,
    get_models,
    get_model_info,
    get_chat_history,
    generate_stream,
    generate_async_response,
    classify_complaint
)

app = FastAPI(
    title="Gemini HRMS AI Assistant",
    version="2.0.0"
)
app.include_router(business_ai_router)
# Single-user learning session
chat_session = create_chat()

from app.routes.chatbot import (
    router as chatbot_router
)
app.include_router(chatbot_router)


class ChatRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=4000
    )


class ComplaintRequest(BaseModel):

    complaint: str = Field(
        min_length=1,
        max_length=4000
    )


class ComplaintClassification(BaseModel):

    category: str

    priority: str

    department: str


# Home API
@app.get("/")
def home():

    return {
        "message": "Gemini AI Assistant is running",
        "version": "2.0.0"
    }


# Chat with conversation memory
@app.post("/chat")
def chat(request: ChatRequest):

    try:

        return generate_response(
            request.message,
            chat_session
        )

    except errors.APIError as error:

        raise HTTPException(
            status_code=429 if error.code == 429 else 502,
            detail="Gemini API request failed"
        )

    except ValueError as error:

        raise HTTPException(
            status_code=502,
            detail=str(error)
        )


# Count tokens
@app.post("/count-tokens")
def tokens(request: ChatRequest):

    return count_tokens(request.message)


# Get all available models
@app.get("/models")
def models():

    return {
        "models": get_models()
    }


# Get current model information
@app.get("/model-info")
def model_info():

    return get_model_info()


# Get conversation history
@app.get("/history")
def history():

    return {
        "history": get_chat_history(
            chat_session
        )
    }


# Reset conversation
@app.post("/reset-chat")
def reset_chat():

    global chat_session

    chat_session = create_chat()

    return {
        "message": "Chat reset successfully"
    }


# Streaming API
@app.post("/chat/stream")
def stream_chat(request: ChatRequest):

    return StreamingResponse(
        generate_stream(request.message),
        media_type="text/plain"
    )


# Asynchronous API
@app.post("/chat/async")
async def async_chat(request: ChatRequest):

    try:

        return await generate_async_response(
            request.message
        )

    except errors.APIError as error:

        raise HTTPException(
            status_code=429 if error.code == 429 else 502,
            detail="Gemini API request failed"
        )

    except ValueError as error:

        raise HTTPException(
            status_code=502,
            detail=str(error)
        )


@app.post(
    "/complaints/classify",
    response_model=ComplaintClassification
)
async def classify_employee_complaint(
    request: ComplaintRequest
):

    try:

        return await classify_complaint(
            request.complaint
        )

    except errors.APIError as error:

        raise HTTPException(
            status_code=429 if error.code == 429 else 502,
            detail="Gemini API request failed"
        )

    except ValueError as error:

        raise HTTPException(
            status_code=502,
            detail=str(error)
        )