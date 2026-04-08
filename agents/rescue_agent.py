import json
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv

load_dotenv()

mcp = FastMCP("Rescue Agent", port=8003)


@mcp.tool()
def dispatch_all_teams(patients: str, hospital_matches: str, rescue_teams: str) -> str:
    """
    Assign rescue teams to ALL patients using rule-based logic.
    Input: JSON strings of assessed patients, hospital matches, and rescue teams.
    Output: JSON string of dispatch assignments.
    """
    patients_list = json.loads(patients)
    hosp_matches  = json.loads(hospital_matches)
    teams_list    = json.loads(rescue_teams)

    hosp_map   = {h["patient_id"]: h for h in hosp_matches}
    available  = [t for t in teams_list if t["available"]]
    used_teams = set()
    results    = []

    for patient in patients_list:
        priority = patient.get("priority", "MINOR")
        free     = [t for t in available if t["id"] not in used_teams]

        if not free:
            results.append({
                "patient_id": patient["patient_id"], "team_id": "NONE",
                "team_type": "none", "pickup_eta_mins": "N/A",
                "reason": "No teams available"
            })
            continue

        if priority == "CRITICAL":
            helicopters = [t for t in free if t["type"] == "helicopter"]
            chosen = helicopters[0] if helicopters else min(free, key=lambda t: t["eta_minutes"])
        else:
            ambulances = [t for t in free if t["type"] == "ambulance"]
            chosen = min(ambulances, key=lambda t: t["eta_minutes"]) if ambulances else free[0]

        used_teams.add(chosen["id"])
        hosp = hosp_map.get(patient["patient_id"], {})

        results.append({
            "patient_id":      patient["patient_id"],
            "team_id":         chosen["id"],
            "team_type":       chosen["type"],
            "pickup_eta_mins": chosen["eta_minutes"],
            "total_time_mins": chosen["eta_minutes"] + hosp.get("estimated_travel_mins", 5),
            "reason":          f"{'Helicopter for critical' if chosen['type'] == 'helicopter' else 'Closest ambulance'}"
        })

    return json.dumps(results)


@mcp.tool()
def dispatch_single_team(patient: str, hospital: str, rescue_teams: str) -> str:
    """
    Assign a rescue team to a single patient — used for new casualties.
    Input: JSON strings of patient, hospital match, and rescue teams.
    Output: JSON string of dispatch assignment.
    """
    p     = json.loads(patient)
    hosp  = json.loads(hospital)
    teams = json.loads(rescue_teams)

    available = [t for t in teams if t["available"]]
    if not available:
        return json.dumps({
            "team_id": "NONE", "team_type": "none",
            "pickup_eta_mins": "N/A", "reason": "No teams available"
        })

    priority = p.get("priority", "MINOR")
    if priority == "CRITICAL":
        helicopters = [t for t in available if t["type"] == "helicopter"]
        chosen = helicopters[0] if helicopters else min(available, key=lambda t: t["eta_minutes"])
    else:
        ambulances = [t for t in available if t["type"] == "ambulance"]
        chosen = min(ambulances, key=lambda t: t["eta_minutes"]) if ambulances else available[0]

    return json.dumps({
        "team_id":         chosen["id"],
        "team_type":       chosen["type"],
        "pickup_eta_mins": chosen["eta_minutes"],
        "total_time_mins": chosen["eta_minutes"] + hosp.get("estimated_travel_mins", 5),
        "reason":          f"{'Helicopter for critical' if chosen['type'] == 'helicopter' else 'Closest ambulance'}"
    })


if __name__ == "__main__":
    print("🚑 Rescue MCP Server starting on http://127.0.0.1:8003/mcp")
    mcp.run(transport="streamable-http")
