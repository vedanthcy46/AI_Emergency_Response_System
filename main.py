import sys
import subprocess
import os

if __name__ == "__main__":
    print("\n" + "="*60)
    print("  🚨 MCP MULTI-AGENT DISASTER RESPONSE SYSTEM")
    print("="*60)
    print("\nSTEP 1: Start all MCP servers (in a separate terminal):")
    print("        python start_servers.py")
    print("\nSTEP 2: Choose mode:")
    print("  1 — CLI Simulation  (terminal output)")
    print("  2 — Dashboard       (streamlit UI)")

    choice = input("\nEnter 1 or 2: ").strip()

    if choice == "1":
        from simulator.disaster_simulator import run_simulation
        run_simulation()
    elif choice == "2":
        subprocess.run([sys.executable, "-m", "streamlit", "run",
                        os.path.join("dashboard", "app.py")])
    else:
        print("Invalid. Running CLI by default.")
        from simulator.disaster_simulator import run_simulation
        run_simulation()
