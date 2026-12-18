#!/usr/bin/env python3
"""Diagram layout registry, template discovery, and figure geometry audit.

This module closes two gaps that the declaration-only figure audit left open:

1. Non-data figures (route maps, flow charts, model schematics) had no notion
   of *layout*.  A single fixed pipeline could be reused for every paper and
   still pass.  Here each diagram figure must declare ``diagram_layout`` plus a
   ``layout_rationale``, and the layout is checked against the figure's
   ``argument_role`` (for example, a ``problem_framing`` figure may not be a
   bare pipeline, and a ``solution_convergence`` figure must be a loop).

2. The figure audit only checked that the string ``"clipping"`` appeared in
   ``visual_checks``; it never measured geometry.  The geometry audit below
   renders the paper's figure module and measures real text boxes: canvas
   clipping, text-on-text overlap, cross-panel intrusion (a right panel's
   ylabel sliding into the left panel), legend-over-data, annotation-over-curve
   and axis-label/tick-label collisions.

Template folders are never hard-coded.  ``resolve_template_dirs`` merges, in
priority order: an explicit override, the ``QMP_DIAGRAM_TEMPLATES`` environment
variable, ``STYLE.json`` -> ``diagram_templates``, ``FIGURES.json`` ->
``diagram_templates``, and two defaults (a project-local folder and this
skill's bundled examples).  Any entry may use ``{root}``, ``~`` or environment
variables, so a user can drop their own reference diagrams into a folder and
point the skill at it without editing code.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path
from typing import Any, Iterable


DIAGRAM_KINDS = {"diagram", "flow", "architecture", "roadmap", "framework"}

# Layout family names.  Keep this list small and semantic; each name should
# describe a distinct reading order, not a cosmetic variant.
LAYOUTS = {
    "pipeline": "single linear chain, no branches or feedback",
    "routing-tree": "start -> shared model -> real decision diamonds -> per-branch columns",
    "swimlane": "parallel columns or lanes, one per sub-question/duty",
    "hub-spoke": "one shared core with satellite scenarios",
    "loop": "iterative calibration/validation with an explicit back edge",
    "layered": "bottom-up stack (data/equation/discretization/validation)",
    "hierarchy": "containment or taxonomy, parent-child nesting",
    "matrix": "2x2 or n x m decision grid",
}

# argument_role -> allowed / forbidden layouts.  A missing role means "any
# layout is acceptable", which keeps the gate quiet for data figures that
# happen to be tagged as diagrams.
ROLE_LAYOUT_RULES: dict[str, dict[str, set[str]]] = {
    "problem_framing": {
        "allowed": {"routing-tree", "swimlane", "hub-spoke", "layered", "hierarchy", "matrix"},
        "forbidden": {"pipeline", "loop"},
    },
    "solution_convergence": {
        "allowed": {"loop"},
        "forbidden": {"pipeline", "routing-tree", "swimlane", "hub-spoke", "layered", "hierarchy", "matrix"},
    },
    "model_mechanism": {
        "allowed": {"layered", "hierarchy", "matrix", "pipeline", "hub-spoke"},
        "forbidden": {"swimlane"},
    },
    "data_audit": {
        "allowed": {"pipeline", "swimlane", "layered", "matrix", "routing-tree"},
        "forbidden": {"loop"},
    },
}

TEMPLATE_SUFFIXES = {".png", ".jpg", ".jpeg", ".svg", ".pdf", ".drawio", ".json"}
DEFAULT_TEMPLATE_DIRS = ("figures/diagram_templates",)
ENV_TEMPLATE_DIRS = "QMP_DIAGRAM_TEMPLATES"
SKILL_TEMPLATE_DIR = "assets/diagram/templates"

MIN_RATIONALE_CHARS = 12
MAX_LABEL_CHARS_PER_LINE = 12
MAX_LABEL_LINES = 2


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, (list, tuple)):
        return [str(item) for item in value if str(item).strip()]
    return []


def _expand_path(raw: str, root: Path) -> Path:
    text = str(raw).strip().replace("{root}", str(root))
    text = os.path.expandvars(os.path.expanduser(text))
    path = Path(text)
    if not path.is_absolute():
        path = root / path
    return path


def _template_files(directory: Path) -> list[str]:
    if not directory.is_dir():
        return []
    return sorted(
        item.name
        for item in directory.iterdir()
        if item.is_file() and item.suffix.lower() in TEMPLATE_SUFFIXES
    )


def _read_index(directory: Path) -> list[dict[str, str]]:
    """Optional ``templates.json`` index: {"templates": [{layout, file, note}]}."""
    index = directory / "templates.json"
    if not index.is_file():
        return []
    try:
        data = json.loads(index.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return []
    records = data.get("templates") if isinstance(data, dict) else data
    if not isinstance(records, list):
        return []
    cleaned: list[dict[str, str]] = []
    for item in records:
        if isinstance(item, dict) and item.get("file"):
            cleaned.append({str(k): str(v) for k, v in item.items()})
    return cleaned


def resolve_template_dirs(
    root: Path,
    *,
    style: dict[str, Any] | None = None,
    manifest: dict[str, Any] | None = None,
    override: Iterable[str] | None = None,
    skill_root: Path | None = None,
) -> list[dict[str, Any]]:
    """Return every template directory with its source, existence and files.

    Resolution order (first occurrence of a path wins):
    override -> env -> STYLE.diagram_templates -> FIGURES.diagram_templates
    -> {root}/figures/diagram_templates -> <skill>/assets/diagram/templates
    """
    root = root.resolve()
    skill_root = (skill_root or Path(__file__).resolve().parents[1]).resolve()
    candidates: list[tuple[str, str]] = []
    for value in _as_list(override):
        candidates.append(("override", value))
    for value in os.environ.get(ENV_TEMPLATE_DIRS, "").split(os.pathsep):
        if value.strip():
            candidates.append(("env", value))
    for value in _as_list((style or {}).get("diagram_templates")):
        candidates.append(("style", value))
    for value in _as_list((manifest or {}).get("diagram_templates")):
        candidates.append(("manifest", value))
    for value in DEFAULT_TEMPLATE_DIRS:
        candidates.append(("default", value))
    candidates.append(("bundled", str(skill_root / SKILL_TEMPLATE_DIR)))

    seen: set[str] = set()
    resolved: list[dict[str, Any]] = []
    for source, raw in candidates:
        path = _expand_path(raw, root)
        key = str(path).lower()
        if key in seen:
            continue
        seen.add(key)
        resolved.append(
            {
                "path": str(path),
                "source": source,
                "exists": path.is_dir(),
                "templates": _template_files(path),
                "index": _read_index(path),
            }
        )
    return resolved


def available_templates(dirs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Flatten indexed templates across directories, inferring layout from name."""
    flat: list[dict[str, Any]] = []
    for entry in dirs:
        for record in entry.get("index", []):
            flat.append(
                {
                    "layout": str(record.get("layout") or infer_layout(record.get("file", "")) or ""),
                    "file": record["file"],
                    "dir": entry["path"],
                    "note": record.get("note", ""),
                }
            )
        indexed = {str(record.get("file", "")).lower() for record in entry.get("index", [])}
        for name in entry.get("templates", []):
            if name.lower() in indexed or name.lower() == "templates.json":
                continue
            flat.append(
                {
                    "layout": infer_layout(name) or "",
                    "file": name,
                    "dir": entry["path"],
                    "note": "",
                }
            )
    return flat


