import json
from datetime import datetime
from collections import Counter

ALERTS_FILE = "canBus/alerts_live.json"
VALID_IDS_FILE = "canBus/valid_ids.json"

def get_summary_data():
    with open(VALID_IDS_FILE) as f:
        valid_ids = json.load(f)
    
    total_ecus = len(valid_ids)

    try:
        with open(ALERTS_FILE) as f:
            alerts = [json.loads(line) for line in f]
    except FileNotFoundError:
        alerts = []

    anomalous_ecus = len(set(a['id'] for a in alerts))
    
    last_anomaly = None
    if alerts:
        last_anomaly = datetime.fromtimestamp(alerts[-1]['timestamp']).isoformat()

    return {
        "active_ecus": total_ecus,
        "anomalous_ecus": anomalous_ecus,
        "last_anomaly": last_anomaly,
    }

def get_alerts():
    try:
        with open(ALERTS_FILE) as f:
            alerts = [json.loads(line) for line in f]
    except FileNotFoundError:
        return []

    # Add severity and confidence for now
    for alert in alerts:
        alert['severity'] = 'High'
        alert['confidence'] = 95
    return alerts

def get_semantic_history():
    try:
        with open(ALERTS_FILE) as f:
            alerts = [json.loads(line) for line in f]
    except FileNotFoundError:
        return []
    
    history = []
    for alert in alerts:
        history.append({
            "timestamp": datetime.fromtimestamp(alert['timestamp']).isoformat(),
            "confidence": 95
        })
    return history
    

def get_violation_rate():
    try:
        with open(ALERTS_FILE) as f:
            alerts = [json.loads(line) for line in f]
    except FileNotFoundError:
        return []

    ten_second_windows = [int(a['timestamp'] // 10) for a in alerts]
    rate = Counter(ten_second_windows)

    return [{"time": datetime.fromtimestamp(t * 10).strftime("%H:%M:%S"), "count": c} for t, c in rate.items()]
