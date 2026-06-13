"""
tabbed_editor.py — Tabbed Editor Manager

Wraps a QTabWidget where each tab holds:
  • A MarkdownTextEdit (left)  +  PreviewView (right)  inside a QSplitter.
  • Individual auto-save timers per tab.
  • Preview toggle (shared across tabs).
"""

import os

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QPlainTextEdit,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from markdown_editor import MarkdownHighlighter, MarkdownTextEdit
from preview_view import PreviewView


# ═══════════════════════════════════════════════════════════════════════════
#  Single Editor Tab (editor + preview split)
# ═══════════════════════════════════════════════════════════════════════════

class EditorTab(QWidget):
    """
    One tab: Markdown code editor on the left, optional live preview
    on the right.  Handles its own file I/O and auto-save.
    """

    content_changed = pyqtSignal()
    file_saved      = pyqtSignal(str)
    link_clicked    = pyqtSignal(str)

    AUTOSAVE_MS = 1_000

    def __init__(self, file_path: str, vault_path: str,
                 editor_bg: str = "#1e1e2e", editor_fg: str = "#cdd6f4",
                 parent=None):
        super().__init__(parent)
        self._path = file_path
        self._vault = vault_path
        self._modified = False
        self._editor_bg = editor_bg
        self._editor_fg = editor_fg
        self._build_ui()
        self._load()
        self._setup_autosave()

    @property
    def file_path(self) -> str:
        return self._path

    @property
    def is_modified(self) -> bool:
        return self._modified

    # ── UI ───────────────────────────────────────────────────────────────

    def _build_ui(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self._splitter = QSplitter(Qt.Orientation.Horizontal)

        # ── Code editor ──────────────────────────────────────────────────
        self._editor = MarkdownTextEdit()
        self._editor.set_vault_path(self._vault)
        self._highlighter = MarkdownHighlighter(self._editor.document())
        self._editor.setStyleSheet(
            f"""
            QPlainTextEdit {{
                background-color: {self._editor_bg};
                color: {self._editor_fg};
                border: none;
                font-family: 'Consolas', 'Cascadia Code', 'Courier New', monospace;
                font-size: 14px;
                padding: 20px;
                selection-background-color: #45475a;
                selection-color: #cdd6f4;
            }}
            QScrollBar:vertical {{
                background: #181825; width: 8px; border: none;
            }}
            QScrollBar::handle:vertical {{
                background: #313244; border-radius: 4px; min-height: 30px;
            }}
            QScrollBar::handle:vertical:hover {{ background: #45475a; }}
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {{ height: 0; }}
            """
        )
        self._editor.setTabStopDistance(40)
        self._editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)

        # ── Preview pane (hidden by default) ─────────────────────────────
        self._preview = PreviewView(bg=self._editor_bg, fg=self._editor_fg)
        self._preview.setVisible(False)

        self._splitter.addWidget(self._editor)
        self._splitter.addWidget(self._preview)
        self._splitter.setSizes([600, 400])

        lay.addWidget(self._splitter)

        # ── Signals ──────────────────────────────────────────────────────
        self._editor.textChanged.connect(self._on_text_changed)
        self._editor.wiki_link_activated.connect(self.link_clicked.emit)

    # ── Autosave ─────────────────────────────────────────────────────────

    def _setup_autosave(self):
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(self.AUTOSAVE_MS)
        self._timer.timeout.connect(self.save)

    def _on_text_changed(self):
        self._modified = True
        self._timer.start()
        self.content_changed.emit()
        # Live-update preview if visible
        if self._preview.isVisible():
            self._preview.update_content(self._editor.toPlainText())

    # ── File I/O ─────────────────────────────────────────────────────────

    def _load(self):
        try:
            with open(self._path, "r", encoding="utf-8") as fh:
                text = fh.read()
            self._editor.blockSignals(True)
            self._editor.setPlainText(text)
            self._editor.blockSignals(False)
            self._modified = False
        except OSError as e:
            print(f"[EditorTab] load error: {e}")

    def save(self):
        if not self._modified:
            return
        try:
            with open(self._path, "w", encoding="utf-8") as fh:
                fh.write(self._editor.toPlainText())
            self._modified = False
            self.file_saved.emit(self._path)
        except OSError as e:
            print(f"[EditorTab] save error: {e}")

    # ── Preview toggle ───────────────────────────────────────────────────

    def set_preview_visible(self, visible: bool):
        self._preview.setVisible(visible)
        if visible:
            self._preview.update_content(self._editor.toPlainText())

    def get_text(self) -> str:
        return self._editor.toPlainText()


# ═══════════════════════════════════════════════════════════════════════════
#  Tabbed Editor (manages multiple EditorTabs)
# ═══════════════════════════════════════════════════════════════════════════

