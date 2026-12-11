# OSPF Network Automation Project

## Introduction

Developed as part of the S9 engineering project at ENSEA, this project aims to automate the configuration, verification and supervision of a multi-area OSPF network with 10 Cisco routers across areas 0, 10, 20 and 30.

Technologies: GNS3, Python, Netmiko, YAML, Jinja2 and Streamlit.

## Project Structure

Main files and directories:

```text
OSPF_Automation_Project/
├── inventory.yaml
├── deploy.py
├── verify.py
├── templates/
│   ├── interfaces.j2
│   └── ospf.j2
├── monitoring/
│   ├── inventory/
│   │   ├── routers.yaml
│   │   └── topology.yaml
│   ├── scripts/
│   │   ├── continuous_monitor.py
│   │   ├── ospf_monitor_all.py
│   │   ├── validate_routes.py
│   │   ├── dashboard_data.py
│   │   └── dashboard.py
│   ├── demo_monitoring.csv
│   ├── sync_dashboard.ps1
│   ├── requirements-dashboard.txt
│   └── requirements-monitoring.txt
├── .gitignore
└── README.md
```

## Run the Dashboard

Python and Git are required. GNS3 is not required for demonstration mode.

### 1. Clone the repository

```bash
git clone https://github.com/Douae-bee/OSPF_Automation_Project.git
cd OSPF_Automation_Project
```

### 2. Install dependencies

```bash
python -m pip install -r monitoring/requirements-dashboard.txt
```

### 3. Start the dashboard

```bash
python -m streamlit run monitoring/scripts/dashboard.py
```

Open the local URL displayed in the terminal.

The dashboard provides:

- Global OSPF verification score.
- Individual router status (PASS, FAIL or ERROR).
- Historical monitoring results.
- Detected network anomalies.
- Automatic refresh every 30 seconds.

Recorded demonstration data is included in the repository. Live monitoring requires the configured GNS3 environment, SSH access and CSV synchronization.

The verification score represents the percentage of routers passing the checks, not network availability or convergence time.

## Project Report

The complete network architecture, configuration procedures, automation methods, live monitoring setup, experimental tests, failure and recovery scenarios, and result analysis are presented in the accompanying project report.

## Authors

- Douae BECHAINE
- Rania BENSLIMA

**ENSEA - Networks, Telecommunications and Security (RTS)**

Academic year: 2026-2027
