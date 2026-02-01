import unittest
from datetime import datetime, timedelta
import time

from backend.core.features import FeatureExtractor
from backend.api_state import VehicleRiskState

class TestFixes(unittest.TestCase):
    def test_feature_extractor_state_isolation(self):
        """Test that FeatureExtractor keeps state separate for different ECUs"""
        fe = FeatureExtractor()
        now = datetime.utcnow()
        
        # 1. Update ECU A
        fe.extract(now, {"node_id": "ECU_A", "velocity": 100})
        
        # 2. Update ECU B (should not mix with A)
        fe.extract(now, {"node_id": "ECU_B", "velocity": 50})
        
        # 3. Update ECU A again (1 sec later, +10 velocity)
        features_a = fe.extract(now + timedelta(seconds=1), {"node_id": "ECU_A", "velocity": 110})
        
        # Derived acceleration should be (110 - 100) / 1 = 10
        self.assertAlmostEqual(features_a["derived_acceleration"], 10.0)

        # 4. Update ECU B again (2 sec later, +0 velocity)
        features_b = fe.extract(now + timedelta(seconds=2), {"node_id": "ECU_B", "velocity": 50})
        
        # Derived acceleration should be 0
        self.assertAlmostEqual(features_b["derived_acceleration"], 0.0)

    def test_risk_latching(self):
        """Test that anomalies are latched for TTL"""
        state = VehicleRiskState()
        node_id = "ECU_TEST_1"
        
        # 1. Normal state
        state.record_semantic_state(node_id, 10.0)
        summary = state.get_summary()
        self.assertEqual(summary["anomalous_ecus"], 0)
        
        # 2. Spike to critical (70 > 60)
        state.record_semantic_state(node_id, 70.0)
        summary = state.get_summary()
        self.assertEqual(summary["anomalous_ecus"], 1)
        
        # 3. Return to normal immediately
        state.record_semantic_state(node_id, 10.0)
        
        # Should STILL be anomalous due to latching
        summary = state.get_summary()
        self.assertEqual(summary["anomalous_ecus"], 1)
        
        # 4. Check expiry
        top = state.get_top_anomalous_ecus(limit=1)
        self.assertTrue(len(top) == 1)
        self.assertEqual(top[0]["node_id"], node_id)


if __name__ == '__main__':
    unittest.main()
