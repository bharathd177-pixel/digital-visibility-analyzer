"""AEO (Answer Engine Optimization) rule-based audit engine."""

from __future__ import annotations

import json
import re
from typing import Any

from bs4 import BeautifulSoup

from app.engines.base import CheckResult, CheckStatus, ai_not_tested


QUESTION_RE = re.compile(
    r"\b(what|why|how|when|where|who|which|can|does|is|are|should)\b.+\?",
    re.I,
)


def run_aeo_audit(page: dict[str, Any]) -> list[CheckResult]:
    soup: BeautifulSoup = page["soup"]
    html: str = page.get("html") or ""
    schemas = _extract_json_ld(soup)

    results = [
        _check_faq_schema(schemas),
        _check_howto_schema(schemas),
        _check_qa_patterns(soup),
        _check_answer_blocks(soup),
        _check_lists_tables(soup),
        _check_speakable(schemas, html),
        _check_author_signals(soup, schemas),
        _check_direct_definitions(soup),
        ai_not_tested(
            "aeo",
            "aeo_answer_likelihood",
            "AI Optional",
            "Answer-engine citation likelihood",
        ),
    ]
    return results


def _extract_json_ld(soup: BeautifulSoup) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = script.string or script.get_text() or ""
        raw = raw.strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(data, list):
            items.extend([d for d in data if isinstance(d, dict)])
        elif isinstance(data, dict):
            if "@graph" in data and isinstance(data["@graph"], list):
                items.extend([d for d in data["@graph"] if isinstance(d, dict)])
            items.append(data)
    return items


def _schema_types(schemas: list[dict[str, Any]]) -> set[str]:
    types: set[str] = set()
    for item in schemas:
        t = item.get("@type")
        if isinstance(t, list):
            types.update(str(x).lower() for x in t)
        elif t:
            types.add(str(t).lower())
    return types


def _check_faq_schema(schemas: list[dict[str, Any]]) -> CheckResult:
    types = _schema_types(schemas)
    if "faqpage" in types:
        return CheckResult(
            "aeo", "aeo_faq_schema", "Structured Data", "FAQ schema",
            CheckStatus.PASSED, "FAQPage schema detected.",
        )
    return CheckResult(
        "aeo", "aeo_faq_schema", "Structured Data", "FAQ schema",
        CheckStatus.WARNING, "FAQPage schema not found.",
        recommendation="Add FAQPage JSON-LD for common questions and answers.",
    )


def _check_howto_schema(schemas: list[dict[str, Any]]) -> CheckResult:
    types = _schema_types(schemas)
    if "howto" in types:
        return CheckResult(
            "aeo", "aeo_howto_schema", "Structured Data", "HowTo schema",
            CheckStatus.PASSED, "HowTo schema detected.",
        )
    return CheckResult(
        "aeo", "aeo_howto_schema", "Structured Data", "HowTo schema",
        CheckStatus.WARNING, "HowTo schema not found.",
        recommendation="Add HowTo schema for procedural content where applicable.",
    )


def _check_qa_patterns(soup: BeautifulSoup) -> CheckResult:
    text_blocks = []
    for tag in soup.find_all(["h1", "h2", "h3", "h4", "p", "summary", "dt"]):
        text = tag.get_text(" ", strip=True)
        if text:
            text_blocks.append(text)
    questions = [t for t in text_blocks if QUESTION_RE.search(t) or t.strip().endswith("?")]
    if len(questions) >= 3:
        return CheckResult(
            "aeo", "aeo_qa_patterns", "Content", "Question/answer patterns",
            CheckStatus.PASSED, f"Detected {len(questions)} question-style headings/phrases.",
            evidence="; ".join(questions[:5]),
        )
    if questions:
        return CheckResult(
            "aeo", "aeo_qa_patterns", "Content", "Question/answer patterns",
            CheckStatus.WARNING, f"Only {len(questions)} question-style phrase(s) found.",
            evidence="; ".join(questions[:5]),
            recommendation="Surface more natural-language questions with clear answers.",
        )
    return CheckResult(
        "aeo", "aeo_qa_patterns", "Content", "Question/answer patterns",
        CheckStatus.FAILED, "No clear question-style content patterns found.",
        recommendation="Add FAQ sections or headings that mirror user questions.",
    )


