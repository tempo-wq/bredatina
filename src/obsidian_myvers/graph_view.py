"""
graph_view.py — Interactive Graph Visualisation with 2D / 3D Toggle

2D mode  → Vis.js force-directed graph (unchanged from v1).
3D mode  → 3d-force-graph (Three.js) for a "beauty overview" mode.

Both modes use the same node/edge data and the same
``console.log("NODE_CLICK:<id>")`` bridge for node-click events.
"""

import json
import os
import tempfile

from PyQt6.QtCore import Qt, QUrl, pyqtSignal
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


# ── Paths to locally bundled JS libraries ────────────────────────────────
_APP_DIR = os.path.dirname(os.path.abspath(__file__))
_VIS_JS  = os.path.join(_APP_DIR, "assets", "vis-network.min.js")
_3D_JS   = os.path.join(_APP_DIR, "assets", "3d-force-graph.min.js")


# ═══════════════════════════════════════════════════════════════════════════
#  Custom page — intercepts console.log for node clicks
# ═══════════════════════════════════════════════════════════════════════════

class _GraphPage(QWebEnginePage):
    node_clicked = pyqtSignal(str)

    def javaScriptConsoleMessage(self, level, msg, line, src):
        if msg.startswith("NODE_CLICK:"):
            self.node_clicked.emit(msg[len("NODE_CLICK:"):])


# ═══════════════════════════════════════════════════════════════════════════
#  Graph View Widget
# ═══════════════════════════════════════════════════════════════════════════

class GraphView(QWidget):
    """
    Force-directed graph with a 2D ↔ 3D toggle.

    Signals
    -------
    node_clicked(str)
        Fired when the user clicks a graph node.
    """

    node_clicked = pyqtSignal(str)

    # ── 2D HTML (Vis.js) — kept EXACTLY as the original ──────────────────
    _HTML_2D = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<script src="%%VIS_JS%%"></script>
<style>
  *,*::before,*::after{margin:0;padding:0;box-sizing:border-box}
  body{background:%%BG%%;overflow:hidden;font-family:'Segoe UI',system-ui,sans-serif}
  #container{width:100vw;height:100vh}
  .badge{position:fixed;top:12px;left:16px;color:#6c7086;font-size:10px;font-weight:700;
         letter-spacing:2px;text-transform:uppercase;pointer-events:none;z-index:5}
  .stats{position:fixed;bottom:10px;right:16px;color:#45475a;font-size:10px;
         pointer-events:none;z-index:5}
</style>
</head>
<body>
<div class="badge">Graph View · 2D</div>
<div class="stats" id="stats"></div>
<div id="container"></div>
<script>
var nodes=new vis.DataSet(%%NODES%%);
var edges=new vis.DataSet(%%EDGES%%);
var options={
  nodes:{shape:'dot',size:20,color:{background:'#7c3aed',border:'#a78bfa',
    highlight:{background:'#8b5cf6',border:'#c4b5fd'},
    hover:{background:'#8b5cf6',border:'#c4b5fd'}},
    font:{color:'#bac2de',size:13,face:'Segoe UI,system-ui,sans-serif',
          strokeWidth:4,strokeColor:'%%BG%%'},
    borderWidth:2,shadow:{enabled:true,color:'rgba(124,58,237,0.25)',size:12}},
  edges:{color:{color:'#45475a',highlight:'#a78bfa',hover:'#585b70',opacity:0.7},
    width:1.5,smooth:{type:'continuous',roundness:0.5},
    arrows:{to:{enabled:true,scaleFactor:0.5}}},
  physics:{solver:'forceAtlas2Based',forceAtlas2Based:{gravitationalConstant:-45,
    centralGravity:0.006,springLength:160,springConstant:0.09,damping:0.42},
    maxVelocity:50,timestep:0.35,stabilization:{enabled:true,iterations:200}},
  interaction:{hover:true,tooltipDelay:200,zoomView:true,dragView:true,dragNodes:true}
};
var network=new vis.Network(document.getElementById('container'),
                            {nodes:nodes,edges:edges},options);
document.getElementById('stats').textContent=
  nodes.length+' nodes  ·  '+edges.length+' edges';
network.on('click',function(p){if(p.nodes.length>0)console.log('NODE_CLICK:'+p.nodes[0])});
network.on('doubleClick',function(p){if(p.nodes.length>0)
  network.focus(p.nodes[0],{scale:1.8,animation:{duration:400,easingFunction:'easeInOutQuad'}})});
function updateGraph(n,e){nodes.clear();edges.clear();nodes.add(n);edges.add(e);
  document.getElementById('stats').textContent=n.length+' nodes  ·  '+e.length+' edges'}
