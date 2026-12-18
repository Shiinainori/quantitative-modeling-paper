#!/usr/bin/env python3
"""Initialize and audit print-safe competition figure styling."""

from __future__ import annotations

import argparse
import copy
import json
import re
from itertools import combinations
from pathlib import Path
from typing import Any

from common import load_json, read_text, utc_now, write_json_atomic
from diagram_kit import validate_layout_record


PALETTE_PRESETS: dict[str, dict[str, str]] = {
    "competition-safe": {
        "ink": "#111827",
        "blue": "#0072B2",
        "teal": "#009E73",
        "vermilion": "#D55E00",
        "purple": "#6A3D9A",
        "gray": "#6B7280",
    },
    # The legacy source system's elegant palette, adjusted only where needed to keep semantic ink
    # at >=3:1 contrast on white. Filled areas may still use lighter tints.
    "elegant-print": {
        "ink": "#111827",
        "blue": "#4A86A6",
        "orange": "#C76A2C",
        "mint": "#4A9F7E",
        "purple": "#75629F",
        "rose": "#A75A69",
    },
    "okabe-ito-print": {
        "ink": "#111827",
        "blue": "#0072B2",
        "orange": "#D55E00",
        "green": "#009E73",
        "pink": "#CC79A7",
        "gray": "#5B5B5B",
    },
    "tol-muted-print": {
        "ink": "#111827",
        "blue": "#4477AA",
        "rose": "#B24F64",
        "green": "#228833",
        "olive": "#7B5D00",
        "teal": "#4F7F8F",
    },
    "journal-print": {
        "ink": "#111827",
        "blue": "#3F7F9F",
        "coral": "#B86653",
        "mint": "#4A9478",
        "gray": "#6B7280",
        "purple": "#75629F",
    },
    "morandi-print": {
        "ink": "#111827",
        "slate": "#53646E",
        "clay": "#A25E3E",
        "sage": "#6F7F52",
        "brown": "#7E5A50",
        "mauve": "#7D5A86",
    },
}

DIAGRAM_STYLES: dict[str, dict[str, str]] = {
    "mono": {"name": "mono", "accent": "#111827", "tint": "#F3F4F6"},
    "plain": {"name": "plain", "accent": "#A37043", "tint": "#F7F2ED"},
    "modern": {"name": "modern", "accent": "#435CA3", "tint": "#EDF0F7"},
}


DEFAULT_STYLE: dict[str, Any] = {
    "schema_version": 1,
    "profile": "competition-safe",
    "authority": "fallback",
    "background": "#FFFFFF",
    "text": "#111827",
    "palette": copy.deepcopy(PALETTE_PRESETS["competition-safe"]),
    "rules": {
        "print_requires_color_redundancy": True,
        "allow_gradients": False,
        "allow_rainbow_colormaps": False,
        "allow_3d": False,
        "allow_shadows": False,
        "min_text_contrast": 4.5,
        "min_graphic_contrast": 3.0,
        "min_palette_delta_e": 12.0,
        "min_background_luminance": 0.8,
        "max_data_colors_per_panel": 5,
    },
    "icons": {
        "style": "monochrome_line",
        "allowed_colors": ["ink", "gray"],
        "stroke_pt_min": 1.0,
        "stroke_pt_max": 1.5,
        "forbid": ["emoji", "gradient", "3d", "glossy", "shadow", "mixed_stroke"],
    },
    "diagram": copy.deepcopy(DIAGRAM_STYLES["mono"]),
    "diagram_templates": ["figures/diagram_templates"],
    "tools": {
        "data_chart": "matplotlib",
        "diagram": "tikz-or-svg",
        "table": "latex-booktabs",
        "exploration_only": ["plotly"],
        "allow_plotly_final": False,
        "raster_min_dpi": 300,
    },
}

