import time
import json
from pathlib import Path
from threading import Thread
from datetime import datetime

from backend.sim.bus import MessageBus
from backend.sim.node_normal import start_normal_node
from backend.sim.node_attack import start_attack_node

from backend.core.features import FeatureExtractor
from backend.core.checks import semantic_checks
from backend.core.scoring import score_violations
from backend.core.alerts import generate_alert

from backend.api import start_api
from backend.api_state import record_semantic_state, record_violation

# ---------------- Setup ----------------
LOG_DIR = Path("backend/logs")
LOG_DIR.mkdir(exist_ok=True)
ALERT_LOG_FILE = LOG_DIR / "alerts.log"

bus = MessageBus()
subscription = bus.subscribe("vehicle_state")
feature_extractor = FeatureExtractor()

print("[*] Semantic Integrity Domain Controller started")

# ---------------- Start API ----------------
# CRITICAL FIX: Run API in a thread because app.run() blocks!
api_thread = Thread(target=start_api, daemon=True)
api_thread.start()
print("[*] Backend API running on http://127.0.0.1:5000 (Threaded)")

# ---------------- Normal nodes ----------------
Thread(target=start_normal_node, args=(bus,), daemon=True).start()

# ---------------- Delayed attack ----------------
def delayed_attack():
    time.sleep(10)
    print("[!] Attack injected")
    start_attack_node(bus)

Thread(target=delayed_attack, daemon=True).start()

# ---------------- Main processing loop ----------------
while True:
    try:
        # Process up to 500 messages per tick to prevent starvation
        # but also yield time to other threads eventually
        processed = 0
        while not subscription.empty() and processed < 500:
            item = subscription.get()
            processed += 1

            # ===== MESSAGE SHAPE NORMALIZATION (CRITICAL FIX) =====
            # Unpack bus wrapper
            if isinstance(item, tuple) and len(item) == 2:
                ts, message = item
            else:
                ts = datetime.utcnow()
                message = item

            # Fix 1: node_attack.py sends (ts, message) tuple inside the bus payload
            if isinstance(message, tuple) and len(message) == 2:
                # Unpack inner tuple from attack node
                _ts_inner, _msg_inner = message
                if isinstance(_msg_inner, dict):
                    message = _msg_inner
                    # Use the inner timestamp if available and valid
                    if isinstance(_ts_inner, datetime):
                        ts = _ts_inner

            # Fix 2: Convert numeric timestamp (from bus) to datetime
            if isinstance(ts, (float, int)):
                ts = datetime.fromtimestamp(float(ts))
            elif not isinstance(ts, datetime):
                # Fallback for unknown types
                print(f"[WARN] Unknown timestamp type: {type(ts)}")
                ts = datetime.utcnow()

            if not isinstance(message, dict):
                continue

            node_id = message.get("node_id")
            if not node_id:
                continue
            # ======================================================

            features = feature_extractor.extract(ts, message)
            violations = semantic_checks(message, features)
            severity, confidence = score_violations(violations)

            # Track ECU state continuously
            record_semantic_state(node_id, confidence)

            if violations:
                record_violation()

                alert = generate_alert(
                    node_id=node_id,
                    violations=violations,
                    severity=severity,
                    confidence=confidence
                )

                if alert:
                    with open(ALERT_LOG_FILE, "a") as f:
                        f.write(json.dumps(alert) + "\n")

                    print(
                        f"[ALERT] {node_id} "
                        f"severity={severity} "
                        f"risk={confidence}"
                    )

        # Only sleep if we exhausted queue or processed a batch
        time.sleep(0.01)

    except Exception as e:
        print(f"[ERROR] Runtime exception: {e}")
        time.sleep(0.2)
