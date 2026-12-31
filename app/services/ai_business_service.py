import time
import random
import logging

from google.genai import types, errors
from pydantic import BaseModel

from app.services.gemini_service import (
    client,
    MODEL
)

from app.prompts.hrms_prompts import (
    BASE_INSTRUCTION,
    TICKET_CLASSIFICATION_PROMPT,
    EMPLOYEE_EXTRACTION_PROMPT,
    SENTIMENT_ANALYSIS_PROMPT,
    REPORT_SUMMARY_PROMPT,
    TASK_EXTRACTION_PROMPT
)

from app.schemas.ai_schema import (
    TicketClassification,
    EmployeeInformation,
    SentimentResult,
    ReportSummary,
    TaskExtraction
)


logger = logging.getLogger(__name__)


# Reusable structured output function
def generate_structured_response(
    user_input: str,
    instruction: str,
    schema: type[BaseModel]
):

    max_attempts = 5

    start_time = time.perf_counter()

    for attempt in range(max_attempts):

        try:

            response = client.models.generate_content(
                model=MODEL,
                contents=user_input,
                config=types.GenerateContentConfig(
                    system_instruction=(
                        BASE_INSTRUCTION
                        + "\n"
                        + instruction
                    ),
                    response_mime_type="application/json",
                    response_schema=schema,
                    max_output_tokens=4096
                )
            )

            if not response.text:

                raise ValueError(
                    "Gemini returned an empty response"
                )

            # Validate Gemini JSON response
            result = schema.model_validate_json(
                response.text
            )

            usage = response.usage_metadata

            return {
                "success": True,
                "data": result.model_dump(),
                "model": MODEL,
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

        except errors.APIError as error:

            if error.code not in (
                429, 500, 502, 503, 504
            ):
                raise

            if attempt == max_attempts - 1:
                raise

            delay = 2 ** attempt

            jitter = random.uniform(0, 0.5)

            wait_time = delay + jitter

            logger.warning(
                "Retrying Gemini in %.2f seconds",
                wait_time
            )

            time.sleep(wait_time)


# 1. Classify ticket
def classify_ticket(complaint):

    result = generate_structured_response(
        user_input=complaint,
        instruction=TICKET_CLASSIFICATION_PROMPT,
        schema=TicketClassification
    )

    # Enforce business rule in backend
    result["data"]["requires_human_review"] = True

    return result


# 2. Extract employee information
def extract_employee_information(text):

    return generate_structured_response(
        user_input=text,
        instruction=EMPLOYEE_EXTRACTION_PROMPT,
        schema=EmployeeInformation
    )


# 3. Analyze sentiment
def analyze_sentiment(text):

    return generate_structured_response(
        user_input=text,
        instruction=SENTIMENT_ANALYSIS_PROMPT,
        schema=SentimentResult
    )


# 4. Summarize report
def summarize_report(report):

    return generate_structured_response(
        user_input=report,
        instruction=REPORT_SUMMARY_PROMPT,
        schema=ReportSummary
    )


# 5. Extract tasks
def extract_tasks(text):

    return generate_structured_response(
        user_input=text,
        instruction=TASK_EXTRACTION_PROMPT,
        schema=TaskExtraction
    )