import csv
import time
from datetime import datetime
from getpass import getpass
from pathlib import Path

from ospf_monitor_all import load_inventory, monitor_router
from validate_routes import load_topology

INTERVAL = 30
LOG_FILE = Path("/workspace/logs/monitoring.csv")

inventory = load_inventory()
topology = load_topology()

routers = inventory["routers"]
ssh = inventory["ssh"]

password = getpass("SSH password: ")

# Create CSV file
if not LOG_FILE.exists():
    with open(LOG_FILE, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["Timestamp", "Router", "Status"])
previous_results = {}
print("\n=== CONTINUOUS OSPF MONITORING ===")

try:
    while True:

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        results = {}

        print("\nMonitoring cycle:", timestamp)

        # Monitor all routers
        for router in routers:
            name = router["name"]
            results[name] = monitor_router(
                router, ssh, password, topology
            )
        # Detect failures and recovery
        print("\n=== NETWORK ALERTS ===")

        for name, status in results.items():

            if status != "PASS":
                print(f"[ALERT] {name}: {status}")

            elif previous_results.get(name) in ["FAIL", "ERROR"]:
                print(f"[RECOVERY] {name}: operational again")

        if all(status == "PASS" for status in results.values()):
            print("[OK] All routers are operational")

        previous_results = results.copy()
        # Save results
        with open(LOG_FILE, "a", newline="") as file:
            writer = csv.writer(file)

            for name, status in results.items():
                writer.writerow([timestamp, name, status])

        # Calculate global score
        passed = list(results.values()).count("PASS")
        failed = list(results.values()).count("FAIL")
        errors = list(results.values()).count("ERROR")

        score = 100 * passed / len(routers)

        print("\n=== MONITORING SUMMARY ===")
        print("Timestamp:", timestamp)
        print("Passed:", passed)
        print("Failed:", failed)
        print("Errors:", errors)
        print(f"Verification score: {score:.1f}%")
        print("Results saved to:", LOG_FILE)
        print(f"Next check in {INTERVAL} seconds")

        time.sleep(INTERVAL)

except KeyboardInterrupt:
    print("\nMonitoring stopped.")
