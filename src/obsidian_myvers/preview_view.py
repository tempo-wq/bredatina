"""
preview_view.py — Markdown + LaTeX Preview Panel

Renders Markdown (via marked.js) and LaTeX equations (via KaTeX)
inside a QWebEngineView.  The template HTML is written to a temp file
so that local ``file://`` references to KaTeX CSS/JS/fonts resolve
correctly.

Usage:
    pv = PreviewView()
    pv.update_content("# Hello\\n\\n$$E = mc^2$$")
"""

import json
import os
import tempfile

from PyQt6.QtCore import QUrl, pyqtSignal
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import QVBoxLayout, QWidget


# ── Paths to locally bundled JS/CSS libraries ───────────────────────────
_LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "lib")

def _file_url(rel: str) -> str:
    """Return a ``file:///`` URL for a path relative to the lib dir."""
    return QUrl.fromLocalFile(os.path.join(_LIB, rel)).toString()


class PreviewView(QWidget):
    """
    Markdown + LaTeX live-preview widget.

    Call :meth:`update_content` with raw Markdown text; the widget
    converts it to styled HTML with rendered math via JavaScript.
    """

    # ── HTML template ────────────────────────────────────────────────────
    _TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<link rel="stylesheet" href="%%KATEX_CSS%%">
<script defer src="%%KATEX_JS%%"></script>
<script defer src="%%AUTO_RENDER_JS%%"></script>
<script defer src="%%MARKED_JS%%"></script>
<style>
  *, *::before, *::after { margin:0; padding:0; box-sizing:border-box; }
  html { font-size: 15px; }
  body {
    background: %%BG%%;
    color: %%FG%%;
    font-family: 'Segoe UI', system-ui, sans-serif;
    padding: 28px 32px;
    line-height: 1.75;
    overflow-y: auto;
  }
  /* ── Headings ──────────────────────────────────────────────────────── */
  h1,h2,h3,h4,h5,h6 { color: #89b4fa; margin: 1.1em 0 0.4em; }
  h1 { font-size: 1.8rem; border-bottom: 1px solid #313244; padding-bottom: .3em; }
  h2 { font-size: 1.45rem; }
  h3 { font-size: 1.2rem; }

  /* ── Links ─────────────────────────────────────────────────────────── */
  a { color: #74c7ec; text-decoration: none; }
  a:hover { text-decoration: underline; }

  /* ── Code ──────────────────────────────────────────────────────────── */
  code {
    background: #313244; color: #f38ba8;
    padding: 2px 7px; border-radius: 5px;
    font-family: 'Consolas', 'Cascadia Code', monospace;
    font-size: 0.92em;
  }
  pre {
    background: #313244; padding: 18px; border-radius: 10px;
    overflow-x: auto; margin: 1em 0;
  }
  pre code { background: none; padding: 0; color: #cdd6f4; }

  /* ── Blockquotes ───────────────────────────────────────────────────── */
  blockquote {
    border-left: 3px solid #7c3aed;
    padding: 4px 16px; margin: 1em 0;
    color: #9399b2; font-style: italic;
    background: rgba(49,50,68,0.4); border-radius: 0 8px 8px 0;
  }

  /* ── Tables ────────────────────────────────────────────────────────── */
  table { border-collapse: collapse; width: 100%; margin: 1em 0; }
  th, td { border: 1px solid #45475a; padding: 10px 14px; text-align: left; }
  th { background: #313244; font-weight: 600; }

  /* ── Misc ──────────────────────────────────────────────────────────── */
  hr { border: none; border-top: 1px solid #45475a; margin: 24px 0; }
  img { max-width: 100%; border-radius: 10px; }
  ul, ol { padding-left: 1.6em; }
  li { margin: 0.25em 0; }

  /* ── KaTeX ─────────────────────────────────────────────────────────── */
  .katex { font-size: 1.08em; }
  .katex-display { overflow-x: auto; overflow-y: hidden; padding: 4px 0; }

  /* ── Scrollbar ─────────────────────────────────────────────────────── */
  ::-webkit-scrollbar { width: 8px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: #313244; border-radius: 4px; }
  ::-webkit-scrollbar-thumb:hover { background: #45475a; }
</style>
</head>
<body>
<div id="content"></div>
<script>
// Wait until all deferred scripts are loaded, then expose renderMarkdown.
window.addEventListener('load', function () {
  window._ready = true;
  if (window._pending) {
    renderMarkdown(window._pending);
    window._pending = null;
  }
});

function renderMarkdown(md) {
  if (!window._ready) { window._pending = md; return; }
  try {
    // Convert Markdown → HTML
    var html = marked.parse(md, { breaks: true, gfm: true });
    document.getElementById('content').innerHTML = html;
    // Render LaTeX maths
    renderMathInElement(document.getElementById('content'), {
      delimiters: [
        { left: '$$', right: '$$', display: true },
        { left: '$',  right: '$',  display: false },
        { left: '\\\\[', right: '\\\\]', display: true },
        { left: '\\\\(', right: '\\\\)', display: false }
      ],
      throwOnError: false
    });
  } catch (e) {
    document.getElementById('content').innerHTML =
      '<p style="color:#f38ba8">Preview error: ' + e.message + '</p>';
  }
}
</script>
</body>
</html>
"""

    _TEMP_PATH = os.path.join(tempfile.gettempdir(), "obsidian_preview.html")

    def __init__(self, bg: str = "#1e1e2e", fg: str = "#cdd6f4", parent=None):
        super().__init__(parent)
        self._bg = bg
        self._fg = fg
        self._page_ready = False
        self._pending: str | None = None
        self._build_ui()

    # ── UI ───────────────────────────────────────────────────────────────

    def _build_ui(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)

        self._view = QWebEngineView()
        self._page = QWebEnginePage(self._view)
        self._view.setPage(self._page)

        self._page.loadFinished.connect(self._on_loaded)

        lay.addWidget(self._view)
        self._write_and_load()

    def _write_and_load(self):
        """Materialise the HTML template to a temp file and load it."""
        html = self._TEMPLATE
        html = html.replace("%%KATEX_CSS%%",     _file_url("katex.min.css"))
        html = html.replace("%%KATEX_JS%%",      _file_url("katex.min.js"))
        html = html.replace("%%AUTO_RENDER_JS%%", _file_url("auto-render.min.js"))
        html = html.replace("%%MARKED_JS%%",     _file_url("marked.min.js"))
        html = html.replace("%%BG%%", self._bg)
        html = html.replace("%%FG%%", self._fg)

        with open(self._TEMP_PATH, "w", encoding="utf-8") as fh:
            fh.write(html)

        self._page_ready = False
        self._view.setUrl(QUrl.fromLocalFile(self._TEMP_PATH))

    def _on_loaded(self, ok: bool):
        self._page_ready = True
        if self._pending is not None:
            self._push(self._pending)
            self._pending = None

    # ── Public API ───────────────────────────────────────────────────────

    def update_content(self, markdown: str):
        """Render *markdown* (with LaTeX) in the preview pane."""
        if self._page_ready:
            self._push(markdown)
        else:
            self._pending = markdown

    def _push(self, md: str):
        escaped = json.dumps(md, ensure_ascii=False)
        self._page.runJavaScript(f"renderMarkdown({escaped})")
