import json
import os
import sys
import asyncio

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from dotenv import load_dotenv

load_dotenv()

TRIAGE_URL   = "http://127.0.0.1:8001/mcp"
HOSPITAL_URL = "http://127.0.0.1:8002/mcp"
RESCUE_URL   = "http://127.0.0.1:8003/mcp"


async def call_mcp_tool_async(url: str, tool_name: str, arguments: dict):
    """Call a tool on an MCP server using the official MCP streamable-http client."""
    async with streamablehttp_client(url) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments)
            return json.loads(result.content[0].text)


def call_mcp_tool(url: str, tool_name: str, arguments: dict):
    """Synchronous wrapper around the async MCP client call."""
    return asyncio.run(call_mcp_tool_async(url, tool_name, arguments))


def orchestrate(incident: dict, patients: list, hospitals: list, rescue_teams: list) -> dict:
    print(f"\n{'='*60}")
    print(f"🚨 ORCHESTRATOR (MCP Client) ACTIVATED")
    print(f"   Incident : {incident['type']} — {incident['location']}")
    print(f"   Magnitude: {incident['magnitude']}")
    print(f"   Patients : {len(patients)}")
    print(f"{'='*60}")

    # ── MCP Call 1 → Triage Agent :8001 ───────────────────────────────────────
    print("\n🏥 [MCP] Calling Triage Agent (port 8001) → assess_all_patients()")
    assessed = call_mcp_tool(
        TRIAGE_URL, "assess_all_patients",
        {"patients": json.dumps(patients)}
    )
    print(f"   ✅ Triage Agent returned {len(assessed)} prioritized patients")

    # ── MCP Call 2 → Hospital Agent :8002 ─────────────────────────────────────
    print("\n🏨 [MCP] Calling Hospital Agent (port 8002) → match_all_patients_to_hospitals()")
    hospital_matches = call_mcp_tool(
        HOSPITAL_URL, "match_all_patients_to_hospitals",
        {"patients": json.dumps(assessed), "hospitals": json.dumps(hospitals)}
    )
    print(f"   ✅ Hospital Agent matched {len(hospital_matches)} patients")

    # ── MCP Call 3 → Rescue Agent :8003 ───────────────────────────────────────
    print("\n🚑 [MCP] Calling Rescue Agent (port 8003) → dispatch_all_teams()")
    dispatch_results = call_mcp_tool(
        RESCUE_URL, "dispatch_all_teams",
        {
            "patients":         json.dumps(assessed),
            "hospital_matches": json.dumps(hospital_matches),
            "rescue_teams":     json.dumps(rescue_teams)
        }
    )
    print(f"   ✅ Rescue Agent dispatched {len(dispatch_results)} teams")

    # ── Orchestrator merges all 3 agent responses into final decisions ─────────
    hosp_map     = {h["patient_id"]: h for h in hospital_matches}
    dispatch_map = {d["patient_id"]: d for d in dispatch_results}
    decisions    = []

    for patient in assessed:
        pid  = patient["patient_id"]
        hosp = hosp_map.get(pid, {})
        disp = dispatch_map.get(pid, {})

        for h in hospitals:
            if h["id"] == hosp.get("hospital_id"):
                h["trauma_beds"] = max(0, h["trauma_beds"] - 1)
        for t in rescue_teams:
            if t["id"] == disp.get("team_id"):
                t["available"] = False

        decisions.append({
            "patient_id":  pid,
            "priority":    patient["priority"],
            "hospital":    hosp.get("hospital_name", "Unknown"),
            "hospital_id": hosp.get("hospital_id", "NONE"),
            "team":        disp.get("team_id", "NONE"),
            "eta":         disp.get("pickup_eta_mins", "N/A"),
            "reason":      hosp.get("reason", ""),
            "re_routed":   False
        })
        print(f"   📋 Patient #{pid} ({patient['priority']}) → {hosp.get('hospital_name')} via Team {disp.get('team_id')}")

    print(f"\n✅ ORCHESTRATOR: {len(decisions)} patients fully coordinated via MCP")

    return {
        "incident":     incident,
        "patients":     assessed,
        "hospitals":    hospitals,
        "rescue_teams": rescue_teams,
        "decisions":    decisions,
        "alerts":       []
    }


