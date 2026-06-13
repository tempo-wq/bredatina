"""
main.py — ObsidianMyVers Entry Point (v2)

A local, Markdown-based note-taking application with:
  • Tabbed Markdown editor with syntax highlighting & autocomplete
  • LaTeX + Markdown live preview (KaTeX + marked.js)
  • Interactive 2D / 3D force-directed graph
  • Customisable theme via Settings panel

Usage:
    python main.py                          # default vault
    python main.py "C:\\path\\to\\vault"    # custom vault
"""

import os
import sys

from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QApplication

from main_window import MainWindow
from settings_manager import SettingsManager


DEFAULT_VAULT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "demo_vault"))


def main():
    vault = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_VAULT
    os.makedirs(vault, exist_ok=True)

    # ── Settings ─────────────────────────────────────────────────────────
    settings_path = os.path.join(vault, "settings.json")
    settings = SettingsManager(settings_path)

    # ── Qt Application ──────────────────────────────────────────────────
    app = QApplication(sys.argv)
    app.setApplicationName("ObsidianMyVers")
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))

    window = MainWindow(vault, settings)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
