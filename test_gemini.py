import json
import os
import sys
import re

sys.path.append(".")
from google import genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
print(f"API Key loaded: {'YES' if api_key and api_key != 'your_gemini_api_key_here' else 'NO - please set in .env'}")

if not api_key or api_key == "your_gemini_api_key_here":
    print("ERROR: Set your GEMINI_API_KEY in .env file first")
    sys.exit(1)

client = genai.Client(api_key=api_key)

# Test 1 - Simple call
print("\n--- Test 1: Simple Gemini call ---")
try:
    response = client.models.generate_content(model="gemini-2.5-flash", contents="Say hello in one word")
    print(f"Response: {response.text}")
    print("PASS")
except Exception as e:
    print(f"FAIL: {e}")
    sys.exit(1)

# Test 2 - Triage prompt
print("\n--- Test 2: Triage prompt ---")
patients = [
    {"id": 1, "age": 34, "injury": "head trauma", "bp_systolic": 75, "conscious": False, "location": "Zone A", "needs_surgery": True},
    {"id": 2, "age": 22, "injury": "broken leg",  "bp_systolic": 115, "conscious": True, "location": "Zone B", "needs_surgery": False}
]

example = '[{"patient_id": 1, "priority": "CRITICAL", "priority_score": 1, "reason": "brief", "care_needed": "surgery"}]'
prompt = (
    "You are an emergency triage expert. "
    "Assess ALL patients. CRITICAL=1, SERIOUS=2, MODERATE=3, MINOR=4. "
    "Patients: " + json.dumps(patients) + " "
    "Respond with JSON array only, no markdown, no extra text: " + example
)

try:
    response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
    raw = re.sub(r"```json|```", "", response.text).strip()
    result = json.loads(raw)
    print(f"Triage result: {json.dumps(result, indent=2)}")
    print("PASS")
except Exception as e:
    print(f"FAIL: {e}")
    print(f"Raw response: {response.text if 'response' in dir() else 'no response'}")
