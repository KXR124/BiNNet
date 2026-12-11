
from typing import Optional

from pydantic import (
    BaseModel,
    Field,
    AwareDatetime,
    ConfigDict
)


class TelemetryPacket(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False
    )

    protocol_version: int = Field(default=1, ge=1, le=1)

    node_id: str = Field(min_length=1, max_length=64)

    boot_id: int = Field(ge=0)
    packet_id: int = Field(ge=0)

    timestamp: AwareDatetime

    fill_percent: Optional[float] = Field(
        default=None, ge=0, le=100
    )

    methane_ppm: Optional[float] = Field(
        default=None, ge=0
    )

    co2_ppm: Optional[float] = Field(
        default=None, ge=0
    )

    battery_percent: Optional[float] = Field(
        default=None, ge=0, le=100
    )

    latitude: Optional[float] = Field(
        default=None, ge=-90, le=90
    )

    longitude: Optional[float] = Field(
        default=None, ge=-180, le=180
    )

    hop_count: int = Field(default=0, ge=0)

    relay_path: list[str] = Field(
        default_factory=list
    )
