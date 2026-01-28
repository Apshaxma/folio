import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def generate_answer(context, question):
    try:
        response = client.models.generate_content(
            model="gemini-1.0-pro",
            contents=f"Context: {context}\nQuestion: {question}"
        )
        return response.text

    except Exception as e:
        return f"[LLM unavailable] Retrieved context:\n{context[:500]}"

