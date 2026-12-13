from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from visual_review_pack import _page_scores, build_pack


class VisualReviewPackTests(unittest.TestCase):
    def test_page_scores_prefer_captioned_results_pages(self) -> None:
        profile = {
            "figures": {"page_locations": {"1": [4], "2": [7]}},
            "tables": {"page_locations": {"1": [5]}},
            "sections": [
                {"page": 4, "end_page": 4, "roles": ["results_and_mechanism"]},
                {"page": 7, "end_page": 7, "roles": ["limitations"]},
            ],
        }
        scores = _page_scores(profile)
        self.assertGreater(scores[4]["score"], scores[7]["score"])
        self.assertEqual(scores[5]["tables"], ["1"])

    def test_build_pack_renders_a_bounded_page_pack(self) -> None:
        try:
            import matplotlib
        except ImportError:
            self.skipTest("matplotlib unavailable")
        matplotlib.use("Agg")
        from matplotlib.backends.backend_pdf import PdfPages
        import matplotlib.pyplot as plt

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            paper = root / "paper.pdf"
            with PdfPages(paper) as pdf:
                for page in range(1, 6):
                    fig = plt.figure(figsize=(8.27, 11.69))
                    fig.text(0.5, 0.5, f"fixture page {page}", ha="center")
                    pdf.savefig(fig)
                    plt.close(fig)
            profile_path = root / "profile.json"
            profile_path.write_text(
                json.dumps(
                    {
                        "figures": {"page_locations": {"1": [4], "2": [5]}},
                        "tables": {"page_locations": {"1": [4]}},
                        "sections": [
                            {"page": 4, "end_page": 4, "roles": ["results_and_mechanism"]},
                            {"page": 5, "end_page": 5, "roles": ["validation"]},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            out_dir = root / "visual"
            manifest = build_pack(paper, profile_path, out_dir, max_pages=1, width=900)
        self.assertEqual(len(manifest["selected_pages"]), 1)
        self.assertEqual(manifest["selected_pages"][0]["page"], 4)
        self.assertIn("local images", manifest["context_policy"])


if __name__ == "__main__":
    unittest.main()
