# ECU registry with criticality weights

ECU_CRITICALITY = {
    "ECU_ENGINE": 5,
    "ECU_BRAKE": 5,
    "ECU_STEERING": 5,

    "ECU_ADAS": 4,
    "ECU_BMS": 4,

    "ECU_BODY": 3,

    "ECU_INFOTAINMENT": 1,
}

def get_ecu_weight(ecu_id):
    return ECU_CRITICALITY.get(ecu_id, 2)  # default medium importance

