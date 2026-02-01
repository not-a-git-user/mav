def semantic_checks(message, features):
    """
    Returns a list of semantic violations with explicit severity.
    """

    violations = []

    velocity = message.get("velocity", 0)
    acceleration = message.get("acceleration", 0)
    steering_angle = message.get("steering_angle", 0)

    # 1. Velocity jump without acceleration → HIGH
    if velocity > 140 and abs(acceleration) < 1:
        violations.append({
            "type": "velocity_without_acceleration",
            "severity": "high"
        })

    # 2. Physically impossible acceleration → CRITICAL
    if abs(acceleration) > 7:
        violations.append({
            "type": "impossible_acceleration",
            "severity": "critical"
        })

    # 3. Unsafe steering at speed → MEDIUM
    if velocity > 80 and abs(steering_angle) > 30:
        violations.append({
            "type": "unsafe_steering_angle",
            "severity": "medium"
        })

    return violations
