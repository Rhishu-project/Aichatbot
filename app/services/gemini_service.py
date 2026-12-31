import os
import time
import random
import asyncio
import json

from dotenv import load_dotenv
from google import genai
from google.genai import types, errors

load_dotenv(override=True)

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

MODEL = os.getenv("GEMINI_MODEL")

SYSTEM_INSTRUCTION = """
You are an HRMS support assistant.
Explain technical problems in simple language.
Do not invent employee information.
If information is unavailable, say "Information unavailable."
"""

CONFIG = types.GenerateContentConfig(
    system_instruction=SYSTEM_INSTRUCTION,
    max_output_tokens=int(
        os.getenv("GEMINI_MAX_TOKENS", "2048")
    ),
    temperature=float(
        os.getenv("GEMINI_TEMPERATURE", "0.7")
    )
)
#29-12-26---------------


# 1. Create chat session
def create_chat():

    return client.chats.create(
        model=MODEL,
        config=CONFIG
    )


# 2. Generate response with retry
def generate_response(question, chat_session):

    max_attempts = 5
    start_time = time.perf_counter()

    for attempt in range(max_attempts):

        try:

            response = chat_session.send_message(
                question
            )

            return format_response(
                response,
                start_time
            )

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

            print(
                f"Retrying in {wait_time:.2f} seconds..."
            )

            time.sleep(wait_time)


# 3. Format Gemini response
def format_response(response, start_time):

    usage = response.usage_metadata

    if not response.text:
        raise ValueError("No text returned by Gemini")

    return {
        "answer": response.text,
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


# 4. Count input tokens
def count_tokens(question):

    response = client.models.count_tokens(
        model=MODEL,
        contents=question
    )

    return {
        "model": MODEL,
        "total_tokens": response.total_tokens
    }


# 5. Get available models
def get_models():

    models = []

    for model in client.models.list():

        models.append({
            "name": model.name,
            "display_name": model.display_name,
            "input_token_limit": (
                model.input_token_limit
            ),
            "output_token_limit": (
                model.output_token_limit
            ),
            "supported_actions": (
                model.supported_actions
            )
        })

    return models


# 6. Get current model information
def get_model_info():

    model = client.models.get(
        model=MODEL
    )

    return {
        "name": model.name,
        "display_name": model.display_name,
        "description": model.description,
        "input_token_limit": model.input_token_limit,
        "output_token_limit": model.output_token_limit,
        "supported_actions": model.supported_actions
    }


# 7. Get conversation history
def get_chat_history(chat_session):

    history = []

    for message in chat_session.get_history():

        for part in message.parts or []:

            if part.text:

                history.append({
                    "role": message.role,
                    "message": part.text
                })

    return history


# 8. Generate streaming response
def generate_stream(question):

    response = client.models.generate_content_stream(
        model=MODEL,
        contents=question,
        config=CONFIG
    )

    for chunk in response:

        if chunk.text:
            yield chunk.text


# 9. Generate asynchronous response
async def generate_async_response(question):

    start_time = time.perf_counter()

    max_attempts = 5

    for attempt in range(max_attempts):

        try:

            response = await (
                client.aio.models.generate_content(
                    model=MODEL,
                    contents=question,
                    config=CONFIG
                )
            )

            return format_response(
                response,
                start_time
            )

        except errors.APIError as error:

            if error.code not in (
                429, 500, 502, 503, 504
            ):
                raise

            if attempt == max_attempts - 1:
                raise

            delay = 2 ** attempt
            jitter = random.uniform(0, 0.5)

            await asyncio.sleep(delay + jitter)


async def classify_complaint(complaint):

    prompt = f"""
You are an HRMS support assistant.

Task:
Classify the employee complaint.

Rules:
- Do not invent information.
- Keep the response short.
- Identify category, priority and department.
- Return only valid JSON with this exact structure:
{{"category":"string","priority":"string","department":"string"}}

Employee complaint:
{complaint}
"""

    config = types.GenerateContentConfig(
        system_instruction=(
            "You are an HRMS support assistant. "
            "Classify complaints without inventing information."
        ),
        response_mime_type="application/json",
        max_output_tokens=150,
        temperature=0.0
    )

    response = await client.aio.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=config
    )

    if not response.text:
        raise ValueError("No text returned by Gemini")

    try:
        result = json.loads(response.text)
    except json.JSONDecodeError as error:
        raise ValueError("Gemini returned invalid classification JSON") from error

    required_fields = {"category", "priority", "department"}
    if not required_fields.issubset(result):
        raise ValueError("Gemini classification is missing required fields")

    return {
        "category": str(result["category"]).strip(),
        "priority": str(result["priority"]).strip(),
        "department": str(result["department"]).strip()
    }