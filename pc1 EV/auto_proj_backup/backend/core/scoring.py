def score_violations(violations):
    if not violations:
        return "low", 0

    severity_map = {
        "critical": 90,
        "high": 75,
        "medium": 60,
        "low": 30,
    }

    max_severity = max(v["severity"] for v in violations)
    base = severity_map.get(max_severity, 50)

    confidence = min(100, base + 5 * len(violations))

    return max_severity, confidence
