"""
settings_manager.py — Application Settings & Customisation

Manages user preferences (colours, theme) persisted to a local
``settings.json`` file.  Provides a ``SettingsDialog`` with colour
pickers for live theme customisation.
"""

import json
import os

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QColorDialog,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QPushButton,
    QVBoxLayout,
)


# ═══════════════════════════════════════════════════════════════════════════
#  Settings Manager (persistence layer)
# ═══════════════════════════════════════════════════════════════════════════

class SettingsManager:
    """Load / save colour-theme settings from/to a JSON file."""

    DEFAULTS: dict[str, str] = {
        "sidebar_bg":   "#181825",
        "sidebar_text": "#cdd6f4",
        "editor_bg":    "#1e1e2e",
        "editor_text":  "#cdd6f4",
        "accent_color": "#7c3aed",
        "graph_bg":     "#11111b",
    }

    def __init__(self, path: str):
        self._path = path
        self._data: dict[str, str] = dict(self.DEFAULTS)
        self._load()

    # ── I/O ──────────────────────────────────────────────────────────────

    def _load(self):
        if os.path.isfile(self._path):
            try:
                with open(self._path, "r", encoding="utf-8") as fh:
                    self._data.update(json.load(fh))
            except (json.JSONDecodeError, OSError):
                pass

    def save(self):
        with open(self._path, "w", encoding="utf-8") as fh:
            json.dump(self._data, fh, indent=2, ensure_ascii=False)

    # ── Accessors ────────────────────────────────────────────────────────

    def get(self, key: str) -> str:
        return self._data.get(key, self.DEFAULTS.get(key, ""))

    def set(self, key: str, value: str):
        self._data[key] = value

    def all(self) -> dict[str, str]:
        return dict(self._data)

    def reset(self):
        self._data = dict(self.DEFAULTS)


# ═══════════════════════════════════════════════════════════════════════════
#  Settings Dialog
# ═══════════════════════════════════════════════════════════════════════════

class SettingsDialog(QDialog):
    """
    Modal dialog exposing colour pickers for each theme property.

    Emits *settings_changed(dict)* when the user clicks **Apply**.
    """

    settings_changed = pyqtSignal(dict)

    _LABELS: dict[str, str] = {
        "sidebar_bg":   "Sidebar Background",
        "sidebar_text": "Sidebar Text",
        "editor_bg":    "Editor Background",
        "editor_text":  "Editor Text",
        "accent_color": "Accent Colour",
        "graph_bg":     "Graph Background",
    }

    def __init__(self, manager: SettingsManager, parent=None):
        super().__init__(parent)
        self._mgr = manager
        self._draft: dict[str, str] = manager.all()
        self._swatches: dict[str, QPushButton] = {}
        self._build_ui()

    # ── UI ───────────────────────────────────────────────────────────────

    def _build_ui(self):
        self.setWindowTitle("Settings")
        self.setFixedSize(460, 440)
        self.setStyleSheet(
            """
            QDialog { background: #1e1e2e; color: #cdd6f4; }
            QGroupBox {
                color: #cdd6f4; font-weight: bold; font-size: 13px;
                border: 1px solid #313244; border-radius: 10px;
                margin-top: 16px; padding: 22px 16px 14px;
            }
            QGroupBox::title {
                subcontrol-origin: margin; left: 18px; padding: 0 8px;
            }
            QLabel { color: #bac2de; font-size: 13px; }
            """
        )

        root = QVBoxLayout(self)
        root.setSpacing(12)

        # ── Colour pickers ───────────────────────────────────────────────
        grp = QGroupBox("Theme Colours")
        form = QFormLayout()
        form.setSpacing(12)
        form.setContentsMargins(8, 8, 8, 8)

        for key, label in self._LABELS.items():
            btn = QPushButton()
            btn.setFixedSize(100, 32)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self._paint_swatch(btn, self._draft[key])
            btn.clicked.connect(lambda _, k=key, b=btn: self._pick(k, b))
            self._swatches[key] = btn
            form.addRow(label, btn)

        grp.setLayout(form)
        root.addWidget(grp)
        root.addStretch()

        # ── Buttons ──────────────────────────────────────────────────────
        bbox = QDialogButtonBox()
        btn_apply  = bbox.addButton("Apply",  QDialogButtonBox.ButtonRole.AcceptRole)
        btn_reset  = bbox.addButton("Reset",  QDialogButtonBox.ButtonRole.ResetRole)
        btn_cancel = bbox.addButton("Cancel", QDialogButtonBox.ButtonRole.RejectRole)

        _btn_style = """
            QPushButton {
                background: #313244; color: #cdd6f4; border: none;
                border-radius: 6px; padding: 9px 22px; font-size: 13px;
            }
            QPushButton:hover { background: #45475a; }
        """
        for b in (btn_apply, btn_reset, btn_cancel):
            b.setStyleSheet(_btn_style)
            b.setCursor(Qt.CursorShape.PointingHandCursor)

        btn_apply.clicked.connect(self._apply)
        btn_reset.clicked.connect(self._reset)
        btn_cancel.clicked.connect(self.reject)

        root.addWidget(bbox)

    # ── Helpers ──────────────────────────────────────────────────────────

    @staticmethod
    def _paint_swatch(btn: QPushButton, colour: str):
        btn.setStyleSheet(
            f"background-color: {colour};"
            "border: 2px solid #585b70; border-radius: 6px;"
        )
        btn.setToolTip(colour)

    def _pick(self, key: str, btn: QPushButton):
        col = QColorDialog.getColor(QColor(self._draft[key]), self)
        if col.isValid():
            self._draft[key] = col.name()
            self._paint_swatch(btn, col.name())

    def _apply(self):
        for k, v in self._draft.items():
            self._mgr.set(k, v)
        self._mgr.save()
        self.settings_changed.emit(self._mgr.all())
        self.accept()

    def _reset(self):
        self._draft = dict(SettingsManager.DEFAULTS)
        for k, btn in self._swatches.items():
            self._paint_swatch(btn, self._draft[k])
