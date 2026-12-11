# OSPF Monitoring Dashboard

## Overview

This project provides automated OSPF supervision
for a multi-area network composed of 10 routers.

## Features

- OSPF neighbor verification
- Routing table validation
- Continuous SSH monitoring
- Failure and recovery detection
- CSV monitoring history
- Interactive Streamlit dashboard
- Automatic dashboard refresh every 30 seconds

## Run the dashboard

From the repository root:

    python -m pip install -r monitoring/requirements-dashboard.txt
    python -m streamlit run monitoring/scripts/dashboard.py

The dashboard can display recorded demonstration data
without starting GNS3.

## Live monitoring

The monitoring scripts run inside the GNS3 Docker
automation container with access to the routers.

Install the monitoring dependencies:

    pip install -r requirements-monitoring.txt

From /workspace:

    python scripts/continuous_monitor.py

SSH credentials are requested at runtime.
Trusted SSH host keys must be configured locally.

The Windows synchronization script retrieves the CSV
file from the GNS3 VM every 30 seconds.

The VM address and SSH key path must be adapted
to the local environment.

## Verification score

Score = PASS routers / expected routers * 100

This score represents the result of network verification,
not network availability or OSPF convergence time.
