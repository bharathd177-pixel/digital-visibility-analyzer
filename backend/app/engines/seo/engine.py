"""SEO rule-based audit engine."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from app.engines.base import CheckResult, CheckStatus, ai_not_tested


def run_seo_audit(page: dict[str, Any]) -> list[CheckResult]:
    soup: BeautifulSoup = page["soup"]
    url: str = page["url"]
    final_url: str = page.get("final_url") or url
    html: str = page.get("html") or ""
    results: list[CheckResult] = []

    results.append(_check_https(final_url))
    results.append(_check_title(soup))
    results.append(_check_meta_description(soup))
    results.append(_check_h1(soup))
    results.append(_check_heading_hierarchy(soup))
    results.append(_check_image_alts(soup))
    results.append(_check_canonical(soup, final_url))
    results.append(_check_robots_meta(soup))
    results.append(_check_viewport(soup))
    results.append(_check_open_graph(soup))
    results.append(_check_lang(soup))
    results.append(_check_favicon(soup))
    results.append(_check_internal_links(soup, final_url))
    results.append(_check_json_ld(soup, html))
    results.append(_check_content_length(soup))
    results.append(
        ai_not_tested(
            "seo",
            "seo_semantic_relevance",
            "AI Optional",
            "Semantic relevance to target query",
        )
    )
    return results


def _check_https(url: str) -> CheckResult:
    parsed = urlparse(url)
    if parsed.scheme == "https":
        return CheckResult(
            "seo", "seo_https", "Technical", "HTTPS enabled",
            CheckStatus.PASSED, "Page is served over HTTPS.", evidence=url,
        )
    return CheckResult(
        "seo", "seo_https", "Technical", "HTTPS enabled",
        CheckStatus.FAILED, "Page is not served over HTTPS.",
        evidence=url, recommendation="Redirect HTTP to HTTPS and serve certificates correctly.",
    )


def _check_title(soup: BeautifulSoup) -> CheckResult:
    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else ""
    if not title:
        return CheckResult(
            "seo", "seo_title", "On-Page", "Title tag",
            CheckStatus.FAILED, "Missing <title> tag.",
            recommendation="Add a descriptive title between 30 and 60 characters.",
        )
    length = len(title)
    if length < 30:
        return CheckResult(
            "seo", "seo_title", "On-Page", "Title tag",
            CheckStatus.WARNING, f"Title is short ({length} chars).",
            evidence=title, recommendation="Expand title toward 30–60 characters.",
        )
    if length > 60:
        return CheckResult(
            "seo", "seo_title", "On-Page", "Title tag",
            CheckStatus.WARNING, f"Title may be truncated in SERPs ({length} chars).",
            evidence=title, recommendation="Keep title around 30–60 characters.",
        )
    return CheckResult(
        "seo", "seo_title", "On-Page", "Title tag",
        CheckStatus.PASSED, f"Title length is appropriate ({length} chars).", evidence=title,
    )


def _check_meta_description(soup: BeautifulSoup) -> CheckResult:
    tag = soup.find("meta", attrs={"name": re.compile("^description$", re.I)})
    content = (tag.get("content") or "").strip() if tag else ""
    if not content:
        return CheckResult(
            "seo", "seo_meta_description", "On-Page", "Meta description",
            CheckStatus.FAILED, "Missing meta description.",
            recommendation="Add a meta description of roughly 120–160 characters.",
        )
    length = len(content)
    if length < 70:
        status, msg = CheckStatus.WARNING, f"Meta description is short ({length} chars)."
    elif length > 160:
        status, msg = CheckStatus.WARNING, f"Meta description may be truncated ({length} chars)."
    else:
        status, msg = CheckStatus.PASSED, f"Meta description length looks good ({length} chars)."
    return CheckResult(
        "seo", "seo_meta_description", "On-Page", "Meta description",
        status, msg, evidence=content[:300],
        recommendation="Aim for a compelling 120–160 character description." if status != CheckStatus.PASSED else None,
    )


def _check_h1(soup: BeautifulSoup) -> CheckResult:
    h1s = [h.get_text(strip=True) for h in soup.find_all("h1")]
    h1s = [h for h in h1s if h]
    if not h1s:
        return CheckResult(
            "seo", "seo_h1", "On-Page", "H1 heading",
            CheckStatus.FAILED, "No H1 heading found.",
            recommendation="Include exactly one clear H1 that describes the page topic.",
        )
    if len(h1s) > 1:
        return CheckResult(
            "seo", "seo_h1", "On-Page", "H1 heading",
            CheckStatus.WARNING, f"Found {len(h1s)} H1 headings; prefer one primary H1.",
            evidence=" | ".join(h1s[:5]),
            recommendation="Consolidate to a single primary H1.",
        )
    return CheckResult(
        "seo", "seo_h1", "On-Page", "H1 heading",
        CheckStatus.PASSED, "Exactly one H1 heading found.", evidence=h1s[0],
    )


def _check_heading_hierarchy(soup: BeautifulSoup) -> CheckResult:
    headings = soup.find_all(re.compile("^h[1-6]$", re.I))
    levels = [int(h.name[1]) for h in headings]
    if not levels:
        return CheckResult(
            "seo", "seo_heading_order", "On-Page", "Heading hierarchy",
            CheckStatus.WARNING, "No headings found on the page.",
            recommendation="Use a logical H1–H3 structure to organize content.",
        )
    skipped = False
    prev = levels[0]
    for level in levels[1:]:
        if level > prev + 1:
            skipped = True
            break
        prev = level
    if skipped:
        return CheckResult(
            "seo", "seo_heading_order", "On-Page", "Heading hierarchy",
            CheckStatus.WARNING, "Heading levels skip at least one level.",
            evidence=" -> ".join(f"H{l}" for l in levels[:12]),
            recommendation="Avoid skipping heading levels (e.g., H2 directly to H4).",
        )
    return CheckResult(
        "seo", "seo_heading_order", "On-Page", "Heading hierarchy",
        CheckStatus.PASSED, "Heading hierarchy appears sequential.",
        evidence=" -> ".join(f"H{l}" for l in levels[:12]),
    )


def _check_image_alts(soup: BeautifulSoup) -> CheckResult:
    images = soup.find_all("img")
    if not images:
        return CheckResult(
            "seo", "seo_img_alt", "Accessibility", "Image alt attributes",
            CheckStatus.WARNING, "No images found to evaluate.",
        )
    missing = [img.get("src") or "(no src)" for img in images if not (img.get("alt") or "").strip()]
    if missing:
        return CheckResult(
            "seo", "seo_img_alt", "Accessibility", "Image alt attributes",
            CheckStatus.FAILED if len(missing) > len(images) / 2 else CheckStatus.WARNING,
            f"{len(missing)} of {len(images)} images missing alt text.",
            evidence="; ".join(missing[:5]),
            recommendation="Add descriptive alt text to informative images.",
        )
    return CheckResult(
        "seo", "seo_img_alt", "Accessibility", "Image alt attributes",
        CheckStatus.PASSED, f"All {len(images)} images include alt attributes.",
    )


def _check_canonical(soup: BeautifulSoup, final_url: str) -> CheckResult:
    link = soup.find("link", attrs={"rel": re.compile("canonical", re.I)})
    href = (link.get("href") or "").strip() if link else ""
    if not href:
        return CheckResult(
            "seo", "seo_canonical", "Technical", "Canonical URL",
            CheckStatus.WARNING, "No canonical link tag found.",
            recommendation="Add <link rel=\"canonical\"> pointing to the preferred URL.",
        )
    return CheckResult(
        "seo", "seo_canonical", "Technical", "Canonical URL",
        CheckStatus.PASSED, "Canonical link is present.",
        evidence=href,
    )


def _check_robots_meta(soup: BeautifulSoup) -> CheckResult:
    tag = soup.find("meta", attrs={"name": re.compile("^robots$", re.I)})
    content = (tag.get("content") or "").lower() if tag else ""
    if "noindex" in content:
        return CheckResult(
            "seo", "seo_robots", "Technical", "Robots meta",
            CheckStatus.FAILED, "Page is marked noindex.",
            evidence=content, recommendation="Remove noindex if the page should be indexed.",
        )
    if content:
        return CheckResult(
            "seo", "seo_robots", "Technical", "Robots meta",
            CheckStatus.PASSED, "Robots meta does not block indexing.", evidence=content,
        )
    return CheckResult(
        "seo", "seo_robots", "Technical", "Robots meta",
        CheckStatus.PASSED, "No restrictive robots meta tag found.",
    )


def _check_viewport(soup: BeautifulSoup) -> CheckResult:
    tag = soup.find("meta", attrs={"name": re.compile("^viewport$", re.I)})
    if not tag or not (tag.get("content") or "").strip():
        return CheckResult(
            "seo", "seo_viewport", "Technical", "Viewport meta",
            CheckStatus.FAILED, "Missing viewport meta tag.",
            recommendation="Add <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">.",
        )
    return CheckResult(
        "seo", "seo_viewport", "Technical", "Viewport meta",
        CheckStatus.PASSED, "Viewport meta tag is present.",
        evidence=tag.get("content"),
    )


def _check_open_graph(soup: BeautifulSoup) -> CheckResult:
    required = ["og:title", "og:description", "og:image"]
    found = {}
    for prop in required:
        tag = soup.find("meta", attrs={"property": prop}) or soup.find("meta", attrs={"name": prop})
        found[prop] = (tag.get("content") or "").strip() if tag else ""
    missing = [k for k, v in found.items() if not v]
    if len(missing) == len(required):
        return CheckResult(
            "seo", "seo_open_graph", "Social", "Open Graph tags",
            CheckStatus.FAILED, "No core Open Graph tags found.",
            recommendation="Add og:title, og:description, and og:image.",
        )
    if missing:
        return CheckResult(
            "seo", "seo_open_graph", "Social", "Open Graph tags",
            CheckStatus.WARNING, f"Missing Open Graph tags: {', '.join(missing)}.",
            evidence=str(found), recommendation="Complete core Open Graph tags.",
        )
    return CheckResult(
        "seo", "seo_open_graph", "Social", "Open Graph tags",
        CheckStatus.PASSED, "Core Open Graph tags are present.",
    )


def _check_lang(soup: BeautifulSoup) -> CheckResult:
    html = soup.find("html")
    lang = (html.get("lang") or "").strip() if html else ""
    if not lang:
        return CheckResult(
            "seo", "seo_lang", "Accessibility", "HTML lang attribute",
            CheckStatus.FAILED, "Missing lang attribute on <html>.",
            recommendation="Set lang on the root HTML element (e.g., lang=\"en\").",
        )
    return CheckResult(
        "seo", "seo_lang", "Accessibility", "HTML lang attribute",
        CheckStatus.PASSED, "HTML lang attribute is set.", evidence=lang,
    )


def _check_favicon(soup: BeautifulSoup) -> CheckResult:
    icon = soup.find("link", attrs={"rel": re.compile(r"icon", re.I)})
    if not icon:
        return CheckResult(
            "seo", "seo_favicon", "Technical", "Favicon",
            CheckStatus.WARNING, "No favicon link detected in HTML.",
            recommendation="Add a favicon via <link rel=\"icon\">.",
        )
    return CheckResult(
        "seo", "seo_favicon", "Technical", "Favicon",
        CheckStatus.PASSED, "Favicon link found.", evidence=icon.get("href"),
    )


def _check_internal_links(soup: BeautifulSoup, final_url: str) -> CheckResult:
    host = urlparse(final_url).netloc
    anchors = soup.find_all("a", href=True)
    internal = 0
    for a in anchors:
        href = a["href"].strip()
        if href.startswith("#") or href.startswith("mailto:") or href.startswith("tel:"):
            continue
        parsed = urlparse(href)
        if not parsed.netloc or parsed.netloc == host:
            internal += 1
    if not anchors:
        return CheckResult(
            "seo", "seo_internal_links", "On-Page", "Internal links",
            CheckStatus.WARNING, "No anchor links found on the page.",
            recommendation="Add contextual internal links to related pages.",
        )
    if internal == 0:
        return CheckResult(
            "seo", "seo_internal_links", "On-Page", "Internal links",
            CheckStatus.WARNING, "No internal links detected.",
            evidence=f"total_links={len(anchors)}",
            recommendation="Include internal navigation and contextual links.",
        )
    return CheckResult(
        "seo", "seo_internal_links", "On-Page", "Internal links",
        CheckStatus.PASSED, f"Found {internal} internal link(s).",
        evidence=f"internal={internal}; total_anchors={len(anchors)}",
    )


def _check_content_length(soup: BeautifulSoup) -> CheckResult:
    # Work on a copy so earlier/later checks keep structured script tags.
    clone = BeautifulSoup(str(soup), "lxml")
    for tag in clone(["script", "style", "noscript"]):
        tag.decompose()
    text = clone.get_text(separator=" ", strip=True)
    words = [w for w in re.split(r"\s+", text) if w]
    count = len(words)
    if count < 100:
        return CheckResult(
            "seo", "seo_content_length", "Content", "Content length",
            CheckStatus.FAILED, f"Very thin content ({count} words).",
            evidence=str(count), recommendation="Expand substantive on-page content.",
        )
    if count < 300:
        return CheckResult(
            "seo", "seo_content_length", "Content", "Content length",
            CheckStatus.WARNING, f"Content is relatively thin ({count} words).",
            evidence=str(count), recommendation="Aim for richer topical coverage where appropriate.",
        )
    return CheckResult(
        "seo", "seo_content_length", "Content", "Content length",
        CheckStatus.PASSED, f"Content length looks sufficient ({count} words).",
        evidence=str(count),
    )


def _check_json_ld(soup: BeautifulSoup, html: str) -> CheckResult:
    scripts = soup.find_all("script", attrs={"type": "application/ld+json"})
    if scripts:
        return CheckResult(
            "seo", "seo_json_ld", "Structured Data", "JSON-LD presence",
            CheckStatus.PASSED, f"Found {len(scripts)} JSON-LD block(s).",
        )
    if "application/ld+json" in html.lower():
        return CheckResult(
            "seo", "seo_json_ld", "Structured Data", "JSON-LD presence",
            CheckStatus.WARNING, "JSON-LD markers found but could not parse cleanly.",
        )
    return CheckResult(
        "seo", "seo_json_ld", "Structured Data", "JSON-LD presence",
        CheckStatus.WARNING, "No JSON-LD structured data detected.",
        recommendation="Add relevant Schema.org JSON-LD (Article, Organization, FAQ, etc.).",
    )