HEX_RE = re.compile(r"#[0-9A-Fa-f]{6}\b")
SHORT_HEX_RE = re.compile(r"(?<![0-9A-Fa-f])#[0-9A-Fa-f]{3}(?![0-9A-Fa-f])")
FORBIDDEN_SOURCE_PATTERNS = (
    (re.compile(r"(?:linear|radial|conic)-gradient", re.I), "CSS gradient is forbidden"),
    (re.compile(r"\bcmap\s*=\s*['\"](?:jet|rainbow|turbo|gist_rainbow)['\"]", re.I), "rainbow/jet colormap is forbidden"),
    (re.compile(r"\bprojection\s*=\s*['\"]3d['\"]", re.I), "3D projection is forbidden by default"),
    (re.compile(r"drop-shadow|box-shadow", re.I), "shadow effects are forbidden"),
    (re.compile(r"^\s*(?:import|from)\s+plotly\b", re.M), "Plotly is exploration-only by default"),
)
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
VECTOR_SUFFIXES = {".pdf", ".svg", ".eps"}
RASTER_SUFFIXES = {".png", ".jpg", ".jpeg", ".tif", ".tiff"}
SOURCE_SUFFIXES = {".py", ".html", ".css", ".svg", ".tex", ".js"}
CHART_TYPES = {
    "line", "scatter", "bar", "dot", "interval", "box", "violin", "histogram",
    "density", "ecdf", "heatmap", "contour", "pareto", "convergence", "residual",
    "calibration", "confusion", "trajectory", "flow", "architecture", "geometry",
    "timeline", "network", "comparison", "multipanel",
}
ARGUMENT_ROLES = {
    "problem_framing", "data_audit", "model_mechanism", "solution_convergence",
    "main_result", "validation", "comparison", "sensitivity", "tradeoff",
    "failure_case", "synthesis",
}
FIGURE_TOOLS = {"matplotlib", "r-ggplot2", "tikz", "svg", "drawio", "other"}


def normalize_hex(value: str) -> str:
    value = value.strip().upper()
    if re.fullmatch(r"#[0-9A-F]{3}", value):
        value = "#" + "".join(character * 2 for character in value[1:])
    if not re.fullmatch(r"#[0-9A-F]{6}", value):
        raise ValueError(f"invalid hex color: {value}")
    return value


