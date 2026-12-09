
from netmiko import ConnectHandler

ROUTERS = {
    "R1": 5000,
    "R2": 5001,
    "R3": 5002,
    "R4": 5003
}

for name, port in ROUTERS.items():

    device = {
        "device_type": "cisco_ios_telnet",
        "host": "127.0.0.1",
        "port": port,
        "username": "admin",
        "password": "admin123",
        "global_delay_factor": 2,
    }

    try:
        with ConnectHandler(**device) as conn:

            print(f"\n========== {name} ==========")

            print("\n--- OSPF NEIGHBORS ---")
            print(conn.send_command("show ip ospf neighbor"))

            print("\n--- OSPF ROUTES ---")
            print(conn.send_command("show ip route ospf"))

            print("\n--- OSPF PROCESS ---")
            print(conn.send_command("show ip protocols"))

    except Exception as e:
        print(f"{name}: FAILED - {e}")