def infer_layout(filename: str) -> str | None:
    """Infer a layout from a template filename token (``hub-spoke__x.png``)."""
    stem = Path(filename).stem.lower()
    tokens = [token for token in stem.replace("-", "_").split("_") if token]
    joined = "_".join(tokens)
    for layout in sorted(LAYOUTS, key=len, reverse=True):
        key = layout.replace("-", "_")
        if key in joined or key in stem:
            return layout
    return None


def validate_layout_record(
    layout: str,
    argument_role: str,
    rationale: str,
    *,
    strict: bool = True,
) -> list[str]:
    """Check one diagram figure's layout against its argument role."""
    problems: list[str] = []
    layout = str(layout or "").strip().lower()
    role = str(argument_role or "").strip().lower()
    if layout not in LAYOUTS:
        problems.append(
            f"diagram_layout must be one of {sorted(LAYOUTS)}; got {layout or '<missing>'}"
        )
        return problems
    if len(str(rationale or "").strip()) < MIN_RATIONALE_CHARS:
        problems.append(
            f"diagram '{layout}' needs a layout_rationale of at least "
            f"{MIN_RATIONALE_CHARS} characters explaining why this topology fits the argument"
        )
    rule = ROLE_LAYOUT_RULES.get(role)
    if rule:
        if layout in rule.get("forbidden", set()):
            problems.append(
                f"layout '{layout}' is not allowed for argument_role '{role}'; "
                f"use one of {sorted(rule.get('allowed', set()))}"
            )
        elif rule.get("allowed") and layout not in rule["allowed"]:
            problems.append(
                f"layout '{layout}' does not fit argument_role '{role}'; "
                f"use one of {sorted(rule['allowed'])}"
            )
    return problems


