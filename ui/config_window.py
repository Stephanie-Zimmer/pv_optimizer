import json
import os
import tkinter as tk
from tkinter import ttk, messagebox


DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
CONFIG_FILE = os.path.join(DATA_DIR, "config.json")


def load_config():
	try:
		with open(CONFIG_FILE, "r", encoding="utf-8") as f:
			return json.load(f)
	except Exception:
		return {}


def save_config(data):
	try:
		os.makedirs(DATA_DIR, exist_ok=True)
		with open(CONFIG_FILE, "w", encoding="utf-8") as f:
			json.dump(data, f, ensure_ascii=False, indent=2)
		return True
	except Exception as e:
		print("Fehler beim Speichern der Konfiguration:", e)
		return False


def _float_or_none(val):
	try:
		return float(val)
	except Exception:
		return None


def show(parent=None):
	parent = parent or tk.Tk()
	win = tk.Toplevel(parent) if parent is not None else tk.Tk()
	win.title("Basisinfos")

	cfg = load_config()

	frame = ttk.Frame(win, padding=12)
	frame.pack(fill="both", expand=True)

	ttk.Label(frame, text="Basisinformationen zum System", font=(None, 12, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0,8))

	# Fields: Standort Koordinaten (lat, lon), Neigungswinkel, Ausrichtung, Modulleistung Wp, Anzahl Module
	ttk.Label(frame, text="Breitengrad (latitude):").grid(row=1, column=0, sticky="w", pady=4)
	lat_var = tk.StringVar(value=str(cfg.get("latitude", "")))
	lat_entry = ttk.Entry(frame, textvariable=lat_var)
	lat_entry.grid(row=1, column=1, sticky="ew")

	ttk.Label(frame, text="Längengrad (longitude):").grid(row=2, column=0, sticky="w", pady=4)
	lon_var = tk.StringVar(value=str(cfg.get("longitude", "")))
	lon_entry = ttk.Entry(frame, textvariable=lon_var)
	lon_entry.grid(row=2, column=1, sticky="ew")

	ttk.Label(frame, text="Neigungswinkel (°):").grid(row=3, column=0, sticky="w", pady=4)
	tilt_var = tk.StringVar(value=str(cfg.get("tilt", "")))
	tilt_entry = ttk.Entry(frame, textvariable=tilt_var)
	tilt_entry.grid(row=3, column=1, sticky="ew")

	ttk.Label(frame, text="Ausrichtung (°):").grid(row=4, column=0, sticky="w", pady=4)
	azimuth_var = tk.StringVar(value=str(cfg.get("azimuth", "")))
	azimuth_entry = ttk.Entry(frame, textvariable=azimuth_var)
	azimuth_entry.grid(row=4, column=1, sticky="ew")

	ttk.Label(frame, text="Modulleistung (Wp):").grid(row=5, column=0, sticky="w", pady=4)
	module_power_var = tk.StringVar(value=str(cfg.get("module_power_wp", "")))
	module_power_entry = ttk.Entry(frame, textvariable=module_power_var)
	module_power_entry.grid(row=5, column=1, sticky="ew")

	ttk.Label(frame, text="Anzahl Module:").grid(row=6, column=0, sticky="w", pady=4)
	module_count_var = tk.StringVar(value=str(cfg.get("module_count", "")))
	module_count_entry = ttk.Entry(frame, textvariable=module_count_var)
	module_count_entry.grid(row=6, column=1, sticky="ew")

	frame.columnconfigure(1, weight=1)

	# Buttons: Ändern (enable), Speichern, Abbrechen, Schließen
	btn_frame = ttk.Frame(win, padding=8)
	btn_frame.pack(fill="x")

	def set_editable(editable: bool):
		state = "normal" if editable else "disabled"
		for e in (lat_entry, lon_entry, tilt_entry, azimuth_entry, module_power_entry, module_count_entry):
			e.config(state=state)

	def on_change():
		set_editable(True)

	def on_save():
		lat = _float_or_none(lat_var.get())
		lon = _float_or_none(lon_var.get())
		tilt = _float_or_none(tilt_var.get())
		az = _float_or_none(azimuth_var.get())
		power = _float_or_none(module_power_var.get())
		try:
			count = int(module_count_var.get())
		except Exception:
			count = None

		if lat is None or lon is None:
			messagebox.showwarning("Validierung", "Bitte gültige Koordinaten (Breite, Länge) angeben.")
			return
		if tilt is None or az is None:
			messagebox.showwarning("Validierung", "Bitte gültigen Neigungswinkel und Ausrichtung angeben.")
			return
		if power is None or count is None:
			messagebox.showwarning("Validierung", "Bitte Modulleistung und Anzahl Module korrekt angeben.")
			return

		new_cfg = {
			"latitude": lat,
			"longitude": lon,
			"tilt": tilt,
			"azimuth": az,
			"module_power_wp": power,
			"module_count": count,
		}
		if save_config(new_cfg):
			messagebox.showinfo("Gespeichert", "Basisinformationen wurden gespeichert.")
			set_editable(False)
		else:
			messagebox.showerror("Fehler", "Speichern fehlgeschlagen. Siehe Konsole.")

	def on_cancel():
		# reload values
		cfg2 = load_config()
		lat_var.set(str(cfg2.get("latitude", "")))
		lon_var.set(str(cfg2.get("longitude", "")))
		tilt_var.set(str(cfg2.get("tilt", "")))
		azimuth_var.set(str(cfg2.get("azimuth", "")))
		module_power_var.set(str(cfg2.get("module_power_wp", "")))
		module_count_var.set(str(cfg2.get("module_count", "")))
		set_editable(True)

	change_btn = ttk.Button(btn_frame, text="Ändern", command=on_change)
	change_btn.pack(side="left", padx=6)
	save_btn = ttk.Button(btn_frame, text="Speichern", command=on_save)
	save_btn.pack(side="left", padx=6)
	cancel_btn = ttk.Button(btn_frame, text="Abbrechen", command=on_cancel)
	cancel_btn.pack(side="left", padx=6)
	close_btn = ttk.Button(btn_frame, text="Schließen", command=win.destroy)
	close_btn.pack(side="right", padx=6)

	# Start editable so the form can be filled immediately.
	set_editable(True)
	lat_entry.focus_set()

	return win

