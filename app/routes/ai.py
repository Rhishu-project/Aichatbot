import logging

from fastapi import APIRouter, HTTPException
from google.genai import errors

from app.schemas.ai import (
    GenerateRequest,
    GenerateResponse
)

from app.services.gemini_service import (
    gemini_service
)

router = APIRouter(
    prefix="/api/ai",
    tags=["Gemini AI"]
)

logger = logging.getLogger(__name__)


@router.post(
    "/generate",
    response_model=GenerateResponse
)
async def generate(request: GenerateRequest):

    try:

        return await gemini_service.generate(
            request.message
        )

    except errors.APIError as error:

        logger.warning(
            "Gemini API failed with code %s",
            error.code
        )

        if error.code == 429:

            raise HTTPException(
                status_code=429,
                detail="AI rate limit exceeded."
            )

        raise HTTPException(
            status_code=502,
            detail="AI provider request failed."
        )

    except ValueError:

        raise HTTPException(
            status_code=502,
            detail="No text returned by AI model."
        )

    except Exception:

        logger.exception("AI generation failed")

        raise HTTPException(
            status_code=500,
            detail="Internal server error."
        )


@router.post("/count-tokens")
async def count_tokens(request: GenerateRequest):

    try:

        return await gemini_service.count_tokens(
            request.message
        )

    except errors.APIError:

        raise HTTPException(
            status_code=502,
            detail="Token counting failed."
        )