def validate_manifest_diagrams(
    manifest: dict[str, Any],
    *,
    style: dict[str, Any] | None = None,
    root: Path | None = None,
) -> dict[str, Any]:
    """Validate diagram layouts in a FIGURES.json manifest."""
    problems: list[str] = []
    warnings: list[str] = []
    diagrams: list[dict[str, str]] = []
    figures = manifest.get("figures") if isinstance(manifest, dict) else None
    if not isinstance(figures, list):
        return {"problems": ["manifest has no figures list"], "warnings": [], "diagrams": [], "layouts": []}
    for index, item in enumerate(figures):
        if not isinstance(item, dict):
            continue
        kind = str(item.get("kind", "")).lower()
        chart_type = str(item.get("chart_type", "")).lower()
        if kind not in DIAGRAM_KINDS and chart_type not in {"flow", "architecture"}:
            continue
        figure_id = str(item.get("id") or f"figure[{index}]")
        layout = str(item.get("diagram_layout", "")).strip().lower()
        role = str(item.get("argument_role", "")).strip().lower()
        rationale = str(item.get("layout_rationale", "")).strip()
        problems.extend(f"{figure_id}: {msg}" for msg in validate_layout_record(layout, role, rationale))
        diagrams.append({"id": figure_id, "layout": layout, "argument_role": role})
    layouts = [entry["layout"] for entry in diagrams if entry["layout"]]
    if len(diagrams) >= 2 and len(set(layouts)) <= 1:
        problems.append(
            "all diagram figures reuse the same layout "
            f"'{layouts[0] if layouts else '<missing>'}'; vary the topology "
            "(for example routing-tree + swimlane, or hub-spoke + loop)"
        )
    if root is not None:
        dirs = resolve_template_dirs(root, style=style, manifest=manifest)
        if not any(entry["exists"] for entry in dirs):
            warnings.append(
                "no diagram template directory exists; create figures/diagram_templates "
                "and drop reference charts there (optional but recommended)"
            )
        for entry in dirs:
            if entry["source"] in {"style", "manifest", "override", "env"} and not entry["exists"]:
                warnings.append(f"configured template directory is missing: {entry['path']}")
    return {"problems": problems, "warnings": warnings, "diagrams": diagrams, "layouts": sorted(set(layouts))}


