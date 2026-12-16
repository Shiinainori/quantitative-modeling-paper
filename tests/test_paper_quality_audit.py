from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from paper_quality_audit import analyze, load_doc


WEAK = """# 摘要
本文建立了一个模型。问题1给出温度。问题2给出温度。问题3得到时间。问题4得到时间。
关键词：模型

# 一、问题重述
题目给出了圆柱药材问题。

# 五、模型
温度满足方程，水分满足方程。

# 七、结果
中心温度为 33.5 °C，表面温度为 36.8 °C。
中心水分为 2.55 kg/kg，表面水分为 1.51 kg/kg。

# 八、模型评价
本文模型具有一定局限，未来可以改进。
"""


STRONG = """# 摘要
针对圆柱药材烘干中的非线性热质耦合与多时间尺度问题，本文建立统一的轴对称模型。
针对问题一，利用径向扩散时间远小于轴向时间和圆柱长径比，建立一维模型；计算得到
中心温度 33.5 °C、表面温度 36.8 °C，说明预热阶段温度梯度已进入内部。
针对问题二，引入温度与含水率相关物性，3 h 时表面水分低于中心，表明表面传质受边界
控制和内部扩散共同驱动。
针对问题三，采用全场最大含水率首次穿越判据，得到 57 h；若仅用平均值判据会低估终点，
说明全断面判据更严格。
针对问题四，采用归一化移动边界并分解物性变慢和路径缩短两种机制，最终干燥时间为
52 h，较固定域缩短约 4.6 h。模型通过粗细网格、守恒残差和参数敏感性验证。
四个问题共同表明，烘干终点由内部滞后、表面传质和几何路径的竞争共同控制；
仅用表面或平均水分会改变工艺判断。
关键词：热质耦合；移动边界；有限体积

# 一、问题分析
该问题的瓶颈在于温度与水分的时间尺度不同，并且全场阈值比平均含水量更严格。
根据径向扩散时间与长径比的量级估计，取中截面一维轴对称近似。与混合模型相比，
分布式模型能保留中心滞后的关键机制。

# 二、模型假设
药材长径比约为 12.5，端面积只占侧面积的一小部分，题设也没有给出端面与侧面不同的
边界数据，因此中截面采用一维径向近似；若端面通量显著，该处理会低估轴向水分通道。
附件只给出径向收缩，故问题四把半径历史视为外生输入而不与水分双向耦合。潜热和
水分活度参数未给出且在现有数据下不可辨识，模型因此省略这两项，并可能使表面温度
和低含水率阶段的干燥势出现方向未定的偏差。

# 三、模型建立
采用圆柱坐标热传导和水分扩散方程。选择有限体积法是因为局部守恒性质与移动边界
兼容。中心为零通量边界，表面采用对流边界。

# 三、数值求解
通过全隐式时间推进处理刚性扩散。使用粗细网格验证收敛，并计算质量收支残差。

# 四、结果分析
1800 s 时中心温度 33.5 °C、表面 36.8 °C，中心与表面差 3.2 °C，表明热量已经深入
药材；中心水分保持 2.55 kg/kg，而表面降至 1.51 kg/kg，是因为表面先与环境发生传质，
内部水分扩散较慢。
在问题三中，若改用平均含水率判据，终点会提前，但中心仍高于 0.15 kg/kg；因此全断面
最大含水率判据更符合题意。
问题四中，附录4物性使扩散系数降低，但半径由 2.0 cm 缩至 1.2 cm，两者作用方向相反；
机制分解表明路径缩短最终占主导，因此收缩模型比固定域缩短约 4.6 h。

# 五、灵敏度与局限
传质系数减半会使干燥时间显著增加，说明过程受表面传质控制。模型忽略蒸发潜热，
可能使表面温度偏高；一维近似忽略端面效应，因此结论适用于长径比较大的中段。

# 参考文献
[1] Example.
"""


