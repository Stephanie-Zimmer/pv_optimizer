import json
import os
import tkinter as tk
from tkinter import ttk, messagebox


DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
CONSUMERS_FILE = os.path.join(DATA_DIR, "consumers.json")


def load_consumers():
	try:
		with open(CONSUMERS_FILE, "r", encoding="utf-8") as f:
			data = json.load(f)
			if isinstance(data, list):
				return data
	except Exception:
		pass
	return []


def open_config_window(parent):
	try:
		# try package import first
		try:
			from . import config_window
			mod = config_window
		except Exception:
			# fallback: load by file path
			import importlib.util
			path = os.path.join(os.path.dirname(__file__), "config_window.py")
			if os.path.exists(path):
				spec = importlib.util.spec_from_file_location("ui.config_window", path)
				mod = importlib.util.module_from_spec(spec)
				spec.loader.exec_module(mod)
			else:
				mod = None

		if mod is not None and hasattr(mod, "show"):
			mod.show(parent)
		else:
			raise ImportError("config_window not available")
	except Exception:
		messagebox.showinfo("Basisinfos", "Konfigurationsfenster ist nicht verfügbar.")


def open_consumer_window(parent):
	try:
		try:
			from . import consumer_window
			mod = consumer_window
		except Exception:
			import importlib.util
			path = os.path.join(os.path.dirname(__file__), "consumer_window.py")
			if os.path.exists(path):
				spec = importlib.util.spec_from_file_location("ui.consumer_window", path)
				mod = importlib.util.module_from_spec(spec)
				spec.loader.exec_module(mod)
			else:
				mod = None

		if mod is not None and hasattr(mod, "show"):
			mod.show(parent)
		else:
			raise ImportError("consumer_window not available")
	except Exception:
		messagebox.showinfo("Großverbraucher", "Consumer-Fenster ist nicht verfügbar.")


def open_recommendation_window(parent, planned_consumers=None):
	try:
		try:
			from . import recommendation_window
			mod = recommendation_window
		except Exception:
			import importlib.util
			path = os.path.join(os.path.dirname(__file__), "recommendation_window.py")
			if os.path.exists(path):
				spec = importlib.util.spec_from_file_location("ui.recommendation_window", path)
				mod = importlib.util.module_from_spec(spec)
				spec.loader.exec_module(mod)
			else:
				mod = None

		if mod is not None and hasattr(mod, "RecommendationWindow"):
			return mod.RecommendationWindow(parent, planned_consumers=planned_consumers)
		else:
			raise ImportError("recommendation_window not available")
	except Exception:
		messagebox.showinfo("Empfehlungen", "Ergebnisfenster ist nicht verfügbar.")
		return None


class StartWindow:
	def __init__(self, root=None):
		self.root = root or tk.Tk()
		self.root.title("PV-Optimierer")
		self.recommendation_window = None
		self._build_ui()

	def _build_ui(self):
		top_frame = ttk.Frame(self.root)
		top_frame.pack(fill="x", padx=10, pady=8)

		title = ttk.Label(top_frame, text="PV-Optimierer", font=(None, 16, "bold"))
		title.pack(side="left")

		basis_btn = ttk.Button(top_frame, text="Basisinfos", command=lambda: open_config_window(self.root))
		basis_btn.pack(side="right")

		# Consumer button
		consumer_btn = ttk.Button(self.root, text="Großverbraucher", command=lambda: open_consumer_window(self.root))
		consumer_btn.pack(fill="x", padx=10, pady=(0, 10))

		# Consumers selection and scheduling
		cons_frame = ttk.LabelFrame(self.root, text="Großverbraucher & Endzeit")
		cons_frame.pack(fill="both", expand=False, padx=10, pady=6)

		self.consumers = load_consumers()
		names = [c.get("name", f"Consumer {i+1}") for i, c in enumerate(self.consumers)]

		ttk.Label(cons_frame, text="Gespeicherte Großverbraucher:").grid(row=0, column=0, sticky="w", padx=6, pady=4)
		self.consumer_cb = ttk.Combobox(cons_frame, values=names, state="readonly")
		self.consumer_cb.grid(row=0, column=1, sticky="ew", padx=6, pady=4)
		if names:
			self.consumer_cb.current(0)

		ttk.Label(cons_frame, text="Endzeit (HH:MM):").grid(row=1, column=0, sticky="w", padx=6, pady=4)
		self.time_entry = ttk.Entry(cons_frame)
		self.time_entry.grid(row=1, column=1, sticky="ew", padx=6, pady=4)

		add_btn = ttk.Button(cons_frame, text="Zur Planung hinzufügen", command=self.add_schedule)
		add_btn.grid(row=2, column=0, columnspan=2, pady=6)

		cons_frame.columnconfigure(1, weight=1)

		# Scheduled list
		sched_frame = ttk.LabelFrame(self.root, text="Geplante Ladevorgänge")
		sched_frame.pack(fill="both", expand=True, padx=10, pady=6)
		self.sched_listbox = tk.Listbox(sched_frame, height=6)
		self.sched_listbox.pack(fill="both", expand=True, padx=6, pady=6)

		# Start button
		update_btn = ttk.Button(self.root, text="Starten", command=self.update_forecast)
		update_btn.pack(fill="x", padx=10, pady=(0, 10))

	def add_schedule(self):
		name = self.consumer_cb.get()
		time = self.time_entry.get().strip()
		if not name:
			messagebox.showwarning("Hinweis", "Bitte einen Großverbraucher auswählen.")
			return
		if not time:
			messagebox.showwarning("Hinweis", "Bitte eine Endzeit angeben (HH:MM).")
			return
		entry = f"{name} — {time}"
		self.sched_listbox.insert(tk.END, entry)
		self.time_entry.delete(0, tk.END)

	def update_forecast(self):
		selected_planned = []
		for item in self.sched_listbox.get(0, tk.END):
			parts = item.split(" — ")
			if len(parts) == 2:
				selected_planned.append({"name": parts[0].strip(), "finish_time": parts[1].strip()})

		if self.recommendation_window is None or not self.recommendation_window.root.winfo_exists():
			self.recommendation_window = open_recommendation_window(self.root, planned_consumers=selected_planned)
		else:
			self.recommendation_window.refresh(planned_consumers=selected_planned)
			self.recommendation_window.root.deiconify()
			self.recommendation_window.root.lift()


def show(root=None):
	w = StartWindow(root)
	if root is None:
		w.root.mainloop()


if __name__ == "__main__":
	show()