def check_diagram_spec(spec: dict[str, Any]) -> list[str]:
    """Structural checks for an optional ``figures/diagram_specs/<id>.json``.

    Shape:
        {"id": "...", "layout": "routing-tree",
         "nodes": [{"id": "n1", "kind": "start|process|decision|end", "label": "..."}],
         "edges": [["n1", "n2"], ...]}
    """
    problems: list[str] = []
    nodes = spec.get("nodes")
    edges = spec.get("edges")
    layout = str(spec.get("layout", "")).strip().lower()
    if not isinstance(nodes, list) or not nodes:
        return ["diagram spec has no nodes"]
    if not isinstance(edges, list):
        edges = []
    ids: list[str] = []
    kinds: dict[str, str] = {}
    labels: dict[str, str] = {}
    for node in nodes:
        if not isinstance(node, dict) or not node.get("id"):
            problems.append("every node needs an id")
            continue
        node_id = str(node["id"])
        if node_id in kinds:
            problems.append(f"duplicate node id {node_id}")
            continue
        ids.append(node_id)
        kinds[node_id] = str(node.get("kind", "process")).lower()
        labels[node_id] = str(node.get("label", ""))
        lines = labels[node_id].splitlines() or [""]
        if len(lines) > MAX_LABEL_LINES:
            problems.append(f"{node_id}: label has {len(lines)} lines (max {MAX_LABEL_LINES})")
        for line in lines:
            if len(line.strip()) > MAX_LABEL_CHARS_PER_LINE:
                problems.append(
                    f"{node_id}: label line '{line.strip()[:16]}...' exceeds "
                    f"{MAX_LABEL_CHARS_PER_LINE} characters"
                )
    out_deg = {node_id: 0 for node_id in ids}
    in_deg = {node_id: 0 for node_id in ids}
    adjacency: dict[str, list[str]] = {node_id: [] for node_id in ids}
    for edge in edges:
        if isinstance(edge, dict):
            src, dst = str(edge.get("from", "")), str(edge.get("to", ""))
        elif isinstance(edge, (list, tuple)) and len(edge) == 2:
            src, dst = str(edge[0]), str(edge[1])
        else:
            problems.append(f"edge {edge!r} is not a pair")
            continue
        if src not in kinds or dst not in kinds:
            problems.append(f"edge {src}->{dst} references a missing node")
            continue
        out_deg[src] += 1
        in_deg[dst] += 1
        adjacency[src].append(dst)
    for node_id in ids:
        kind = kinds[node_id]
        if kind != "start" and in_deg[node_id] == 0:
            problems.append(f"{node_id}: no incoming edge (dangling branch)")
        if kind != "end" and out_deg[node_id] == 0:
            problems.append(f"{node_id}: no outgoing edge (flow stops here)")
        if kind == "decision" and out_deg[node_id] < 2:
            problems.append(f"{node_id}: decision has {out_deg[node_id]} exit(s); a real branch needs at least two")
    starts = [node_id for node_id in ids if kinds[node_id] == "start"]
    ends = [node_id for node_id in ids if kinds[node_id] == "end"]
    if not starts:
        problems.append("no start node")
    if not ends:
        problems.append("no end node")
    if starts:
        reachable = {starts[0]}
        stack = [starts[0]]
        while stack:
            current = stack.pop()
            for nxt in adjacency.get(current, []):
                if nxt not in reachable:
                    reachable.add(nxt)
                    stack.append(nxt)
        unreachable = [node_id for node_id in ids if node_id not in reachable]
        if unreachable:
            problems.append(f"unreachable from start: {unreachable}")
    has_cycle = _has_cycle(ids, adjacency)
    if has_cycle and layout and layout != "loop":
        problems.append(f"layout '{layout}' contains a cycle; only 'loop' may have a back edge")
    if layout == "loop" and not has_cycle:
        problems.append("layout 'loop' must contain an explicit back edge")
    return problems


def _has_cycle(ids: list[str], adjacency: dict[str, list[str]]) -> bool:
    state: dict[str, int] = {node_id: 0 for node_id in ids}

    def visit(node_id: str) -> bool:
        state[node_id] = 1
        for nxt in adjacency.get(node_id, []):
            if state.get(nxt, 0) == 1:
                return True
            if state.get(nxt, 0) == 0 and visit(nxt):
                return True
        state[node_id] = 2
        return False

    return any(state[node_id] == 0 and visit(node_id) for node_id in ids)


# --------------------------------------------------------------------------
# Geometry audit for matplotlib figures
# --------------------------------------------------------------------------


def _bbox(obj, renderer):
    try:
        return obj.get_window_extent(renderer)
    except Exception:
        return None


