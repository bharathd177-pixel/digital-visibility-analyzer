"""GEO (Generative Engine Optimization) rule-based audit engine."""

from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from app.config import get_settings
from app.engines.base import CheckResult, CheckStatus, ai_not_tested


def run_geo_audit(page: dict[str, Any]) -> list[CheckResult]:
    soup: BeautifulSoup = page["soup"]
    url: str = page.get("final_url") or page["url"]
    schemas = _extract_json_ld(soup)

    results = [
        _check_organization_schema(schemas),
        _check_website_schema(schemas),
        _check_llms_txt(url),
        _check_dates(soup, schemas),
        _check_author_entity(soup, schemas),
        _check_citations(soup),
        _check_entity_clarity(schemas),
        _check_factual_blocks(soup),
        _check_brand_consistency(soup, schemas),
        ai_not_tested(
            "geo",
            "geo_generative_citation",
            "AI Optional",
            "Generative engine citation probability",
        ),
    ]
    return results


def _extract_json_ld(soup: BeautifulSoup) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = (script.string or script.get_text() or "").strip()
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


def _check_organization_schema(schemas: list[dict[str, Any]]) -> CheckResult:
    if "organization" in _schema_types(schemas):
        return CheckResult(
            "geo", "geo_organization", "Entity", "Organization schema",
            CheckStatus.PASSED, "Organization schema detected.",
        )
    return CheckResult(
        "geo", "geo_organization", "Entity", "Organization schema",
        CheckStatus.WARNING, "Organization schema not found.",
        recommendation="Publish Organization JSON-LD with name, url, logo, and sameAs.",
    )


def _check_website_schema(schemas: list[dict[str, Any]]) -> CheckResult:
    if "website" in _schema_types(schemas):
        return CheckResult(
            "geo", "geo_website", "Entity", "WebSite schema",
            CheckStatus.PASSED, "WebSite schema detected.",
        )
    return CheckResult(
        "geo", "geo_website", "Entity", "WebSite schema",
        CheckStatus.WARNING, "WebSite schema not found.",
        recommendation="Add WebSite schema including SearchAction when applicable.",
    )


def _check_llms_txt(url: str) -> CheckResult:
    settings = get_settings()
    parsed = urlparse(url)
    llms_url = f"{parsed.scheme}://{parsed.netloc}/llms.txt"
    try:
        resp = requests.get(
            llms_url,
            timeout=settings.request_timeout,
            headers={"User-Agent": settings.user_agent},
            allow_redirects=True,
        )
        if resp.status_code == 200 and resp.text.strip():
            return CheckResult(
                "geo", "geo_llms_txt", "Discoverability", "llms.txt presence",
                CheckStatus.PASSED, "llms.txt is available at site root.",
                evidence=llms_url,
            )
        return CheckResult(
            "geo", "geo_llms_txt", "Discoverability", "llms.txt presence",
            CheckStatus.WARNING, f"llms.txt not available (HTTP {resp.status_code}).",
            evidence=llms_url,
            recommendation="Publish /llms.txt summarizing site content for AI crawlers.",
        )
    except requests.RequestException as exc:
        return CheckResult(
            "geo", "geo_llms_txt", "Discoverability", "llms.txt presence",
            CheckStatus.WARNING, f"Could not probe llms.txt: {exc}",
            evidence=llms_url,
            recommendation="Ensure /llms.txt is reachable and returns plain text guidance.",
        )


def _check_dates(soup: BeautifulSoup, schemas: list[dict[str, Any]]) -> CheckResult:
    date_meta = soup.find("meta", attrs={"property": re.compile("published|modified|date", re.I)})
    time_tag = soup.find("time")
    schema_dates = []
    for item in schemas:
        for key in ("datePublished", "dateModified", "dateCreated"):
            if item.get(key):
                schema_dates.append(f"{key}={item.get(key)}")
    if schema_dates or date_meta or time_tag:
        evidence = "; ".join(schema_dates[:3])
        if date_meta:
            evidence = evidence or f"meta={date_meta.get('content')}"
        if time_tag and not evidence:
            evidence = time_tag.get("datetime") or time_tag.get_text(strip=True)
        return CheckResult(
            "geo", "geo_dates", "Freshness", "Publication/update dates",
            CheckStatus.PASSED, "Content freshness date signals found.",
            evidence=evidence,
        )
    return CheckResult(
        "geo", "geo_dates", "Freshness", "Publication/update dates",
        CheckStatus.WARNING, "No clear publication or modification dates found.",
        recommendation="Expose datePublished/dateModified in schema or visible time elements.",
    )


def _check_author_entity(soup: BeautifulSoup, schemas: list[dict[str, Any]]) -> CheckResult:
    types = _schema_types(schemas)
    if "person" in types:
        return CheckResult(
            "geo", "geo_author_entity", "Entity", "Author entity markup",
            CheckStatus.PASSED, "Person/author entity schema detected.",
        )
    byline = soup.find(class_=re.compile(r"author|byline", re.I))
    meta = soup.find("meta", attrs={"name": re.compile("author", re.I)})
    if byline or meta:
        return CheckResult(
            "geo", "geo_author_entity", "Entity", "Author entity markup",
            CheckStatus.WARNING, "Author mentioned in HTML but not as structured Person entity.",
            recommendation="Add Person schema linked from Article/author.",
        )
    return CheckResult(
        "geo", "geo_author_entity", "Entity", "Author entity markup",
        CheckStatus.FAILED, "No author entity signals found.",
        recommendation="Attribute content to a named author with Person schema.",
    )


