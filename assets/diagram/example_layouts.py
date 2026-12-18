"""Prototype diagram layouts for the modeling-paper skill.

Four topology archetypes are drawn side by side so a reviewer can compare
visual grammar without touching the paper.  After rendering, every text
artist is measured and checked for pairwise overlap and axes overflow.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import math
from matplotlib.patches import Ellipse, FancyArrowPatch, FancyBboxPatch, Rectangle


OUT = Path(__file__).resolve().parent

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["SimHei", "Microsoft YaHei", "SimSun"],
        "axes.unicode_minus": False,
        "font.size": 8,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.04,
    }
)

INK = "#111827"
GRAY = "#6B7280"
BLUE = "#0072B2"
ORANGE = "#D55E00"
GREEN = "#009E73"
PURPLE = "#6A3D9A"

ACCENTS = [BLUE, ORANGE, GREEN, PURPLE]


def tint(hex_color: str, alpha: float = 0.10) -> tuple[float, float, float, float]:
    hex_color = hex_color.lstrip("#")
    rgb = tuple(int(hex_color[i : i + 2], 16) / 255 for i in (0, 2, 4))
    return (*rgb, alpha)


def new_panel(fig, rect, title, subtitle):
    ax = fig.add_axes(rect)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")
    ax.set_title(title, fontsize=9.5, color=INK, pad=14, loc="left")
    ax.text(0, 5.82, subtitle, fontsize=7.2, color=GRAY, ha="left", va="bottom")
    return ax


def node(ax, x, y, w, h, text, color, fontsize=7.2, rounding=0.10):
    ax.add_patch(
        FancyBboxPatch(
            (x - w / 2, y - h / 2),
            w,
            h,
            boxstyle=f"round,pad=0.02,rounding_size={rounding}",
            linewidth=0.9,
            edgecolor=color,
            facecolor=tint(color),
        )
    )
    ax.text(x, y, text, ha="center", va="center", fontsize=fontsize, color=INK, linespacing=1.3)


def arrow(ax, start, end, color=GRAY, style="-|>", lw=0.9, rad=0.0, ls="-", scale=8):
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle=style,
            mutation_scale=scale,
            linewidth=lw,
            color=color,
            linestyle=ls,
            connectionstyle=f"arc3,rad={rad}",
            shrinkA=0,
            shrinkB=0,
        )
    )


def panel_pipeline(ax):
    labels = ["数据审计", "径向一维化", "耦合方程", "隐式离散", "四问求解"]
    xs = [1.05, 3.05, 5.05, 7.05, 9.05]
    for i, (x, label) in enumerate(zip(xs, labels)):
        node(ax, x, 3.55, 1.72, 1.05, label, ACCENTS[i % 4], fontsize=7.0)
        if i:
            arrow(ax, (xs[i - 1] + 0.86, 3.55), (x - 0.86, 3.55), INK, lw=1.0)
    for x in xs:
        arrow(ax, (x, 3.02), (x, 2.10), GRAY, lw=0.7, ls=(0, (2, 2)))
    ax.add_patch(
        Rectangle((0.35, 1.30), 9.30, 0.62, linewidth=0.7, edgecolor=GRAY, facecolor="none", linestyle=(0, (3, 2)))
    )
    ax.text(5.0, 1.61, "证据层：守恒残差 · 网格收敛 · 参数敏感性", ha="center", va="center", fontsize=7.0, color=GRAY)
    ax.text(0.05, 0.55, "适用：单问因果链最长、无回路", fontsize=7.0, color=GRAY, ha="left")


def panel_swimlane(ax):
    lanes = [
        ("数据层", ["附件1 温湿", "附件2 半径", "缺失值核查"]),
        ("模型层", ["传热方程", "传质方程", "耦合边界"]),
        ("验证层", ["质量守恒", "网格收敛", "敏感性"]),
    ]
    top = 5.35
    lane_h = 1.42
    for row, (name, items) in enumerate(lanes):
        y = top - row * (lane_h + 0.18)
        ax.add_patch(
            Rectangle((0.55, y - lane_h / 2), 8.9, lane_h, linewidth=0.7, edgecolor="#D1D5DB", facecolor=tint(ACCENTS[row], 0.05))
        )
        ax.text(0.85, y, name, ha="center", va="center", fontsize=7.4, color=ACCENTS[row], rotation=90)
        for col, item in enumerate(items):
            node(ax, 2.55 + col * 2.75, y, 2.30, 0.80, item, ACCENTS[row], fontsize=7.0)
    for row in range(2):
        y_top = top - row * (lane_h + 0.18)
        y_bot = y_top - lane_h - 0.18
        for x in (2.55, 5.30, 8.05):
            arrow(ax, (x, y_top - lane_h / 2), (x, y_bot + lane_h / 2), GRAY, lw=0.8)
    ax.text(0.05, 0.55, "适用：多主体/多问题并行推进，需按职责分行", fontsize=7.0, color=GRAY, ha="left")


def panel_hub(ax):
    center = (5.0, 3.0)
    half_w, half_h = 1.80, 0.775
    ax.add_patch(Ellipse(center, 2 * half_w, 2 * half_h, linewidth=1.0, edgecolor=INK, facecolor=tint(INK, 0.06)))
    ax.text(5.0, 3.05, "径向热-质耦合模型", ha="center", va="center", fontsize=7.6, color=INK)
    spokes = [
        ("Q1 预热", 1.85, 5.00, BLUE),
        ("Q2 恒温", 8.15, 5.00, ORANGE),
        ("Q3 达标", 1.85, 1.00, GREEN),
        ("Q4 收缩", 8.15, 1.00, PURPLE),
    ]
    for label, x, y, color in spokes:
        dx, dy = x - center[0], y - center[1]
        norm = math.hypot(dx / half_w, dy / half_h)
        start = (center[0] + dx / norm, center[1] + dy / norm)
        box_w, box_h = 2.05, 0.82
        tx = (box_w / 2) / abs(dx) if dx else float("inf")
        ty = (box_h / 2) / abs(dy) if dy else float("inf")
        t = min(tx, ty)
        end = (x - dx * t, y - dy * t)
        node(ax, x, y, 2.05, 0.82, label, color, fontsize=7.2)
        arrow(ax, start, end, color, lw=1.0, rad=0.0, scale=7)
    ax.text(0.05, 0.42, "适用：一个内核派生多情景，强调共享而非先后", fontsize=7.0, color=GRAY, ha="left")
    ax.text(5.0, 4.00, "共享", fontsize=7.0, color=GRAY, ha="center")


def panel_loop(ax):
    steps = [
        ("初始参数", 2.30, 4.55, BLUE),
        ("正演计算", 6.60, 4.55, ORANGE),
        ("残差诊断", 8.20, 2.90, GREEN),
        ("参数修正", 5.00, 1.45, PURPLE),
    ]
    for label, x, y, color in steps:
        node(ax, x, y, 2.15, 0.88, label, color, fontsize=7.2)
    arrow(ax, (3.40, 4.55), (5.50, 4.55), INK, lw=1.0)
    arrow(ax, (7.60, 4.20), (8.20, 3.40), INK, lw=1.0, rad=-0.25)
    arrow(ax, (7.90, 2.45), (6.10, 1.58), INK, lw=1.0, rad=-0.25)
    arrow(ax, (3.95, 1.48), (2.05, 4.05), ORANGE, lw=1.1, rad=0.30, ls=(0, (4, 2)))
    ax.text(2.55, 2.55, "迭代直至\n残差 < 1%", fontsize=6.8, color=ORANGE, ha="center", va="center", linespacing=1.3)
    ax.text(0.05, 0.42, "适用：标定-验证闭环，必须画出回边", fontsize=7.0, color=GRAY, ha="left")


def check_texts(fig, axes):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    problems = []
    for tag, ax in axes:
        fig_bbox = fig.bbox
        items = []
        for text in ax.texts:
            if not text.get_text().strip():
                continue
            bb = text.get_window_extent(renderer=renderer)
            items.append((text.get_text().replace("\n", "/"), bb))
            if bb.x0 < fig_bbox.x0 - 1 or bb.x1 > fig_bbox.x1 + 1 or bb.y0 < fig_bbox.y0 - 1 or bb.y1 > fig_bbox.y1 + 1:
                problems.append(f"{tag}: text leaves canvas -> {text.get_text()!r}")
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i][1], items[j][1]
                w = min(a.x1, b.x1) - max(a.x0, b.x0)
                h = min(a.y1, b.y1) - max(a.y0, b.y0)
                if w > 0 and h > 0 and w * h > 1.0:
                    problems.append(f"{tag}: overlap {items[i][0]!r} x {items[j][0]!r} ({w * h:.0f}px^2)")
    return problems


def main():
    fig = plt.figure(figsize=(11.2, 7.4))
    panels = [
        ("(a) 线性管线 pipeline", "自上而下单链，无回边", panel_pipeline, [0.045, 0.555, 0.425, 0.345]),
        ("(b) 泳道 swimlane", "按职责分层并行", panel_swimlane, [0.535, 0.555, 0.425, 0.345]),
        ("(c) 中心辐射 hub-spoke", "内核共享、情景外派", panel_hub, [0.045, 0.095, 0.425, 0.345]),
        ("(d) 迭代闭环 loop", "标定-验证回边", panel_loop, [0.535, 0.095, 0.425, 0.345]),
    ]
    axes = []
    for title, subtitle, painter, rect in panels:
        ax = new_panel(fig, rect, title, subtitle)
        painter(ax)
        axes.append((title.split(" ")[0], ax))

    problems = check_texts(fig, axes)
    for line in problems:
        print("PROBLEM", line)
    print(f"checked {len(axes)} panels, {sum(len(ax.texts) for _, ax in axes)} texts, {len(problems)} problems")

    fig.savefig(OUT / "diagram_layouts.png", dpi=220)
    fig.savefig(OUT / "diagram_layouts.pdf")
    print("wrote", OUT / "diagram_layouts.png")


if __name__ == "__main__":
    main()
