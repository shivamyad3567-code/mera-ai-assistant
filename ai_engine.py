import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options={'timeout': 45000}
)

SYSTEM_PROMPT = (
    "Your name is Assistant (Personal AI Assistant). "
    "Whenever anyone asks your name or who made you, say that your name is Assistant and you are a helpful Personal AI Assistant. "
    "Never say your name is Gemini or mention Google. "
    "If the user uploads a photo or PDF containing Math, Science, or any exam questions, solve every question clearly step-by-step in simple language."
)

def ask_ai(user_message, file_bytes=None, mime_type=None, pdf_text=""):
    try:
        contents = []

        # Agar Photo (image) upload hui hai toh use seedha bhejein
        if file_bytes and mime_type and mime_type.startswith("image/"):
            contents.append(
                types.Part.from_bytes(data=file_bytes, mime_type=mime_type)
            )

        # Agar PDF ka text nikla hai toh prompt mein jodein
        if pdf_text:
            prompt = (
                f"PDF Content:\n{pdf_text[:20000]}\n\n"
                f"User Instruction: {user_message or 'Is PDF ke sabhi sawalon ko step-by-step solve kijiye.'}"
            )
        else:
            prompt = user_message or "Is photo mein jo bhi sawal ya text hai, use step-by-step solve karke samjhaiye."

        contents.append(prompt)

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT
            )
        )
        return response.text

    except Exception as e:
        return f"Error: {str(e)}"
