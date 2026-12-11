\# BiNNet — Smart Waste Management System



University of Surrey  

EEE3035 — Engineering Professional Studies  

Group 5 | 2026/27



\## Project Overview



BiNNet is a smart waste management system designed to monitor public waste bins using embedded sensors, wireless communication and a centralised monitoring platform.



The central server operates on a Raspberry Pi 4 Model B and provides data processing, persistent storage, network monitoring and a dedicated graphical administration interface.



\## Features



\- Python-based FastAPI backend

\- SQLite database for historical sensor measurements

\- Telemetry validation and duplicate packet detection

\- Virtual network of 50 sensor nodes

\- Live graphical monitoring dashboard

\- Node availability monitoring and system alerts

\- Offline access through direct Ethernet

\- LoRa-based physical network integration under development



\## Software Technologies



Python, FastAPI, SQLAlchemy, SQLite, Pydantic, Uvicorn, Tkinter, PySide6, Raspberry Pi OS and C++.



\## Installation



Create a Python virtual environment and install the required backend dependencies:



```bash

python3 -m venv .venv

source .venv/bin/activate

pip install -r requirements.txt

```



\## Running the Backend



```bash

python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

```



\## Running the Virtual Sensor Network



In a separate terminal:



```bash

source .venv/bin/activate

python simulator/virtual\_nodes.py

```



\## API Documentation



The interactive API documentation can be accessed locally at:



http://127.0.0.1:8000/docs



\## Project Status



The central server, database, virtual sensor network and graphical monitoring interface have been developed. Physical LoRa integration and advanced route optimisation remain areas for further development and testing.



\## Contributors



\- Karthik Gopakumar Nair

\- Ayyad Hashmi

\- Calvin Manning

\- Jason Gutierrez-Rzepczyk

\- Gurtej Sehra



Developed as part of the University of Surrey Year 3 Engineering Professional Studies group project.