class PaperQualityAuditTests(unittest.TestCase):
    def _analyze_text(self, text: str):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "paper.md"
            path.write_text(text, encoding="utf-8")
            return analyze(load_doc(path))

    def test_strong_argument_scores_above_result_report(self):
        weak = self._analyze_text(WEAK)
        strong = self._analyze_text(STRONG)
        self.assertLess(weak["score"], 55)
        self.assertGreaterEqual(strong["score"], 45)
        self.assertGreater(strong["score"], weak["score"] + 15)
        self.assertGreater(strong["scores"]["depth"], weak["scores"]["depth"])
        self.assertGreater(
            strong["metrics"]["interpretive_numeric_sentences"],
            weak["metrics"]["interpretive_numeric_sentences"],
        )

    def test_process_leak_is_critical(self):
        text = STRONG.replace(
            "# 五、灵敏度与局限",
            "# 五、能力验收与质量门\n本文通过内部流程和本 skill 完成结果文件。\n\n# 六、灵敏度与局限",
        )
        result = self._analyze_text(text)
        self.assertTrue(result["critical"])
        self.assertTrue(result["metrics"]["process_leaks"])

    def test_encoded_ai_workspace_filename_remains_a_process_leak(self):
        marker = bytes.fromhex("636c617564652e6d64").decode("ascii")
        text = STRONG.replace(
            "# 五、灵敏度与局限",
            f"# 五、灵敏度与局限\n过程说明见 {marker}。\n\n# 六、模型评价",
        )
        result = self._analyze_text(text)
        self.assertTrue(result["critical"])
        self.assertTrue(result["metrics"]["process_leaks"])

    def test_clean_code_appendix_is_not_process_leak(self):
        text = STRONG + """

A 附录：代码
全部计算使用 Python 实现，主要依赖 numpy、pandas、statsmodels、scikit-learn、
xgboost、PuLP 和 mlxtend。以下代码按问题组织。

```python
import pandas as pd
import numpy as np

def rolling_mean(series, window=5):
    return series.rolling(window).mean()
```
"""
        result = self._analyze_text(text)
        self.assertTrue(result["metrics"]["appendix_present"])
        self.assertEqual(result["metrics"]["appendix_process_leaks"], [])

    def test_table_of_contents_appendix_entry_is_not_the_appendix_start(self):
        text = STRONG.replace(
            "# 三、模型建立",
            "# 目录\nA 附录：代码 44\n\n# 三、模型建立",
        )
        text += """

A 附录：代码
正文附录从当前位置开始，使用 Python 完成计算。
"""
        result = self._analyze_text(text)
        self.assertTrue(result["metrics"]["appendix_present"])
        self.assertGreater(result["metrics"]["chars"], len(STRONG) - 100)

    def test_author_directive_in_appendix_is_critical(self):
        text = STRONG + """

# 附录
若后续正文需要使用外部方法或比较结果，应先核验来源并同步更新文献台账。
"""
        result = self._analyze_text(text)
        self.assertTrue(result["metrics"]["appendix_process_leaks"])
        self.assertTrue(any("附录" in item for item in result["critical"]))

    def test_internal_audit_registry_in_appendix_is_critical(self):
        text = STRONG + """

# 附录
审计材料：audit/、COMPILE_REPORT.md、SIMILARITY_AUDIT.json。
"""
        result = self._analyze_text(text)
        self.assertTrue(result["metrics"]["appendix_process_leaks"])
        self.assertTrue(any("附录" in item for item in result["critical"]))

    def test_legitimate_future_research_sentence_is_not_flagged(self):
        text = STRONG + """

# 附录
后续研究将进一步引入外部数据，检验模型在相邻场景中的适用性。
"""
        result = self._analyze_text(text)
        self.assertEqual(result["metrics"]["appendix_process_leaks"], [])

    def test_latex_appendix_is_audited(self):
        latex = r"""
\section{摘要}
针对中心滞后问题，本文建立径向场模型。问题一得到 33.5 °C，问题二得到 1.77 kg/kg，
问题三得到 57 h，问题四得到 52 h。四问共同表明，全场判据和内部扩散控制终点。
关键词：热质耦合
\section{问题分析}
难点是平均水分掩盖中心滞后，判据是全场最大值，替代模型若仅用平均值会提前停机。
\section{模型假设}
长径比 12.5、端面占比 8% 和题设缺失边界数据支持一维近似；若端面通量显著，
该简化会低估轴向通道。潜热参数未给出，因此省略该项并可能使表面温度偏高。
\section{模型建立}
采用方程。中心零通量，表面采用对流边界。
\section{结果}
1800 s 中心温度 33.5 °C，相比表面 36.8 °C 低 3.3 °C，表明热量已深入内部。
\section{模型评价}
局限是端面效应，敏感性和守恒残差用于验证适用边界。
\appendix
\section{代码}
若后续正文需要补充引用，应先核验来源。
"""
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "paper.tex"
            path.write_text(latex, encoding="utf-8")
            result = analyze(load_doc(path))
        self.assertTrue(result["metrics"]["appendix_present"])
        self.assertTrue(result["metrics"]["appendix_process_leaks"])
        self.assertTrue(any("附录" in item for item in result["critical"]))

    def test_process_like_assumptions_are_critical(self):
        start = STRONG.index("# 二、模型假设")
        end = STRONG.index("# 三、模型建立")
        text = STRONG[:start] + "# 二、模型假设\n本文采用以下可检验、可追踪的假设。\n1. 采用一维模型。\n2. 忽略端面。\n\n" + STRONG[end:]
        result = self._analyze_text(text)
        self.assertEqual(result["metrics"]["assumption_style"]["quality"], "process_like")
        self.assertTrue(any("模型假设" in item for item in result["critical"]))

    def test_question_sequence_passes_only_with_cross_question_synthesis(self):
        combined = self._analyze_text(STRONG)
        self.assertFalse(any("摘要" in item for item in combined["critical"]))
        without_synthesis = STRONG.replace(
            "四个问题共同表明，烘干终点由内部滞后、表面传质和几何路径的竞争共同控制；\n"
            "仅用表面或平均水分会改变工艺判断。",
            "",
        )
        result = self._analyze_text(without_synthesis)
        self.assertTrue(result["metrics"]["abstract_argument"]["question_only"])
        self.assertTrue(any("摘要" in item for item in result["critical"]))

    def test_pdf_like_bibliography_numbers_are_not_body_citations(self):
        text = STRONG.replace(
            "# 参考文献\n[1] Example.\n",
            "外部方法见[1]。\n\n# 参考文献\n[1] Example.\n[2] Second.\n[3] Third.\n[4] Fourth.\n",
        )
        result = self._analyze_text(text)
        self.assertEqual(result["metrics"]["unique_citations"], 1)
        self.assertEqual(result["metrics"]["bibliography_entries"], 4)

    def test_latex_citations_deduplicate_false_bracket_numbers(self):
        latex = r"""
\section{摘要}
摘要 问题一 问题二 问题三 问题四。模型 机制 比较 验证 局限。数值 1.0。
关键词：测试
\section{问题分析}
难点是中心滞后，判据是首次穿越阈值，替代模型若仅用平均值会过早终止。
\section{模型建立}
采用方程。\cite{alpha,beta} 与 \cite{beta}。
\section{结果}
数值 2.0，相比 1.0 高 1.0，表明机制成立。
\section{模型评价}
局限是适用边界，验证由守恒残差完成，敏感性由扰动完成。
\bibliography{refs}
"""
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "paper.tex"
            path.write_text(latex, encoding="utf-8")
            result = analyze(load_doc(path))
        self.assertEqual(result["metrics"]["unique_citations"], 2)

    def test_table_rows_do_not_pollute_narrative_depth(self):
        latex = r"""
\section{摘要}
针对热质耦合中的中心滞后问题，本文建立径向场模型。问题一得到 33.5 °C，
问题二得到 1.77 kg/kg，问题三得到 57 h，问题四得到 52 h。四问共同表明，
全场判据和内部扩散控制终点。关键词：热质耦合
\section{问题分析}
难点是平均水分掩盖中心滞后，判据是全场最大值，替代模型若仅用平均值会提前停机。
\section{模型假设}
长径比 12.5、端面占比 8% 和题设缺失边界数据支持一维近似；若端面通量显著，
该简化会低估轴向通道。潜热参数未给出，因此省略该项并可能使表面温度偏高。
\section{模型建立}
采用方程。中心零通量，表面采用对流边界。
\section{结果}
1800 s 中心温度 33.5 °C，相比表面 36.8 °C 低 3.3 °C，表明热量已深入内部。
\section{模型评价}
局限是端面效应，敏感性和守恒残差用于验证适用边界。
\begin{table}
\begin{tabular}{ll}
tabular & 1.0000 \\
tabular & 2.0000 \\
tabular & 3.0000 \\
tabular & 4.0000 \\
tabular & 5.0000 \\
\end{tabular}
\end{table}
\bibliography{refs}
"""
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "paper.tex"
            path.write_text(latex, encoding="utf-8")
            result = analyze(load_doc(path))
        self.assertLess(result["metrics"]["repeated_openings"], 4)
        self.assertLess(result["metrics"]["numeric_sentences"], 12)

    def test_template_openings_and_missing_generalization_are_flagged(self):
        text = STRONG.replace(
            "该问题的瓶颈在于温度与水分的时间尺度不同，并且全场阈值比平均含水量更严格。",
            "不是温度误差本身，而是时间尺度差异决定了建模边界。",
        ).replace(
            "采用圆柱坐标热传导和水分扩散方程。",
            "不是追求更复杂模型，而是局部守恒决定了有限体积法。采用圆柱坐标热传导和水分扩散方程。",
        )
        result = self._analyze_text(text)
        self.assertGreaterEqual(result["metrics"]["contrastive_opening_count"], 2)
        self.assertFalse(result["metrics"]["generalization_detected"])
        self.assertTrue(any("模型推广" in item for item in result["recommendations"]))


if __name__ == "__main__":
    unittest.main()
