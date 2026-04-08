import json
import os
import sys
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.orchestrator import orchestrate, trigger_twist_event, print_final_summary


def load_data():
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(base, "data", "patients.json"))     as f: patients     = json.load(f)
    with open(os.path.join(base, "data", "hospitals.json"))    as f: hospitals    = json.load(f)
    with open(os.path.join(base, "data", "rescue_teams.json")) as f: rescue_teams = json.load(f)
    return patients, hospitals, rescue_teams


def run_simulation():
    print("\n" + "="*60)
    print("  🌍 DISASTER RESPONSE SIMULATION STARTING")
    print("="*60)

    incident = {
        "type": "Earthquake", "magnitude": 7.2,
        "location": "San Francisco, CA", "time": "08:32 AM"
    }

    patients, hospitals, rescue_teams = load_data()

    print(f"\n📡 Scenario: {incident['type']} M{incident['magnitude']} — {incident['location']}")
    print(f"   Patients: {len(patients)} | Hospitals: {len(hospitals)} | Teams: {len(rescue_teams)}")
    print("\n⚠️  Make sure MCP servers are running: python start_servers.py\n")

    # Phase 1 — Initial coordination via MCP agents
    ctx = orchestrate(incident, patients, hospitals, rescue_teams)

    # Phase 2 — Twist: hospital goes offline
    print("\n⏱️  Twist event in 3 seconds...")
    time.sleep(3)
    ctx = trigger_twist_event(
        "hospital_offline", "City General Hospital ER collapsed",
        ctx["decisions"], ctx["hospitals"], ctx["patients"], ctx["rescue_teams"]
    )

    # Phase 3 — Twist: new casualties
    print("\n⏱️  New casualties event in 3 seconds...")
    time.sleep(3)
    ctx = trigger_twist_event(
        "new_casualties", "More victims found in Zone E",
        ctx["decisions"], ctx["hospitals"], ctx["patients"], ctx["rescue_teams"]
    )

    print_final_summary(ctx["decisions"])
    print("\n✅ Simulation complete.")


if __name__ == "__main__":
    run_simulation()
