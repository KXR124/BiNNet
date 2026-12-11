
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    Float,
    String,
    ForeignKey,
    UniqueConstraint,
    JSON
)

from backend.database import Base


def utc_now():
    return datetime.now(timezone.utc).isoformat()


# Registered sensor nodes
class Node(Base):
    __tablename__ = "nodes"

    node_id = Column(String, primary_key=True)
    name = Column(String, nullable=False)

    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    registered_at = Column(String, default=utc_now)
    last_seen = Column(String, nullable=True)


# Historical sensor measurements
class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id = Column(Integer, primary_key=True)

    node_id = Column(
        String,
        ForeignKey("nodes.node_id"),
        nullable=False,
        index=True
    )

    boot_id = Column(Integer, nullable=False)
    packet_id = Column(Integer, nullable=False)

    timestamp = Column(String, nullable=False)
    received_at = Column(String, default=utc_now)

    fill_percent = Column(Float, nullable=True)
    methane_ppm = Column(Float, nullable=True)
    co2_ppm = Column(Float, nullable=True)
    battery_percent = Column(Float, nullable=True)

    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    hop_count = Column(Integer, default=0)
    relay_path = Column(JSON, default=list)

    # Prevent duplicate sensor measurements
    __table_args__ = (
        UniqueConstraint(
            "node_id",
            "boot_id",
            "packet_id",
            name="unique_sensor_packet"
        ),
    )
