from __future__ import annotations

import sys
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from problem_formulation_check import analyze


class ProblemFormulationCheckTests(unittest.TestCase):
    def test_complete_question_ladder_beats_restatement(self):
        weak = "问题三要求计算干燥时间。采用模型求解并给出结果。"
        strong = (
            "本问的难点是全断面而非平均值达到阈值，若仅用表面含水率作为判据会过早终止。"
            "研究对象是所有径向位置，决策目标是首次穿越时间，约束是 C<0.15。"
            "将问题三分解为固定半径模型与全场最大含水率判据。"
            "替代模型是面积平均判据，但无法满足各处均达标的硬约束。"
            "证据包括中心与表面的时序比较、粗细网格验证和传质系数敏感性。"
            "若中心仍然高于阈值，则说明全断面判据尚未满足；模型适用范围是长径比较大的中段。"
        )
        weak_result = analyze(weak)
        strong_result = analyze(strong)
        self.assertGreater(strong_result["score"], weak_result["score"] + 40)
        self.assertEqual(strong_result["band"], "ready_for_argument_plan")


if __name__ == "__main__":
    unittest.main()
