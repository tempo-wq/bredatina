"""
main_window.py — Application Main Window (v2)

Assembles the upgraded layout:
  Sidebar (FileBrowser) | Tabbed Editor | Graph View

Integrates:
  • Settings panel (gear icon → SettingsDialog)
  • Preview toggle (toolbar button)
  • Dynamic QSS from SettingsManager
"""

import os

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QKeySequence
from PyQt6.QtWidgets import (
    QFileDialog,
    QMainWindow,
    QSplitter,
    QStatusBar,
    QToolBar,
    QToolButton,
)

from file_browser import FileBrowser
from graph_view import GraphView
from link_parser import LinkParser
from settings_manager import SettingsDialog, SettingsManager
from tabbed_editor import TabbedEditor


class MainWindow(QMainWindow):
    """
    Top-level window for ObsidianMyVers v2.

    Layout::

        ┌───────────┬──────────────────────┬──────────────┐
        │  Sidebar   │  Tabbed Editor       │  Graph View  │
        │  (files)   │  (code + preview)    │  (2D / 3D)   │
        └───────────┴──────────────────────┴──────────────┘
    """

    def __init__(self, vault_path: str, settings: SettingsManager):
        super().__init__()
        self._vault = vault_path
        self._settings = settings
        self._preview_on = False

        self._apply_theme()
        self._build_toolbar()
        self._build_panels()
        self._build_menubar()
        self._wire()
        self._refresh_graph()

    # ═════════════════════════════════════════════════════════════════════
    #  Theme
    # ═════════════════════════════════════════════════════════════════════

    def _apply_theme(self, s: dict[str, str] | None = None):
        if s is None:
            s = self._settings.all()

        self.setWindowTitle(f"ObsidianMyVers  —  {os.path.basename(self._vault)}")
        self.setMinimumSize(1100, 650)
        self.resize(1500, 860)

        self.setStyleSheet(f"""
            QMainWindow {{ background: {s['editor_bg']}; }}

            QSplitter::handle {{ background: #313244; width: 2px; }}
            QSplitter::handle:hover {{ background: #7c3aed; }}

            QMenuBar {{
                background: {s['sidebar_bg']}; color: {s['sidebar_text']};
                border-bottom: 1px solid #313244; padding: 4px 8px; font-size: 13px;
            }}
            QMenuBar::item:selected {{ background: #313244; border-radius: 4px; }}

            QMenu {{
                background: {s['editor_bg']}; color: {s['editor_text']};
                border: 1px solid #313244; border-radius: 8px; padding: 6px;
            }}
            QMenu::item {{ padding: 8px 28px; border-radius: 4px; }}
            QMenu::item:selected {{ background: #313244; }}
            QMenu::separator {{ height: 1px; background: #313244; margin: 4px 12px; }}

            QStatusBar {{
                background: {s['sidebar_bg']}; color: #6c7086;
                border-top: 1px solid #313244; font-size: 12px; padding: 2px 12px;
            }}

            QInputDialog, QMessageBox {{
                background: {s['editor_bg']}; color: {s['editor_text']};
            }}
            QLineEdit {{
                background: #313244; color: {s['editor_text']};
                border: 1px solid #45475a; border-radius: 6px;
                padding: 8px 10px; font-size: 13px;
            }}
            QLineEdit:focus {{ border-color: {s['accent_color']}; }}
            QDialog QPushButton, QMessageBox QPushButton {{
                background: #313244; color: {s['editor_text']};
                border: none; border-radius: 6px;
                padding: 8px 20px; font-size: 13px; min-width: 80px;
            }}
            QDialog QPushButton:hover, QMessageBox QPushButton:hover {{
                background: #45475a;
            }}
        """)

    # ═════════════════════════════════════════════════════════════════════
    #  Toolbar (Preview toggle)
    # ═════════════════════════════════════════════════════════════════════

    def _build_toolbar(self):
        self._toolbar = QToolBar("Main")
        self._toolbar.setMovable(False)
        self._toolbar.setFixedHeight(38)
        self._toolbar.setStyleSheet("""
            QToolBar {
                background: #181825;
                border-bottom: 1px solid #313244;
                spacing: 6px;
                padding: 0 8px;
            }
        """)

        # Preview toggle
        self._btn_preview = QToolButton()
        self._btn_preview.setText("👁  Preview")
        self._btn_preview.setCheckable(True)
        self._btn_preview.setChecked(False)
        self._btn_preview.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_preview.setStyleSheet("""
            QToolButton {
                background: transparent; color: #6c7086; border: none;
                border-radius: 6px; padding: 5px 12px; font-size: 12px;
            }
            QToolButton:hover { background: #313244; color: #cdd6f4; }
            QToolButton:checked {
                background: #313244; color: #a6e3a1; font-weight: bold;
            }
        """)
        self._btn_preview.toggled.connect(self._toggle_preview)

        self._toolbar.addWidget(self._btn_preview)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self._toolbar)

    # ═════════════════════════════════════════════════════════════════════
    #  Menu bar
    # ═════════════════════════════════════════════════════════════════════

    def _build_menubar(self):
        mb = self.menuBar()

        file_m = mb.addMenu("&File")
        self._act(file_m, "Open Vault…", "Ctrl+O", self._open_vault)
        self._act(file_m, "Save", "Ctrl+S", self._save)
        self._act(file_m, "Save All", "Ctrl+Shift+S", self._save_all)
        file_m.addSeparator()
        self._act(file_m, "Exit", "Ctrl+Q", self.close)

        view_m = mb.addMenu("&View")
        self._act(view_m, "Toggle Preview", "Ctrl+P", self._btn_preview.toggle)
        self._act(view_m, "Refresh Graph", "Ctrl+R", self._refresh_graph)

    @staticmethod
    def _act(menu, text, shortcut, slot):
        a = QAction(text, menu)
        a.setShortcut(QKeySequence(shortcut))
        a.triggered.connect(slot)
        menu.addAction(a)
        return a

    # ═════════════════════════════════════════════════════════════════════
    #  Panels
    # ═════════════════════════════════════════════════════════════════════

    def _build_panels(self):
        s = self._settings.all()

        self._splitter = QSplitter(Qt.Orientation.Horizontal, self)

        self._browser = FileBrowser(self._vault,
                                    bg=s["sidebar_bg"], fg=s["sidebar_text"])
        self._browser.setMinimumWidth(190)
        self._browser.setMaximumWidth(380)

        self._editor = TabbedEditor(self._vault,
                                    editor_bg=s["editor_bg"],
                                    editor_fg=s["editor_text"])
        self._editor.setMinimumWidth(350)

        self._graph = GraphView(graph_bg=s["graph_bg"])
        self._graph.setMinimumWidth(260)

        self._splitter.addWidget(self._browser)
        self._splitter.addWidget(self._editor)
        self._splitter.addWidget(self._graph)
        self._splitter.setSizes([240, 700, 560])
        self._splitter.setStretchFactor(0, 0)
        self._splitter.setStretchFactor(1, 1)
        self._splitter.setStretchFactor(2, 1)

        self.setCentralWidget(self._splitter)

        self._status = QStatusBar()
        self.setStatusBar(self._status)
        self._status.showMessage(f"Vault: {self._vault}")

    # ═════════════════════════════════════════════════════════════════════
    #  Signal wiring
    # ═════════════════════════════════════════════════════════════════════

    def _wire(self):
        # Browser → Editor
        self._browser.file_selected.connect(self._on_file_selected)
        self._browser.file_created.connect(self._on_file_created)
        self._browser.file_deleted.connect(self._on_file_deleted)
        self._browser.vault_changed.connect(self._refresh_graph)

        # Browser → Settings dialog
        self._browser.settings_requested.connect(self._open_settings)

        # Editor → Graph
        self._editor.file_saved.connect(self._on_file_saved)
        self._editor.link_clicked.connect(self._navigate_to)

        # Graph → Editor
        self._graph.node_clicked.connect(self._navigate_to)

    # ═════════════════════════════════════════════════════════════════════
    #  Slots
    # ═════════════════════════════════════════════════════════════════════

    def _on_file_selected(self, path):
        self._editor.open_file(path)
        self._status.showMessage(f"Opened  {os.path.basename(path)}")

    def _on_file_created(self, path):
        self._editor.open_file(path)
        self._refresh_graph()

    def _on_file_deleted(self, path):
        self._editor.close_file(path)
        self._refresh_graph()

    def _on_file_saved(self, path):
        self._refresh_graph()
        self._status.showMessage(f"Saved  {os.path.basename(path)}", 3000)

    def _navigate_to(self, name):
        path = os.path.join(self._vault, f"{name}.md")
        if not os.path.exists(path):
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(f"# {name}\n\n")
                self._browser.refresh_files()
                self._refresh_graph()
            except OSError as e:
                self._status.showMessage(f"Error: {e}")
                return
        self._editor.open_file(path)
        self._browser.select_file(path)
        self._status.showMessage(f"→  {name}")

    def _toggle_preview(self, on: bool):
        self._preview_on = on
        self._editor.set_preview_visible(on)

    def _refresh_graph(self):
        n, e = LinkParser.build_graph(self._vault)
        self._graph.update_graph(n, e)

    # ── Menu actions ─────────────────────────────────────────────────────

    def _open_vault(self):
        p = QFileDialog.getExistingDirectory(self, "Select Vault", self._vault)
        if not p:
            return
        self._vault = p

        old = self._browser
        s = self._settings.all()
        self._browser = FileBrowser(self._vault, bg=s["sidebar_bg"], fg=s["sidebar_text"])
        self._browser.setMinimumWidth(190)
        self._browser.setMaximumWidth(380)
        self._splitter.replaceWidget(0, self._browser)
        old.deleteLater()

        self._browser.file_selected.connect(self._on_file_selected)
        self._browser.file_created.connect(self._on_file_created)
        self._browser.file_deleted.connect(self._on_file_deleted)
        self._browser.vault_changed.connect(self._refresh_graph)
        self._browser.settings_requested.connect(self._open_settings)

        self._editor.update_vault_path(self._vault)
        self._refresh_graph()
        self.setWindowTitle(f"ObsidianMyVers  —  {os.path.basename(p)}")
        self._status.showMessage(f"Vault: {p}")

    def _save(self):
        self._editor.save_current()

    def _save_all(self):
        self._editor.save_all()

    # ── Settings ─────────────────────────────────────────────────────────

    def _open_settings(self):
        dlg = SettingsDialog(self._settings, parent=self)
        dlg.settings_changed.connect(self._on_settings_changed)
        dlg.exec()

    def _on_settings_changed(self, s: dict):
        """Re-apply the theme live when the user changes settings."""
        self._apply_theme(s)
        # Ideally we'd also update child widgets, but for the MVP
        # a restart is needed for full propagation.  The main window
        # and menus update instantly.
        self._status.showMessage("Theme updated — some changes take effect after restart", 5000)

    # ── Shutdown ─────────────────────────────────────────────────────────

    def closeEvent(self, event):
        self._editor.save_all()
        event.accept()
