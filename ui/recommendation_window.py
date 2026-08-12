import json
import os
import tkinter as tk
from tkinter import ttk

from typing import Any, Dict, List

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
CONFIG_FILE = os.path.join(DATA_DIR, "config.json")
CONSUMERS_FILE = os.path.join(DATA_DIR, "consumers.json")


def _load_json(path: str):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


class RecommendationWindow:
    def __init__(self, root=None, planned_consumers=None):
        self.root = root or tk.Toplevel()
        self.root.title("Empfehlungen")
        self.planned_consumers = planned_consumers or []
        self._refresh_pending = False
        self._build_ui()

    def _build_ui(self):
        top = ttk.Frame(self.root)
        top.pack(fill="x", padx=8, pady=8)

        title = ttk.Label(top, text="PV-Prognose und Empfehlungen", font=(None, 14, "bold"))
        title.pack(side="left")

        self.today_canvas = tk.Canvas(self.root, bg="white")
        self.today_canvas.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        table_frame = ttk.Frame(self.root)
        table_frame.pack(fill="both", expand=False, padx=8, pady=(0, 8))

        recommendation_frame = ttk.LabelFrame(table_frame, text="Empfehlungen")
        recommendation_frame.pack(fill="both", expand=True, pady=0)

        self.recommended_tree = ttk.Treeview(recommendation_frame, columns=("name", "recommendation"), show="headings", height=8)
        self.recommended_tree.heading("name", text="Großverbraucher")
        self.recommended_tree.heading("recommendation", text="Empfehlung")
        self.recommended_tree.column("name", width=180, anchor="w")
        self.recommended_tree.column("recommendation", width=220, anchor="w")
        self.recommended_tree.pack(fill="both", expand=True, side="left", padx=6, pady=6)

        rec_scroll = ttk.Scrollbar(recommendation_frame, orient="vertical", command=self.recommended_tree.yview)
        self.recommended_tree.configure(yscrollcommand=rec_scroll.set)
        rec_scroll.pack(side="right", fill="y")

        self.status_label = ttk.Label(self.root, text="Bereit")
        self.status_label.pack(fill="x", padx=8, pady=(0, 8))

        # initial refresh
        self.refresh()

    def refresh(self, planned_consumers=None):
        if planned_consumers is not None:
            self.planned_consumers = planned_consumers

        if not getattr(self, "today_canvas", None):
            return

        self.root.update_idletasks()
        w = self.today_canvas.winfo_width()
        h = self.today_canvas.winfo_height()

        if (w or 0) <= 1 or (h or 0) <= 1:
            if not self._refresh_pending:
                self._refresh_pending = True
                self.root.after(50, self._deferred_refresh)
            return

        self._refresh_pending = False
        self.status_label.config(text="Lade Daten...")

        config = _load_json(CONFIG_FILE) or {}
        consumers = _load_json(CONSUMERS_FILE) or []

        # Safe imports to avoid hard dependency during UI load
        try:
            from modules.pv_model import calculate_hourly_pv_generation
            from modules.optimizer import optimize_consumers
            from modules.weather.api import get_weather_for_location, get_weather_data
        except Exception:
            self._show_error("Module fehlen oder konnten nicht geladen werden.")
            return

        # Build location and module_info
        location = {"latitude": config.get("latitude"), "longitude": config.get("longitude")}
        module_info = {
            "module_power_w": config.get("module_power_w") or config.get("module_power_wp"),
            "module_count": int(config.get("module_count") or 0),
            "performance_factor": config.get("performance_factor", 0.9),
        }

        # Today's weather + pv generation
        try:
            today_weather = get_weather_for_location(location)
            today_pv = calculate_hourly_pv_generation(module_info, weather_data=today_weather)
            pv_today = today_pv.get("power_kw", [])
        except Exception:
            pv_today = [0.0] * 24

        # Prepare consumer list for optimizer using only planned loads selected by the user
        consumer_specs = []
        for planned in self.planned_consumers:
            if not planned or "name" not in planned:
                continue
            matching = next((c for c in consumers if c.get("name") == planned["name"]), None)
            if matching is None:
                continue
            consumer_specs.append(
                {
                    "name": matching.get("name", "Consumer"),
                    "power_kw": matching.get("power_kw", matching.get("power", 1.0)),
                    "duration_hours": int(matching.get("duration_hours", matching.get("duration", matching.get("duration_h", 1)))),
                    "finish_time": planned.get("finish_time") or matching.get("finish_time") or matching.get("end_time"),
                }
            )

        if consumer_specs:
            try:
                schedule_res = optimize_consumers(consumer_specs, pv_today, horizon_hours=len(pv_today), start_hour=0)
            except Exception:
                schedule_res = {"schedule": [], "load_profile_kw": [], "pv_generation_kw": pv_today}
        else:
            schedule_res = {"schedule": [], "load_profile_kw": [0.0] * len(pv_today), "pv_generation_kw": pv_today}

        # Render results
        self._render_today(pv_today, schedule_res)

        self.status_label.config(text="Aktualisiert")

    def _deferred_refresh(self):
        self._refresh_pending = False
        self.refresh()

    def _render_today(self, pv_today: List[float], schedule_res: Dict[str, Any]):
        self.today_canvas.delete("all")
        w = self.today_canvas.winfo_width() or 600
        h = self.today_canvas.winfo_height() or 200

        self.today_canvas.create_text(10, 10, text="PV-Prognose des Tages", anchor="nw", font=(None, 10, "bold"))

        max_pv = max(pv_today) if pv_today else 1.0
        bar_w = max(4, (w - 60) // max(24, len(pv_today)))
        chart_left = 40
        chart_top = 50
        chart_bottom = h - 70
        chart_right = chart_left + max(24, len(pv_today)) * bar_w

        # draw y axis and labels
        self.today_canvas.create_line(chart_left, chart_top, chart_left, chart_bottom, fill="#999999")
        self.today_canvas.create_text(chart_left - 5, chart_top, text=f"{max_pv:.1f} kW", anchor="ne", font=(None, 8))
        self.today_canvas.create_text(chart_left - 5, (chart_top + chart_bottom) / 2, text=f"{max_pv/2:.1f}", anchor="ne", font=(None, 8))
        self.today_canvas.create_text(chart_left - 5, chart_bottom, text="0", anchor="ne", font=(None, 8))
        self.today_canvas.create_text(chart_left + 5, chart_top - 14, text="Leistung", anchor="s", font=(None, 8, "italic"))

        for i, pv in enumerate(pv_today):
            x0 = chart_left + i * bar_w
            x1 = x0 + max(3, bar_w - 2)
            ph = int((pv / max_pv) * (chart_bottom - chart_top)) if max_pv > 0 else 0
            y0 = chart_bottom - ph
            y1 = chart_bottom
            self.today_canvas.create_rectangle(x0, y0, x1, y1, fill="#ffc107", outline="#d08b00")
            if i % 3 == 0:
                self.today_canvas.create_text(x0 + 2, chart_bottom + 6, text=str(i), anchor="nw", font=(None, 8))

        self.today_canvas.create_line(chart_left, chart_bottom, chart_right, chart_bottom, fill="#999999")
        self.today_canvas.create_text((chart_left + chart_right) / 2, chart_bottom + 16, text="Stunde", anchor="n", font=(None, 8, "italic"))

        self.recommended_tree.delete(*self.recommended_tree.get_children())

        schedule = schedule_res.get("schedule", []) if schedule_res else []
        schedule_map = {s.get("name"): s.get("start_hour") for s in schedule}

        for planned in getattr(self, "planned_consumers", []):
            name = planned.get("name", "")
            start_hour = schedule_map.get(name)
            start_text = f"{int(start_hour):02d}:00" if start_hour is not None else ""
            recommendation = f"Start {start_text}" if start_text else "Keine Empfehlung"
            self.recommended_tree.insert("", tk.END, values=(name, recommendation))

    def _show_error(self, msg: str):
        for child in self.root.winfo_children():
            child.destroy()
        ttk.Label(self.root, text=msg, foreground="red").pack(padx=8, pady=8)


def show(root=None):
    w = RecommendationWindow(root)
    if root is None:
        w.root.mainloop()


if __name__ == "__main__":
    show()
