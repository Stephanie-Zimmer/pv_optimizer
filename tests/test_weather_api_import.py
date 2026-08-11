import importlib
import unittest


class WeatherApiImportTests(unittest.TestCase):
    def test_weather_api_module_imports(self):
        module = importlib.import_module("modules.weather.api")
        self.assertTrue(hasattr(module, "get_weather_data"))
        self.assertTrue(hasattr(module, "get_weather_for_location"))


if __name__ == "__main__":
    unittest.main()
