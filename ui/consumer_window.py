import json
import os
import tkinter as tk
from tkinter import ttk, messagebox

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
CONSUMERS_FILE = os.path.join(DATA_DIR, "consumers.json")


def parse_decimal_input(value):
	if value is None:
		return None
	text = str(value).strip()
	if not text:
		return None
	if "," in text and "." in text:
		if text.rfind(",") > text.rfind("."):
			text = text.replace(".", "").replace(",", ".")
		else:
			text = text.replace(",", "")
	else:
		text = text.replace(",", ".")
	try:
		return float(text)
	except Exception:
		return None


def load_consumers():
	try:
		with open(CONSUMERS_FILE, "r", encoding="utf-8") as f:
			data = json.load(f)
			if isinstance(data, list):
				return data
	except Exception:
		pass
	return []


def save_consumers(data_list):
	try:
		os.makedirs(DATA_DIR, exist_ok=True)
		with open(CONSUMERS_FILE, "w", encoding="utf-8") as f:
			json.dump(data_list, f, ensure_ascii=False, indent=2)
		return True
	except Exception as e:
		print("Fehler beim Speichern der Großverbraucher:", e)
		return False


def show(parent=None):
	parent = parent or tk.Tk()
	win = tk.Toplevel(parent) if parent is not None else tk.Tk()
	win.title("Großverbraucher")

	frame = ttk.Frame(win, padding=10)
	frame.pack(fill="both", expand=True)

	ttk.Label(frame, text="Neuen Großverbraucher anlegen", font=(None, 12, "bold")).grid(row=0, column=0, columnspan=3, sticky="w")

	ttk.Label(frame, text="Name:").grid(row=1, column=0, sticky="w", pady=6)
	name_var = tk.StringVar()
	name_entry = ttk.Entry(frame, textvariable=name_var)
	name_entry.grid(row=1, column=1, columnspan=2, sticky="ew", padx=6)

	ttk.Label(frame, text="Betriebsdauer (h):").grid(row=2, column=0, sticky="w", pady=6)
	duration_var = tk.StringVar()
	duration_entry = ttk.Entry(frame, textvariable=duration_var)
	duration_entry.grid(row=2, column=1, sticky="ew", padx=6)
	duration_entry.insert(0, "0")

	ttk.Label(frame, text="Leistung (kW):").grid(row=2, column=2, sticky="w", pady=6)
	power_var = tk.StringVar()
	power_entry = ttk.Entry(frame, textvariable=power_var)
	power_entry.grid(row=2, column=3, sticky="ew", padx=6)
	power_entry.insert(0, "0")

	def add_consumer():
		name = name_var.get().strip()
		duration = parse_decimal_input(duration_var.get())
		power = parse_decimal_input(power_var.get())

		if not name:
			messagebox.showwarning("Validierung", "Bitte einen Namen angeben.")
			return
		if duration is None or duration <= 0:
			messagebox.showwarning("Validierung", "Bitte eine gültige Betriebsdauer in Stunden angeben.")
			return
		if power is None or power <= 0:
			messagebox.showwarning("Validierung", "Bitte eine gültige Leistung in kW angeben.")
			return

		consumers = load_consumers()
		consumers.append({"name": name, "duration_h": duration, "power_kw": power})
		if save_consumers(consumers):
			_refresh_list()
			name_var.set("")
			duration_var.set("")
			power_var.set("")
		else:
			messagebox.showerror("Fehler", "Konnte Großverbraucher nicht speichern.")

	add_btn = ttk.Button(frame, text="Hinzufügen", command=add_consumer)
	add_btn.grid(row=3, column=0, columnspan=4, pady=8)

	for i in range(4):
		frame.columnconfigure(i, weight=1)

	sep = ttk.Separator(win, orient="horizontal")
	sep.pack(fill="x", pady=6)

	list_frame = ttk.Frame(win, padding=8)
	list_frame.pack(fill="both", expand=True)

	ttk.Label(list_frame, text="Gespeicherte Großverbraucher", font=(None, 12, "bold")).pack(anchor="w")

	cols = ("name", "duration_h", "power_kw")
	tree = ttk.Treeview(list_frame, columns=cols, show="headings", selectmode="browse")
	tree.heading("name", text="Name")
	tree.heading("duration_h", text="Dauer (h)")
	tree.heading("power_kw", text="Leistung (kW)")
	tree.pack(fill="both", expand=True, pady=6)

	def _refresh_list():
		for r in tree.get_children():
			tree.delete(r)
		for c in load_consumers():
			tree.insert("", tk.END, values=(c.get("name"), c.get("duration_h"), c.get("power_kw")))

	def delete_selected():
		sel = tree.selection()
		if not sel:
			messagebox.showwarning("Auswahl", "Bitte einen Eintrag auswählen.")
			return
		vals = tree.item(sel[0], "values")
		name = vals[0]
		consumers = load_consumers()
		new = [c for c in consumers if c.get("name") != name or str(c.get("duration_h")) != str(vals[1])]
		if save_consumers(new):
			_refresh_list()
		else:
			messagebox.showerror("Fehler", "Löschen fehlgeschlagen.")

	del_btn = ttk.Button(list_frame, text="Löschen", command=delete_selected)
	del_btn.pack(pady=6)

	close_btn = ttk.Button(list_frame, text="Schließen", command=win.destroy)
	close_btn.pack(pady=(0,6))

	_refresh_list()
	return win
