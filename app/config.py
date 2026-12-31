import os
from dotenv import load_dotenv

load_dotenv(override=True)


class Settings:

    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

    GEMINI_MODEL = os.getenv("GEMINI_MODEL")

    GEMINI_MAX_TOKENS = int(
        os.getenv("GEMINI_MAX_TOKENS", "1000")
    )

    GEMINI_TEMPERATURE = float(
        os.getenv("GEMINI_TEMPERATURE", "0.7")
    )


settings = Settings()

if not settings.GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing")

if not settings.GEMINI_MODEL:
    raise RuntimeError("GEMINI_MODEL is missing")