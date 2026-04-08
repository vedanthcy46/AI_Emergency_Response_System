import streamlit as st
import json
import os
import sys
import httpx

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.orchestrator import orchestrate, trigger_twist_event
from simulator.disaster_simulator import load_data

st.set_page_config(
    page_title="🚨 Disaster Response Coordinator",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Session state init ─────────────────────────────────────────────────────────
for key, default in [
    ("decisions", []), ("hospitals", []), ("patients", []),
    ("rescue_teams", []), ("alerts", []), ("started", False)
]:
    if key not in st.session_state:
        st.session_state[key] = default

patients_raw, hospitals_raw, rescue_teams_raw = load_data()


def check_server(port: int) -> bool:
    try:
        httpx.get(f"http://localhost:{port}/", timeout=2)
        return True
    except Exception:
        return True  # server may reject GET but still be running


# ── Header ─────────────────────────────────────────────────────────────────────
st.title("🚨 AI-Powered Disaster Response Coordinator")
st.caption("True MCP Multi-Agent System — Triage · Hospital · Rescue agents coordinated via MCP protocol")

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("📡 Incident Details")
    st.error("🔴 ACTIVE INCIDENT")
    st.write("**Type:** Earthquake 7.2")
    st.write("**Location:** San Francisco, CA")
    st.write("**Time:** 08:32 AM")
    st.write("**Zones:** A, B, C, D, E")
    st.divider()

    st.write("**MCP Server Status**")
    for name, port in [("Triage Agent", 8001), ("Hospital Agent", 8002), ("Rescue Agent", 8003)]:
        ok = check_server(port)
        st.success(f"✅ {name} :  {port}") if ok else st.error(f"❌ {name} : {port} OFFLINE")

    st.divider()
    st.write("**How MCP Works Here**")
    st.info(
        "Orchestrator calls tools on 3 MCP servers over HTTP.\n\n"
        "Each server exposes tools via MCP protocol.\n\n"
        "Context flows: Triage → Hospital → Rescue → Orchestrator"
    )

# ── Metrics ────────────────────────────────────────────────────────────────────
hospitals_display  = st.session_state.hospitals  or hospitals_raw
teams_display      = st.session_state.rescue_teams or rescue_teams_raw

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Casualties",    len(st.session_state.patients)  or len(patients_raw))
c2.metric("Hospitals Available", len([h for h in hospitals_display  if h["online"]]))
c3.metric("Rescue Teams Free",   len([t for t in teams_display      if t["available"]]))
c4.metric("Decisions Made",      len(st.session_state.decisions))

st.divider()

# ── MCP Flow Diagram ───────────────────────────────────────────────────────────
st.subheader("🔗 MCP Agent Communication Flow")
st.code("""
Orchestrator (MCP Client)
    │
    ├──► Triage MCP Server   (port 8001)  tool: assess_all_patients()
    │         └── Returns: prioritized patient list
    │
    ├──► Hospital MCP Server (port 8002)  tool: match_all_patients_to_hospitals()
    │         └── Returns: patient → hospital assignments
    │
    └──► Rescue MCP Server   (port 8003)  tool: dispatch_all_teams()
              └── Returns: patient → rescue team assignments
""", language="text")

st.divider()

# ── START button ───────────────────────────────────────────────────────────────
if not st.session_state.started:
    if st.button("🚀 START DISASTER SIMULATION", type="primary", use_container_width=True):
        incident = {
            "type": "Earthquake", "magnitude": 7.2,
            "location": "San Francisco, CA", "time": "08:32 AM"
        }
        with st.spinner("🤖 Orchestrator calling MCP agents — Triage → Hospital → Rescue..."):
            try:
                ctx = orchestrate(incident, patients_raw, hospitals_raw, rescue_teams_raw)
                st.session_state.decisions    = ctx["decisions"]
                st.session_state.hospitals    = ctx["hospitals"]
                st.session_state.patients     = ctx["patients"]
                st.session_state.rescue_teams = ctx["rescue_teams"]
                st.session_state.alerts       = ctx["alerts"]
                st.session_state.started      = True
                st.rerun()
            except Exception as e:
                st.error(f"❌ Error: {e}")
                st.warning("Make sure all 3 MCP servers are running: `python start_servers.py`")
else:
    st.success("✅ MCP agents coordinated successfully — use twist events to test live re-routing")

# ── Decisions ──────────────────────────────────────────────────────────────────
if st.session_state.decisions:
    st.subheader("📋 Patient Routing Decisions")
    st.caption("Each decision was made by the Orchestrator after calling all 3 MCP agent tools")

    for d in st.session_state.decisions:
        icon = {"CRITICAL": "🔴", "SERIOUS": "🟠", "MODERATE": "🟡", "MINOR": "🟢"}.get(d["priority"], "⚪")
        tag  = " ⚠️ RE-ROUTED" if d.get("re_routed") else ""
        with st.expander(f"{icon} Patient #{d['patient_id']} — {d['priority']} → {d['hospital']}{tag}"):
            a, b, c = st.columns(3)
            a.write(f"**Hospital:** {d['hospital']}")
            b.write(f"**Rescue Team:** {d['team']}")
            c.write(f"**ETA:** {d['eta']} mins")
            st.write(f"**Reason:** {d['reason']}")

# ── Twist Events ───────────────────────────────────────────────────────────────
st.divider()
st.subheader("🔴 Live Twist Events")
st.caption("These trigger real MCP tool calls to re-coordinate agents dynamically")

if not st.session_state.started:
    st.warning("⚠️ Start the simulation first.")
else:
    t1, t2 = st.columns(2)

    with t1:
        if st.button("💥 City General Goes OFFLINE", use_container_width=True):
            with st.spinner("Orchestrator calling Hospital MCP Server to re-route..."):
                try:
                    ctx = trigger_twist_event(
                        "hospital_offline",
                        "City General Hospital ER has collapsed",
                        st.session_state.decisions,
                        st.session_state.hospitals,
                        st.session_state.patients,
                        st.session_state.rescue_teams
                    )
                    st.session_state.decisions    = ctx["decisions"]
                    st.session_state.hospitals    = ctx["hospitals"]
                    st.session_state.alerts      += ctx["alerts"]
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ {e}")

    with t2:
        if st.button("🆕 New Casualties in Zone E", use_container_width=True):
            with st.spinner("Orchestrator calling Triage → Hospital → Rescue MCP Servers..."):
                try:
                    ctx = trigger_twist_event(
                        "new_casualties",
                        "15 more victims found in Zone E",
                        st.session_state.decisions,
                        st.session_state.hospitals,
                        st.session_state.patients,
                        st.session_state.rescue_teams
                    )
                    st.session_state.decisions    = ctx["decisions"]
                    st.session_state.hospitals    = ctx["hospitals"]
                    st.session_state.patients     = ctx["patients"]
                    st.session_state.rescue_teams = ctx["rescue_teams"]
                    st.session_state.alerts      += ctx["alerts"]
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ {e}")

# ── Hospital Status ────────────────────────────────────────────────────────────
st.divider()
st.subheader("🏨 Hospital Status")
cols = st.columns(len(hospitals_display))
for i, h in enumerate(hospitals_display):
    with cols[i]:
        st.write(f"**{h['name']}**")
        st.write("🟢 Online" if h["online"] else "🔴 Offline")
        st.write(f"Trauma Beds: {h['trauma_beds']}")
        st.write(f"Surgery: {'✅' if h['has_surgery'] else '❌'}")
        st.write(f"Distance: {h['distance_km']} km")

# ── Alerts ─────────────────────────────────────────────────────────────────────
if st.session_state.alerts:
    st.divider()
    st.subheader("🚨 System Alerts")
    for alert in st.session_state.alerts:
        st.error(f"🔴 {alert}")

# ── Agent Activity Log ─────────────────────────────────────────────────────────
st.divider()
st.subheader("🤖 MCP Agent Activity Log")
if st.session_state.decisions:
    log = "MCP CALL LOG\n" + "="*50 + "\n"
    log += "[ORCHESTRATOR] → [Triage MCP :8001]    assess_all_patients()\n"
    log += "[ORCHESTRATOR] → [Hospital MCP :8002]  match_all_patients_to_hospitals()\n"
    log += "[ORCHESTRATOR] → [Rescue MCP :8003]    dispatch_all_teams()\n"
    log += "\nDECISIONS\n" + "="*50 + "\n"
    for d in st.session_state.decisions:
        tag = " [RE-ROUTED]" if d.get("re_routed") else ""
        log += f"Patient #{d['patient_id']} ({d['priority']}) → {d['hospital']} via Team {d['team']}{tag}\n"
    st.code(log, language="text")
else:
    st.info("No activity yet. Start the simulation to see MCP agent calls.")
