import sys
import types


def test_refresh_retries_when_canvas_is_not_ready(monkeypatch):
    from ui import recommendation_window as rec_mod

    class DummyCanvas:
        def __init__(self):
            self.width = 1
            self.height = 1
            self.deleted = False
            self.items = []

        def delete(self, *_args, **_kwargs):
            self.deleted = True

        def winfo_width(self):
            return self.width

        def winfo_height(self):
            return self.height

        def create_text(self, *args, **kwargs):
            self.items.append(("text", args, kwargs))

        def create_line(self, *args, **kwargs):
            self.items.append(("line", args, kwargs))

        def create_rectangle(self, *args, **kwargs):
            self.items.append(("rect", args, kwargs))

    class DummyLabel:
        def __init__(self):
            self.text = None

        def config(self, **kwargs):
            self.text = kwargs.get("text")

    class DummyRoot:
        def __init__(self):
            self.after_calls = []

        def after(self, ms, callback):
            self.after_calls.append((ms, callback))
            return 1

        def winfo_exists(self):
            return True

        def winfo_children(self):
            return []

    window = rec_mod.RecommendationWindow.__new__(rec_mod.RecommendationWindow)
    window.root = DummyRoot()
    window.today_canvas = DummyCanvas()
    window.status_label = DummyLabel()
    window.planned_consumers = []

    fake_modules_pkg = types.ModuleType("modules")
    fake_modules_pkg.__path__ = []
    monkeypatch.setitem(sys.modules, "modules", fake_modules_pkg)

    fake_pv_model = types.ModuleType("modules.pv_model")
    fake_pv_model.calculate_hourly_pv_generation = lambda module_info, weather_data=None, **kwargs: {"power_kw": [1.0] * 24}
    monkeypatch.setitem(sys.modules, "modules.pv_model", fake_pv_model)

    fake_optimizer = types.ModuleType("modules.optimizer")
    fake_optimizer.optimize_consumers = lambda consumer_specs, pv_today, horizon_hours, start_hour: {"schedule": [], "load_profile_kw": [0.0] * 24, "pv_generation_kw": pv_today}
    monkeypatch.setitem(sys.modules, "modules.optimizer", fake_optimizer)

    fake_weather_api = types.ModuleType("modules.weather.api")
    fake_weather_api.get_weather_for_location = lambda location, **kwargs: {"time": list(range(24)), "global_radiation": [0.0] * 24}
    fake_weather_api.get_weather_data = lambda *args, **kwargs: {"time": list(range(24)), "global_radiation": [0.0] * 24}
    monkeypatch.setitem(sys.modules, "modules.weather.api", fake_weather_api)

    monkeypatch.setattr(rec_mod, "_load_json", lambda path: {"latitude": 48.0, "longitude": 11.0} if path.endswith("config.json") else [])

    window.refresh()

    assert window.root.after_calls
