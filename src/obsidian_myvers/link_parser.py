"""
link_parser.py — Wiki-Link Parser & Graph Builder

Scans all .md files in a vault directory, extracts [[wiki-links]] using regex,
and builds node/edge data structures suitable for Vis.js rendering.

Nodes  = individual .md files (by stem name)
Edges  = directional links from source file → target referenced in [[...]]
"""

import re
from pathlib import Path


class LinkParser:
    """
    Stateless utility class that parses Markdown files for [[wiki-links]]
    and produces graph data (nodes + edges) for the visualisation layer.
    """

    # ── Regex ────────────────────────────────────────────────────────────
    # Matches [[Link Target]] — captures the text between the brackets.
    # Supports display aliases like [[Target|Alias]] by capturing only
    # the part before the pipe (the actual target).
    WIKI_LINK_PATTERN = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]")

    # ── Public API ───────────────────────────────────────────────────────

    @staticmethod
    def extract_links(text: str) -> list[str]:
        """
        Return a list of all wiki-link targets found in *text*.

        Example
        -------
        >>> LinkParser.extract_links("See [[Calculus]] and [[Algebra|alg]]")
        ['Calculus', 'Algebra']
        """
        return [m.strip() for m in LinkParser.WIKI_LINK_PATTERN.findall(text)]

    @staticmethod
    def build_graph(vault_path: str) -> tuple[list[dict], list[dict]]:
        """
        Walk every ``*.md`` file in *vault_path* and return
        ``(nodes, edges)`` lists ready for Vis.js ``DataSet`` consumption.

        Parameters
        ----------
        vault_path : str
            Absolute path to the vault directory.

        Returns
        -------
        nodes : list[dict]
            Each dict has keys ``id``, ``label``, ``title``,
            and optionally ``color`` for phantom (not-yet-created) notes.
        edges : list[dict]
            Each dict has keys ``id``, ``from``, ``to``.
        """
        vault = Path(vault_path)
        nodes: dict[str, dict] = {}
        edges: list[dict] = []
        edge_id = 0

        # ── First pass: register every existing .md file as a node ────
        for md_file in vault.glob("*.md"):
            name = md_file.stem
            nodes[name] = {
                "id": name,
                "label": name,
                "title": name,          # tooltip on hover
            }

        # ── Second pass: read each file, parse links, create edges ────
        for md_file in vault.glob("*.md"):
            source = md_file.stem
            try:
                content = md_file.read_text(encoding="utf-8")
            except Exception:
                continue  # skip unreadable files silently

            for target in LinkParser.extract_links(content):
                # If the target note doesn't exist yet, add a "phantom" node
                # rendered with a muted colour so the user can see it's missing.
                if target not in nodes:
                    nodes[target] = {
                        "id": target,
                        "label": target,
                        "title": f"{target}  (not created yet)",
                        "color": {
                            "background": "#45475a",
                            "border": "#585b70",
                            "highlight": {"background": "#585b70", "border": "#6c7086"},
                            "hover": {"background": "#585b70", "border": "#6c7086"},
                        },
                    }

                edges.append({
                    "id": str(edge_id),
                    "from": source,
                    "to": target,
                })
                edge_id += 1

        return list(nodes.values()), edges
