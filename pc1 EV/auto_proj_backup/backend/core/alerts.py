import uuid
from datetime import datetime

from backend.core.vehicle_risk import compute_vehicle_risk
from ai.advisor import explain_vehicle_anomaly

ACTIVE_ALERTS = {}

def generate_alert(node_id, violations, severity, confidence):
    # Deduplicate per ECU
    if node_id in ACTIVE_ALERTS:
        return None

    alert = {
        "alert_id": str(uuid.uuid4()),
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "node_id": node_id,
        "violations": violations,
        "severity": severity,
        "confidence": confidence
    }

    ACTIVE_ALERTS[node_id] = alert

    # -------- Phase 2: AI advisory --------
    vehicle_summary = {
        "risk_score": compute_vehicle_risk(list(ACTIVE_ALERTS.values())),
        "active_ecus": len(ACTIVE_ALERTS),
        "anomalous_ecus": len(ACTIVE_ALERTS),
        "duration_seconds": 30,
        "anomalies": [
            {
                "ecu": a["node_id"],
                "violation": a["violations"],
                "confidence": a["confidence"]
            }
            for a in ACTIVE_ALERTS.values()
        ]
    }

    alert["ai_analysis"] = explain_vehicle_anomaly(vehicle_summary)

    return alert

def get_active_alerts():
    return list(ACTIVE_ALERTS.values())
