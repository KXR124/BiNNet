
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select, update
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Node, SensorReading
from backend.schemas import TelemetryPacket


router = APIRouter(prefix="/api", tags=["Telemetry"])


@router.post("/telemetry")
def receive_telemetry(
    packet: TelemetryPacket,
    db: Session = Depends(get_db)
):

    received_at = datetime.now(timezone.utc).isoformat()

    # Register the node if it does not already exist
    node_statement = insert(Node).values(
        node_id=packet.node_id,
        name=packet.node_id,
        latitude=packet.latitude,
        longitude=packet.longitude,
        registered_at=received_at
    ).on_conflict_do_nothing(
        index_elements=["node_id"]
    )

    db.execute(node_statement)

    # Prepare sensor measurements
    reading_data = packet.model_dump(
        exclude={"protocol_version"}
    )

    reading_data["timestamp"] = (
        packet.timestamp
        .astimezone(timezone.utc)
        .isoformat()
    )

    reading_data["received_at"] = received_at

    # Store the packet without creating duplicates
    reading_statement = insert(SensorReading).values(
        **reading_data
    ).on_conflict_do_nothing(
        index_elements=[
            "node_id",
            "boot_id",
            "packet_id"
        ]
    ).returning(SensorReading.id)

    reading_id = db.execute(
        reading_statement
    ).scalar_one_or_none()

    if reading_id is None:
        db.rollback()

        return {
            "status": "duplicate",
            "node_id": packet.node_id,
            "packet_id": packet.packet_id,
            "message": "Packet already stored"
        }

    # Update the node's last communication time
    node_updates = {"last_seen": received_at}

    if packet.latitude is not None:
        node_updates["latitude"] = packet.latitude

    if packet.longitude is not None:
        node_updates["longitude"] = packet.longitude

    db.execute(
        update(Node)
        .where(Node.node_id == packet.node_id)
        .values(**node_updates)
    )

    db.commit()

    return {
        "status": "accepted",
        "node_id": packet.node_id,
        "packet_id": packet.packet_id,
        "reading_id": reading_id,
        "received_at": received_at
    }


# Retrieve all registered nodes
@router.get("/nodes")
def get_nodes(db: Session = Depends(get_db)):

    rows = db.execute(
        select(Node.__table__)
        .order_by(Node.node_id)
    ).mappings().all()

    return [dict(row) for row in rows]


# Retrieve recent sensor measurements
@router.get("/readings")
def get_readings(
    node_id: str | None = None,
    db: Session = Depends(get_db)
):

    statement = select(SensorReading.__table__)

    if node_id is not None:
        statement = statement.where(
            SensorReading.node_id == node_id
        )

    statement = statement.order_by(
        SensorReading.id.desc()
    ).limit(100)

    rows = db.execute(statement).mappings().all()

    return [dict(row) for row in rows]
