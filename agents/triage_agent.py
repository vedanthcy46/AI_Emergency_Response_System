import json
import re
import os
import sys
import time
import random

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server.fastmcp import FastMCP
from google import genai
from google.genai import errors as genai_errors
from dotenv import load_dotenv

load_dotenv()
client    = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL     = "gemini-2.5-flash"
MOCK_MODE = os.getenv("MOCK_MODE", "false").lower() == "true"

mcp = FastMCP("Triage Agent", port=8001)


def parse_json(text: str):
    text = re.sub(r"```json|```", "", text).strip()
    return json.loads(text)


def gemini_call_with_retry(prompt: str, retries: int = 4) -> str:
    for attempt in range(retries):
        try:
            response = client.models.generate_content(model=MODEL, contents=prompt)
            return response.text
        except genai_errors.ClientError as e:
            if "429" in str(e) and attempt < retries - 1:
                wait = (attempt + 1) * 20
                print(f"   Rate limit hit - waiting {wait}s (attempt {attempt+1}/{retries})...")
                time.sleep(wait)
            else:
                raise
    raise Exception("Max retries exceeded")


def mock_assess(patients_list: list) -> list:
    """Mock triage when API quota is exhausted - for demo purposes."""
    priority_map = {
        "head trauma":        ("CRITICAL", 1, "Unconscious with head trauma, critical BP"),
        "internal bleeding":  ("CRITICAL", 1, "Internal bleeding, dangerously low BP"),
        "cardiac arrest":     ("CRITICAL", 1, "Cardiac arrest, immediate intervention needed"),
        "chest wound":        ("CRITICAL", 1, "Chest wound with low BP"),
        "lung puncture":      ("CRITICAL", 1, "Lung puncture, respiratory failure risk"),
        "spinal injury":      ("SERIOUS",  2, "Spinal injury, needs urgent stabilization"),
        "burns":              ("SERIOUS",  2, "Burns requiring urgent wound care"),
        "broken leg":         ("MODERATE", 3, "Fracture, stable vitals"),
        "broken arm":         ("MODERATE", 3, "Fracture, stable vitals"),
        "broken ribs":        ("MODERATE", 3, "Rib fracture, monitoring needed"),
        "cuts and bruises":   ("MINOR",    4, "Minor injuries, stable"),
    }
    results = []
    for p in patients_list:
        injury = p.get("injury", "").lower()
        bp     = p.get("bp_systolic", 120)
        conscious = p.get("conscious", True)

        # Override to CRITICAL if vitals are bad regardless of injury
        if bp < 70 or not conscious:
            priority, score, reason = "CRITICAL", 1, f"BP {bp}, {'unconscious' if not conscious else 'critical vitals'}"
        else:
            priority, score, reason = priority_map.get(injury, ("MODERATE", 3, "Assessed as moderate"))

        results.append({
            "patient_id":    p["id"],
            "priority":      priority,
            "priority_score": score,
            "reason":        reason,
            "care_needed":   "Immediate trauma care" if score == 1 else "Urgent care" if score == 2 else "Standard care",
            "location":      p.get("location", "Unknown"),
            "needs_surgery": p.get("needs_surgery", False)
        })

    results.sort(key=lambda x: x["priority_score"])
    return results


@mcp.tool()
def assess_all_patients(patients: str) -> str:
    """
    Assess ALL patients in a mass casualty incident and assign triage priorities.
    Input: JSON string of patient list.
    Output: JSON string of assessed patients sorted by priority score.
    """
    patients_list = json.loads(patients)

    if MOCK_MODE:
        print("   [MOCK MODE] Triage Agent using rule-based scoring")
        return json.dumps(mock_assess(patients_list))

    example = '[{"patient_id": 1, "priority": "CRITICAL", "priority_score": 1, "reason": "brief reason", "care_needed": "surgery needed"}]'
    prompt = (
        "You are an emergency triage expert. "
        "Assess ALL patients. CRITICAL=1, SERIOUS=2, MODERATE=3, MINOR=4. "
        "Patients: " + json.dumps(patients_list) + " "
        "Respond with JSON array only, no markdown, no extra text: " + example
    )

    try:
        raw     = gemini_call_with_retry(prompt)
        results = parse_json(raw)
        patient_map = {p["id"]: p for p in patients_list}
        for r in results:
            original           = patient_map.get(r["patient_id"], {})
            r["location"]      = original.get("location", "Unknown")
            r["needs_surgery"] = original.get("needs_surgery", False)
        results.sort(key=lambda x: x["priority_score"])
        return json.dumps(results)
    except Exception as e:
        print(f"   Gemini failed ({e}), falling back to mock triage")
        return json.dumps(mock_assess(patients_list))


if __name__ == "__main__":
    print("Triage MCP Server starting on http://127.0.0.1:8001/mcp")
    print(f"Model: {MODEL} | Mock mode: {MOCK_MODE}")
    mcp.run(transport="streamable-http")