def _check_answer_blocks(soup: BeautifulSoup) -> CheckResult:
    paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
    concise = [p for p in paragraphs if 40 <= len(p) <= 300]
    if len(concise) >= 3:
        return CheckResult(
            "aeo", "aeo_answer_blocks", "Content", "Concise answer blocks",
            CheckStatus.PASSED, f"Found {len(concise)} concise paragraph answer candidates.",
            evidence=concise[0][:200],
        )
    if concise:
        return CheckResult(
            "aeo", "aeo_answer_blocks", "Content", "Concise answer blocks",
            CheckStatus.WARNING, "Limited concise answer-style paragraphs.",
            recommendation="Lead sections with short, direct answers before deeper detail.",
        )
    return CheckResult(
        "aeo", "aeo_answer_blocks", "Content", "Concise answer blocks",
        CheckStatus.FAILED, "No concise answer-style paragraphs detected.",
        recommendation="Add short direct-answer paragraphs under key headings.",
    )


def _check_lists_tables(soup: BeautifulSoup) -> CheckResult:
    lists = soup.find_all(["ul", "ol"])
    tables = soup.find_all("table")
    total = len(lists) + len(tables)
    if total >= 2:
        return CheckResult(
            "aeo", "aeo_lists_tables", "Content", "Lists and tables",
            CheckStatus.PASSED, f"Found structured content blocks (lists={len(lists)}, tables={len(tables)}).",
        )
    if total == 1:
        return CheckResult(
            "aeo", "aeo_lists_tables", "Content", "Lists and tables",
            CheckStatus.WARNING, "Only one list/table found.",
            recommendation="Use lists or tables to present scannable facts for answer engines.",
        )
    return CheckResult(
        "aeo", "aeo_lists_tables", "Content", "Lists and tables",
        CheckStatus.FAILED, "No lists or tables detected.",
        recommendation="Structure key points as bullet lists or comparison tables.",
    )


def _check_speakable(schemas: list[dict[str, Any]], html: str) -> CheckResult:
    for item in schemas:
        if "speakable" in {k.lower() for k in item.keys()}:
            return CheckResult(
                "aeo", "aeo_speakable", "Structured Data", "Speakable markup",
                CheckStatus.PASSED, "Speakable property found in structured data.",
            )
    if "speakable" in html.lower():
        return CheckResult(
            "aeo", "aeo_speakable", "Structured Data", "Speakable markup",
            CheckStatus.WARNING, "Speakable mentioned in HTML but not clearly structured.",
        )
    return CheckResult(
        "aeo", "aeo_speakable", "Structured Data", "Speakable markup",
        CheckStatus.WARNING, "No speakable markup detected.",
        recommendation="Consider SpeakableSpecification for key summary content.",
    )


def _check_author_signals(soup: BeautifulSoup, schemas: list[dict[str, Any]]) -> CheckResult:
    types = _schema_types(schemas)
    author_meta = soup.find("meta", attrs={"name": re.compile("author", re.I)})
    author_rel = soup.find(attrs={"rel": re.compile("author", re.I)})
    has_person = "person" in types or "author" in types
    if author_meta or author_rel or has_person:
        evidence = []
        if author_meta:
            evidence.append(f"meta={author_meta.get('content')}")
        if has_person:
            evidence.append("schema=Person/Author")
        return CheckResult(
            "aeo", "aeo_author", "E-E-A-T", "Author signals",
            CheckStatus.PASSED, "Author attribution signals detected.",
            evidence="; ".join(evidence) or None,
        )
    return CheckResult(
        "aeo", "aeo_author", "E-E-A-T", "Author signals",
        CheckStatus.WARNING, "No clear author attribution found.",
        recommendation="Expose author name via meta, byline, or Person schema.",
    )


def _check_direct_definitions(soup: BeautifulSoup) -> CheckResult:
    patterns = [
        re.compile(r"\bis\s+(a|an|the)\b", re.I),
        re.compile(r"\brefers to\b", re.I),
        re.compile(r"\bdefined as\b", re.I),
        re.compile(r"\bin short[,:]?\b", re.I),
    ]
    hits = []
    for p in soup.find_all(["p", "li"]):
        text = p.get_text(" ", strip=True)
        if any(pat.search(text) for pat in patterns) and 40 <= len(text) <= 400:
            hits.append(text)
    if hits:
        return CheckResult(
            "aeo", "aeo_definitions", "Content", "Direct definition statements",
            CheckStatus.PASSED, f"Found {len(hits)} definition-style statement(s).",
            evidence=hits[0][:220],
        )
    return CheckResult(
        "aeo", "aeo_definitions", "Content", "Direct definition statements",
        CheckStatus.WARNING, "No clear definition-style statements detected.",
        recommendation="Open key topics with a one-sentence definition answer engines can quote.",
    )
