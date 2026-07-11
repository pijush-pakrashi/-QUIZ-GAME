import os
import google.generativeai as genai
from django.conf import settings


genai.configure(api_key=settings.GOOGLE_KEY)

model = genai.GenerativeModel("gemini-2.5-pro")  

def get_gemini_response(user_input: str) -> str:
    """
    Takes a user message, sends it to Gemini, and returns the model's reply.
    """
    response = model.generate_content(user_input)
    return response.text
