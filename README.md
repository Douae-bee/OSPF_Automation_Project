\# OSPF Network Automation Project



\## Introduction



This project was developed as part of the S9 engineering project at ENSEA.



The objective is to automate the configuration, verification and supervision of a multi-area OSPF network composed of 10 Cisco routers distributed across four OSPF areas (0, 10, 20 and 30).



The solution uses GNS3, Python, Netmiko, YAML, Jinja2 and Streamlit to reduce manual configuration, detect network anomalies and simplify network supervision.



\## Project Structure



```text

OSPF\_Automation\_Project/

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

│   │   ├── continuous\_monitor.py

│   │   ├── ospf\_monitor\_all.py

│   │   ├── validate\_routes.py

│   │   ├── dashboard\_data.py

│   │   └── dashboard.py

│   ├── demo\_monitoring.csv

│   ├── sync\_dashboard.ps1

│   ├── requirements-dashboard.txt

│   ├── requirements-monitoring.txt

│   └── README.md

├── .gitignore

└── README.md

```



\## Run the Dashboard



The dashboard can be tested using recorded monitoring data without installing or starting GNS3.



\### 1. Clone the repository



```bash

git clone https://github.com/Douae-bee/OSPF\_Automation\_Project.git

cd OSPF\_Automation\_Project

```



\### 2. Install the dependencies



```bash

python -m pip install -r monitoring/requirements-dashboard.txt

```



\### 3. Start the dashboard



```bash

python -m stream