def _text_items(fig):
    items = []
    for owner, ax in enumerate(fig.axes):
        for attr, obj in (("title", ax.title), ("xlabel", ax.xaxis.label), ("ylabel", ax.yaxis.label)):
            if obj.get_text().strip():
                items.append((f"panel{owner}.{attr}", obj, owner, "label"))
        for txt in ax.texts:
            if txt.get_text().strip():
                items.append((f"panel{owner}.text:{txt.get_text()[:16]}", txt, owner, "text"))
        legend = ax.get_legend()
        if legend is not None:
            items.append((f"panel{owner}.legend", legend, owner, "legend"))
    for txt in fig.texts:
        if txt.get_text().strip():
            items.append((f"fig.text:{txt.get_text()[:16]}", txt, None, "text"))
    return items


def _line_vertices(ax):
    import numpy as np

    clouds = []
    for line in ax.get_lines():
        xy = ax.transData.transform(np.asarray(line.get_xydata(), dtype=float))
        clouds.append(xy)
    for patch in ax.patches:
        try:
            path = patch.get_path()
            xy = patch.get_transform().transform(path.vertices)
        except Exception:
            continue
        if len(xy) > 1:
            clouds.append(xy)
    return clouds


def _poly_hits_rect(xy, rect) -> bool:
    import numpy as np

    if rect is None or len(xy) == 0:
        return False
    x0, y0, x1, y1 = rect.x0, rect.y0, rect.x1, rect.y1
    inside = (xy[:, 0] >= x0) & (xy[:, 0] <= x1) & (xy[:, 1] >= y0) & (xy[:, 1] <= y1)
    if bool(np.any(inside)):
        return True
    for (ax_, ay_), (bx_, by_) in zip(xy[:-1], xy[1:]):
        for t in (0.25, 0.5, 0.75):
            x = ax_ + (bx_ - ax_) * t
            y = ay_ + (by_ - ay_) * t
            if x0 <= x <= x1 and y0 <= y <= y1:
                return True
    return False


def audit_figure(fig, name: str) -> list[dict[str, str]]:
    """Measure one matplotlib figure and return issue dicts."""
    import matplotlib

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    width, height = fig.canvas.get_width_height()
    if str(matplotlib.rcParams.get("savefig.bbox", "")).lower() == "tight":
        tight = fig.get_tightbbox(renderer)
        dpi = fig.dpi
        frame = (tight.x0 * dpi, tight.y0 * dpi, tight.x1 * dpi, tight.y1 * dpi)
    else:
        frame = (0.0, 0.0, float(width), float(height))
    issues: list[dict[str, str]] = []

    def add(severity: str, code: str, message: str) -> None:
        issues.append({"severity": severity, "code": code, "figure": name, "message": message})

    measured = []
    for label, obj, owner, kind in _text_items(fig):
        box = _bbox(obj, renderer)
        if box is not None and box.width > 0 and box.height > 0:
            measured.append((label, box, owner, kind))

    for label, box, _owner, _kind in measured:
        over = (
            max(0.0, frame[0] - box.x0)
            + max(0.0, frame[1] - box.y0)
            + max(0.0, box.x1 - frame[2])
            + max(0.0, box.y1 - frame[3])
        )
        if over > 0.5:
            add("error", "CLIP", f"{label}: text extends {over:.0f}px outside the canvas")

    for i in range(len(measured)):
        for j in range(i + 1, len(measured)):
            a, b = measured[i][1], measured[j][1]
            ix = max(0.0, min(a.x1, b.x1) - max(a.x0, b.x0))
            iy = max(0.0, min(a.y1, b.y1) - max(a.y0, b.y0))
            if ix <= 2 or iy <= 2:
                continue
            ratio = (ix * iy) / max(1.0, min(a.width * a.height, b.width * b.height))
            if ratio > 0.30:
                add("error", "TEXT_OVERLAP", f"{measured[i][0]} / {measured[j][0]}: {ratio:.0%} overlap")
            elif ratio > 0.10:
                add("warning", "TEXT_OVERLAP", f"{measured[i][0]} / {measured[j][0]}: {ratio:.0%} overlap")

    for idx, ax in enumerate(fig.axes):
        for label, box, owner, kind in measured:
            if owner is None:
                continue
            own = ax.bbox if owner == idx else None
            if own is None:
                continue
            inside_own = own.x0 <= box.x0 and box.x1 <= own.x1 and own.y0 <= box.y0 and box.y1 <= own.y1
            if inside_own:
                continue
            for jdx, other in enumerate(fig.axes):
                if jdx == idx:
                    continue
                o = other.bbox
                ix = max(0.0, min(box.x1, o.x1) - max(box.x0, o.x0))
                iy = max(0.0, min(box.y1, o.y1) - max(box.y0, o.y0))
                if ix > 2 and iy > 2:
                    share = (ix * iy) / max(1.0, box.width * box.height)
                    if share > 0.15:
                        add(
                            "error",
                            "CROSS_PANEL",
                            f"{label} intrudes panel{jdx} by {share:.0%} (move the label or widen the panel gap)",
                        )

    for idx, ax in enumerate(fig.axes):
        _audit_axis_label_crowding(ax, idx, add)
        verts = _line_vertices(ax)
        legend = ax.get_legend()
        if legend is not None:
            lb = legend.get_window_extent(renderer)
            hits = sum(1 for xy in verts if _poly_hits_rect(xy, lb))
            if hits:
                add("error", "LEGEND_OVER_DATA", f"panel {idx}: {hits} curve(s) pass under the legend")
        for txt in ax.texts:
            if not txt.get_text().strip():
                continue
            tb = txt.get_window_extent(renderer)
            hits = sum(1 for xy in verts if _poly_hits_rect(xy, tb))
            if hits:
                add("warning", "TEXT_OVER_CURVE", f"'{txt.get_text()[:14]}' panel {idx}: {hits} curve(s) cross it")
    return issues


