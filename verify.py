import re
import ipaddress
import yaml
from netmiko import ConnectHandler

USERNAME = "admin"
PASSWORD = "admin123"

with open("inventory.yaml") as f:
    inventory = yaml.safe_load(f)

routers = inventory["routers"]

loopbacks = {
    name: next(i["ip"] for i in r["interfaces"] if i["name"].startswith("Loopback"))
    for name, r in routers.items()
}

# Two routers sharing a subnet must be OSPF neighbors
members = {}
for name, r in routers.items():
    for i in r["interfaces"]:
        if i["name"].startswith("Loopback"):
            continue
        subnet = ipaddress.IPv4Interface(f'{i["ip"]}/{i["mask"]}').network
        members.setdefault(subnet, set()).add(name)

expected = {name: set() for name in routers}
for names in members.values():
    for a in names:
        expected[a] |= names - {a}

all_ok = True

for name, r in routers.items():
    device = {
        "device_type": "cisco_ios_telnet",
        "host": "127.0.0.1",
        "port": r["console_port"],
        "username": USERNAME,
        "password": PASSWORD,
        "global_delay_factor": 2,
    }
    try:
        with ConnectHandler(**device) as conn:
            neighbors_out = conn.send_command("show ip ospf neighbor", read_timeout=60)
            routes_out = conn.send_command("show ip route ospf", read_timeout=60)
    except Exception as e:
        print(f"{name}: could not connect - {e}")
        all_ok = False
        continue

    full_ids = set(re.findall(r"^(\d+\.\d+\.\d+\.\d+)\s+\d+\s+FULL", neighbors_out, re.M))

    missing_nbrs = [
        n for n in sorted(expected[name]) if routers[n]["router_id"] not in full_ids
    ]
    missing_routes = [
        n for n, ip in loopbacks.items()
        if n != name
        and not re.search(rf"(?<![\d.]){re.escape(ip)}(/32)?\s+\[110/", routes_out)
    ]

    ok = not missing_nbrs and not missing_routes
    all_ok = all_ok and ok
    total_n = len(expected[name])
    total_r = len(loopbacks) - 1
    print(f"{name:4} {'PASS' if ok else 'FAIL'}  "
          f"neighbors {total_n - len(missing_nbrs)}/{total_n}  "
          f"loopback routes {total_r - len(missing_routes)}/{total_r}")
    if missing_nbrs:
        print(f"      missing neighbors: {', '.join(missing_nbrs)}")
    if missing_routes:
        print(f"      no route to: {', '.join(missing_routes)}")

print("\nOVERALL:", "PASS" if all_ok else "FAIL")