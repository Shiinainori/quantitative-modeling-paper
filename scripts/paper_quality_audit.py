#!/usr/bin/env python3
"""Audit academic-writing depth and evidence flow in competition papers.

This tool is a diagnostic, not a peer-review grade. Lexical features surface
missing argumentative moves and compare a candidate with reference papers.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from common import read_text, utc_now, write_json_atomic


ABSTRACT_RE = re.compile(r"(?:摘\s*要|abstract)", re.I)
KEYWORDS_RE = re.compile(r"(?:关\s*键\s*[词字]|keywords?)\s*[:：]", re.I)
REFERENCE_RE = re.compile(
    r"(?m)^\s*(?:#{1,6}\s*)?(?:参\s*考\s*文\s*献|references)\s*[:：]?\s*$",
    re.I,
)
APPENDIX_RE = re.compile(
    r"(?m)^\s*(?:#{1,6}\s*)?(?:[A-Z]\s*)?(?:附\s*录(?:\s*[A-Z])?|appendix(?:\s+[A-Z])?)"
    r"\s*(?:[:：]\s*[^\n]{0,80})?\s*$",
    re.I,
)
CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
NUMBER_RE = re.compile(
    r"(?<![A-Za-z])[-+]?(?:\d+\.\d+|\d+)(?:\s*[%％])?"
    r"(?:\s*(?:°C|℃|kg|m|s|h|K|W|J|Pa|MPa|次|倍|个|篇|%))?"
)
SENTENCE_SPLIT_RE = re.compile(r"(?<=[。！？!?])\s+|\n+")
QUESTION_RE = re.compile(r"(?:针对)?问题\s*([一二三四1-4])")

MECHANISM_WORDS = (
    "表明", "说明", "意味着", "反映", "原因", "由于", "因为", "导致", "使得",
    "机制", "归因", "抵消", "主导", "控制", "驱动", "制约", "敏感", "非线性",
    "suggest", "indicate", "because", "therefore", "mechanism", "driven",
)
COMPARISON_WORDS = (
    "相比", "相较", "较之", "高于", "低于", "优于", "劣于", "不同于", "区别于",
    "替代", "反事实", "若仅", "如果仅", "保守", "严格", "compared", "whereas",
    "relative to", "higher", "lower", "instead",
)
VALIDATION_WORDS = (
    "验证", "校验", "收敛", "残差", "守恒", "质量收支", "误差", "容差", "对照",
    "交叉验证", "validate", "validation", "residual", "conservation", "tolerance",
)
METHOD_WORDS = (
    "采用", "选择", "选取", "建立", "构造", "离散", "降维", "近似", "依据",
    "必要性", "时间尺度", "无量纲", "Biot", "毕奥", "Péclet", "Pecl",
    "使用", "相比", "为了避免", "model", "approach", "method",
)
LIMITATION_WORDS = (
    "局限", "限制", "不足", "适用范围", "适用边界", "不适用", "假设", "未考虑",
    "忽略", "保守", "下界", "limitation", "assumption", "scope",
)
FORMULATION_GAP_WORDS = (
    "难点", "瓶颈", "矛盾", "尚未", "不足", "无法", "难以", "失效", "冲突",
    "bottleneck", "gap", "failure", "cannot", "trade-off",
)
FORMULATION_CRITERION_WORDS = (
    "判据", "指标", "阈值", "首次穿越", "终止条件", "可检验", "可观测", "误差",
    "criterion", "metric", "threshold", "observable", "tolerance", "falsif",
)
FORMULATION_ALT_WORDS = (
    "替代", "基线", "反事实", "若仅", "简化模型", "候选模型", "对照",
    "baseline", "counterfactual", "alternative", "instead",
)
SENSITIVITY_WORDS = (
    "灵敏度", "敏感性", "参数扰动", "鲁棒性", "弹性", "扰动", "scenario",
    "sensitivity", "robustness",
)
_AI_WORKSPACE_MARKER = bytes.fromhex("636c617564652e6d64").decode("ascii")
PROCESS_LEAKS = (
    "能力验收", "质量门", "证据链", "本技能", "本 skill", "内部流程", "自动审计",
    "检查器", "通过断言", "ok=true", "figures/*.json", "results.md",
    "modeling_report.md", _AI_WORKSPACE_MARKER, "可检验、可追踪", "可追踪",
    "工作流", "结果文件已生成", "流程日志", "运行日志", "产物清单",
)
AI_FLUFF = (
    "具有重要的理论意义和实践价值", "深入探讨", "创新性地", "值得注意的是",
    "综上所述", "赋能", "抓手", "闭环", "兜底", "对齐", "颗粒度",
    "delve", "pivotal", "noteworthy", "it is worth noting",
)
CONTRASTIVE_TEMPLATE_RE = re.compile(
    r"(?:不是|并非|并不是)[^。！？!?\n]{0,80}?(?:而是|才)[^。！？!?\n]{0,80}"
)
CONTRASTIVE_OPENING_RE = re.compile(r"^\s*(?:不是|并非|并不是)")
GENERALIZATION_WORDS = (
    "模型推广", "模型迁移", "可迁移", "迁移到", "推广到", "泛化能力", "泛化到",
    "generalization", "generalize", "transferable",
)
ABSTRACT_STEP_WORDS = (
    "首先", "其次", "接着", "然后", "随后", "最后", "第一步", "第二步", "第三步",
    "first", "then", "next", "finally",
)
ABSTRACT_SYNTHESIS_WORDS = (
    "四问共同", "各问共同", "总体", "贯穿全文", "跨问", "统一表明",
    "这些结果共同", "综上", "由此可以", "整体上", "综合来看", "共同说明",
    "共同表明", "最终结论",
    "collectively", "overall", "taken together",
)
ABSTRACT_THESIS_WORDS = (
    "不能", "不足", "难点", "矛盾", "取决于", "必须", "核心", "关键在于",
    "无法", "失效", "冲突", "决定", "rather than", "cannot", "depends on",
)
ASSUMPTION_EVIDENCE_WORDS = (
    "题设", "题目", "附件", "附录", "根据", "由", "因为", "长径比", "端面",
    "面积占比", "占比", "时间尺度", "量级", "Biot", "毕奥", "无量纲", "数据",
    "未给出", "不可辨识", "各向同性", "均匀", "实验", "表", "图",
)
ASSUMPTION_IMPACT_WORDS = (
    "因此", "从而", "使", "影响", "导致", "改变", "高估", "低估", "偏差",
    "适用", "限制", "仅能", "不能", "可能偏", "方向", "边界", "therefore",
    "affect", "bias", "underestimate", "overestimate", "valid",
)
ASSUMPTION_META_WORDS = (
    "本文采用以下", "以下假设", "可检验、可追踪", "可审计", "本文假设",
)

AUTHOR_PROCESS_PATTERNS = (
    (
        "若后续正文…应先",
        re.compile(
            r"(?:若|如果)\s*(?:后续|以后|之后)?\s*(?:正文|论文|稿件|本稿)"
            r"[^。！？!?\n]{0,100}?(?:应|须|需|必须|务必|先|再)"
            r"[^。！？!?\n]{0,140}",
            re.I,
        ),
    ),
    (
        "不能仅凭标题或记忆",
        re.compile(
            r"不能(?:仅|只)?凭(?:标题|记忆|印象)"
            r"[^。！？!?\n]{0,80}?(?:参考文献|文献|补写|补引|引用)",
            re.I,
        ),
    ),
    (
        "不能把结果文件当作证据",
        re.compile(
            r"(?:不能|不得|不要)把[^。！？!?\n]{0,80}?"
            r"(?:结果文件|报告文件|检查结果|审计结果)"
            r"[^。！？!?\n]{0,60}?(?:当作|作为)"
            r"[^。！？!?\n]{0,50}?(?:证据|结论)",
            re.I,
        ),
    ),
    (
        "内部审计/构建文件",
        re.compile(
            r"(?i)(?:\baudit[/\\]|\bCOMPILE_REPORT(?:\.md)?\b|"
            r"\bSIMILARITY_AUDIT(?:\.json)?\b|\bWORKFLOW_CHECK\b|"
            r"\bPAPER_QUALITY_AUDIT\b|\bSKILL_SELF_CHECK\b|"
            r"\bLITERATURE_AUDIT(?:\.json)?\b)"
        ),
    ),
    (
        "内部流程报告",
        re.compile(r"质量门|能力验收|内部流程|工作流报告|检查报告|审计报告|构建报告", re.I),
    ),
)


@dataclass
class PaperDoc:
    path: Path
    raw: str
    text: str
    appendix: str
    abstract: str
    references: str
    source_kind: str
    citation_keys: list[str] = field(default_factory=list)


def _latex_clean(text: str) -> str:
    text = re.sub(r"(?<!\\)%.*", "", text)
    text = re.sub(r"\\begin\{lstlisting\}.*?\\end\{lstlisting\}", " ", text, flags=re.S)
    text = re.sub(r"\\begin\{verbatim\}.*?\\end\{verbatim\}", " ", text, flags=re.S)
    for environment in ("figure", "table", "longtable", "equation", "align", "array"):
        text = re.sub(
            rf"\\begin\{{{environment}\*?\}}.*?\\end\{{{environment}\*?\}}",
            " ",
            text,
            flags=re.S,
        )
    text = re.sub(r"\\begin\{(?:figure|table|equation|align|array|longtable)\*?\}", " ", text)
    text = re.sub(r"\\end\{(?:figure|table|equation|align|array|longtable)\*?\}", " ", text)
    text = re.sub(r"\\(?:cite|upcite|citep|citet)\*?(?:\[[^\]]*\])?\{([^{}]+)\}", r" [\1] ", text)
    text = re.sub(r"\\(?:ref|eqref|autoref)\{[^{}]+\}", " ", text)
    text = re.sub(r"\\(?:label|index)\{[^{}]+\}", " ", text)
    text = re.sub(r"\\(?:includegraphics)(?:\[[^\]]*\])?\{[^{}]+\}", " ", text)
    text = re.sub(r"\\(?:section|subsection|subsubsection)\*?\{([^{}]*)\}", r"\n\1\n", text)
    text = re.sub(r"\\(?:textbf|textit|emph|underline|text|mathrm|mathbf)\{([^{}]*)\}", r"\1", text)
    text = re.sub(r"\\[A-Za-z]+\*?(?:\[[^\]]*\])?", " ", text)
    text = text.replace("\\\\", "\n").replace("~", " ")
    text = re.sub(r"[{}$]", " ", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _read_latex_tree(path: Path) -> str:
    base = path.parent
    seen: set[Path] = set()

    def visit(current: Path, depth: int = 0) -> str:
        if depth > 8 or current in seen:
            return ""
        seen.add(current)
        text = read_text(current)

        def replace_input(match: re.Match[str]) -> str:
            value = match.group(1).strip()
            candidate = base / value
            if not candidate.suffix:
                candidate = candidate.with_suffix(".tex")
            if candidate.is_file():
                return visit(candidate.resolve(), depth + 1)
            return ""

        return re.sub(r"\\input\{([^{}]+)\}", replace_input, text)

    return visit(path.resolve())


def _pdf_text(path: Path) -> str:
    try:
        import pypdfium2 as pdfium
    except ImportError as exc:
        raise RuntimeError("PDF input requires pypdfium2") from exc
    pdf = pdfium.PdfDocument(str(path))
    return "\n".join(pdf[index].get_textpage().get_text_range() for index in range(len(pdf)))


def load_doc(path: Path) -> PaperDoc:
    path = path.resolve()
    if path.is_dir():
        path = path / "main.tex"
    if not path.is_file():
        raise FileNotFoundError(path)
    if path.suffix.lower() == ".pdf":
        raw = _pdf_text(path)
        text = raw
        appendix = ""
        kind = "pdf"
    elif path.suffix.lower() == ".tex":
        raw = _read_latex_tree(path)
        latex_appendix = re.search(r"(?m)^\s*\\appendix\b.*$", raw)
        if latex_appendix:
            text = _latex_clean(raw[: latex_appendix.start()])
            appendix = raw[latex_appendix.start():]
        else:
            text = _latex_clean(raw)
            appendix = ""
        kind = "latex"
    elif path.suffix.lower() in {".md", ".txt"}:
        raw = read_text(path)
        text = raw
        appendix = ""
        kind = "text"
    else:
        raise ValueError(f"unsupported input: {path}")

    appendix_matches = [
        match
        for match in APPENDIX_RE.finditer(text)
        if not re.search(r"(?:\s*\.\s*){3,}|\s+\d{1,4}\s*$", match.group(0))
    ]
    if appendix_matches:
        appendix = text[appendix_matches[0].start():]
        text = text[:appendix_matches[0].start()]

    abstract = ""
    keyword_match = KEYWORDS_RE.search(text)
    abstract_match = ABSTRACT_RE.search(text)
    if abstract_match:
        end = keyword_match.start() if keyword_match and keyword_match.start() > abstract_match.end() else min(len(text), abstract_match.end() + 3500)
        abstract = text[abstract_match.end():end]

    references = ""
    reference_matches = list(REFERENCE_RE.finditer(text))
    if reference_matches:
        references = text[reference_matches[-1].end():]

    citations: list[str] = []
    if kind == "latex":
        # LaTeX citations come only from citation commands. Counting bracketed
        # text in the source would also count labels, option lists, and
        # bibliography entry numbers.
        for group in re.findall(
            r"\\(?:cite|upcite|citep|citet|nocite)\*?(?:\[[^\]]*\])?\{([^{}]+)\}",
            raw,
        ):
            citations.extend(item.strip() for item in group.split(",") if item.strip())
    else:
        # PDF/text bibliographies often print [1], [2], ... and those must not
        # be mistaken for body citations. Strip the references section first.
        body_for_citations = text
        if reference_matches:
            body_for_citations = text[: reference_matches[-1].start()]
        citations = re.findall(
            r"\[\s*\d{1,3}(?:\s*[,，\-–]\s*\d{1,3})*\s*\]",
            body_for_citations,
        )
    return PaperDoc(path, raw, text, appendix, abstract, references, kind, citations)


def _sentences(text: str) -> list[str]:
    return [chunk.strip() for chunk in SENTENCE_SPLIT_RE.split(text) if chunk.strip()]


def _count_words(text: str, words: tuple[str, ...]) -> int:
    lowered = text.lower()
    return sum(lowered.count(word.lower()) for word in words)


def _process_leak_hits(text: str) -> list[str]:
    hits = [word for word in PROCESS_LEAKS if word.lower() in text.lower()]
    for _, pattern in AUTHOR_PROCESS_PATTERNS:
        match = pattern.search(text)
        if match:
            hits.append(re.sub(r"\s+", " ", match.group(0)).strip()[:100])
    return list(dict.fromkeys(hits))


def _per_10k(value: int, text: str) -> float:
    chars = max(len(CJK_RE.findall(text)) + len(re.findall(r"[A-Za-z]+", text)), 1)
    return value * 10000.0 / chars


def _bibliography_entries(doc: PaperDoc) -> int:
    if doc.source_kind == "latex":
        entries = len(re.findall(r"(?m)^\s*@\w+\s*\{", doc.raw))
        for group in re.findall(r"\\(?:bibliography|addbibresource)\{([^{}]+)\}", doc.raw):
            for item in group.split(","):
                name = item.strip()
                if not name:
                    continue
                bib_path = doc.path.parent / (name if name.lower().endswith(".bib") else f"{name}.bib")
                if bib_path.is_file():
                    entries += len(re.findall(r"(?m)^\s*@\w+\s*\{", read_text(bib_path)))
        return entries
    numbers = {
        int(value)
        for value in re.findall(r"(?m)^\s*\[(\d+)\]", doc.references)
        if value.isdigit()
    }
    return len(numbers)


def _section_presence(text: str) -> dict[str, bool]:
    lowered = text.lower()
    return {
        "problem_analysis": any(word in lowered for word in ("问题分析", "问题背景", "problem analysis")),
        "assumptions": any(word in lowered for word in ("模型假设", "基本假设", "assumptions")),
        "model": any(word in lowered for word in ("控制方程", "模型建立", "数学模型", "方程", "model formulation")),
        "solution": any(word in lowered for word in ("数值方法", "求解", "算法", "solution", "solver")),
        "validation": any(word in lowered for word in VALIDATION_WORDS),
        "results": any(word in lowered for word in ("结果与分析", "结果", "results")),
        "sensitivity": any(word in lowered for word in SENSITIVITY_WORDS),
        "evaluation": any(word in lowered for word in ("模型评价", "模型局限", "局限", "不足", "limitations")),
        "references": bool(REFERENCE_RE.search(text)),
    }


def _question_coverage(text: str) -> dict[str, int]:
    aliases = {"一": "1", "二": "2", "三": "3", "四": "4", "1": "1", "2": "2", "3": "3", "4": "4"}
    found: dict[str, int] = {}
    for match in QUESTION_RE.finditer(text):
        key = aliases.get(match.group(1))
        if key:
            found[key] = found.get(key, 0) + 1
    return found


def section_has(text: str, words: tuple[str, ...]) -> bool:
    return any(word.lower() in text.lower() for word in words)


def _assumption_block(text: str) -> str:
    heading = re.compile(
        r"(?m)^\s*(?:#{1,6}\s*)?(?:(?:[一二三四五六七八九十]+|\d+(?:\.\d+)*)[、.．]?\s*)?"
        r"(?:模型假设|基本假设|assumptions?)\s*[：:]?\s*$",
        re.I,
    )
    match = heading.search(text)
    if not match:
        return ""
    tail = text[match.end():]
    next_heading = re.search(
        r"(?m)^\s*(?:#{1,6}\s*)?(?:(?:[一二三四五六七八九十]+|\d+(?:\.\d+)*)[、.．]?\s*)?"
        r"(?:符号(?:与物性|说明)?|模型建立|控制方程|数值方法|求解方法|"
        r"结果与分析|模型评价|模型局限|references?)\s*[：:]?\s*$",
        tail,
        re.I,
    )
    if next_heading:
        tail = tail[:next_heading.start()]
    return tail[:6000].strip()


def _abstract_paragraphs(abstract: str) -> list[str]:
    normalized = re.sub(r"\n{2,}", "\f", abstract)
    normalized = re.sub(r"\n+", " ", normalized)
    paragraphs = [re.sub(r"\s+", " ", part).strip() for part in normalized.split("\f")]
    useful = []
    for paragraph in paragraphs:
        compact = re.sub(r"\s+", "", paragraph)
        if len(CJK_RE.findall(compact)) + len(re.findall(r"[A-Za-z]+", compact)) < 8:
            continue
        useful.append(paragraph)
    return useful


def _abstract_argument(abstract: str) -> dict[str, Any]:
    paragraphs = _abstract_paragraphs(abstract)
    question_count = len(set(QUESTION_RE.findall(abstract)))
    question_indices = [
        index for index, paragraph in enumerate(paragraphs) if QUESTION_RE.search(paragraph)
    ]
    question_paragraphs = [paragraphs[index] for index in question_indices]
    opening = " ".join(paragraphs[:2])
    thesis = bool(
        len(opening) >= 80
        and section_has(opening, ABSTRACT_THESIS_WORDS)
        and section_has(opening, MECHANISM_WORDS + COMPARISON_WORDS + ("建立", "模型", "判据"))
    )
    synthesis = section_has(abstract, ABSTRACT_SYNTHESIS_WORDS)
    question_depth = sum(
        section_has(paragraph, MECHANISM_WORDS + COMPARISON_WORDS)
        for paragraph in question_paragraphs
    )
    argument_paragraphs = sum(
        bool(NUMBER_RE.search(paragraph))
        or section_has(paragraph, MECHANISM_WORDS + COMPARISON_WORDS)
        for paragraph in paragraphs
    )
    long_unstructured_abstract = (
        len(abstract) >= 700
        and section_has(abstract, MECHANISM_WORDS + COMPARISON_WORDS)
        and len(NUMBER_RE.findall(abstract)) >= 4
    )
    coverage_units = max(
        question_count,
        min(4, max(0, argument_paragraphs - 1)),
        4 if long_unstructured_abstract else 0,
    )
    step_chain = _count_words(abstract, ABSTRACT_STEP_WORDS)
    question_only = question_count >= 3 and not synthesis
    process_like = step_chain >= 3 or question_only or (not thesis and step_chain >= 2)
    return {
        "paragraphs": len(paragraphs),
        "question_count": question_count,
        "question_paragraphs": len(question_paragraphs),
        "question_depth": question_depth,
        "argument_paragraphs": argument_paragraphs,
        "coverage_units": coverage_units,
        "thesis": thesis,
        "synthesis": synthesis,
        "step_chain_words": step_chain,
        "question_only": question_only,
        "process_like": process_like,
    }


def _assumption_style(doc: PaperDoc, block: str) -> dict[str, Any]:
    if not block:
        return {
            "quality": "missing",
            "chars": 0,
            "evidence_hits": [],
            "impact_hits": [],
            "process_hits": [],
            "scale_justification": False,
        }
    evidence_hits = [word for word in ASSUMPTION_EVIDENCE_WORDS if word.lower() in block.lower()]
    impact_hits = [word for word in ASSUMPTION_IMPACT_WORDS if word.lower() in block.lower()]
    process_hits = [
        word for word in PROCESS_LEAKS + ASSUMPTION_META_WORDS if word.lower() in block.lower()
    ]
    scale_justification = bool(
        re.search(r"长径比|端面|面积占比|时间尺度|量级|Biot|毕奥|无量纲|不可辨识|未给出", block, re.I)
    )
    if process_hits:
        quality = "process_like"
    elif len(evidence_hits) >= 2 and impact_hits and (scale_justification or len(block) >= 260):
        quality = "strong"
    elif evidence_hits and impact_hits:
        quality = "developing"
    else:
        quality = "weak"
    enumerated_items = len(re.findall(r"\\item", doc.raw)) + len(
        re.findall(r"(?m)^\s*(?:\d+[.)]|[-*])\s+", doc.raw)
    )
    return {
        "quality": quality,
        "chars": len(block),
        "evidence_hits": evidence_hits[:10],
        "impact_hits": impact_hits[:10],
        "process_hits": list(dict.fromkeys(process_hits))[:10],
        "scale_justification": scale_justification,
        "enumerated_items_in_source": enumerated_items,
    }


def analyze(doc: PaperDoc) -> dict[str, Any]:
    text = doc.text
    abstract = doc.abstract
    sentences = _sentences(text)
    numeric_sentences = [sentence for sentence in sentences if NUMBER_RE.search(sentence)]
    interpretive = [
        sentence
        for sentence in numeric_sentences
        if any(word.lower() in sentence.lower() for word in MECHANISM_WORDS + COMPARISON_WORDS)
    ]
    comparison = _count_words(text, COMPARISON_WORDS)
    mechanism = _count_words(text, MECHANISM_WORDS)
    validation = _count_words(text, VALIDATION_WORDS)
    sensitivity = _count_words(text, SENSITIVITY_WORDS)
    limitations = _count_words(text, LIMITATION_WORDS)
    formulation_gap = _count_words(text, FORMULATION_GAP_WORDS)
    formulation_criterion = _count_words(text, FORMULATION_CRITERION_WORDS)
    formulation_alternative = _count_words(text, FORMULATION_ALT_WORDS)
    process_hits = _process_leak_hits(text)
    appendix_process_hits = _process_leak_hits(doc.appendix)
    all_process_hits = list(dict.fromkeys(process_hits + appendix_process_hits))
    fluff_hits = [word for word in AI_FLUFF if word.lower() in text.lower()]
    contrastive_templates = CONTRASTIVE_TEMPLATE_RE.findall(text)
    contrastive_template_count = len(contrastive_templates)
    generalization_hits = [word for word in GENERALIZATION_WORDS if word.lower() in text.lower()]
    sections = _section_presence(text)
    questions = _question_coverage(text)
    abstract_questions = _question_coverage(abstract)
    abstract_numbers = len(
        {
            match.group(0).strip()
            for match in NUMBER_RE.finditer(abstract)
            if re.search(r"\d", match.group(0))
        }
    )
    abstract_mechanism = _count_words(abstract, MECHANISM_WORDS)
    abstract_comparison = _count_words(abstract, COMPARISON_WORDS)
    abstract_validation = _count_words(abstract, VALIDATION_WORDS)
    abstract_limitation = _count_words(abstract, LIMITATION_WORDS)
    abstract_argument = _abstract_argument(abstract)
    assumption_block = _assumption_block(text)
    assumption_style = _assumption_style(doc, assumption_block)

    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    substantive_paragraphs = [
        paragraph
        for paragraph in paragraphs
        if len(CJK_RE.findall(paragraph)) >= 45
        and section_has(
            paragraph,
            MECHANISM_WORDS + COMPARISON_WORDS + VALIDATION_WORDS + METHOD_WORDS,
        )
    ]
    repeated_openings = 0
    if paragraphs:
        opening_counts: dict[str, int] = {}
        for paragraph in paragraphs:
            opening_text = re.sub(r"^\s*(?:#{1,6}\s*[^\n]*\n)+", "", paragraph)
            opening = re.sub(r"\s+", "", opening_text)[:8]
            if len(opening) >= 4:
                opening_counts[opening] = opening_counts.get(opening, 0) + 1
        repeated_openings = max(opening_counts.values(), default=0)
    contrastive_opening_count = sum(
        bool(CONTRASTIVE_OPENING_RE.match(re.sub(r"^\s*(?:#{1,6}\s*[^\n]*\n)+", "", paragraph)))
        for paragraph in paragraphs
    )

    bullet_lists = len(re.findall(r"\\begin\{itemize\}|\\begin\{enumerate\}", doc.raw, re.I))
    long_sentences = sum(
        len(CJK_RE.findall(sentence)) > 100 or len(re.findall(r"[A-Za-z]+", sentence)) > 60
        for sentence in sentences
    )

    per_10k = {
        "mechanism": round(_per_10k(mechanism, text), 3),
        "comparison": round(_per_10k(comparison, text), 3),
        "validation": round(_per_10k(validation, text), 3),
        "interpretive_numeric_sentences": round(_per_10k(len(interpretive), text), 3),
        "citations": round(_per_10k(len(doc.citation_keys), text), 3),
    }

    bibliography_entries = _bibliography_entries(doc)
    structure_score = 7.0 * sum(sections.values()) / len(sections)
    formulation_score = min(
        9.0,
        2.5 * bool(sections["problem_analysis"])
        + 2.0 * bool(formulation_gap)
        + 2.0 * bool(formulation_criterion)
        + 1.5 * bool(formulation_alternative)
        + 1.0 * bool(validation),
    )
    abstract_question_score = min(5.0, 1.25 * abstract_argument["coverage_units"])
    abstract_number_score = min(2.0, 0.5 * min(abstract_numbers, 4))
    abstract_score = min(
        14.0,
        abstract_question_score
        + abstract_number_score
        + 2.0 * bool(abstract_mechanism)
        + 1.5 * bool(abstract_comparison)
        + 1.0 * bool(abstract_validation)
        + 1.0 * bool(abstract_limitation)
        + 1.0 * bool(abstract_argument["thesis"])
        + 1.5 * bool(abstract_argument["synthesis"]),
    )
    argument_score = min(
        18.0,
        5.0 * sum(sections[key] for key in ("problem_analysis", "assumptions", "model", "solution", "validation")) / 5.0
        + 3.0 * min(1.0, _count_words(text, METHOD_WORDS) / 35.0)
        + 3.0 * min(1.0, comparison / 20.0)
        + 3.0 * min(1.0, mechanism / 80.0)
        + 1.0 * (assumption_style["quality"] == "strong")
        + 1.0 * bool(sensitivity)
        + 1.0 * bool(limitations)
        + 1.0 * bool(section_has(text, ("时间尺度", "毕奥", "Biot", "无量纲", "降维"))),
    )
    interpretation_ratio = len(interpretive) / max(len(numeric_sentences), 1)
    result_score = min(
        19.0,
        10.0 * min(1.0, len(interpretive) / 36.0)
        + 4.0 * min(1.0, len(numeric_sentences) / 180.0)
        + 3.0 * min(1.0, comparison / 20.0)
        + 3.0 * min(1.0, mechanism / 80.0),
    )
    body_chars = len(text)
    depth_units = max(len(substantive_paragraphs), len(interpretive)) if doc.source_kind == "pdf" else len(substantive_paragraphs)
    depth_score = min(8.0, 8.0 * depth_units / 45.0)
    evidence_score = min(
        8.0,
        3.0 * bool(validation)
        + 2.5 * bool(sensitivity)
        + 2.5 * bool(limitations)
        + 2.0 * bool(re.search(r"守恒|残差|质量收支|conservation|residual", text, re.I)),
    )
    unique_citations = len(set(doc.citation_keys))
    literature_score = min(5.0, 3.0 * min(1.0, bibliography_entries / 5.0) + 2.0 * min(1.0, unique_citations / 3.0))
    language_penalty = min(
        4.0,
        1.2 * len(all_process_hits)
        + 0.4 * len(fluff_hits)
        + 0.4 * bullet_lists
        + 0.15 * max(0, contrastive_template_count - 3),
    )
    language_score = max(0.0, 4.0 - language_penalty)
    assumption_rhetoric = 1.0 if assumption_style["quality"] == "strong" else 0.5 if assumption_style["quality"] == "developing" else 0.0
    rhetoric_score = min(
        8.0,
        1.5 * bool(abstract_argument["thesis"])
        + 2.0 * bool(abstract_argument["synthesis"])
        + min(2.0, 0.5 * abstract_argument["question_depth"])
        + 1.0 * (not abstract_argument["process_like"])
        + assumption_rhetoric
        + 1.0 * bool(assumption_style["evidence_hits"] and assumption_style["impact_hits"])
        + 0.5 * (not all_process_hits),
    )
    raw_score = round(
        structure_score + formulation_score + abstract_score + argument_score + result_score + depth_score
        + evidence_score + literature_score + language_score + rhetoric_score,
        1,
    )

    recommendations: list[str] = []
    if abstract_argument["coverage_units"] < 4:
        recommendations.append("摘要应逐问说明问题、方法、关键结果、机制或边界，而不是只给统一概述。")
    if not abstract_argument["thesis"]:
        recommendations.append("摘要开头没有形成问题特定的中心命题；应先说明朴素答案为何不足以及全文要检验什么。")
    if abstract_argument["question_count"] >= 3 and not abstract_argument["synthesis"]:
        recommendations.append("摘要按问题分段但缺少跨问综合；应说明各问共同建立了什么判断、由哪项比较支撑、适用到哪里。")
    if abstract_argument["step_chain_words"] >= 3:
        recommendations.append("摘要出现连续“首先、然后、最后”式步骤叙述，应改为机制、判据或决策上的递进。")
    if abstract_mechanism == 0 or abstract_comparison == 0:
        recommendations.append("摘要缺少机制解释或替代方案比较，应说明结果为何如此、与何种基线或判据相比。")
    if formulation_gap == 0 or formulation_criterion == 0:
        recommendations.append("问题提出缺少“现有答案为何不足”和可检验判据，应先把题目改写为可证伪的问题。")
    if formulation_alternative == 0:
        recommendations.append("问题分析没有记录替代模型、基线或反事实，无法说明为何采用当前建模路径。")
    if not section_has(text, ("时间尺度", "毕奥", "Biot", "无量纲", "降维")):
        recommendations.append("在建模前补充降维依据或时间尺度分析，解释为什么一维或径向近似成立。")
    if assumption_style["quality"] == "missing":
        recommendations.append("没有识别到模型假设；至少应说明决定计算域、边界和结果解释的关键简化。")
    elif assumption_style["quality"] == "weak":
        recommendations.append("假设只有断言，缺少题设/数据依据、模型影响或偏差方向；关键假设应改成科学简化论证。")
    elif assumption_style["quality"] == "process_like":
        recommendations.append("假设段出现流程或审计语言，应说明具体简化依据以及该简化对模型和结论的影响。")
    if comparison < 4:
        recommendations.append("结果部分缺少有意义的比较；至少加入替代判据、基线或反事实情景。")
    if mechanism < 10:
        recommendations.append("数值结果后的机制解释不足，应使用“数值—原因—推论—边界”链条。")
    if depth_units < 30:
        recommendations.append(
            f"仅识别到约 {depth_units} 个承载机制、比较或验证的实质单元；"
            "需要补足模型选择依据、逐问结果解释和比较，而不是单纯增加字数。"
        )
    if len(interpretive) < 20:
        recommendations.append(
            f"只有 {len(interpretive)} 个数值句进一步解释原因或比较，结果多为报数而非论证。"
        )
    if sensitivity < 2:
        recommendations.append("缺少灵敏度或鲁棒性分析，无法说明结论对关键参数的依赖。")
    if limitations < 3:
        recommendations.append("局限与适用范围不足，应说明模型不适用的条件和可能偏差方向。")
    if bibliography_entries < 3:
        recommendations.append("外部文献支撑偏少；补充真实的方法来源、对照研究或数据依据。")
    if process_hits:
        recommendations.append("正文检测到工程流程语汇，应改写为读者视角的学术表述：" + "、".join(process_hits[:6]))
    if appendix_process_hits:
        recommendations.append(
            "附录检测到内部审计/构建文件或面向作者的流程指令；附录应只保留复现所需的环境、代码、数据和输出。"
        )
    if fluff_hits:
        recommendations.append("正文存在口号式或模板化表达，应删除并替换为具体事实：" + "、".join(fluff_hits[:6]))
    if bullet_lists:
        recommendations.append("正文存在项目符号列表，竞赛论文主体通常应改为连贯段落。")
    if repeated_openings >= 4:
        recommendations.append("多个段落使用相同开头，需调整论证句式和承接关系。")
    if contrastive_opening_count >= 2:
        recommendations.append(
            "多个段落以“不是……而是……”或同义对比模板开头；应直接陈述机制、判据或比较结果，避免统一修辞骨架。"
        )
    elif contrastive_template_count >= 5:
        recommendations.append("正文多次使用“不是/并非……而是……”结构；保留确有科学必要的对比，其余改为直接命题。")
    if sum(questions.values()) >= 3 and not generalization_hits:
        recommendations.append(
            "多问题论文缺少模型推广或迁移边界；应说明可复用的状态、信息集、结算和反事实结构，以及对象改变时必须重建的约束。"
        )

    critical: list[str] = []
    if not abstract:
        critical.append("没有识别到摘要。")
    if not sections["results"]:
        critical.append("没有识别到结果章节。")
    if not sections["evaluation"]:
        critical.append("没有识别到模型评价、局限或适用边界。")
    if process_hits:
        critical.append("正文出现工程流程语汇或面向作者的指令：" + "、".join(process_hits[:6]))
    if appendix_process_hits:
        critical.append("附录出现内部审计/构建文件登记或面向作者的流程指令：" + "、".join(appendix_process_hits[:6]))
    if assumption_style["quality"] == "process_like":
        critical.append(
            "模型假设写成流程声明或缺少科学依据："
            + "、".join(assumption_style["process_hits"][:6])
        )
    if abstract_argument["question_count"] >= 3 and not abstract_argument["synthesis"]:
        critical.append("摘要逐问展开但没有任何跨问综合，呈任务流水账而非论文摘要。")

    score = round(min(raw_score, 67.0) if critical else raw_score, 1)
    band = "needs_revision" if critical or score < 68 else "strong" if score >= 78 else "developing"
    return {
        "path": str(doc.path),
        "source_kind": doc.source_kind,
        "score_type": "lexical_rhetoric_index",
        "score_scope": "Diagnostic only. Page structure, argument roles, figure evidence, and citation support require separate audits.",
        "character_count_used_as_page_proxy": False,
        "score": score,
        "raw_score": raw_score,
        "band": band,
        "scores": {
            "structure": round(structure_score, 1),
            "formulation": round(formulation_score, 1),
            "abstract": round(abstract_score, 1),
            "argument": round(argument_score, 1),
            "results": round(result_score, 1),
            "depth": round(depth_score, 1),
            "evidence": round(evidence_score, 1),
            "literature": round(literature_score, 1),
            "language": round(language_score, 1),
            "rhetoric": round(rhetoric_score, 1),
        },
        "metrics": {
            "chars": len(text),
            "substantive_paragraphs": len(substantive_paragraphs),
            "depth_units": depth_units,
            "sentences": len(sentences),
            "numeric_sentences": len(numeric_sentences),
            "interpretive_numeric_sentences": len(interpretive),
            "comparison_words": comparison,
            "mechanism_words": mechanism,
            "validation_words": validation,
            "sensitivity_words": sensitivity,
            "limitation_words": limitations,
            "formulation_gap_words": formulation_gap,
            "formulation_criterion_words": formulation_criterion,
            "formulation_alternative_words": formulation_alternative,
            "unique_citations": unique_citations,
            "bibliography_entries": bibliography_entries,
            "sections": sections,
            "questions": questions,
            "abstract_questions": abstract_questions,
            "abstract_numbers": abstract_numbers,
            "abstract_argument": abstract_argument,
            "assumption_style": assumption_style,
            "process_leaks": process_hits,
            "appendix_present": bool(doc.appendix),
            "appendix_chars": len(doc.appendix),
            "appendix_process_leaks": appendix_process_hits,
            "ai_fluff": fluff_hits,
            "bullet_lists": bullet_lists,
            "repeated_openings": repeated_openings,
            "contrastive_template_count": contrastive_template_count,
            "contrastive_opening_count": contrastive_opening_count,
            "generalization_detected": bool(generalization_hits),
            "generalization_hits": generalization_hits,
            "long_sentences": long_sentences,
            "per_10k": per_10k,
        },
        "recommendations": recommendations,
        "critical": critical,
    }


def reference_comparison(candidate: dict[str, Any], references: list[dict[str, Any]]) -> dict[str, Any]:
    if not references:
        return {}
    keys = ("mechanism", "comparison", "validation", "interpretive_numeric_sentences", "citations")
    summary = {}
    for key in keys:
        values = [ref["metrics"]["per_10k"][key] for ref in references]
        mean = sum(values) / len(values)
        candidate_value = candidate["metrics"]["per_10k"][key]
        summary[key] = {
            "candidate": candidate_value,
            "reference_mean": round(mean, 3),
            "ratio": round(candidate_value / mean, 3) if mean else None,
        }
    for key in ("substantive_paragraphs", "numeric_sentences", "interpretive_numeric_sentences", "bibliography_entries"):
        values = [ref["metrics"][key] for ref in references]
        mean = sum(values) / len(values)
        candidate_value = candidate["metrics"][key]
        summary[key] = {
            "candidate": candidate_value,
            "reference_mean": round(mean, 3),
            "ratio": round(candidate_value / mean, 3) if mean else None,
        }
    return summary


def _markdown(report: dict[str, Any]) -> str:
    candidate = report["candidate"]
    lines = [
        "# Paper Quality Audit",
        "",
        "> 这是词法与修辞信号索引，不是论文质量评分。正文页段、论证角色、图表证据和文献支持必须由独立审计检查，也不能用字符数代替页数。",
        "",
        f"- Candidate: `{candidate['path']}`",
        f"- Score: **{candidate['score']} / 100** ({candidate['band']})",
        f"- Raw weighted score before mandatory-revision cap: **{candidate.get('raw_score', candidate['score'])} / 100**",
        "",
        "## Dimension Scores",
        "",
        "| Dimension | Score |",
        "|---|---:|",
    ]
    for name, value in candidate["scores"].items():
        lines.append(f"| {name} | {value} |")
    lines += ["", "## Metrics", ""]
    for key, value in candidate["metrics"]["per_10k"].items():
        lines.append(f"- {key}: {value} per 10k chars")
    abstract = candidate["metrics"].get("abstract_argument", {})
    if abstract:
        lines += [
            "",
            "## Abstract Rhetoric",
            "",
            f"- Thesis detected: {abstract.get('thesis')}",
            f"- Question count: {abstract.get('question_count')}",
            f"- Cross-question synthesis detected: {abstract.get('synthesis')}",
            f"- Step-chain words: {abstract.get('step_chain_words')}",
            f"- Question-only/process-like: {abstract.get('process_like')}",
        ]
    assumptions = candidate["metrics"].get("assumption_style", {})
    if assumptions:
        lines += [
            "",
            "## Assumption Rhetoric",
            "",
            f"- Quality: {assumptions.get('quality')}",
            f"- Evidence markers: {', '.join(assumptions.get('evidence_hits', [])) or 'none'}",
            f"- Impact/bias markers: {', '.join(assumptions.get('impact_hits', [])) or 'none'}",
            f"- Process leaks: {', '.join(assumptions.get('process_hits', [])) or 'none'}",
            f"- Dimensional/identifiability basis: {assumptions.get('scale_justification')}",
        ]
    lines += [
        "",
        "## Appendix Rhetoric",
        "",
        f"- Appendix detected: {candidate['metrics'].get('appendix_present', False)}",
        f"- Appendix characters: {candidate['metrics'].get('appendix_chars', 0)}",
        f"- Process/audit leaks: {', '.join(candidate['metrics'].get('appendix_process_leaks', [])) or 'none'}",
        f"- Body process/audit leaks: {', '.join(candidate['metrics'].get('process_leaks', [])) or 'none'}",
    ]
    lines += [
        "",
        "## Rhetorical Template Signals",
        "",
        f"- Contrastive templates (`不是/并非...而是/才...`): {candidate['metrics'].get('contrastive_template_count', 0)}",
        f"- Paragraphs opening with a contrastive template: {candidate['metrics'].get('contrastive_opening_count', 0)}",
        f"- Repeated opening fragments: {candidate['metrics'].get('repeated_openings', 0)}",
        f"- Model generalization detected: {candidate['metrics'].get('generalization_detected', False)}",
    ]
    comparison = report.get("reference_comparison", {})
    if comparison:
        lines += ["", "## Reference Comparison", "", "| Metric | Candidate | Reference mean | Ratio |", "|---|---:|---:|---:|"]
        for key, value in comparison.items():
            lines.append(f"| {key} | {value['candidate']} | {value['reference_mean']} | {value['ratio']} |")
    if candidate["critical"]:
        lines += ["", "## Critical Issues", ""]
        lines.extend(f"- {item}" for item in candidate["critical"])
    if candidate["recommendations"]:
        lines += ["", "## Revision Priorities", ""]
        lines.extend(f"- {item}" for item in candidate["recommendations"])
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--reference", action="append", default=[], type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    candidate = analyze(load_doc(args.candidate))
    reference_docs = [analyze(load_doc(path)) for path in args.reference]
    report = {
        "schema_version": 2,
        "generated_at": utc_now(),
        "candidate": candidate,
        "references": [
            {
                "path": item["path"],
                "score": item["score"],
                "band": item["band"],
                "metrics": item["metrics"],
            }
            for item in reference_docs
        ],
        "reference_comparison": reference_comparison(candidate, reference_docs),
    }
    report_path = (args.report or (Path.cwd() / "WRITING_QUALITY_AUDIT.md")).resolve()
    if report_path.suffix.lower() == ".json":
        write_json_atomic(report_path, report)
    else:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(_markdown(report), encoding="utf-8", newline="\n")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(
            f"paper_quality_audit: {candidate['score']}/100 ({candidate['band']}); "
            f"report={report_path}"
        )
        for item in candidate["critical"]:
            print(f"  CRITICAL: {item}")
    failed = bool(candidate["critical"]) or (args.strict and candidate["score"] < 68)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