def _audit_axis_label_crowding(ax, idx: int, add) -> None:
    """Flag an axis label that touches its own tick labels.

    The generic text-overlap test skips tick labels on purpose (they are laid
    out by matplotlib).  But a ylabel with almost no padding is a real defect
    that a reviewer sees as "the label is on top of the numbers".
    """
    try:
        renderer = ax.figure.canvas.get_renderer()
    except Exception:
        return
    pairs = (
        ("ylabel", ax.yaxis.label, ax.get_yticklabels()),
        ("xlabel", ax.xaxis.label, ax.get_xticklabels()),
    )
    for name, label, ticks in pairs:
        if not label.get_text().strip():
            continue
        lb = label.get_window_extent(renderer)
        gaps = []
        for tick in ticks:
            if not tick.get_text().strip():
                continue
            tb = tick.get_window_extent(renderer)
            if name == "ylabel":
                vertical = min(lb.y1, tb.y1) - max(lb.y0, tb.y0)
                if vertical <= 0:
                    continue
                gap = tb.x0 - lb.x1
            else:
                horizontal = min(lb.x1, tb.x1) - max(lb.x0, tb.x0)
                if horizontal <= 0:
                    continue
                gap = tb.y0 - lb.y1
            gaps.append(gap)
        if not gaps:
            continue
        smallest = min(gaps)
        if smallest < 0.5:
            add(
                "error",
                "TICK_LABEL_TOUCH",
                f"panel {idx}: {name} touches its tick labels (gap {smallest:.1f}px); "
                "increase labelpad or use constrained_layout",
            )
        elif smallest < 1.5:
            add(
                "warning",
                "TICK_LABEL_CROWD",
                f"panel {idx}: {name} nearly touches its tick labels (gap {smallest:.1f}px)",
            )


