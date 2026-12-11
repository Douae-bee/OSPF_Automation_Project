
import re
from pathlib import Path
from ipaddress import IPv4Network

import yaml


BASE_DIR = Path(__file__).resolve().parents[1]
TOPOLOGY_FILE = BASE_DIR / "inventory" / "topology.yaml"


def load_topology():
    """Load the network topology from YAML."""

    with TOPOLOGY_FILE.open() as file:
        return yaml.safe_load(file)


def calculate_expected_routes(topology, router_name):
    """Calculate expected OSPF prefixes for a router."""

    all_networks = set()
    connected_networks = set()

    router_names = {
        router["name"]
        for router in topology["routers"]
    }

    if router_name not in router_names:
        raise ValueError(f"Unknown router: {router_name}")

    # Loopback networks
    for router in topology["routers"]:

        prefix = IPv4Network(
            f"{router['router_id']}/32"
        )

        all_networks.add(prefix)

        if router["name"] == router_name:
            connected_networks.add(prefix)

    # Inter-router networks
    for link in topology["links"]:

        prefix = IPv4Network(link["network"])

        all_networks.add(prefix)

        for endpoint in link["endpoints"]:

            if endpoint["router"] == router_name:
                connected_networks.add(prefix)

    # Management network
    management = topology["management"]

    prefix = IPv4Network(management["network"])

    all_networks.add(prefix)

    if management["router"] == router_name:
        connected_networks.add(prefix)

    # Future LAN networks
    for lan in topology.get("lans", []):

        prefix = IPv4Network(lan["network"])

        all_networks.add(prefix)

        for router in lan["routers"]:

            if router["router"] == router_name:
                connected_networks.add(prefix)

    return all_networks - connected_networks


def parse_ospf_routes(output):
    """Extract unique OSPF prefixes from Cisco IOS output."""

    routes = {}

    current_prefix_length = None

    subnet_pattern = re.compile(
        r"^\s*(\d+\.\d+\.\d+\.\d+)"
        r"(?:/(\d+))?\s+is\s+"
        r"(?:variably\s+)?subnetted"
    )

    route_pattern = re.compile(
        r"^\s*O(?:\s+(IA|E1|E2|N1|N2))?"
        r"\s+(\d+\.\d+\.\d+\.\d+)"
        r"(?:/(\d+))?\s+\["
    )

    for line in output.splitlines():

        subnet_match = subnet_pattern.match(line)

        if subnet_match:

            length = subnet_match.group(2)

            current_prefix_length = (
                int(length) if length else None
            )

            continue

        route_match = route_pattern.match(line)

        if not route_match:
            continue

        route_type = route_match.group(1)
        address = route_match.group(2)
        length = route_match.group(3)

        if length is not None:

            prefix_length = int(length)

        elif current_prefix_length is not None:

            prefix_length = current_prefix_length

        else:

            raise ValueError(
                f"Cannot determine prefix length: {line}"
            )

        prefix = IPv4Network(
            f"{address}/{prefix_length}",
            strict=False
        )

        routes[prefix] = (
            f"O {route_type}" if route_type else "O"
        )

    return routes


def validate_routing_table(topology, router_name, output):
    """Compare expected and actual OSPF routes."""

    expected = calculate_expected_routes(
        topology, router_name
    )

    actual = parse_ospf_routes(output)

    missing = expected - set(actual)
    unexpected = set(actual) - expected

    intra_area = sum(
        route_type == "O"
        for route_type in actual.values()
    )

    inter_area = sum(
        route_type == "O IA"
        for route_type in actual.values()
    )

    print("\n--- ROUTING TABLE VALIDATION ---")

    print(f"Expected routes: {len(expected)}")
    print(f"Learned routes: {len(actual)}")
    print(f"Matched routes: {len(expected & set(actual))}")

    print(f"Intra-area routes: {intra_area}")
    print(f"Inter-area routes: {inter_area}")

    print(f"Missing routes: {len(missing)}")
    print(f"Unexpected routes: {len(unexpected)}")

    for prefix in sorted(missing):
        print(f"[MISSING] {prefix}")

    for prefix in sorted(unexpected):
        print(f"[UNEXPECTED] {prefix}")

    if not missing and not unexpected:

        print("[PASS] OSPF routing table is consistent")

        return True

    print("[FAIL] OSPF routing table mismatch")

    return False


def main():
    """Display expected routes for all routers."""

    topology = load_topology()

    print("\n=== EXPECTED OSPF ROUTES ===")

    total = 0

    for router in topology["routers"]:

        name = router["name"]

        expected = calculate_expected_routes(
            topology, name
        )

        total += len(expected)

        print(f"\nRouter: {name}")

        for prefix in sorted(expected):
            print(f" - {prefix}")

        print(f"Expected routes: {len(expected)}")

    print(f"\nTotal expected routes: {total}")


if __name__ == "__main__":
    main()
