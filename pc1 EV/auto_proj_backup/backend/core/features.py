class FeatureExtractor:
    def __init__(self):
        # node_id -> {"velocity": float, "time": datetime}
        self.states = {}

    def extract(self, timestamp, message):
        features = {}
        node_id = message.get("node_id")

        if not node_id:
             features["derived_acceleration"] = 0.0
             return features

        prev_state = self.states.get(node_id)

        if prev_state:
            prev_velocity = prev_state["velocity"]
            prev_time = prev_state["time"]

            # Safe subtraction (timestamp expected to be datetime object)
            # logic in main.py ensures normalization
            dt = (timestamp - prev_time).total_seconds()
            dv = message["velocity"] - prev_velocity
            
            # Avoid division by zero
            if dt > 0:
                features["derived_acceleration"] = dv / dt
            else:
                features["derived_acceleration"] = 0.0
        else:
            features["derived_acceleration"] = 0.0

        # Update state for this node
        self.states[node_id] = {
            "velocity": message["velocity"],
            "time": timestamp
        }

        return features
