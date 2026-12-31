import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types, errors

load_dotenv(override=True)

# Initialize Gemini client
client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

# Create chat session only once
chat = client.chats.create(
    model=os.getenv("GEMINI_MODEL"),
    config=types.GenerateContentConfig(
        system_instruction=(
            "You are a helpful programming assistant. "
            "Explain concepts with simple examples."
        ),
        max_output_tokens=1000,
        temperature=0.7
    )
)


def generate_response(question):

    max_attempts = 5

    for attempt in range(max_attempts):

        try:

            response = chat.send_message(question)

            return response.text

        except errors.APIError as error:

            if error.code in (500, 503, 504):

                if attempt == max_attempts - 1:
                    return "AI service is temporarily unavailable."

                delay = 2 ** attempt

                print(
                    f"Server busy. Retrying in {delay} seconds..."
                )

                time.sleep(delay)

            else:
                return f"API Error: {error}"

        except Exception as error:
            return f"Error: {error}"


# Start chatbot
while True:

    question = input("You: ")

    if question.strip().lower() == "exit":
        print("Goodbye!")
        break

    if not question.strip():
        continue

    answer = generate_response(question)

    print("AI:", answer)