def trigger_twist_event(event_type: str, detail: str,
                        decisions: list, hospitals: list,
                        patients: list, rescue_teams: list) -> dict:
    print(f"\n{'='*60}")
    print(f"🔴 TWIST EVENT: {detail}")
    print(f"{'='*60}")

    alerts = [detail]

    if event_type == "hospital_offline":
        for h in hospitals:
            if h["id"] == "H1":
                h["online"] = False
                print(f"   ⚠️  {h['name']} is now OFFLINE")

        affected = [d for d in decisions if "City General" in d["hospital"]]
        print(f"   🔄 [MCP] Calling Hospital Agent to re-route {len(affected)} patients...")

        for decision in affected:
            patient = next((p for p in patients if p["patient_id"] == decision["patient_id"]), None)
            if patient:
                new_hosp = call_mcp_tool(
                    HOSPITAL_URL, "get_best_hospital_for_patient",
                    {"patient": json.dumps(patient), "hospitals": json.dumps(hospitals)}
                )
                old = decision["hospital"]
                decision["hospital"]    = new_hosp["hospital_name"]
                decision["hospital_id"] = new_hosp["hospital_id"]
                decision["reason"]      = new_hosp["reason"]
                decision["re_routed"]   = True
                for h in hospitals:
                    if h["id"] == new_hosp["hospital_id"]:
                        h["trauma_beds"] = max(0, h["trauma_beds"] - 1)
                print(f"   Patient #{decision['patient_id']}: {old} → {new_hosp['hospital_name']}")

    elif event_type == "new_casualties":
        new_patients = [
            {"id": 11, "age": 42, "injury": "head trauma", "bp_systolic": 72,  "conscious": False, "location": "Zone E", "needs_surgery": True},
            {"id": 12, "age": 31, "injury": "broken ribs", "bp_systolic": 100, "conscious": True,  "location": "Zone E", "needs_surgery": False}
        ]

        print("   🏥 [MCP] Calling Triage Agent for new casualties...")
        new_assessed = call_mcp_tool(
            TRIAGE_URL, "assess_all_patients",
            {"patients": json.dumps(new_patients)}
        )

        for patient in new_assessed:
            print(f"   🏨 [MCP] Calling Hospital Agent for Patient #{patient['patient_id']}...")
            hosp = call_mcp_tool(
                HOSPITAL_URL, "get_best_hospital_for_patient",
                {"patient": json.dumps(patient), "hospitals": json.dumps(hospitals)}
            )
            print(f"   🚑 [MCP] Calling Rescue Agent for Patient #{patient['patient_id']}...")
            disp = call_mcp_tool(
                RESCUE_URL, "dispatch_single_team",
                {"patient": json.dumps(patient), "hospital": json.dumps(hosp),
                 "rescue_teams": json.dumps(rescue_teams)}
            )

            for h in hospitals:
                if h["id"] == hosp.get("hospital_id"):
                    h["trauma_beds"] = max(0, h["trauma_beds"] - 1)
            for t in rescue_teams:
                if t["id"] == disp.get("team_id"):
                    t["available"] = False

            patients.append(patient)
            decisions.append({
                "patient_id":  patient["patient_id"],
                "priority":    patient["priority"],
                "hospital":    hosp.get("hospital_name", "Unknown"),
                "hospital_id": hosp.get("hospital_id", "NONE"),
                "team":        disp.get("team_id", "NONE"),
                "eta":         disp.get("pickup_eta_mins", "N/A"),
                "reason":      hosp.get("reason", ""),
                "re_routed":   False
            })
            print(f"   Patient #{patient['patient_id']} ({patient['priority']}) → {hosp.get('hospital_name')}")

    return {
        "decisions":    decisions,
        "hospitals":    hospitals,
        "patients":     patients,
        "rescue_teams": rescue_teams,
        "alerts":       alerts
    }


def print_final_summary(decisions: list):
    print(f"\n{'='*60}")
    print("📋 FINAL INCIDENT SUMMARY")
    print(f"{'='*60}")
    print(f"{'ID':<6} {'Priority':<12} {'Hospital':<30} {'Team':<8} {'ETA'}")
    print("-" * 60)
    for d in decisions:
        tag = " ↩ RE-ROUTED" if d.get("re_routed") else ""
        print(f"{d['patient_id']:<6} {d['priority']:<12} {d['hospital']:<30} {d['team']:<8} {d['eta']}{tag}")
    print(f"\nTotal decisions: {len(decisions)}")
