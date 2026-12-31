from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends

from fastapi.middleware.cors import CORSMiddleware

from app.config.database import (
    connect_database,
    close_database
)

from app.core.security import get_current_user

from app.routes.auth import router as auth_router

from app.routes.chatbot import router as chatbot_router

from app.routes.business_ai import (
    router as business_ai_router
)


@asynccontextmanager
async def lifespan(app: FastAPI):

    await connect_database()

    try:

        yield

    finally:

        await close_database()


app = FastAPI(
    title="Gemini AI Business Assistant",
    version="5.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173"
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


app.include_router(auth_router)

app.include_router(chatbot_router)

app.include_router(
    business_ai_router,
    dependencies=[
        Depends(get_current_user)
    ]
)


@app.get("/")
async def home():

    return {
        "message": "AI Assistant is running",
        "version": "5.0.0"
    }