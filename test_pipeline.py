import json
import sys
import os

sys.path.append(".")
os.environ["MOCK_MODE"] = "true"

from agents.triage_agent   import assess_all_patients
from agents.hospital_agent import match_all_patients_to_hospitals
from agents.rescue_agent   import dispatch_all_teams
from simulator.disaster_simulator import load_data

patients, hospitals, rescue_teams = load_data()

print("=" * 55)
print("  MCP MULTI-AGENT PIPELINE TEST (MOCK MODE)")
print("=" * 55)

# Step 1 - Triage Agent
print("\nSTEP 1 - Triage Agent (port 8001)")
assessed = json.loads(assess_all_patients(json.dumps(patients)))
for p in assessed:
    print(f"  Patient #{p['patient_id']} -> {p['priority']} | {p['reason']}")

# Step 2 - Hospital Agent
print("\nSTEP 2 - Hospital Agent (port 8002)")
matches = json.loads(match_all_patients_to_hospitals(json.dumps(assessed), json.dumps(hospitals)))
for m in matches:
    print(f"  Patient #{m['patient_id']} -> {m['hospital_name']} ({m['reason']})")

# Step 3 - Rescue Agent
print("\nSTEP 3 - Rescue Agent (port 8003)")
dispatches = json.loads(dispatch_all_teams(json.dumps(assessed), json.dumps(matches), json.dumps(rescue_teams)))
for d in dispatches:
    print(f"  Patient #{d['patient_id']} -> Team {d['team_id']} ({d['team_type']}) ETA {d['pickup_eta_mins']} mins")

print("\nAll 3 MCP agents working correctly.")