def geometry_audit(root: Path, entry: str | None = None) -> dict[str, Any]:
    """Import a figure module, hook its save(), and audit every rendered figure."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    root = root.resolve()
    entry_path = Path(entry) if entry else root / "code" / "make_figures.py"
    if not entry_path.is_absolute():
        entry_path = root / entry_path
    if not entry_path.is_file():
        return {"entry": str(entry_path), "error": "figure entry not found", "figures": {}, "issues": []}
    sys.path.insert(0, str(entry_path.parent))
    sys.path.insert(0, str(root))
    spec = importlib.util.spec_from_file_location("qmp_figure_entry", entry_path)
    if spec is None or spec.loader is None:
        return {"entry": str(entry_path), "error": "cannot import figure entry", "figures": {}, "issues": []}
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    report: dict[str, list[dict[str, str]]] = {}

    def hook(fig, name):
        report[str(name)] = audit_figure(fig, str(name))
        plt.close(fig)

    original = getattr(module, "save", None)
    module.save = hook
    try:
        if callable(getattr(module, "main", None)):
            module.main()
        elif callable(getattr(module, "run", None)):
            module.run()
        else:
            for attr in sorted(dir(module)):
                func = getattr(module, attr)
                if attr.startswith("fig_") and callable(func):
                    try:
                        func()
                    except TypeError:
                        continue
    finally:
        if original is not None:
            module.save = original
    issues = [issue for items in report.values() for issue in items]
    return {"entry": str(entry_path), "figures": report, "issues": issues}


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    p_templates = sub.add_parser("templates", help="list resolved diagram template directories")
    p_templates.add_argument("--root", default=".")
    p_templates.add_argument("--dir", dest="dirs", action="append", default=[], help="extra template directory")
    p_templates.add_argument("--json", action="store_true")

    p_manifest = sub.add_parser("audit-manifest", help="validate diagram layouts in FIGURES.json")
    p_manifest.add_argument("--root", default=".")
    p_manifest.add_argument("--json", action="store_true")

    p_spec = sub.add_parser("check-spec", help="check one diagram spec file")
    p_spec.add_argument("spec")
    p_spec.add_argument("--json", action="store_true")

    p_geom = sub.add_parser("geometry", help="measure rendered figure geometry")
    p_geom.add_argument("--root", default=".")
    p_geom.add_argument("--entry", default=None)
    p_geom.add_argument("--strict", action="store_true")
    p_geom.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    if args.command == "templates":
        root = Path(args.root).resolve()
        style = _load_json(root / "figures" / "STYLE.json")
        manifest = _load_json(root / "figures" / "FIGURES.json")
        dirs = resolve_template_dirs(root, style=style, manifest=manifest, override=args.dirs)
        flat = available_templates(dirs)
        payload = {"directories": dirs, "templates": flat}
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            for entry in dirs:
                flag = "ok" if entry["exists"] else "missing"
                print(f"[{flag}] {entry['source']:<9} {entry['path']} ({len(entry['templates'])} files)")
            print(f"{len(flat)} template(s) available")
        return 0
    if args.command == "audit-manifest":
        root = Path(args.root).resolve()
        manifest = _load_json(root / "figures" / "FIGURES.json")
        style = _load_json(root / "figures" / "STYLE.json")
        result = validate_manifest_diagrams(manifest, style=style, root=root)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            for problem in result["problems"]:
                print("PROBLEM", problem)
            for warning in result["warnings"]:
                print("WARN", warning)
            print(f"{len(result['diagrams'])} diagram figure(s), layouts={result['layouts']}")
        return 1 if result["problems"] else 0
    if args.command == "check-spec":
        spec = _load_json(Path(args.spec))
        problems = check_diagram_spec(spec if isinstance(spec, dict) else {})
        if args.json:
            print(json.dumps({"problems": problems}, ensure_ascii=False, indent=2))
        else:
            for problem in problems:
                print("PROBLEM", problem)
            print("ok" if not problems else f"{len(problems)} problem(s)")
        return 1 if problems else 0
    if args.command == "geometry":
        result = geometry_audit(Path(args.root), args.entry)
        errors = [item for item in result["issues"] if item["severity"] == "error"]
        warnings = [item for item in result["issues"] if item["severity"] == "warning"]
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            for item in result["issues"]:
                print(item["severity"].upper(), item["figure"], item["code"], item["message"])
            print(f"{len(result['figures'])} figure(s): {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1 if (args.strict and errors) or result.get("error") else 0
    return 2


def _load_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


if __name__ == "__main__":
    raise SystemExit(main())
