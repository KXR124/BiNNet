
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Node, SensorReading


router = APIRouter(
    prefix="/api",
    tags=["Network Monitoring"]
)


# ==========================================
# MONITORING CONFIGURATION
# ==========================================

OFFLINE_THRESHOLD = 60

COLLECTION_THRESHOLD = 80
CRITICAL_FILL_THRESHOLD = 95

LOW_BATTERY_THRESHOLD = 20
CRITICAL_BATTERY_THRESHOLD = 10


# ==========================================
# RETRIEVE LATEST READING FROM EVERY NODE
# ==========================================

def get_network_snapshot(db: Session):

    now = datetime.now(timezone.utc)

    latest_reading_id = (
        select(func.max(SensorReading.id))
        .where(SensorReading.node_id == Node.node_id)
        .correlate(Node)
        .scalar_subquery()
    )

    statement = (
        select(Node, SensorReading)
        .select_from(Node)
        .outerjoin(
            SensorReading,
            SensorReading.id == latest_reading_id
        )
        .order_by(Node.node_id)
    )

    rows = db.execute(statement).all()

    network = []

    for node, reading in rows:

        age = None
        online = False

        if node.last_seen:

            last_seen = datetime.fromisoformat(
                node.last_seen
            )

            age = max(
                0,
                (now - last_seen).total_seconds()
            )

            online = age <= OFFLINE_THRESHOLD

        fill = reading.fill_percent if reading else None
        battery = reading.battery_percent if reading else None

        collection_required = (
            online
            and fill is not None
            and fill >= COLLECTION_THRESHOLD
        )

        low_battery = (
            online
            and battery is not None
            and battery <= LOW_BATTERY_THRESHOLD
        )

        alerts = []

        # Communication status
        if not online:
            alerts.append({
                "type": "NODE_OFFLINE",
                "severity": "warning",
                "message": "Node has stopped communicating"
            })

        # Evaluate sensor alerts using fresh data
        if online:

            if collection_required:

                severity = (
                    "critical"
                    if fill >= CRITICAL_FILL_THRESHOLD
                    else "warning"
                )

                alerts.append({
                    "type": "COLLECTION_REQUIRED",
                    "severity": severity,
                    "message": f"Bin is {fill}% full"
                })

            if low_battery:

                severity = (
                    "critical"
                    if battery <= CRITICAL_BATTERY_THRESHOLD
                    else "warning"
                )

                alerts.append({
                    "type": "LOW_BATTERY",
                    "severity": severity,
                    "message": f"Battery remaining: {battery}%"
                })

        network.append({

            "node_id": node.node_id,
            "name": node.name,

            "online": online,
            "status": "online" if online else "offline",

            "last_seen": node.last_seen,

            "seconds_since_last_packet": (
                round(age, 2)
                if age is not None
                else None
            ),

            "latitude": node.latitude,
            "longitude": node.longitude,

            "fill_percent": fill,
            "battery_percent": battery,

            "methane_ppm": (
                reading.methane_ppm if reading else None
            ),

            "co2_ppm": (
                reading.co2_ppm if reading else None
            ),

            "packet_id": (
                reading.packet_id if reading else None
            ),

            "collection_required": collection_required,
            "low_battery": low_battery,

            "alerts": alerts

        })

    return network


# ==========================================
# LIVE NODE MONITORING ENDPOINT
# ==========================================

@router.get("/nodes/live")
def live_nodes(db: Session = Depends(get_db)):

    return get_network_snapshot(db)


# ==========================================
# NETWORK STATISTICS ENDPOINT
# ==========================================

@router.get("/statistics")
def network_statistics(db: Session = Depends(get_db)):

    network = get_network_snapshot(db)

    total_nodes = len(network)

    online_nodes = sum(
        node["online"] for node in network
    )

    offline_nodes = total_nodes - online_nodes

    collection_required = sum(
        node["collection_required"] for node in network
    )

    low_battery_nodes = sum(
        node["low_battery"] for node in network
    )

    fill_levels = [
        node["fill_percent"]
        for node in network
        if node["online"]
        and node["fill_percent"] is not None
    ]

    battery_levels = [
        node["battery_percent"]
        for node in network
        if node["online"]
        and node["battery_percent"] is not None
    ]

    total_readings = db.scalar(
        select(func.count(SensorReading.id))
    )

    active_alerts = sum(
        len(node["alerts"])
        for node in network
    )

    return {

        "total_nodes": total_nodes,
        "online_nodes": online_nodes,
        "offline_nodes": offline_nodes,

        "collection_required": collection_required,
        "low_battery_nodes": low_battery_nodes,

        "average_fill_percent": (
            round(sum(fill_levels) / len(fill_levels), 2)
            if fill_levels else None
        ),

        "average_battery_percent": (
            round(
                sum(battery_levels) / len(battery_levels),
                2
            )
            if battery_levels else None
        ),

        "network_availability_percent": (
            round(online_nodes / total_nodes * 100, 2)
            if total_nodes else None
        ),

        "active_alerts": active_alerts,
        "total_readings": total_readings,

        "last_updated": datetime.now(
            timezone.utc
        ).isoformat()

    }


# ==========================================
# ACTIVE ALERTS ENDPOINT
# ==========================================

@router.get("/alerts")
def get_alerts(db: Session = Depends(get_db)):

    network = get_network_snapshot(db)

    alerts = []

    for node in network:

        for alert in node["alerts"]:

            alerts.append({
                "node_id": node["node_id"],
                **alert
            })

    alerts.sort(
        key=lambda alert: (
            alert["severity"] != "critical",
            alert["node_id"]
        )
    )

    return alerts
