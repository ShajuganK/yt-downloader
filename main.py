"""Entry point:  python main.py"""
import os
import sys

# In a windowed .exe (PyInstaller --windowed) there is no console, so stdout/stderr
# are None. Point them at devnull so any library that prints can't crash the app.
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

from app.gui import run  # noqa: E402

if __name__ == "__main__":
    run()
