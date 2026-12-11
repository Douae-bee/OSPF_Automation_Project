import time
import yaml
import ipaddress
import os
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from netmiko import ConnectHandler


# ==============================
# SETTINGS
# ==============================

DRY_RUN = True
RESET_OSPF_FIRST = FalseONLY = []          # e.g. ["R3", "R8"] to redo only these; [] = all routers
ATTEMPTS = 3       # tries per router before giving up

USERNAME = os.getenv("OSPF_USERNAME", "")
PASSWORD = os.getenv("OSPF_PASSWORD", "")
BASE_DIR = Path(__file__).resolve().parent
TEMPLATE_DIR = BASE_DIR / "templates"
GENERATED_DIR = BASE_DIR / "generated"
GENERATED_DIR.mkdir(exist_ok=True)

with open(BASE_DIR / "inventory.yaml", "r") as f:
    inventory = yaml.safe_load(f)

env = Environment(
    loader=FileSystemLoader(str(TEMPLATE_DIR)),
    trim_blocks=True,
    lstrip_blocks=True,
)
interfaces_template = env.get_template("interfaces.j2")
ospf_template = env.get_template("ospf.j2")


def push(conn, commands):
    """Send configuration lines and raise an error if IOS rejects one."""
    output = conn.send_config_set(commands, cmd_verify=False, read_timeout=60)
    if any(err in output for err in ("% Invalid", "% Incomplete", "% Ambiguous")):
        raise ValueError(f"IOS rejected a command:\n{output}")
    return output


failed = []

for name, router in inventory["routers"].items():
    if ONLY and name not in ONLY:
        continue

    # OSPF network statements derived from the interfaces
    ospf_networks = []
    seen = set()
    for interface in router["interfaces"]:
        network = ipaddress.IPv4Interface(
            f'{interface["ip"]}/{interface["mask"]}'
        ).network
        entry = (str(network.network_address), str(network.hostmask), interface["area"])
        if entry not in seen:
            seen.add(entry)
            ospf_networks.append(
                {"network": entry[0], "wildcard": entry[1], "area": entry[2]}
            )

    router_data = {**router, "networks": ospf_networks}

    interface_config = interfaces_template.render(router=router_data)
    ospf_config = ospf_template.render(
        ospf_process=inventory["ospf_process"], router=router_data
    )

    (GENERATED_DIR / f"{name}_interfaces.cfg").write_text(interface_config)
    (GENERATED_DIR / f"{name}_ospf.cfg").write_text(ospf_config)

    print(f"\n========== {name} ==========")
    print(interface_config)
    print(ospf_config)

    if DRY_RUN:
        continue

    console_commands = ["line con 0", "logging synchronous", "exec-timeout 0 0", "exit"]
    interface_commands = [
        l for l in interface_config.splitlines() if l.strip() and l.strip() != "!"
    ]
    ospf_commands = [l for l in ospf_config.splitlines() if l.strip()]
    if RESET_OSPF_FIRST:
        ospf_commands.insert(0, f'no router ospf {inventory["ospf_process"]}')

    device = {
        "device_type": "cisco_ios_telnet",
        "host": "127.0.0.1",
        "port": router["console_port"],
        "username": USERNAME,
        "password": PASSWORD,
        "global_delay_factor": 2,
        "conn_timeout": 15,
    }

    for attempt in range(1, ATTEMPTS + 1):
        try:
            with ConnectHandler(**device) as conn:
                push(conn, console_commands)
                push(conn, interface_commands)
                push(conn, ospf_commands)
                conn.save_config()
            print(f"{name}: deployment completed")
            break
        except Exception as e:
            print(f"{name}: attempt {attempt} failed - {e}")
            time.sleep(5)
    else:
        failed.append(name)
        print(f"{name}: DEPLOYMENT FAILED after {ATTEMPTS} attempts")

print("\n========== DEPLOYMENT PROCESS FINISHED ==========")
print("Failed routers:", ", ".join(failed) if failed else "none")