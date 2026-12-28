from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import page_layout_check as plc  # noqa: E402


def _pdf(objects: list[bytes]) -> bytes:
    out = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = []
    for index, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{index} 0 obj\n".encode("ascii") + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode("ascii")
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode("ascii")
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref}\n%%EOF\n"
    ).encode("ascii")
    return bytes(out)


def _bars(lines: int, top: int = 800, left: int = 40, width: int = 515) -> bytes:
    commands = ["0 0 0 rg"]
    for index in range(lines):
        y = top - index * 17
        commands.append(f"{left} {y} {width} 9 re f")
    return "\n".join(commands).encode("ascii")


def _document(contents: list[bytes]) -> bytes:
    count = len(contents)
    objects: list[bytes] = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{' '.join(f'{3 + 2 * i} 0 R' for i in range(count))}] /Count {count} >>".encode("ascii"),
    ]
    for index, content in enumerate(contents):
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                f"/Contents {4 + 2 * index} 0 R /Resources << >> >>"
            ).encode("ascii")
        )
        objects.append(b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream")
    return _pdf(objects)


def _write(root: Path, contents: list[bytes]) -> Path:
    pdf = root / "paper" / "main.pdf"
    pdf.parent.mkdir(parents=True, exist_ok=True)
    pdf.write_bytes(_document(contents))
    return pdf


class PageLayoutCheckTest(unittest.TestCase):
    def test_full_pages_pass(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            _write(root, [_bars(44), _bars(44), _bars(44)])
            result = plc.audit(root, strict=True, out=root / "audit" / "PAGE_LAYOUT.json")
        self.assertEqual(result["status"], "ok")
        self.assertTrue(result["passed"], result["problems"])
        self.assertEqual(result["page_count"], 3)
        self.assertEqual(result["summary"]["problems"], 0)

    def test_half_empty_page_is_blocking(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            _write(root, [_bars(44), _bars(14), _bars(44)])
            result = plc.audit(root, strict=True, out=root / "audit" / "PAGE_LAYOUT.json")
        self.assertFalse(result["passed"])
        flagged = [problem for problem in result["problems"] if problem.startswith("page 2:")]
        self.assertTrue(flagged, result["problems"])
        self.assertTrue(any("half-empty" in problem or "bottom void" in problem for problem in flagged))
        self.assertFalse(any(problem.startswith("page 1:") for problem in result["problems"]))
        self.assertFalse(any(problem.startswith("page 3:") for problem in result["problems"]))

    def test_non_strict_keeps_warnings_open(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            _write(root, [_bars(44), _bars(27), _bars(44)])
            strict = plc.audit(root, strict=True, out=root / "audit" / "strict.json")
            relaxed = plc.audit(root, strict=False, out=root / "audit" / "relaxed.json")
        self.assertTrue(relaxed["problems"] == [] or relaxed["passed"] is False)
        self.assertGreaterEqual(len(strict["problems"]), len(relaxed["problems"]))

    def test_missing_pdf_fails_and_records_status(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result = plc.audit(root, out=root / "audit" / "PAGE_LAYOUT.json")
        self.assertEqual(result["status"], "missing_pdf")
        self.assertFalse(result["passed"])

    def test_body_end_stops_before_appendix(self) -> None:
        pages = [
            {"page": 1, "density": 0.3, "appendix": False},
            {"page": 2, "density": 0.3, "appendix": False},
            {"page": 3, "density": 0.05, "appendix": True},
            {"page": 4, "density": 0.04, "appendix": False},
        ]
        self.assertEqual(plc._body_range(pages, None, None), (1, 2))
        self.assertEqual(plc._body_range(pages, 1, 3), (1, 3))
        self.assertEqual(plc._body_range(pages, 2, None), (2, 2))

    def test_classification_uses_median_ratio(self) -> None:
        limits = plc.Thresholds()
        record = {"density": 0.02, "bottom_gap": 0.05, "internal_band": 0.22, "appendix": False}
        errors, warnings = plc.classify(record, 0.08, limits)
        self.assertTrue(any("half-empty" in error for error in errors))
        self.assertEqual(warnings, [])
        # Low ink alone on a figure-dense page is not a defect.
        record = {"density": 0.04, "bottom_gap": 0.05, "internal_band": 0.0, "appendix": False}
        errors, warnings = plc.classify(record, 0.08, limits)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_float_void_needs_wide_band(self) -> None:
        limits = plc.Thresholds()
        record = {"density": 0.06, "bottom_gap": 0.05, "internal_band": 0.22, "appendix": False}
        errors, _ = plc.classify(record, 0.09, limits)
        self.assertTrue(any("float void" in error for error in errors))
        record = {"density": 0.06, "bottom_gap": 0.05, "internal_band": 0.04, "appendix": False}
        errors, _ = plc.classify(record, 0.09, limits)
        self.assertEqual(errors, [])

    def test_tightened_structural_rule_catches_distributed_table_page(self) -> None:
        limits = plc.Thresholds()
        # A table-only page at 36% of median ink with a 17% bottom gap must fail.
        record = {"density": 0.0288, "bottom_gap": 0.17, "internal_band": 0.02, "appendix": False}
        errors, _ = plc.classify(record, 0.08, limits)
        self.assertTrue(any("half-empty" in error for error in errors), errors)
        # An acceptable distributed figure page at 40% ink and a 19.6% bottom gap stays clean.
        record = {"density": 0.0321, "bottom_gap": 0.196, "internal_band": 0.044, "appendix": False}
        errors, warnings = plc.classify(record, 0.08, limits)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_float_void_threshold_tightened_to_ten_percent(self) -> None:
        limits = plc.Thresholds()
        record = {"density": 0.06, "bottom_gap": 0.05, "internal_band": 0.10, "appendix": False}
        errors, _ = plc.classify(record, 0.09, limits)
        self.assertTrue(any("float void" in error for error in errors), errors)

    def test_last_body_page_allows_trailing_whitespace(self) -> None:
        limits = plc.Thresholds()
        record = {
            "density": 0.07,
            "bottom_gap": 0.4,
            "internal_band": 0.0,
            "appendix": False,
            "last_body": True,
        }
        errors, warnings = plc.classify(record, 0.08, limits)
        self.assertEqual(errors, [])
        self.assertFalse(any("bottom" in warning for warning in warnings))
        record["last_body"] = False
        record["density"] = 0.05
        errors, _ = plc.classify(record, 0.08, limits)
        self.assertTrue(any("bottom void" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
