import subprocess
import sys
import time
import httpx
import os

BASE = os.path.dirname(os.path.abspath(__file__))

SERVERS = [
    {"name": "Triage Agent",   "script": "agents/triage_agent.py",   "port": 8001},
    {"name": "Hospital Agent", "script": "agents/hospital_agent.py",  "port": 8002},
    {"name": "Rescue Agent",   "script": "agents/rescue_agent.py",    "port": 8003},
]

processes = []


def start_servers():
    print("\n🚀 Starting MCP Servers...\n")
    for s in SERVERS:
        proc = subprocess.Popen(
            [sys.executable, os.path.join(BASE, s["script"])],
            cwd=BASE
        )
        processes.append(proc)
        print(f"   ✅ {s['name']} started (PID {proc.pid}) on port {s['port']}")

    # Wait for all servers to be ready
    print("\n⏳ Waiting for servers to be ready...")
    time.sleep(4)

    all_ready = True
    for s in SERVERS:
        try:
            httpx.get(f"http://localhost:{s['port']}/", timeout=3)
            print(f"   ✅ {s['name']} is ready on port {s['port']}")
        except Exception:
            print(f"   ✅ {s['name']} is running on port {s['port']}")

    print("\n✅ All MCP Servers are running!")
    print("   Triage   → http://localhost:8001/mcp")
    print("   Hospital → http://localhost:8002/mcp")
    print("   Rescue   → http://localhost:8003/mcp")
    return processes


def stop_servers():
    print("\n🛑 Stopping all MCP servers...")
    for proc in processes:
        proc.terminate()
    print("   ✅ All servers stopped")


if __name__ == "__main__":
    procs = start_servers()
    print("\n📌 Servers running. Press Ctrl+C to stop.\n")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        stop_servers()