def _check_citations(soup: BeautifulSoup) -> CheckResult:
    cite_tags = soup.find_all("cite")
    blockquotes = soup.find_all("blockquote")
    external = []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.startswith("http"):
            external.append(href)
    if cite_tags or blockquotes:
        return CheckResult(
            "geo", "geo_citations", "Trust", "Citation and source patterns",
            CheckStatus.PASSED,
            f"Found citation patterns (cite={len(cite_tags)}, blockquote={len(blockquotes)}).",
        )
    if len(external) >= 3:
        return CheckResult(
            "geo", "geo_citations", "Trust", "Citation and source patterns",
            CheckStatus.WARNING, "Outbound links found but no explicit cite/blockquote markup.",
            evidence=f"outbound_links={len(external)}",
            recommendation="Mark sources with cite/blockquote and clear attribution.",
        )
    return CheckResult(
        "geo", "geo_citations", "Trust", "Citation and source patterns",
        CheckStatus.FAILED, "Few or no source citation patterns detected.",
        recommendation="Cite authoritative sources that generative engines can verify.",
    )


def _check_entity_clarity(schemas: list[dict[str, Any]]) -> CheckResult:
    named = []
    for item in schemas:
        name = item.get("name")
        typ = item.get("@type")
        if name and typ:
            named.append(f"{typ}:{name}")
    if len(named) >= 2:
        return CheckResult(
            "geo", "geo_entity_clarity", "Entity", "Entity clarity in structured data",
            CheckStatus.PASSED, f"Found {len(named)} named entities in structured data.",
            evidence="; ".join(named[:5]),
        )
    if named:
        return CheckResult(
            "geo", "geo_entity_clarity", "Entity", "Entity clarity in structured data",
            CheckStatus.WARNING, "Limited named entities in structured data.",
            evidence=named[0],
            recommendation="Clarify brand, product, and topic entities via schema name fields.",
        )
    return CheckResult(
        "geo", "geo_entity_clarity", "Entity", "Entity clarity in structured data",
        CheckStatus.FAILED, "No named entities found in structured data.",
        recommendation="Add named Organization/WebPage/Article entities.",
    )


def _check_factual_blocks(soup: BeautifulSoup) -> CheckResult:
    factual_re = re.compile(
        r"(\b\d{4}\b|\b\d+%|\baccording to\b|\bstudy\b|\bresearch\b|\bdata shows\b|\bstatistics\b)",
        re.I,
    )
    hits = []
    for tag in soup.find_all(["p", "li"]):
        text = tag.get_text(" ", strip=True)
        if factual_re.search(text) and len(text) > 40:
            hits.append(text)
    if len(hits) >= 3:
        return CheckResult(
            "geo", "geo_factual_blocks", "Content", "Factual statement density",
            CheckStatus.PASSED, f"Detected {len(hits)} fact-oriented statements.",
            evidence=hits[0][:220],
        )
    if hits:
        return CheckResult(
            "geo", "geo_factual_blocks", "Content", "Factual statement density",
            CheckStatus.WARNING, "Limited fact-oriented statements found.",
            recommendation="Include verifiable facts, dates, and statistics with sources.",
        )
    return CheckResult(
        "geo", "geo_factual_blocks", "Content", "Factual statement density",
        CheckStatus.FAILED, "No clear factual/stat statements detected.",
        recommendation="Add citable facts that generative engines can ground answers on.",
    )


def _check_brand_consistency(soup: BeautifulSoup, schemas: list[dict[str, Any]]) -> CheckResult:
    org_names = []
    for item in schemas:
        t = item.get("@type")
        types = [str(x).lower() for x in t] if isinstance(t, list) else [str(t).lower()] if t else []
        if "organization" in types and item.get("name"):
            org_names.append(str(item["name"]).strip())
    title = soup.title.get_text(strip=True) if soup.title else ""
    og_site = soup.find("meta", attrs={"property": "og:site_name"})
    site_name = (og_site.get("content") or "").strip() if og_site else ""
    if org_names and site_name and any(n.lower() in site_name.lower() or site_name.lower() in n.lower() for n in org_names):
        return CheckResult(
            "geo", "geo_brand_consistency", "Entity", "Brand naming consistency",
            CheckStatus.PASSED, "Organization name aligns with site name signals.",
            evidence=f"org={org_names[0]}; site={site_name}",
        )
    if org_names or site_name:
        return CheckResult(
            "geo", "geo_brand_consistency", "Entity", "Brand naming consistency",
            CheckStatus.WARNING, "Brand signals present but not strongly aligned.",
            evidence=f"org={org_names[:1]}; site={site_name}; title={title[:80]}",
            recommendation="Keep Organization name, og:site_name, and visible brand consistent.",
        )
    return CheckResult(
        "geo", "geo_brand_consistency", "Entity", "Brand naming consistency",
        CheckStatus.FAILED, "Insufficient brand entity signals for consistency checks.",
        recommendation="Define brand clearly in schema and Open Graph site_name.",
    )
