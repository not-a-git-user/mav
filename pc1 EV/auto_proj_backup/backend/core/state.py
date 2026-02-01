from datetime import datetime
from collections import deque

TOTAL_ECUS = 120

semantic_history = deque(maxlen=300)
alerts = []
violation_rate = deque(maxlen=30)

def record_state(confidence):
    semantic_history.append({
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "confidence": confidence
    })

def record_alert(alert):
    alerts.insert(0, alert)
    violation_rate.append({
        "time": datetime.utcnow().strftime("%H:%M:%S"),
        "count": 1
    })

def get_summary():
    anomalous = len({a["node_id"] for a in alerts})
    return {
        "active_ecus": TOTAL_ECUS,
        "anomalous_ecus": anomalous,
        "last_anomaly": alerts[0]["timestamp"] if alerts else None
    }

def get_alerts():
    return alerts[:10]

def get_semantic_history():
    return list(semantic_history)

def get_violation_rate():
    return list(violation_rate)