</script>
</body></html>
"""

    # ── 3D HTML (3d-force-graph) ─────────────────────────────────────────
    _HTML_3D = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<script src="%%3D_JS%%"></script>
<style>
  *{margin:0;padding:0;box-sizing:border-box}
  body{background:%%BG%%;overflow:hidden;font-family:'Segoe UI',sans-serif}
  #container{width:100vw;height:100vh}
  .badge{position:fixed;top:12px;left:16px;color:#6c7086;font-size:10px;font-weight:700;
         letter-spacing:2px;text-transform:uppercase;pointer-events:none;z-index:5}
  .stats{position:fixed;bottom:10px;right:16px;color:#45475a;font-size:10px;
         pointer-events:none;z-index:5}
</style>
</head>
<body>
<div class="badge">Graph View · 3D</div>
<div class="stats" id="stats"></div>
<div id="container"></div>
<script>
var rawNodes=%%NODES%%;
var rawEdges=%%EDGES%%;
// 3d-force-graph uses {source, target} instead of {from, to}
var links=rawEdges.map(function(e){return{source:e.from,target:e.to}});
document.getElementById('stats').textContent=
  rawNodes.length+' nodes  ·  '+links.length+' edges';
var graph=ForceGraph3D()(document.getElementById('container'))
  .graphData({nodes:rawNodes,links:links})
  .nodeId('id')
  .nodeLabel('label')
  .nodeColor(function(n){return n.color&&n.color.background?n.color.background:'#7c3aed'})
  .nodeOpacity(0.92)
  .nodeResolution(20)
  .linkColor(function(){return 'rgba(88,91,112,0.6)'})
  .linkWidth(1.2)
  .linkDirectionalArrowLength(4)
  .linkDirectionalArrowRelPos(1)
  .backgroundColor('%%BG%%')
  .width(window.innerWidth)
  .height(window.innerHeight)
  .onNodeClick(function(n){console.log('NODE_CLICK:'+n.id)});
window.addEventListener('resize',function(){
  graph.width(window.innerWidth).height(window.innerHeight)});
</script>
</body></html>
"""

    _TEMP = os.path.join(tempfile.gettempdir(), "obsidian_myvers_graph.html")

    # ── Construction ─────────────────────────────────────────────────────

    def __init__(self, graph_bg: str = "#11111b", parent=None):
        super().__init__(parent)
        self._bg = graph_bg
        self._mode = "2d"
        self._nodes: list[dict] = []
        self._edges: list[dict] = []
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Toggle bar ───────────────────────────────────────────────────
        bar = QWidget()
        bar.setFixedHeight(36)
        bar.setStyleSheet("background: #181825; border-bottom: 1px solid #313244;")
        bar_lay = QHBoxLayout(bar)
        bar_lay.setContentsMargins(12, 4, 12, 4)
        bar_lay.setSpacing(0)

        self._btn_2d = QPushButton("2D")
        self._btn_3d = QPushButton("3D")

        for btn in (self._btn_2d, self._btn_3d):
            btn.setFixedSize(48, 26)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self._btn_2d.clicked.connect(lambda: self._set_mode("2d"))
        self._btn_3d.clicked.connect(lambda: self._set_mode("3d"))
        self._update_toggle_style()

        bar_lay.addWidget(self._btn_2d)
        bar_lay.addWidget(self._btn_3d)
        bar_lay.addStretch()
        root.addWidget(bar)

        # ── WebView ──────────────────────────────────────────────────────
        self._view = QWebEngineView()
        self._page = _GraphPage(self._view)
        self._page.node_clicked.connect(self.node_clicked.emit)
        self._view.setPage(self._page)
        root.addWidget(self._view)

        self.update_graph([], [])

    def _update_toggle_style(self):
        active = """
            QPushButton {
                background: #7c3aed; color: #ffffff; border: none;
                border-radius: 6px; font-size: 11px; font-weight: 700;
            }
        """
        inactive = """
            QPushButton {
                background: #313244; color: #6c7086; border: none;
                border-radius: 6px; font-size: 11px; font-weight: 700;
            }
            QPushButton:hover { background: #45475a; color: #cdd6f4; }
        """
        self._btn_2d.setStyleSheet(active if self._mode == "2d" else inactive)
        self._btn_3d.setStyleSheet(active if self._mode == "3d" else inactive)

    def _set_mode(self, mode: str):
        if mode == self._mode:
            return
        self._mode = mode
        self._update_toggle_style()
        self._render()

    # ── Public API ───────────────────────────────────────────────────────

    def update_graph(self, nodes: list[dict], edges: list[dict]):
        self._nodes = nodes
        self._edges = edges
        self._render()

    def _render(self):
        if self._mode == "2d":
            html = self._HTML_2D
            html = html.replace("%%VIS_JS%%",
                                QUrl.fromLocalFile(_VIS_JS).toString())
        else:
            html = self._HTML_3D
            html = html.replace("%%3D_JS%%",
                                QUrl.fromLocalFile(_3D_JS).toString())

        html = html.replace("%%BG%%", self._bg)
        html = html.replace("%%NODES%%", json.dumps(self._nodes, ensure_ascii=False))
        html = html.replace("%%EDGES%%", json.dumps(self._edges, ensure_ascii=False))

        with open(self._TEMP, "w", encoding="utf-8") as fh:
            fh.write(html)
        self._view.setUrl(QUrl.fromLocalFile(self._TEMP))

    def refresh_graph_js(self, nodes: list[dict], edges: list[dict]):
        """Incremental JS update (2D only)."""
        if self._mode != "2d":
            self.update_graph(nodes, edges)
            return
        self._nodes, self._edges = nodes, edges
        js = (f"if(typeof updateGraph==='function')"
              f"updateGraph({json.dumps(nodes, ensure_ascii=False)},"
              f"{json.dumps(edges, ensure_ascii=False)});")
        self._page.runJavaScript(js)
