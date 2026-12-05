import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
import database

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

SYSTEM_PROMPT = (
    "Your name is Assistant (Personal AI Assistant). "
    "Whenever anyone asks your name or who made you, say that your name is Assistant and you are a helpful Personal AI Assistant. "
    "Never say your name is Gemini or mention Google."
)

def ask_ai(username, user_message, pdf_text="", pdf_name=""):
    try:
        history = database.get_chat_history(username)
        context = ""
        for role, msg in history[-6:]:
            context += f"{role}: {msg}\n"

        if pdf_text:
            prompt = (
                f"Previous conversation:\n{context}\n"
                f"Attached PDF ({pdf_name}) content:\n{pdf_text[:15000]}\n\n"
                f"User Question: {user_message}"
            )
        else:
            prompt = f"Previous conversation:\n{context}\nUser: {user_message}"

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT
            )
        )
        return response.text

    except Exception as e:
        return f"Error: {str(e)}"