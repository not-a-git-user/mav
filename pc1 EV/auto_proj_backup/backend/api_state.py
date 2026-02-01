from collections import deque
from datetime import datetime, timedelta
import threading

# ---------------- Configuration ----------------
ROLLING_WINDOW_SECONDS = 60
RATE_BUCKET_SECONDS = 10

ANOMALY_THRESHOLD = 60.0
ANOMALY_TTL_SECONDS = 30  # ECU stays anomalous for 30s minimum

class VehicleRiskState:
    def __init__(self):
        self.lock = threading.Lock()
        
        # Global history
        self.semantic_history = deque(maxlen=500)
        self.violation_events = deque(maxlen=500)
        
        # Per-ECU state
        # node_id -> {"last_seen": datetime, "risk": float, "anomaly_expiry": datetime}
        self.nodes = {}

    def record_semantic_state(self, node_id: str, confidence: float):
        now = datetime.utcnow()
        confidence = max(0, min(100, confidence))

        with self.lock:
            # Init node state if new
            if node_id not in self.nodes:
                self.nodes[node_id] = {
                    "last_seen": now,
                    "risk": 0.0,
                    "anomaly_expiry": datetime.min
                }
            
            state = self.nodes[node_id]
            state["last_seen"] = now
            state["risk"] = confidence

            # LATCHING LOGIC
            # If risk spikes, latch anomaly state for TTL
            if confidence >= ANOMALY_THRESHOLD:
                state["anomaly_expiry"] = now + timedelta(seconds=ANOMALY_TTL_SECONDS)

            # Record history
            self.semantic_history.append({
                "timestamp": now,
                "node_id": node_id,
                "confidence": confidence
            })

    def record_violation(self):
        now = datetime.utcnow()
        with self.lock:
            self.violation_events.append({"timestamp": now})

    def get_summary(self):
        now = datetime.utcnow()
        with self.lock:
            # Active ECUs (seen in last 60s)
            active_cutoff = now - timedelta(seconds=ROLLING_WINDOW_SECONDS)
            active_count = sum(1 for n in self.nodes.values() if n["last_seen"] > active_cutoff)

            # Anomalous ECUs (latched state)
            anomalous_count = sum(1 for n in self.nodes.values() if n["anomaly_expiry"] > now)

            last_anomaly = None
            if self.semantic_history:
                last_anomaly = self.semantic_history[-1]["timestamp"].isoformat()

            return {
                "active_ecus": active_count,
                "anomalous_ecus": anomalous_count,
                "last_anomaly": last_anomaly,
            }

    def get_semantic_history(self):
        with self.lock:
            return [
                {
                    "timestamp": e["timestamp"].isoformat(),
                    "node_id": e["node_id"],
                    "confidence": e["confidence"],
                }
                for e in self.semantic_history
            ]

    def get_violation_rate(self):
        now = datetime.utcnow()
        buckets = {}

        with self.lock:
            # Quick separate copy to avoid holding lock during calculation if large
            events = list(self.violation_events)

        for v in events:
            # Filter old
            if v["timestamp"] < now - timedelta(seconds=ROLLING_WINDOW_SECONDS):
                continue
                
            bucket = int((now - v["timestamp"]).total_seconds() // RATE_BUCKET_SECONDS)
            buckets[bucket] = buckets.get(bucket, 0) + 1

        result = []
        for i in range(ROLLING_WINDOW_SECONDS // RATE_BUCKET_SECONDS):
            ts = now - timedelta(seconds=i * RATE_BUCKET_SECONDS)
            result.append({
                "time": ts.strftime("%H:%M:%S"),
                "count": buckets.get(i, 0),
            })
        return list(reversed(result))

    def get_top_anomalous_ecus(self, limit=3):
        now = datetime.utcnow()
        items = []
        
        with self.lock:
            for node_id, state in self.nodes.items():
                if state["anomaly_expiry"] > now:
                    items.append((node_id, state["risk"], state["anomaly_expiry"]))

        # Sort by risk (desc), then anomaly expiry (desc)
        items.sort(key=lambda x: (x[1], x[2]), reverse=True)

        return [
            {
                "node_id": nid,
                "confidence": risk,
                "anomaly_until": expiry.isoformat(),
            }
            for nid, risk, expiry in items[:limit]
        ]

# Singleton instance
_state = VehicleRiskState()

# Wrapper functions for API compatibility
def record_semantic_state(node_id: str, confidence: float):
    _state.record_semantic_state(node_id, confidence)

def record_violation():
    _state.record_violation()

def get_summary():
    return _state.get_summary()

def get_semantic_history():
    return _state.get_semantic_history()

def get_violation_rate():
    return _state.get_violation_rate()

def get_top_anomalous_ecus(limit=3):
    return _state.get_top_anomalous_ecus(limit)
