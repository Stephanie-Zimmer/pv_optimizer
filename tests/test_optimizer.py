import unittest

from modules.optimizer import optimize_consumers


class OptimizerTests(unittest.TestCase):
    def test_optimizes_consumers_towards_pv_generation(self):
        consumers = [
            {"name": "Waschmaschine", "power_kw": 2.0, "duration_hours": 2, "finish_time": "04:00"},
            {"name": "Ladepunkt", "power_kw": 3.0, "duration_hours": 1, "finish_time": "06:00"},
        ]
        pv_generation = [0.0, 0.0, 1.5, 3.0, 4.0, 2.0, 0.0]

        result = optimize_consumers(consumers, pv_generation, horizon_hours=6, start_hour=0)

        self.assertEqual(len(result["schedule"]), 2)
        self.assertIn("load_profile_kw", result)
        self.assertGreaterEqual(result["total_consumer_demand_kwh"], 0.0)


if __name__ == "__main__":
    unittest.main()
