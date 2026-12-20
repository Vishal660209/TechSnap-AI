
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

MODEL_NAME = "gemini-3.5-flash-lite"

# Create the network client only when an answer is requested.  This keeps the
# API health, document and support-session endpoints available when a model
# credential has not been configured yet.
client = None


def generate_answer(prompt: str) -> str:
    global client

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured")

    if client is None:
        client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    return response.text or ""
