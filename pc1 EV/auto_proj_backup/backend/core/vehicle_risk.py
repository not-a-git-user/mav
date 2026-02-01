from backend.core.ecu_registry import get_ecu_weight

def compute_vehicle_risk(active_alerts):
    """
    active_alerts: list of active ECU alerts
    Returns: risk score 0–100
    """

    if not active_alerts:
        return 0

    weighted_sum = 0
    max_possible = 0

    for alert in active_alerts:
        ecu = alert["node_id"]
        weight = get_ecu_weight(ecu)

        weighted_sum += weight * (alert["confidence"] / 100)
        max_possible += weight

    if max_possible == 0:
        return 0

    risk = (weighted_sum / max_possible) * 100
    return round(min(risk, 100), 1)
