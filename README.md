♻️ BiNNet — Smart Waste Management System

**University of Surrey**  
EEE3035 — Engineering Professional Studies  
Group 5 | 2026/27

---

📖 Project Overview

BiNNet is a smart waste management system designed to monitor public waste bins using embedded sensors, wireless communication and a centralised monitoring platform.

The central server operates on a Raspberry Pi 4 Model B and provides data processing, persistent storage, network monitoring and a dedicated graphical administration interface.

✨ Features

- Python-based FastAPI backend
- SQLite database for historical sensor measurements
- Telemetry validation and duplicate packet detection
- Virtual network of 50 sensor nodes
- Live graphical monitoring dashboard
- Node availability monitoring and system alerts
- Offline access through direct Ethernet
- LoRa-based physical network integration under development

🛠️ Software Technologies

| Technology | Application |
|---|---|
| Python | Central server development |
| FastAPI | REST API and backend |
| SQLite | Database storage |
| SQLAlchemy | Database management |
| Pydantic | Data validation |
| Uvicorn | Backend application server |
| Tkinter | Initial graphical interface |
| PySide6 / Qt | Updated graphical interface |
| Raspberry Pi OS | Central server operating system |
| C++ | Embedded firmware |

📁 Repository Structure

```text
BiNNet/
├── backend/             # API and data processing
├── binnet_os_preview/   # Initial graphical interface
├── binnet_os_v02/       # Updated Qt interface
├── simulator/           # Virtual sensor network
├── .gitignore
├── requirements.txt
└── README.md
```

⚙️ Installation

Create a Python virtual environment and install the required backend dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
🚀 Running the System

### Running the Backend

```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

### Running the Virtual Sensor Network

In a separate terminal:

```bash
source .venv/bin/activate
python simulator/virtual_nodes.py
```

#API Documentation

The interactive Swagger API documentation can be accessed locally at:

http://127.0.0.1:8000/docs

📊 Project Status

- [x] Central server development
- [x] Backend API development
- [x] Database implementation
- [x] Virtual sensor network
- [x] Graphical monitoring interface
- [x] Remote desktop access
- [x] Offline Ethernet connectivity
- [ ] Physical LoRa network integration
- [ ] Advanced route optimisation

The central server, database, virtual sensor network and graphical monitoring interface have been developed. Physical LoRa integration and advanced route optimisation remain areas for further development and testing.

👥 Contributors

- Karthik Gopakumar Nair
- Ayyad Hashmi
- Calvin Manning
- Jason Gutierrez-Rzepczyk
- Gurtej Sehra

---

Developed as part of the University of Surrey Year 3 
Engineering Professional Studies group project, 2026/27.
