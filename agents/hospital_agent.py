import json
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv

load_dotenv()

mcp = FastMCP("Hospital Agent", port=8002)


@mcp.tool()
def match_all_patients_to_hospitals(patients: str, hospitals: str) -> str:
    """
    Match ALL patients to best available hospital using rule-based logic.
    Input: JSON strings of assessed patients list and hospitals list.
    Output: JSON string of patient-to-hospital assignments.
    """
    patients_list  = json.loads(patients)
    hospitals_list = json.loads(hospitals)
    hospital_beds  = {h["id"]: h["trauma_beds"] for h in hospitals_list}
    results        = []

    for patient in patients_list:
        available = [
            h for h in hospitals_list
            if h["online"] and hospital_beds.get(h["id"], 0) > 0
        ]
        if not available:
            results.append({
                "patient_id": patient["patient_id"], "hospital_id": "NONE",
                "hospital_name": "No Hospital Available",
                "reason": "All hospitals full or offline", "estimated_travel_mins": 0
            })
            continue

        priority      = patient.get("priority", "MINOR")
        needs_surgery = patient.get("needs_surgery", False)
        suitable      = [h for h in available if not needs_surgery or h["has_surgery"]] or available

        if priority == "CRITICAL":
            suitable.sort(key=lambda h: h["distance_km"])
        else:
            suitable.sort(key=lambda h: (-hospital_beds[h["id"]], h["distance_km"]))

        best = suitable[0]
        hospital_beds[best["id"]] -= 1

        results.append({
            "patient_id":           patient["patient_id"],
            "hospital_id":          best["id"],
            "hospital_name":        best["name"],
            "reason":               f"{'Closest' if priority == 'CRITICAL' else 'Best capacity'}, {'surgery available' if best['has_surgery'] else 'no surgery needed'}",
            "estimated_travel_mins": round(best["distance_km"] * 3)
        })

    return json.dumps(results)


@mcp.tool()
def get_best_hospital_for_patient(patient: str, hospitals: str) -> str:
    """
    Find best hospital for a single patient — used during re-routing after twist events.
    Input: JSON strings of single patient dict and hospitals list.
    Output: JSON string with best hospital assignment.
    """
    p    = json.loads(patient)
    hosp = json.loads(hospitals)

    available = [h for h in hosp if h["online"] and h["trauma_beds"] > 0]
    if not available:
        return json.dumps({
            "hospital_id": "NONE", "hospital_name": "No Hospital Available",
            "reason": "All full or offline", "estimated_travel_mins": 0
        })

    priority      = p.get("priority", "MINOR")
    needs_surgery = p.get("needs_surgery", False)
    suitable      = [h for h in available if not needs_surgery or h["has_surgery"]] or available

    if priority == "CRITICAL":
        suitable.sort(key=lambda h: h["distance_km"])
    else:
        suitable.sort(key=lambda h: (-h["trauma_beds"], h["distance_km"]))

    best = suitable[0]
    return json.dumps({
        "hospital_id":           best["id"],
        "hospital_name":         best["name"],
        "reason":                f"{'Closest' if priority == 'CRITICAL' else 'Best capacity'}, {'surgery available' if best['has_surgery'] else 'no surgery needed'}",
        "estimated_travel_mins": round(best["distance_km"] * 3)
    })


if __name__ == "__main__":
    print("🏨 Hospital MCP Server starting on http://127.0.0.1:8002/mcp")
    mcp.run(transport="streamable-http")
