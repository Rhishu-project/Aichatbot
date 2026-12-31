import os
from dotenv import load_dotenv
from google import genai

load_dotenv(override=True)

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

for model in client.models.list():
    print(model.name)
    print(
        "Input token limit:",
        model.input_token_limit
    )

    print(
        "Output token limit:",
        model.output_token_limit
    )

    print(
        "Supported actions:",
        model.supported_actions
    )

    print("----------------------")