class TabbedEditor(QWidget):
    """
    QTabWidget managing up to N open MarkdownEditor tabs.
    Prevents duplicate tabs for the same file.

    Signals
    -------
    file_saved(str)
        Emitted after a tab saves its file.
    link_clicked(str)
        Emitted when a wiki-link is Ctrl+Clicked.
    active_file_changed(str)
        Emitted when the active tab changes — carries the file path.
    """

    file_saved          = pyqtSignal(str)
    link_clicked        = pyqtSignal(str)
    active_file_changed = pyqtSignal(str)

    def __init__(self, vault_path: str,
                 editor_bg: str = "#1e1e2e", editor_fg: str = "#cdd6f4",
                 parent=None):
        super().__init__(parent)
        self._vault = vault_path
        self._editor_bg = editor_bg
        self._editor_fg = editor_fg
        self._preview_on = False
        self._open: dict[str, EditorTab] = {}   # path → widget
        self._build_ui()

    # ── UI ───────────────────────────────────────────────────────────────

    def _build_ui(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self._tabs = QTabWidget()
        self._tabs.setTabsClosable(True)
        self._tabs.setMovable(True)
        self._tabs.setDocumentMode(True)
        self._tabs.tabCloseRequested.connect(self._close_tab)
        self._tabs.currentChanged.connect(self._on_current_changed)

        self._tabs.setStyleSheet(
            """
            QTabWidget::pane {
                border: none;
                background: #1e1e2e;
            }
            QTabBar {
                background: #181825;
                border-bottom: 1px solid #313244;
            }
            QTabBar::tab {
                background: #181825;
                color: #6c7086;
                padding: 9px 18px;
                margin: 0;
                border-bottom: 2px solid transparent;
                font-size: 12px;
            }
            QTabBar::tab:selected {
                color: #cdd6f4;
                border-bottom: 2px solid #7c3aed;
                background: #1e1e2e;
            }
            QTabBar::tab:hover:!selected {
                color: #a6adc8;
                background: #1e1e2e;
            }
            QTabBar::close-button {
                image: none;
                subcontrol-position: right;
                padding: 3px;
            }
            QTabBar::close-button:hover {
                background: #45475a;
                border-radius: 4px;
            }
            """
        )

        lay.addWidget(self._tabs)

        # Placeholder when no tabs are open
        self._placeholder = QWidget()
        ph_lay = QVBoxLayout(self._placeholder)
        from PyQt6.QtWidgets import QLabel
        lbl = QLabel("Open a note from the sidebar")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("color: #45475a; font-size: 16px; font-style: italic;")
        ph_lay.addWidget(lbl)

    # ── Public API ───────────────────────────────────────────────────────

    def open_file(self, path: str):
        """Open *path* in a new tab, or focus the existing tab."""
        # Normalise path for reliable dedup
        path = os.path.normpath(path)

        if path in self._open:
            idx = self._tabs.indexOf(self._open[path])
            if idx >= 0:
                self._tabs.setCurrentIndex(idx)
            return

        tab = EditorTab(path, self._vault,
                        editor_bg=self._editor_bg, editor_fg=self._editor_fg)
        tab.file_saved.connect(self.file_saved.emit)
        tab.link_clicked.connect(self.link_clicked.emit)
        tab.set_preview_visible(self._preview_on)

        # Connect content_changed to update tab title (show ● for unsaved)
        tab.content_changed.connect(lambda t=tab: self._mark_modified(t))
        tab.file_saved.connect(lambda _, t=tab: self._unmark_modified(t))

        name = os.path.splitext(os.path.basename(path))[0]
        idx = self._tabs.addTab(tab, f"  {name}  ")
        self._open[path] = tab
        self._tabs.setCurrentIndex(idx)

    def save_all(self):
        """Save every modified tab."""
        for tab in self._open.values():
            tab.save()

    def save_current(self):
        """Save the active tab."""
        tab = self._current_tab()
        if tab:
            tab.save()

    def get_current_file(self) -> str | None:
        tab = self._current_tab()
        return tab.file_path if tab else None

    def set_preview_visible(self, on: bool):
        """Toggle the preview pane in all open tabs."""
        self._preview_on = on
        for tab in self._open.values():
            tab.set_preview_visible(on)

    def close_file(self, path: str):
        """Close the tab for *path* if it's open."""
        path = os.path.normpath(path)
        tab = self._open.pop(path, None)
        if tab:
            idx = self._tabs.indexOf(tab)
            if idx >= 0:
                self._tabs.removeTab(idx)
            tab.deleteLater()

    def update_vault_path(self, vault_path: str):
        """Update the vault path for all future tabs."""
        self._vault = vault_path

    # ── Internal ─────────────────────────────────────────────────────────

    def _current_tab(self) -> EditorTab | None:
        w = self._tabs.currentWidget()
        return w if isinstance(w, EditorTab) else None

    def _close_tab(self, index: int):
        w = self._tabs.widget(index)
        if isinstance(w, EditorTab):
            w.save()
            self._open.pop(w.file_path, None)
            self._tabs.removeTab(index)
            w.deleteLater()

    def _on_current_changed(self, index: int):
        tab = self._current_tab()
        if tab:
            self.active_file_changed.emit(tab.file_path)

    def _mark_modified(self, tab: EditorTab):
        idx = self._tabs.indexOf(tab)
        if idx >= 0:
            name = os.path.splitext(os.path.basename(tab.file_path))[0]
            self._tabs.setTabText(idx, f"  {name} ●  ")

    def _unmark_modified(self, tab: EditorTab):
        idx = self._tabs.indexOf(tab)
        if idx >= 0:
            name = os.path.splitext(os.path.basename(tab.file_path))[0]
            self._tabs.setTabText(idx, f"  {name}  ")
