#!/usr/bin/env python3
"""Render a small, evidence-focused page pack for selective model-vision review."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from common import load_json, utc_now, write_json_atomic


ROLE_WEIGHTS = {
    "problem_framing": 1,
    "data_and_assumptions": 1,
    "model_formulation": 2,
    "solution_method": 1,
    "validation": 2,
    "results_and_mechanism": 3,
    "sensitivity": 2,
    "limitations": 1,
}


def _page_scores(profile: dict[str, Any]) -> dict[int, dict[str, Any]]:
    scores: dict[int, dict[str, Any]] = {}

    def record(page: int) -> dict[str, Any]:
        return scores.setdefault(
            int(page),
            {"score": 0, "figures": [], "tables": [], "roles": []},
        )

    for figure_id, pages in (profile.get("figures", {}).get("page_locations") or {}).items():
        for page in pages or []:
            item = record(int(page))
            item["score"] += 3
            item["figures"].append(str(figure_id))
    for table_id, pages in (profile.get("tables", {}).get("page_locations") or {}).items():
        for page in pages or []:
            item = record(int(page))
            item["score"] += 2
            item["tables"].append(str(table_id))
    for section in profile.get("sections") or []:
        if not isinstance(section, dict) or not section.get("page"):
            continue
        page = int(section["page"])
        end_page = int(section.get("end_page") or page)
        roles = [str(role) for role in (section.get("roles") or [section.get("role")]) if role]
        weight = max((ROLE_WEIGHTS.get(role, 0) for role in roles), default=0)
        if weight:
            item = record(page)
            item["score"] += weight
            for role in roles:
                if role not in item["roles"]:
                    item["roles"].append(role)
        if section.get("figures") or section.get("tables"):
            for target in range(page, min(end_page, page) + 1):
                item = record(target)
                item["score"] += 1
    return scores


def build_pack(paper: Path, profile_path: Path, out_dir: Path, max_pages: int, width: int) -> dict[str, Any]:
    try:
        import pypdfium2 as pdfium
    except ImportError as exc:
        raise RuntimeError("visual review pack requires pypdfium2") from exc

    profile = load_json(profile_path)
    if not isinstance(profile, dict):
        raise ValueError(f"invalid paper profile: {profile_path}")
    scores = _page_scores(profile)
    if not scores:
        raise ValueError("profile contains no captioned visual or argument-role page candidates")
    ranked = sorted(scores.items(), key=lambda item: (-item[1]["score"], item[0]))
    chosen = sorted(ranked[: max(1, max_pages)], key=lambda item: item[0])

    out_dir.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = []
    pdf = pdfium.PdfDocument(str(paper))
    try:
        for page_number, metadata in chosen:
            if page_number < 1 or page_number > len(pdf):
                continue
            page = pdf[page_number - 1]
            try:
                page_width = float(page.get_size()[0])
                scale = max(0.5, width / page_width)
                bitmap = page.render(scale=scale)
                image = bitmap.to_pil()
                target = out_dir / f"page_{page_number:03d}.png"
                image.save(target, format="PNG", optimize=True)
            finally:
                page.close()
            records.append(
                {
                    "page": page_number,
                    "image": target.name,
                    "score": metadata["score"],
                    "figures": metadata["figures"],
                    "tables": metadata["tables"],
                    "roles": metadata["roles"],
                }
            )
    finally:
        pdf.close()

    manifest = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "paper": str(paper.resolve()),
        "profile": str(profile_path.resolve()),
        "render_width_px": width,
        "max_pages": max_pages,
        "selected_pages": records,
        "context_policy": (
            "Inspect only the listed local images through model vision, write structured "
            "visual notes, and do not carry full page images into later prompts."
        ),
        "review_contract": [
            "identify chart or table type and what each visual is used to establish",
            "record axes, units, legend semantics, comparisons, uncertainty, and apparent limitations",
            "for tables, compare critical cells with OCR or native text and mark conflicts unresolved",
            "record exact panel, caption, and page locators for derived notes",
            "do not transcribe or reproduce the full paper page",
        ],
    }
    write_json_atomic(out_dir / "VISUAL_REVIEW_PACK.json", manifest)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper", required=True, type=Path)
    parser.add_argument("--profile", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--max-pages", type=int, default=8)
    parser.add_argument("--width", type=int, default=1400)
    args = parser.parse_args()

    manifest = build_pack(
        args.paper.resolve(),
        args.profile.resolve(),
        args.out_dir.resolve(),
        max(1, args.max_pages),
        max(800, args.width),
    )
    print(
        f"visual_review_pack: {len(manifest['selected_pages'])} page(s) -> "
        f"{args.out_dir.resolve() / 'VISUAL_REVIEW_PACK.json'}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
