
import argparse
import json
import random
import secrets
import time

from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError


# ==========================================
# SIMULATOR CONFIGURATION
# ==========================================

API_URL = "http://127.0.0.1:8000/api/telemetry"

NUM_NODES = 50
TRANSMISSION_INTERVAL = 15

BASE_LATITUDE = 51.2435
BASE_LONGITUDE = -0.5902


def clamp(value, minimum, maximum):
    return max(minimum, min(value, maximum))


# ==========================================
# VIRTUAL SMART BIN
# ==========================================

class VirtualNode:

    def __init__(self, node_number):

        self.node_id = f"BIN-{node_number:03d}"

        # Unique boot identifier for each session
        self.boot_id = secrets.randbits(62) + 2
        self.packet_id = 0

        # Initial simulated sensor values
        self.fill_percent = random.uniform(5, 95)
        self.battery_percent = random.uniform(15, 100)

        self.methane_ppm = random.uniform(200, 400)
        self.co2_ppm = random.uniform(420, 700)

        # Different filling rates for each bin
        self.fill_rate = random.uniform(0.05, 0.5)

        # Synthetic GPS coordinates
        self.latitude = round(
            BASE_LATITUDE + random.uniform(-0.015, 0.015),
            6
        )

        self.longitude = round(
            BASE_LONGITUDE + random.uniform(-0.015, 0.015),
            6
        )

    def update_sensors(self):

        # Simulate waste accumulating
        self.fill_percent = clamp(
            self.fill_percent + self.fill_rate,
            0, 100
        )

        # Simulate gas concentration changes
        self.methane_ppm = clamp(
            200 + self.fill_percent * 2
            + random.uniform(-15, 15),
            200, 1000
        )

        self.co2_ppm = clamp(
            420 + self.fill_percent * 3
            + random.uniform(-20, 20),
            400, 1500
        )

        # Simplified solar charging model
        hour = datetime.now().hour

        if 8 <= hour < 16:
            battery_change = random.uniform(-0.02, 0.08)
        else:
            battery_change = -random.uniform(0.01, 0.05)

        self.battery_percent = clamp(
            self.battery_percent + battery_change,
            0, 100
        )

    def generate_packet(self):

        self.packet_id += 1

        return {
            "protocol_version": 1,
            "node_id": self.node_id,
            "boot_id": self.boot_id,
            "packet_id": self.packet_id,

            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "fill_percent": round(self.fill_percent, 2),
            "methane_ppm": round(self.methane_ppm, 2),
            "co2_ppm": round(self.co2_ppm, 2),
            "battery_percent": round(self.battery_percent, 2),

            "latitude": self.latitude,
            "longitude": self.longitude,

            "hop_count": 0,
            "relay_path": []
        }


# ==========================================
# PACKET TRANSMISSION
# ==========================================

def transmit_packet(packet):

    data = json.dumps(packet).encode("utf-8")

    request = Request(
        API_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urlopen(request, timeout=5) as response:
            result = json.loads(response.read())
            return result.get("status", "unknown")

    except HTTPError as error:
        print(f"HTTP ERROR {error.code}: {packet['node_id']}")
        return "failed"

    except (URLError, TimeoutError) as error:
        print(f"CONNECTION ERROR: {error}")
        return "failed"


# ==========================================
# MAIN SIMULATION LOOP
# ==========================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--rounds",
        type=int,
        default=0,
        help="Number of transmission rounds. 0 = continuous"
    )

    args = parser.parse_args()

    if args.rounds < 0:
        parser.error("--rounds must be zero or positive")

    nodes = [
        VirtualNode(i)
        for i in range(1, NUM_NODES + 1)
    ]

    cycle = 0

    print("=" * 55)
    print("biNNet Virtual Sensor Network")
    print(f"Registered virtual nodes: {NUM_NODES}")
    print(f"Transmission interval: {TRANSMISSION_INTERVAL}s")
    print(f"Backend: {API_URL}")
    print("=" * 55)

    try:
        while args.rounds == 0 or cycle < args.rounds:

            cycle += 1
            accepted = 0
            failed = 0
            duplicates = 0

            cycle_start = time.monotonic()

            print(f"\nTRANSMISSION CYCLE {cycle}")

            for node in nodes:

                node.update_sensors()
                packet = node.generate_packet()

                status = transmit_packet(packet)

                if status == "accepted":
                    accepted += 1
                elif status == "duplicate":
                    duplicates += 1
                else:
                    failed += 1

                print(
                    f"{node.node_id} | "
                    f"Packet: {node.packet_id:04d} | "
                    f"Fill: {node.fill_percent:6.2f}% | "
                    f"Battery: {node.battery_percent:6.2f}% | "
                    f"{status.upper()}"
                )

            print("-" * 55)
            print(f"Accepted:   {accepted}")
            print(f"Duplicates: {duplicates}")
            print(f"Failed:     {failed}")

            if args.rounds and cycle >= args.rounds:
                break

            elapsed = time.monotonic() - cycle_start

            time.sleep(
                max(0, TRANSMISSION_INTERVAL - elapsed)
            )

    except KeyboardInterrupt:
        print("\nSimulator stopped safely.")


if __name__ == "__main__":
    main()
