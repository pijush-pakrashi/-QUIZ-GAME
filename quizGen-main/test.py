import os
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

genai.configure(api_key=os.getenv("GOOGLE_KEY"))

for model in genai.list_models():
    if "embed" in model.name.lower():
        print(model.name)