def relative_luminance(value: str) -> float:
    value = normalize_hex(value)
    channels = [int(value[index:index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [
        channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
        for channel in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast_ratio(foreground: str, background: str) -> float:
    first = relative_luminance(foreground)
    second = relative_luminance(background)
    lighter, darker = max(first, second), min(first, second)
    return (lighter + 0.05) / (darker + 0.05)


def _srgb_channel(value: int) -> float:
    channel = value / 255.0
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def lab_color(value: str) -> tuple[float, float, float]:
    color = normalize_hex(value).lstrip("#")
    red, green, blue = (_srgb_channel(int(color[index : index + 2], 16)) for index in (0, 2, 4))
    x = (0.4124 * red + 0.3576 * green + 0.1805 * blue) / 0.95047
    y = 0.2126 * red + 0.7152 * green + 0.0722 * blue
    z = (0.0193 * red + 0.1192 * green + 0.9505 * blue) / 1.08883

    def pivot(channel: float) -> float:
        return channel ** (1.0 / 3.0) if channel > 0.008856 else 7.787 * channel + 16.0 / 116.0

    fx, fy, fz = pivot(x), pivot(y), pivot(z)
    return (116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz))


def delta_e(first: str, second: str) -> float:
    return sum((a - b) ** 2 for a, b in zip(lab_color(first), lab_color(second))) ** 0.5


def _resolve_pointer(value: Any, pointer: str) -> tuple[bool, str]:
    current = value
    if not pointer or pointer == "/":
        return True, "document root"
    for token in pointer.lstrip("/").split("/"):
        token = token.replace("~1", "/").replace("~0", "~")
        if isinstance(current, list):
            try:
                current = current[int(token)]
            except (ValueError, IndexError):
                return False, f"missing list index {token}"
        elif isinstance(current, dict) and token in current:
            current = current[token]
        else:
            return False, f"missing key {token}"
    return True, "pointer resolved"


def _audit_data_keys(root: Path, figure_id: str, data_keys: Any) -> list[str]:
    problems: list[str] = []
    if not isinstance(data_keys, list) or not data_keys:
        return [f"{figure_id}: data_keys must be a nonempty list"]
    root_resolved = root.resolve()
    for raw in data_keys:
        key = str(raw).strip()
        if not key:
            problems.append(f"{figure_id}: empty data key")
            continue
        path_part, separator, pointer = key.partition("#")
        candidate = (root / path_part).resolve()
        try:
            candidate.relative_to(root_resolved)
        except ValueError:
            problems.append(f"{figure_id}: data key escapes the workspace: {key}")
            continue
        if not candidate.is_file():
            problems.append(f"{figure_id}: data source is missing: {path_part}")
            continue
        if separator and candidate.suffix.lower() == ".json":
            payload = load_json(candidate)
            resolved, detail = _resolve_pointer(payload, pointer)
            if not resolved:
                problems.append(f"{figure_id}: JSON pointer failed for {key}: {detail}")
    return problems


def _allowed_hex(style: dict[str, Any]) -> set[str]:
    values = {normalize_hex(str(style.get("background", "#FFFFFF")))}
    values.add(normalize_hex(str(style.get("text", "#111827"))))
    for color in (style.get("palette") or {}).values():
        try:
            values.add(normalize_hex(str(color)))
        except ValueError:
            continue
    for color in (style.get("diagram") or {}).values():
        if isinstance(color, str) and color.startswith("#"):
            try:
                values.add(normalize_hex(color))
            except ValueError:
                continue
    return values


def _validate_style(style: dict[str, Any], strict: bool) -> tuple[list[str], list[str]]:
    problems: list[str] = []
    warnings: list[str] = []
    if not isinstance(style, dict) or not style:
        return ["figure style is missing or invalid"], warnings
    rules = style.get("rules") or {}
    icons = style.get("icons") or {}
    diagram = style.get("diagram") or {}
    tools = style.get("tools") or {}

    try:
        background = normalize_hex(str(style.get("background", "")))
        text = normalize_hex(str(style.get("text", "")))
        if relative_luminance(background) < float(rules.get("min_background_luminance", 0.8)):
            problems.append("figure background is not white/near-white")
        if contrast_ratio(text, background) < float(rules.get("min_text_contrast", 4.5)):
            problems.append("text/background contrast is below the required threshold")
    except ValueError as exc:
        problems.append(str(exc))

    palette = style.get("palette")
    if not isinstance(palette, dict) or not palette:
        problems.append("palette must be a non-empty object")
        palette = {}
    elif len(palette) > 8:
        warnings.append("palette has more than 8 roles; too many colors invite decoration")

    for name, value in palette.items():
        try:
            color = normalize_hex(str(value))
            if contrast_ratio(color, str(style.get("background", "#FFFFFF"))) < float(
                rules.get("min_graphic_contrast", 3.0)
            ):
                problems.append(f"palette color {name} has insufficient background contrast")
        except ValueError as exc:
            problems.append(f"palette color {name}: {exc}")

    min_delta = float(rules.get("min_palette_delta_e", 12.0))
    data_colors = {
        name: str(value)
        for name, value in palette.items()
        if str(name).lower() not in {"ink", "text", "background"}
    }
    for (first_name, first_value), (second_name, second_value) in combinations(data_colors.items(), 2):
        try:
            distance = delta_e(first_value, second_value)
        except ValueError as exc:
            problems.append(f"palette colors {first_name}/{second_name}: {exc}")
            continue
        if distance < min_delta:
            problems.append(
                f"palette colors {first_name} and {second_name} are too similar "
                f"(deltaE {distance:.1f} < {min_delta:.1f})"
            )

    for rule_name, expected in (
        ("allow_gradients", False),
        ("allow_rainbow_colormaps", False),
        ("allow_3d", False),
        ("allow_shadows", False),
        ("print_requires_color_redundancy", True),
    ):
        if bool(rules.get(rule_name, expected)) != expected:
            problems.append(f"competition-safe rule must keep {rule_name}={expected}")

    icon_style = str(icons.get("style", "")).strip()
    if icon_style not in {"monochrome_line", "template"}:
        problems.append("icons.style must be monochrome_line or template")
    stroke_min = float(icons.get("stroke_pt_min", 0))
    stroke_max = float(icons.get("stroke_pt_max", 0))
    if stroke_min <= 0 or stroke_max < stroke_min or stroke_max > 2.0:
        problems.append("icon stroke range must be positive, ordered, and no wider than 2.0 pt")
    if str(diagram.get("name", "")) not in DIAGRAM_STYLES:
        problems.append("diagram family must be mono, plain, or modern")
    else:
        try:
            accent = normalize_hex(str(diagram.get("accent", "")))
            tint = normalize_hex(str(diagram.get("tint", "")))
            background = str(style.get("background", "#FFFFFF"))
            if contrast_ratio(accent, background) < float(rules.get("min_graphic_contrast", 3.0)):
                problems.append("diagram accent has insufficient contrast")
            if relative_luminance(tint) < 0.75:
                problems.append("diagram tint must remain a very light background")
            if delta_e(accent, tint) < 15.0:
                problems.append(
                    f"diagram accent and tint are too similar (deltaE {delta_e(accent, tint):.1f} < 15.0)"
                )
        except ValueError as exc:
            problems.append(f"diagram colors: {exc}")

    template_dirs = style.get("diagram_templates")
    if template_dirs is not None and not isinstance(template_dirs, (str, list, tuple)):
        problems.append("diagram_templates must be a string or a list of directory paths")
    elif isinstance(template_dirs, (list, tuple)):
        if any(not str(item).strip() for item in template_dirs):
            problems.append("diagram_templates contains an empty path")

    data_chart = str(tools.get("data_chart", "")).lower()
    if data_chart not in {"matplotlib", "r-ggplot2", "gnuplot", "tikz"}:
        problems.append("data_chart must be a controlled vector-first tool")
    diagram = str(tools.get("diagram", "")).lower()
    if diagram not in {"tikz", "tikz-or-svg", "svg", "drawio-svg-pdf"}:
        problems.append("diagram tool must preserve vector output")
    if bool(tools.get("allow_plotly_final", False)):
        if strict:
            problems.append("final Plotly output is disabled in strict competition mode")
        else:
            warnings.append("final Plotly output is not print-first")
    return problems, warnings


def style_from_preset(name: str, diagram_family: str = "mono") -> dict[str, Any]:
    if name not in PALETTE_PRESETS:
        raise ValueError(f"unknown palette preset: {name}")
    if diagram_family not in DIAGRAM_STYLES:
        raise ValueError(f"unknown diagram family: {diagram_family}")
    style = copy.deepcopy(DEFAULT_STYLE)
    style["profile"] = name
    style["palette"] = copy.deepcopy(PALETTE_PRESETS[name])
    style["diagram"] = copy.deepcopy(DIAGRAM_STYLES[diagram_family])
    return style


def _scan_sources(figure_dir: Path, style: dict[str, Any]) -> tuple[list[str], list[str]]:
    problems: list[str] = []
    warnings: list[str] = []
    allowed = _allowed_hex(style)
    tools = style.get("tools") or {}
    allow_plotly = bool(tools.get("allow_plotly_final", False))
    for path in sorted(figure_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in SOURCE_SUFFIXES:
            continue
        if path.name in {"STYLE_AUDIT.json"}:
            continue
        text = read_text(path)
        for match in HEX_RE.finditer(text):
            color = normalize_hex(match.group(0))
            if color not in allowed:
                problems.append(f"{path.name}: undeclared hex color {color}")
        for match in SHORT_HEX_RE.finditer(text):
            color = normalize_hex(match.group(0))
            if color not in allowed:
                problems.append(f"{path.name}: undeclared short hex color {color}")
        for pattern, message in FORBIDDEN_SOURCE_PATTERNS:
            if pattern.search(text):
                if "Plotly" in message and allow_plotly:
                    warnings.append(f"{path.name}: {message} (explicitly allowed by style)")
                else:
                    problems.append(f"{path.name}: {message}")
        if EMOJI_RE.search(text):
            problems.append(f"{path.name}: emoji/decorative symbol found in figure source")
    return problems, warnings


def _manifest_audit(root: Path, style: dict[str, Any], strict: bool) -> tuple[list[str], list[str]]:
    problems: list[str] = []
    warnings: list[str] = []
    manifest_path = root / "figures" / "FIGURES.json"
    manifest = load_json(manifest_path)
    if not isinstance(manifest, dict) or not isinstance(manifest.get("figures"), list):
        return [f"invalid or missing figure manifest: {manifest_path}"], warnings
    try:
        manifest_schema = int(manifest.get("schema_version") or 0)
    except (TypeError, ValueError):
        manifest_schema = 0
    if manifest_schema < 2:
        message = "figure manifest must use schema_version 2 for semantic evidence checks"
        if strict:
            problems.append(message)
        else:
            warnings.append(message)
    tools = style.get("tools") or {}
    required_checks = {"grayscale", "contrast", "font_size", "clipping", "source_data"}
    check_aliases = {
        "final_font_size": "font_size",
        "source_data_consistency": "source_data",
    }
    for index, item in enumerate(manifest.get("figures", [])):
        if not isinstance(item, dict):
            problems.append(f"figure record {index} is not an object")
            continue
        figure_id = str(item.get("id") or f"figure[{index}]")
        file_value = str(item.get("file", ""))
        file_path = root / file_value
        if not file_value or not file_path.is_file():
            problems.append(f"{figure_id}: figure file is missing")
            continue
        suffix = file_path.suffix.lower()
        output_kind = str(item.get("output_kind", "")).lower()
        if not output_kind:
            output_kind = "vector" if suffix in VECTOR_SUFFIXES else "raster"
        if output_kind == "vector" and suffix not in VECTOR_SUFFIXES:
            problems.append(f"{figure_id}: declared vector but suffix is {suffix}")
        if output_kind == "raster" or suffix in RASTER_SUFFIXES:
            if not item.get("raster_justified"):
                problems.append(f"{figure_id}: raster final figure needs a written justification")
            if int(item.get("dpi", 0)) < int(tools.get("raster_min_dpi", 300)):
                problems.append(f"{figure_id}: raster dpi is below the required minimum")

        palette_profile = str(item.get("palette_profile", "")).strip()
        if strict and not palette_profile:
            problems.append(f"{figure_id}: palette_profile is not declared")
        elif palette_profile and palette_profile not in {
            str(style.get("profile", "")),
            "competition-safe",
            "template",
            *PALETTE_PRESETS.keys(),
        }:
            problems.append(f"{figure_id}: unknown palette_profile {palette_profile}")

        redundant = item.get("redundant_encoding")
        if not redundant:
            problems.append(f"{figure_id}: no non-color encoding is declared")

        kind = str(item.get("kind", "")).lower()
        chart_type_value = str(item.get("chart_type", "")).lower()
        if kind in {"diagram", "flow", "architecture", "roadmap", "framework"} or chart_type_value in {
            "flow",
            "architecture",
        }:
            if str(item.get("icon_style", "")) != str((style.get("icons") or {}).get("style", "")):
                problems.append(f"{figure_id}: icon_style does not match the global style")
            diagram_style = str(item.get("diagram_style", "")).strip()
            global_diagram = str((style.get("diagram") or {}).get("name", ""))
            if diagram_style not in DIAGRAM_STYLES:
                problems.append(f"{figure_id}: diagram_style must be mono, plain, or modern")
            elif diagram_style != global_diagram:
                problems.append(f"{figure_id}: diagram_style does not match the global diagram family")
            diagram_layout = str(item.get("diagram_layout", "")).strip().lower()
            layout_role = str(item.get("argument_role", "")).strip().lower()
            layout_rationale = str(item.get("layout_rationale", "")).strip()
            if not diagram_layout and not strict:
                warnings.append(
                    f"{figure_id}: no diagram_layout declared; declare a layout family "
                    "and a layout_rationale"
                )
            else:
                for message in validate_layout_record(diagram_layout, layout_role, layout_rationale, strict=strict):
                    problems.append(f"{figure_id}: {message}")

        series_colors = item.get("series_colors")
        if isinstance(series_colors, list) and len(series_colors) >= 2:
            min_delta = float((style.get("rules") or {}).get("min_palette_delta_e", 12.0))
            for first, second in combinations(series_colors, 2):
                try:
                    distance = delta_e(str(first), str(second))
                except ValueError as exc:
                    problems.append(f"{figure_id}: series_colors: {exc}")
                    break
                if distance < min_delta:
                    problems.append(
                        f"{figure_id}: series colors {first} and {second} are too similar "
                        f"(deltaE {distance:.1f} < {min_delta:.1f})"
                    )
        elif series_colors is not None and not isinstance(series_colors, list):
            problems.append(f"{figure_id}: series_colors must be a list of hex colors")

        checks = item.get("visual_checks")
        if not isinstance(checks, list):
            checks = []
        normalized_checks = {
            check_aliases.get(str(value).strip().lower(), str(value).strip().lower()) for value in checks
        }
        missing_checks = sorted(required_checks - normalized_checks)
        if missing_checks:
            if strict:
                problems.append(f"{figure_id}: missing visual checks {missing_checks}")
            else:
                warnings.append(f"{figure_id}: missing visual checks {missing_checks}")

        if strict:
            argument_role = str(item.get("argument_role", "")).strip()
            chart_type = str(item.get("chart_type", "")).strip().lower()
            supported_claim = str(item.get("supported_claim", "")).strip()
            manuscript_section = str(item.get("manuscript_section", "")).strip()
            tool = str(item.get("tool", "")).strip().lower()
            data_keys = item.get("data_keys")
            if argument_role not in ARGUMENT_ROLES:
                problems.append(f"{figure_id}: argument_role is missing or unsupported")
            if chart_type not in CHART_TYPES:
                problems.append(f"{figure_id}: chart_type is missing or unsupported")
            if len(supported_claim) < 8:
                problems.append(f"{figure_id}: supported_claim is too short to identify an argument")
            if not manuscript_section:
                problems.append(f"{figure_id}: manuscript_section is not declared")
            if tool not in FIGURE_TOOLS:
                problems.append(f"{figure_id}: tool is missing or unsupported")
            if not data_keys:
                problems.append(f"{figure_id}: data_keys do not identify source data or result keys")
            else:
                problems.extend(_audit_data_keys(root, figure_id, data_keys))
            source_value = str(item.get("source", "")).strip()
            if source_value:
                source_path = (root / source_value).resolve()
                try:
                    source_path.relative_to(root.resolve())
                except ValueError:
                    problems.append(f"{figure_id}: source escapes the workspace")
                else:
                    if not source_path.is_file():
                        problems.append(f"{figure_id}: generating source is missing: {source_value}")
                    expected_tool = {"py": {"matplotlib", "other"}, "r": {"r-ggplot2", "other"}, "svg": {"svg", "other"}, "tex": {"tikz", "other"}}.get(source_path.suffix.lower().lstrip("."))
                    if expected_tool and tool not in expected_tool:
                        problems.append(f"{figure_id}: declared tool {tool} does not match source suffix {source_path.suffix}")
            comparison = str(item.get("comparison", "")).strip()
            if argument_role in {"main_result", "validation", "comparison", "sensitivity", "tradeoff", "failure_case"} and len(comparison) < 4:
                problems.append(f"{figure_id}: evidence role `{argument_role}` needs an explicit comparison")
    return problems, warnings


def audit_root(root: Path, strict: bool = True) -> dict[str, Any]:
    root = root.resolve()
    style_path = root / "figures" / "STYLE.json"
    style = load_json(style_path)
    checks: list[dict[str, Any]] = []
    warnings: list[str] = []
    if not isinstance(style, dict):
        problems = [f"missing figure style: {style_path}"]
        style = {}
    else:
        style_problems, style_warnings = _validate_style(style, strict)
        source_problems, source_warnings = _scan_sources(root / "figures", style)
        manifest_problems, manifest_warnings = _manifest_audit(root, style, strict)
        problems = style_problems + source_problems + manifest_problems
        warnings.extend(style_warnings + source_warnings + manifest_warnings)
    checks.append(
        {
            "name": "figure style audit",
            "passed": not problems,
            "problems": problems,
            "warnings": warnings,
        }
    )
    result = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "root": str(root),
        "profile": style.get("profile") if isinstance(style, dict) else None,
        "strict": strict,
        "passed": not problems,
        "summary": {
            "problems": len(problems),
            "warnings": len(warnings),
        },
        "problems": problems,
        "warnings": warnings,
        "checks": checks,
    }
    write_json_atomic(root / "figures" / "STYLE_AUDIT.json", result)
    return result


def mplstyle_text(style: dict[str, Any]) -> str:
    palette = style.get("palette") or {}
    preferred = ["blue", "teal", "vermilion", "purple", "gray", "orange", "mint", "rose", "olive"]
    ordered_names = [name for name in preferred if name in palette]
    ordered_names += [
        name for name in palette if name not in ordered_names and name != "ink"
    ]
    colors = [normalize_hex(str(palette[name])) for name in ordered_names]
    ink = normalize_hex(str(style.get("text", "#111827"))).lstrip("#")
    # Matplotlib's style parser expects bare hex values inside cycler(...).
    color_list = ", ".join(f"'{color.lstrip('#')}'" for color in colors)
    return "\n".join(
        [
            "# Generated by quantitative-modeling-paper-v0-7-2-beta",
            "figure.facecolor: white",
            "axes.facecolor: white",
            "savefig.facecolor: white",
            "savefig.edgecolor: white",
            f"axes.edgecolor: {ink}",
            f"xtick.color: {ink}",
            f"ytick.color: {ink}",
            f"text.color: {ink}",
            f"axes.labelcolor: {ink}",
            "font.family: sans-serif",
            "font.size: 10",
            "axes.titlesize: 10",
            "axes.labelsize: 10",
            "xtick.labelsize: 9",
            "ytick.labelsize: 9",
            "legend.fontsize: 9",
            "lines.linewidth: 1.4",
            "lines.markersize: 5",
            "axes.linewidth: 0.8",
            "axes.spines.top: False",
            "axes.spines.right: False",
            "xtick.direction: out",
            "ytick.direction: out",
            "axes.unicode_minus: False",
            "grid.color: D1D5DB",
            "grid.linewidth: 0.5",
            "axes.grid: false",
            "legend.frameon: false",
            "patch.edgecolor: white",
            "patch.linewidth: 1.0",
            "pdf.fonttype: 42",
            "ps.fonttype: 42",
            "mathtext.fontset: stix",
            "figure.dpi: 300",
            "figure.subplot.left: 0.12",
            "figure.subplot.right: 0.97",
            "figure.subplot.bottom: 0.17",
            "figure.subplot.top: 0.86",
            "figure.subplot.hspace: 0.3",
            "figure.subplot.wspace: 0.3",
            "savefig.dpi: 300",
            "savefig.bbox: standard",
            "savefig.pad_inches: 0.1",
            "savefig.format: pdf",
            f"axes.prop_cycle: cycler('color', [{color_list}])",
            "",
        ]
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="create a competition-safe figure style")
    init_parser.add_argument("--root", required=True, type=Path)
    init_parser.add_argument("--force", action="store_true")
    init_parser.add_argument("--preset", choices=sorted(PALETTE_PRESETS), default="competition-safe")
    init_parser.add_argument("--diagram", choices=sorted(DIAGRAM_STYLES), default="mono")

    palette_parser = subparsers.add_parser("palette", help="print the fallback palette")
    palette_parser.add_argument("--json", action="store_true")
    palette_parser.add_argument("--preset", choices=sorted(PALETTE_PRESETS), default="competition-safe")
    palette_parser.add_argument("--diagram", choices=sorted(DIAGRAM_STYLES), default="mono")

    contrast_parser = subparsers.add_parser("contrast", help="compute WCAG contrast")
    contrast_parser.add_argument("foreground")
    contrast_parser.add_argument("background", nargs="?", default="#FFFFFF")

    audit_parser = subparsers.add_parser("audit", help="audit style, sources, and figure manifest")
    audit_parser.add_argument("--root", required=True, type=Path)
    audit_parser.add_argument("--strict", action="store_true")

    mpl_parser = subparsers.add_parser("mplstyle", help="write a matplotlib style file")
    mpl_parser.add_argument("--root", required=True, type=Path)
    mpl_parser.add_argument("--out", type=Path)

    args = parser.parse_args()
    if args.command == "palette":
        style = style_from_preset(args.preset, args.diagram)
        if args.json:
            print(json.dumps(style, ensure_ascii=False, indent=2))
        else:
            print(f"preset: {args.preset}")
            for name, color in style["palette"].items():
                print(f"{name:12s} {color}")
            print(f"diagram      {style['diagram']['name']} / {style['diagram']['accent']}")
            print(f"{'background':12s} {style['background']}")
        return 0
    if args.command == "contrast":
        ratio = contrast_ratio(args.foreground, args.background)
        print(f"{ratio:.2f}:1")
        return 0 if ratio >= 3.0 else 1

    root = args.root.resolve()
    style_path = root / "figures" / "STYLE.json"
    if args.command == "init":
        if style_path.exists() and not args.force:
            print(f"style exists, preserved: {style_path}")
            return 0
        write_json_atomic(style_path, style_from_preset(args.preset, args.diagram))
        print(f"created: {style_path}")
        return 0
    if args.command == "audit":
        result = audit_root(root, strict=args.strict)
        print(
            f"figure_style: {'PASS' if result['passed'] else 'FAIL'} "
            f"({result['summary']['problems']} problems, {result['summary']['warnings']} warnings)"
        )
        for problem in result["problems"]:
            print(f"  FAIL: {problem}")
        for warning in result["warnings"]:
            print(f"  WARN: {warning}")
        print(f"  report: {root / 'figures' / 'STYLE_AUDIT.json'}")
        return 0 if result["passed"] else 1
    if args.command == "mplstyle":
        style = load_json(style_path, DEFAULT_STYLE)
        out = (args.out or root / "figures" / "competition.mplstyle").resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(mplstyle_text(style), encoding="utf-8", newline="\n")
        print(f"created: {out}")
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
