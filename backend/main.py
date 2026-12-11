
from fastapi import FastAPI
from datetime import datetime, timezone
import platform
import socket
import time

from backend.telemetry import router as telemetry_router
from backend.monitoring import router as monitoring_router


START_TIME = time.monotonic()


app = FastAPI(
    title="biNNet Central Server",
    description="Smart Waste Management and IoT Monitoring System",
    version="0.2.0"
)


@app.get("/")
def home():

    return {
        "project": "biNNet",
        "description": "Smart Waste Management System",
        "status": "online",
        "version": "0.2.0"
    }


@app.get("/api/health")
def health():

    return {
        "status": "online",
        "hostname": socket.gethostname(),
        "architecture": platform.machine(),
        "operating_system": platform.system(),

        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "uptime_seconds": round(
            time.monotonic() - START_TIME,
            2
        )
    }


# Register telemetry endpoints
app.include_router(telemetry_router)

# Register monitoring endpoints
app.include_router(monitoring_router)
