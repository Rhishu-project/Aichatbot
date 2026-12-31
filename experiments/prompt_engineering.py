import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(override=True)

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

MODEL = os.getenv("GEMINI_MODEL")

prompt = """
You are an HRMS support assistant.

Task:
Classify the employee complaint.

Rules:
- Do not invent information.
- Keep the response short.
- Identify category, priority and department.

Employee complaint:
I cannot download my salary slip.
"""

response = client.models.generate_content(
    model=MODEL,
    contents=prompt
)

print(response.text)