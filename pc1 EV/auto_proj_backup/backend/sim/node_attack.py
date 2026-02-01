import time
from datetime import datetime
import random

ATTACK_ECUS = [
    {
        "node_id": "ECU_SPEED",
        "payload": lambda: {
            "velocity": 180.0,
            "acceleration": -12.0,
            "steering_angle": 2.0,
        },
    },
    {
        "node_id": "ECU_BRAKE",
        "payload": lambda: {
            "brake_pressure": 0.95,
            "velocity": 120.0,
        },
    },
    {
        "node_id": "ECU_STEER",
        "payload": lambda: {
            "steering_angle": 45.0,
            "velocity": 80.0,
        },
    },
]


def start_attack_node(bus):
    print("[*] Semantic attack node active")

    while True:
        ts = datetime.utcnow()

        # THREE anomalous ECUs
        messages = [
            {
                "node_id": "ECU_SPEED",
                "velocity": 180.0,
                "acceleration": -12.0,
                "steering_angle": 5.0,
            },
            {
                "node_id": "ECU_BRAKE",
                "velocity": 140.0,
                "acceleration": 10.0,
                "steering_angle": 2.0,
            },
            {
                "node_id": "ECU_STEER",
                "velocity": 100.0,
                "acceleration": 0.5,
                "steering_angle": 45.0,
            },
        ]

        for message in messages:
            # 🔴 CRITICAL: publish EXACTLY like normal nodes
            bus.publish("vehicle_state", (ts, message))

        time.sleep(2)
