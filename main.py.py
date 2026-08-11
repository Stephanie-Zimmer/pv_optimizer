
"""Entrypoint für die PV-Optimierer-Anwendung.

Dieses Modul startet die Tkinter-GUI und stellt sicher, dass alle
Submodule verfügbar sind. Der eigentliche Start erfolgt durch Aufruf
von `main()` oder über die Kommandozeile.
"""
#hallo Steve
import os
import sys
import traceback


def main():
	try:
		import tkinter as tk

		# UI modules
		from ui import start_window

		# optional modules are imported inside the UIs when needed

		# Start the application
		start_window.show()

	except Exception:
		print("Fehler beim Starten der Anwendung:")
		traceback.print_exc()
		sys.exit(1)


def _ensure_data_dir():
	data_dir = os.path.join(os.path.dirname(__file__), "data")
	if not os.path.isdir(data_dir):
		try:
			os.makedirs(data_dir, exist_ok=True)
		except Exception:
			pass


if __name__ == "__main__":
	_ensure_data_dir()
	main()
