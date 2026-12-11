
from pathlib import Path
from getpass import getpass

import yaml
from netmiko import ConnectHandler
from netmiko.exceptions import (
    NetmikoTimeoutException,
    NetmikoAuthenticationException,
    ReadTimeout,
)
from paramiko.ssh_exception import SSHException

from validate_routes import (
    load_topology,
    validate_routing_table,
)


BASE_DIR = Path(__file__).resolve().parents[1]
INVENTORY_FILE = BASE_DIR / "inventory" / "routers.yaml"


def load_inventory():
    """Load network information from the YAML inventory."""

    with INVENTORY_FILE.open() as file:
        return yaml.safe_load(file)


def parse_neighbors(output):
    """Extract router IDs and OSPF neighbor states."""

    neighbors = {}

    for line in output.splitlines():

        fields = line.split()

        if len(fields) >= 6:

            router_id = fields[0]
            state = fields[2]

            if router_id.count(".") == 3:
                neighbors[router_id] = state

    return neighbors


def monitor_router(router, ssh, password, topology):
    """Verify OSPF adjacencies and routing tables."""

    name = router["name"]
    expected = set(router["expected_neighbors"])

    print("\n" + "=" * 60)
    print(f"Router: {name} ({router['host']})")
    print("=" * 60)

    device = {
        "device_type": router["device_type"],
        "host": router["host"],
        "username": ssh["username"],
        "password": password,
        "port": ssh["port"],
        "ssh_strict": True,
        "alt_host_keys": True,
        "alt_key_file": ssh["known_hosts"],
        "conn_timeout": 10,
    }

    try:

        with ConnectHandler(**device) as connection:

            print("[OK] SSH connection established")

            # OSPF neighbor verification
            output = connection.send_command(
                "show ip ospf neighbor"
            )

            print("\n--- OSPF Neighbors ---")
            print(output)

            neighbors = parse_neighbors(output)

            full_neighbors = {
                router_id
                for router_id, state in neighbors.items()
                if state.split("/")[0] == "FULL"
            }

            missing = expected - full_neighbors
            unexpected = set(neighbors) - expected

            print(f"\nExpected neighbors: {len(expected)}")
            print(f"FULL neighbors: {len(full_neighbors)}")

            if missing:
                print(
                    "Missing or non-FULL:",
                    sorted(missing)
                )

            if unexpected:
                print(
                    "Unexpected neighbors:",
                    sorted(unexpected)
                )

            neighbors_ok = not missing and not unexpected

            if neighbors_ok:
                print(
                    "\n[PASS] OSPF adjacencies are operational"
                )
            else:
                print("\n[FAIL] OSPF neighbor mismatch")

            # OSPF routing table collection
            routes = connection.send_command(
                "show ip route ospf"
            )

            print("\n--- OSPF Routing Table ---")
            print(routes)

            # Automatic routing table validation
            routes_ok = validate_routing_table(
                topology,
                name,
                routes
            )

            # Combined router verification
            if neighbors_ok and routes_ok:

                print("\n[PASS] Global router verification")

                return "PASS"

            print("\n[FAIL] Global router verification")

            return "FAIL"

    except (
        NetmikoTimeoutException,
        NetmikoAuthenticationException,
        ReadTimeout,
        SSHException,
        OSError,
        ValueError,
    ) as error:

        print(f"[ERROR] {error}")

        return "ERROR"


def main():
    """Monitor all routers and display a global report."""

    inventory = load_inventory()
    topology = load_topology()

    routers = inventory["routers"]
    ssh = inventory["ssh"]

    password = getpass("SSH password: ")

    results = {}

    # Monitor every router in the inventory
    for router in routers:

        results[router["name"]] = monitor_router(
            router,
            ssh,
            password,
            topology
        )

    # Global monitoring report
    print("\n" + "=" * 60)
    print("GLOBAL OSPF MONITORING REPORT")
    print("=" * 60)

    for name, status in results.items():

        print(f"{name}: {status}")

    total = len(results)

    passed = list(results.values()).count("PASS")
    failed = list(results.values()).count("FAIL")
    errors = list(results.values()).count("ERROR")

    print(f"\nTotal routers: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Errors: {errors}")

    if total:

        health = 100 * passed / total

        print(
            f"OSPF verification score: {health:.1f}%"
        )


if __name__ == "__main__":
    main()
