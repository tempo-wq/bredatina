"""
file_browser.py — Vault Sidebar / File Browser (v2)

Minimalist sidebar with icon-only toolbar (New / Delete / Settings)
and a clean file list.  Watches the vault directory for external changes.
"""

import os
from pathlib import Path

from PyQt6.QtCore import Qt, QFileSystemWatcher, QSize, pyqtSignal
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QToolButton,
    QVBoxLayout,
    QWidget,
)


class FileBrowser(QWidget):
    """
    Sidebar widget – lists ``.md`` files, provides icon-button actions.

    Signals
    -------
    file_selected(str)  — user clicked a file.
    file_created(str)   — new file was created.
    file_deleted(str)   — file was deleted.
    vault_changed()     — directory content changed on disk.
    settings_requested()— user clicked the gear icon.
    """

    file_selected      = pyqtSignal(str)
    file_created       = pyqtSignal(str)
    file_deleted        = pyqtSignal(str)
    vault_changed      = pyqtSignal()
    settings_requested = pyqtSignal()

    def __init__(self, vault_path: str,
                 bg: str = "#181825", fg: str = "#cdd6f4",
                 parent=None):
        super().__init__(parent)
        self._vault = vault_path
        self._bg = bg
        self._fg = fg
        self._build_ui()
        self._setup_watcher()
        self.refresh_files()

    # ── UI ───────────────────────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Header label ─────────────────────────────────────────────────
        hdr = QLabel("  EXPLORER")
        hdr.setStyleSheet(
            f"""
            QLabel {{
                background: {self._bg};
                color: #6c7086;
                padding: 14px 14px 6px 14px;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 2.5px;
            }}
            """
        )
        root.addWidget(hdr)

        # ── Icon toolbar ─────────────────────────────────────────────────
        tb = QHBoxLayout()
        tb.setContentsMargins(10, 4, 10, 6)
        tb.setSpacing(2)

        def _icon_btn(text: str, tooltip: str, slot, color: str = "#cdd6f4"):
            b = QToolButton()
            b.setText(text)
            b.setToolTip(tooltip)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setFixedSize(QSize(32, 28))
            b.setStyleSheet(
                f"""
                QToolButton {{
                    background: transparent;
                    color: {color};
                    border: none;
                    border-radius: 6px;
                    font-size: 15px;
                }}
                QToolButton:hover {{ background: #313244; }}
                QToolButton:pressed {{ background: #45475a; }}
                """
            )
            b.clicked.connect(slot)
            return b

        self._btn_new  = _icon_btn("＋", "New note",     self._create_file,  "#a6e3a1")
        self._btn_del  = _icon_btn("🗑", "Delete note",  self._delete_file,  "#f38ba8")
        self._btn_cfg  = _icon_btn("⚙", "Settings",     self.settings_requested.emit, "#a6adc8")

        tb.addWidget(self._btn_new)
        tb.addWidget(self._btn_del)
        tb.addStretch()
        tb.addWidget(self._btn_cfg)
        root.addLayout(tb)

        # ── Divider ─────────────────────────────────────────────────────
        div = QWidget()
        div.setFixedHeight(1)
        div.setStyleSheet("background: #313244;")
        root.addWidget(div)

        # ── File list ────────────────────────────────────────────────────
        self._list = QListWidget()
        self._list.setStyleSheet(
            f"""
            QListWidget {{
                background: {self._bg};
                color: {self._fg};
                border: none;
                padding: 4px 0;
                font-size: 13px;
                outline: none;
            }}
            QListWidget::item {{
                padding: 8px 16px;
                border-radius: 6px;
                margin: 1px 6px;
            }}
            QListWidget::item:selected {{
                background: #313244;
                color: {self._fg};
            }}
            QListWidget::item:hover:!selected {{
                background: #1e1e2e;
            }}
            """
        )
        self._list.itemClicked.connect(self._on_item_clicked)
        root.addWidget(self._list)

    # ── Watcher ──────────────────────────────────────────────────────────

    def _setup_watcher(self):
        self._watcher = QFileSystemWatcher([self._vault])
        self._watcher.directoryChanged.connect(self._on_dir_changed)

    def _on_dir_changed(self, _p: str):
        self.refresh_files()
        self.vault_changed.emit()

    # ── Refresh ──────────────────────────────────────────────────────────

    def refresh_files(self):
        prev = None
        cur = self._list.currentItem()
        if cur:
            prev = cur.data(Qt.ItemDataRole.UserRole)

        self._list.clear()
        for md in sorted(Path(self._vault).glob("*.md"), key=lambda p: p.name.lower()):
            item = QListWidgetItem(f"  {md.stem}")
            item.setData(Qt.ItemDataRole.UserRole, str(md))
            self._list.addItem(item)
            if prev and str(md) == prev:
                self._list.setCurrentItem(item)

    def _on_item_clicked(self, item: QListWidgetItem):
        p = item.data(Qt.ItemDataRole.UserRole)
        if p:
            self.file_selected.emit(p)

    # ── Create / Delete ──────────────────────────────────────────────────

    def _create_file(self):
        name, ok = QInputDialog.getText(self, "New Note", "Note name:", text="Untitled")
        if not ok or not name.strip():
            return
        name = name.strip()
        if not name.endswith(".md"):
            name += ".md"
        path = os.path.join(self._vault, name)
        if os.path.exists(path):
            QMessageBox.warning(self, "Exists", f"'{name}' already exists.")
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"# {os.path.splitext(name)[0]}\n\n")
            self.refresh_files()
            self.file_created.emit(path)
        except OSError as e:
            QMessageBox.critical(self, "Error", str(e))

    def _delete_file(self):
        cur = self._list.currentItem()
        if not cur:
            return
        path = cur.data(Qt.ItemDataRole.UserRole)
        bn = os.path.basename(path)
        if QMessageBox.question(
            self, "Delete", f"Delete '{bn}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        ) != QMessageBox.StandardButton.Yes:
            return
        try:
            os.remove(path)
            self.file_deleted.emit(path)
            self.refresh_files()
        except OSError as e:
            QMessageBox.critical(self, "Error", str(e))

    def select_file(self, file_path: str):
        file_path = os.path.normpath(file_path)
        for i in range(self._list.count()):
            item = self._list.item(i)
            if item and os.path.normpath(item.data(Qt.ItemDataRole.UserRole)) == file_path:
                self._list.setCurrentItem(item)
                return
