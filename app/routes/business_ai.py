import logging

from fastapi import APIRouter, HTTPException
from google.genai import errors
from pydantic import ValidationError

from app.schemas.ai_schema import TextRequest

from app.services.ai_business_service import (
    classify_ticket,
    extract_employee_information,
    analyze_sentiment,
    summarize_report,
    extract_tasks
)


router = APIRouter(
    prefix="/api/ai",
    tags=["Business AI"]
)

logger = logging.getLogger(__name__)


# Common exception handling
def execute_ai_service(service, message):

    try:

        return service(message)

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

    except ValidationError:

        raise HTTPException(
            status_code=502,
            detail="Invalid structured AI response"
        )

    except ValueError:

        raise HTTPException(
            status_code=502,
            detail="AI response could not be processed"
        )

    except Exception:

        logger.error("Business AI operation failed")

        raise HTTPException(
            status_code=500,
            detail="Internal server error"
        )


# 1. Ticket classification API
@router.post("/classify-ticket")
def classify(request: TextRequest):

    return execute_ai_service(
        classify_ticket,
        request.message
    )


# 2. Employee extraction API
@router.post("/extract-employee")
def employee(request: TextRequest):

    return execute_ai_service(
        extract_employee_information,
        request.message
    )


# 3. Sentiment analysis API
@router.post("/sentiment")
def sentiment(request: TextRequest):

    return execute_ai_service(
        analyze_sentiment,
        request.message
    )


# 4. Report summary API
@router.post("/summarize")
def summarize(request: TextRequest):

    return execute_ai_service(
        summarize_report,
        request.message
    )


# 5. Task extraction API
@router.post("/extract-tasks")
def tasks(request: TextRequest):

    return execute_ai_service(
        extract_tasks,
        request.message
    )