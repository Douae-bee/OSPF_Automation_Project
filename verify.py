import os
import re
import yaml
import ipaddress

from pathlib import Path
from netmiko import ConnectHandler

BASE_DIR = Path(__file__).resolve().parent

with open(BASE_DIR / "inventory.yaml") as f:
    inventory = yaml.safe_load(f)

routers = inventory["routers"]


def get_network(interface):
    """Return the network of an interface."""
    return ipaddress.IPv4Interface(
        f'{interface["ip"]}/{interface["mask"]}'
    ).network


def expected_neighbors(name):
    """Calculate expected OSPF neighbors."""

    neighbors = set()

    for interface in routers[name]["interfaces"]:

        if interface.get("passive", False):
            continue

        if interface["name"].startswith("Loopback"):
            continue

        for other, router in routers.items():

            if other == name:
                continue

            for i in router["interfaces"]:

                if i.get("passive", False):
                    continue

                if i["name"].startswith("Loopback"):
                    continue

                if (get_network(i) == get_network(interface)
                        and i["area"] == interface["area"]):

                    neighbors.add(router["router_id"])

    return neighbors


def expected_routes(name):
    """Calculate expected learned OSPF networks."""

    networks = set()

    for router in routers.values():
        for interface in router["interfaces"]:
            networks.add(get_network(interface))

    connected = {
        get_network(i)
        for i in routers[name]["interfaces"]
    }

    return networks - connected


def verify_router(name):
    """Verify one router and return its status."""

    router = routers[name]

    device = {
        "device_type": "cisco_ios_telnet",
        "host": "127.0.0.1",
        "port": router["console_port"],
        "username": os.getenv("OSPF_USERNAME", ""),
        "password": os.getenv("OSPF_PASSWORD", ""),
        "conn_timeout": 10
    }

    try:
        with ConnectHandler(**device) as conn:

            neighbors_out = conn.send_command(
                "show ip ospf neighbor"
            )

            routes_out = conn.send_command(
                "show ip route ospf"
            )

        # Verify FULL neighbors
        actual = set(re.findall(
            r"^\s*(\d+\.\d+\.\d+\.\d+)\s+\d+\s+FULL",
            neighbors_out,
            re.M
        ))

        expected = expected_neighbors(name)

        missing_neighbors = expected - actual
        unexpected_neighbors = actual - expected

        # Verify learned routes
        routes = expected_routes(name)
        missing_routes = []

        for network in routes:

            address = re.escape(str(network.network_address))

            pattern = (
                rf"(?<![\d.]){address}"
                rf"(?:/{network.prefixlen})?\s+\[\d+/"
            )

            if not re.search(pattern, routes_out):
                missing_routes.append(str(network))

        if (missing_neighbors or unexpected_neighbors
                or missing_routes):
            status = "FAIL"
        else:
            status = "PASS"

        print(
            f"{name}: {status} | "
            f"Neighbors: {len(expected & actual)}/{len(expected)} | "
            f"Routes: {len(routes) - len(missing_routes)}/{len(routes)}"
        )

        if missing_neighbors:
            print("Missing neighbors:", missing_neighbors)

        if unexpected_neighbors:
            print("Unexpected neighbors:", unexpected_neighbors)

        if missing_routes:
            print("Missing routes:", missing_routes)

        return status

    except Exception as e:
        print(f"{name}: ERROR - {e}")
        return "ERROR"


def main():

    results = []

    for name in routers:
        results.append(verify_router(name))

    passed = results.count("PASS")
    score = 100 * passed / len(routers)

    print("\n--- GLOBAL OSPF REPORT ---")
    print("Total routers:", len(routers))
    print("Passed:", passed)
    print("Failed:", results.count("FAIL"))
    print("Errors:", results.count("ERROR"))
    print(f"Verification score: {score:.1f}%")


if __name__ == "__main__":
    main()