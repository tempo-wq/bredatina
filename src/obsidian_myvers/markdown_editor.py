"""
markdown_editor.py — Markdown Text Editor Widget

A QPlainTextEdit with:
  • Real-time Markdown syntax highlighting (headers, bold, italic,
    wiki-links, code, blockquotes, lists, horizontal rules).
  • Ctrl+Click navigation on [[wiki-links]].
  • Autocomplete popup when typing ``[[`` — lists all vault notes.
"""

import re
from pathlib import Path

from PyQt6.QtCore import Qt, QRegularExpression, QStringListModel, pyqtSignal, QRect
from PyQt6.QtGui import (
    QColor,
    QFont,
    QKeyEvent,
    QMouseEvent,
    QSyntaxHighlighter,
    QTextCharFormat,
    QTextCursor,
)
from PyQt6.QtWidgets import QCompleter, QPlainTextEdit


# ═══════════════════════════════════════════════════════════════════════════
#  Syntax Highlighter
# ═══════════════════════════════════════════════════════════════════════════

class MarkdownHighlighter(QSyntaxHighlighter):
    """Applies colour formatting to Markdown constructs."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rules: list[tuple[QRegularExpression, QTextCharFormat]] = []
        self._init_rules()

    def _init_rules(self):
        def _r(pat, *, fg=None, bg=None, bold=False, italic=False, ul=False):
            f = QTextCharFormat()
            if fg:      f.setForeground(QColor(fg))
            if bg:      f.setBackground(QColor(bg))
            if bold:    f.setFontWeight(QFont.Weight.Bold)
            if italic:  f.setFontItalic(True)
            if ul:      f.setFontUnderline(True)
            self._rules.append((QRegularExpression(pat), f))

        _r(r"^#{1,6}\s.*$",                        fg="#89b4fa", bold=True)
        _r(r"\*\*[^*]+\*\*",                       fg="#fab387", bold=True)
        _r(r"__[^_]+__",                            fg="#fab387", bold=True)
        _r(r"(?<!\*)\*(?!\*)[^*]+\*(?!\*)",         fg="#f9e2af", italic=True)
        _r(r"(?<!_)_(?!_)[^_]+_(?!_)",              fg="#f9e2af", italic=True)
        _r(r"\[\[[^\]]+\]\]",                       fg="#a6e3a1", ul=True)
        _r(r"\[[^\]]+\]\([^)]+\)",                  fg="#74c7ec", ul=True)
        _r(r"`[^`]+`",                              fg="#f38ba8", bg="#313244")
        _r(r"^```.*$",                              fg="#a6adc8", bg="#313244")
        _r(r"^>.*$",                                fg="#9399b2", italic=True)
        _r(r"^\s*[-*+]\s",                          fg="#cba6f7")
        _r(r"^\s*\d+\.\s",                          fg="#cba6f7")
        _r(r"^(-{3,}|\*{3,}|_{3,})$",              fg="#585b70")
        # Inline math  $...$
        _r(r"(?<!\$)\$(?!\$)[^$\n]+\$(?!\$)",       fg="#f9e2af")
        # Display math  $$...$$
        _r(r"\$\$[^$]+\$\$",                        fg="#f9e2af", bold=True)

    def highlightBlock(self, text: str):
        for pat, fmt in self._rules:
            it = pat.globalMatch(text)
            while it.hasNext():
                m = it.next()
                self.setFormat(m.capturedStart(), m.capturedLength(), fmt)


# ═══════════════════════════════════════════════════════════════════════════
#  Text Editor with Ctrl+Click + Autocomplete
# ═══════════════════════════════════════════════════════════════════════════

class MarkdownTextEdit(QPlainTextEdit):
    """
    QPlainTextEdit enhanced with:
      • **Ctrl+Click** on ``[[wiki-links]]`` → emits *wiki_link_activated*.
      • **Autocomplete** when typing ``[[`` → popup of vault note names.
    """

    wiki_link_activated = pyqtSignal(str)

    _LINK_RE = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]")

    def __init__(self, parent=None):
        super().__init__(parent)
        self._vault_path: str = ""
        self._setup_completer()

    # ── Vault path (needed for autocomplete) ─────────────────────────────

    def set_vault_path(self, path: str):
        self._vault_path = path

    # ── Completer setup ──────────────────────────────────────────────────

    def _setup_completer(self):
        self._completer = QCompleter(self)
        self._completer.setWidget(self)
        self._completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self._completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self._completer_model = QStringListModel(self)
        self._completer.setModel(self._completer_model)
        self._completer.activated.connect(self._insert_completion)

        # Style the popup dropdown
        self._completer.popup().setStyleSheet(
            """
            QListView {
                background: #313244;
                color: #cdd6f4;
                border: 1px solid #585b70;
                border-radius: 8px;
                padding: 4px;
                font-size: 13px;
                outline: none;
            }
            QListView::item {
                padding: 6px 10px;
                border-radius: 5px;
            }
            QListView::item:selected {
                background: #7c3aed;
                color: #ffffff;
            }
            QListView::item:hover:!selected {
                background: #45475a;
            }
            """
        )

    def _refresh_note_list(self):
        """Reload the autocomplete model with current vault file stems."""
        if not self._vault_path:
            return
        names = sorted(
            [f.stem for f in Path(self._vault_path).glob("*.md")],
            key=str.lower,
        )
        self._completer_model.setStringList(names)

    # ── Key handling ─────────────────────────────────────────────────────

    def keyPressEvent(self, event: QKeyEvent):
        popup = self._completer.popup()

        # If completer popup is visible, let it handle navigation keys
        if popup.isVisible():
            if event.key() in (
                Qt.Key.Key_Enter, Qt.Key.Key_Return,
                Qt.Key.Key_Tab, Qt.Key.Key_Backtab,
            ):
                event.ignore()     # completer will fire activated()
                return
            if event.key() == Qt.Key.Key_Escape:
                popup.hide()
                event.accept()
                return

        # Default text editing
        super().keyPressEvent(event)

        # After processing the key, check if we should show autocomplete
        self._maybe_show_completer()

    def _maybe_show_completer(self):
        """Show the autocomplete popup if the cursor sits inside ``[[ … ``."""
        tc = self.textCursor()
        block_text = tc.block().text()
        col = tc.positionInBlock()
        before = block_text[:col]

        # Find the last unclosed [[
        idx = before.rfind("[[")
        if idx == -1:
            self._completer.popup().hide()
            return
        after_bracket = before[idx + 2:]

        # If a closing ]] exists between [[ and the cursor → not inside a link
        if "]]" in after_bracket:
            self._completer.popup().hide()
            return

        prefix = after_bracket  # text typed so far after [[
        self._refresh_note_list()
        self._completer.setCompletionPrefix(prefix)

        if self._completer.completionCount() == 0:
            self._completer.popup().hide()
            return

        # Position popup at the cursor
        cr: QRect = self.cursorRect()
        cr.setWidth(
            max(260, self._completer.popup().sizeHintForColumn(0) + 30)
        )
        self._completer.complete(cr)

    # ── Insertion ────────────────────────────────────────────────────────

    def _insert_completion(self, text: str):
        """Replace the partial text after ``[[`` with *text* + ``]]``."""
        tc = self.textCursor()
        block_text = tc.block().text()
        col = tc.positionInBlock()
        before = block_text[:col]

        idx = before.rfind("[[")
        if idx == -1:
            return

        chars_after_bracket = col - (idx + 2)

        tc = self.textCursor()
        for _ in range(chars_after_bracket):
            tc.deletePreviousChar()
        tc.insertText(f"{text}]]")
        self.setTextCursor(tc)

    # ── Ctrl+Click on wiki-links ─────────────────────────────────────────

    def mousePressEvent(self, event: QMouseEvent):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            cur = self.cursorForPosition(event.pos())
            cur.select(QTextCursor.SelectionType.LineUnderCursor)
            line = cur.selectedText()
            col = self.cursorForPosition(event.pos()).positionInBlock()

            for m in self._LINK_RE.finditer(line):
                if m.start() <= col <= m.end():
                    self.wiki_link_activated.emit(m.group(1).strip())
                    event.accept()
                    return

        super().mousePressEvent(event)
