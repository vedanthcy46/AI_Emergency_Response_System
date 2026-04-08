import os, sys
sys.path.append(".")
from google import genai
from google.genai import errors as genai_errors
from dotenv import load_dotenv

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

models_to_test = [
    "gemini-2.0-flash-lite",
    "gemini-2.0-flash",
    "gemini-2.5-flash",
    "gemma-3-4b-it",
    "gemma-3-1b-it",
]

print("Testing which models have quota available...\n")
working_model = None
for model in models_to_test:
    try:
        response = client.models.generate_content(model=model, contents="Say OK")
        print(f"WORKS: {model} -> use this model")
        working_model = model
        break
    except genai_errors.ClientError as e:
        if "429" in str(e):
            print(f"QUOTA EXHAUSTED: {model}")
        elif "404" in str(e):
            print(f"NOT FOUND: {model}")
        else:
            print(f"ERROR: {model} -> {str(e)[:100]}")
    except Exception as e:
        print(f"ERROR: {model} -> {str(e)[:100]}")

if not working_model:
    print("\nAll models quota exhausted on this API key.")
    print("Solutions:")
    print("  1. Get a new API key from a different Google account: https://aistudio.google.com/app/apikey")
    print("  2. Wait until tomorrow (quota resets daily)")
    print("  3. Run in MOCK MODE (no API key needed) - set MOCK_MODE=true in .env")
