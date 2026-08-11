import unittest

from modules.pv_model import calculate_hourly_pv_generation


class PvModelTests(unittest.TestCase):
    def test_calculates_hourly_generation_from_weather_and_module_data(self):
        module_info = {
            "module_power_w": 400.0,
            "module_count": 2,
            "tilt_degrees": 35.0,
            "orientation": "Süd",
            "performance_factor": 0.9,
        }
        weather_data = {
            "time": ["2026-07-08T00:00:00", "2026-07-08T01:00:00"],
            "temperature": [20.0, 30.0],
            "global_radiation": [0.0, 800.0],
            "rain_probability": [80.0, 10.0],
        }

        result = calculate_hourly_pv_generation(module_info, weather_data=weather_data)

        self.assertEqual(len(result["time"]), 2)
        self.assertEqual(len(result["power_kw"]), 2)
        self.assertAlmostEqual(result["power_kw"][0], 0.0, places=6)
        self.assertGreater(result["power_kw"][1], 0.0)
        self.assertAlmostEqual(result["total_capacity_kw"], 0.8, places=6)


if __name__ == "__main__":
    unittest.main()
