#!/usr/bin/env python3
"""
Golden Path SEO -- On-Page Inspector
Comprehensive single-page SEO audit. Zero tokens. Zero APIs.

Usage:
  python inspector.py <url>                    # Single URL -> markdown report
  python inspector.py <url> --json             # Single URL -> JSON output
  python inspector.py <csv_path>               # Batch from CSV
  python inspector.py <csv_path> --json        # Batch JSON
"""

import sys
import csv
import json
import re
import time
from urllib.parse import urlparse, urljoin
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Compatible; GoldenPathSEO/2.0; +https://goldenpathseo.com)"
}

# -- Core inspection -------------------------------------

def inspect_page(url: str) -> dict:
    """Full on-page SEO analysis of a single URL."""
    url = url.strip()
    result = {
        "url": url,
        "error": None,
        "status_code": None,
        "final_url": None,
        "load_time_ms": None,
        "page_size_kb": None,
        "https": url.startswith("https://"),
        "meta": {},
        "headings": {},
        "content": {},
        "images": {},
        "links": {},
        "structured_data": {},
        "technical": {},
        "issues": [],
        "warnings": [],
        "passes": [],
    }

    if not url.startswith(("http://", "https://")):
        result["error"] = "Missing http/https protocol"
        return result

    # Fetch
    t0 = time.time()
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15, allow_redirects=True)
        result["status_code"] = resp.status_code
        result["final_url"] = resp.url
        result["load_time_ms"] = round((time.time() - t0) * 1000)
        html = resp.text
        result["page_size_kb"] = round(len(resp.content) / 1024, 1)
    except requests.exceptions.Timeout:
        result["error"] = "Request timed out"
        return result
    except requests.exceptions.ConnectionError:
        result["error"] = "Connection failed"
        return result
    except Exception as e:
        result["error"] = str(e)
        return result

    if resp.status_code >= 400:
        result["issues"].append(f"HTTP {resp.status_code} status")
        # Still try to parse what we got
        if not html:
            return result

    soup = BeautifulSoup(html, "lxml")

    # -- Meta tags --
    _analyze_meta(result, soup)

    # -- Content --
    _analyze_content(result, soup, html)

    # -- Headings --
    _analyze_headings(result, soup)

    # -- Images --
    _analyze_images(result, soup, url)

    # -- Links --
    _analyze_links(result, soup, url)

    # -- Structured data --
    _analyze_structured_data(result, soup)

    # -- Technical --
    _analyze_technical(result, soup, url)

    return result


# -- Analyzers --------------------------------------------

def _analyze_meta(r: dict, soup):
    m = {}
    # Title
    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else ""
    m["title"] = title
    m["title_length"] = len(title)
    if not title:
        r["issues"].append("Missing <title> tag")
    elif len(title) < 30:
        r["warnings"].append(f"Title too short ({len(title)} chars -- aim for 50-60)")
    elif len(title) > 60:
        r["warnings"].append(f"Title too long ({len(title)} chars -- may get truncated in SERPs)")
    else:
        r["passes"].append(f"Title length OK ({len(title)} chars)")

    # Meta description
    desc_tag = soup.find("meta", attrs={"name": "description"})
    desc = desc_tag.get("content", "").strip() if desc_tag else ""
    m["description"] = desc
    m["description_length"] = len(desc)
    if not desc:
        r["issues"].append("Missing meta description")
    elif len(desc) < 70:
        r["warnings"].append(f"Meta description too short ({len(desc)} chars)")
    elif len(desc) > 160:
        r["warnings"].append(f"Meta description too long ({len(desc)} chars -- may get truncated)")
    else:
        r["passes"].append(f"Meta description length OK ({len(desc)} chars)")

    # Robots
    robots = soup.find("meta", attrs={"name": "robots"})
    m["robots"] = robots.get("content", "") if robots else None

    # Canonical
    canonical = soup.find("link", rel="canonical")
    m["canonical"] = canonical.get("href") if canonical else None
    if not canonical:
        r["warnings"].append("No canonical URL set")

    # Keywords
    kw_tag = soup.find("meta", attrs={"name": "keywords"})
    m["keywords"] = kw_tag.get("content", "") if kw_tag else None

    # Viewport
    viewport = soup.find("meta", attrs={"name": "viewport"})
    m["viewport"] = viewport.get("content", "") if viewport else None
    if not viewport:
        r["issues"].append("Missing viewport meta tag (not mobile-friendly)")

    # Open Graph
    og_title = soup.find("meta", property="og:title")
    og_desc = soup.find("meta", property="og:description")
    og_image = soup.find("meta", property="og:image")
    og_type = soup.find("meta", property="og:type")
    m["og"] = {
        "title": og_title.get("content") if og_title else None,
        "description": og_desc.get("content") if og_desc else None,
        "image": og_image.get("content") if og_image else None,
        "type": og_type.get("content") if og_type else None,
    }
    og_missing = [k for k, v in m["og"].items() if not v]
    if og_missing:
        r["warnings"].append(f"Open Graph tags missing: {', '.join(og_missing)}")
    else:
        r["passes"].append("Open Graph tags complete")

    # Twitter card
    tw_card = soup.find("meta", attrs={"name": "twitter:card"})
    m["twitter_card"] = tw_card.get("content") if tw_card else None

    # Charset
    charset_tag = soup.find("meta", attrs={"charset": True}) or soup.find("meta", attrs={"http-equiv": lambda v: v and "content-type" in v.lower()})
    m["charset"] = "utf-8" if charset_tag else "not declared"

    r["meta"] = m


def _analyze_headings(r: dict, soup):
    h = {}
    levels = []
    for tag in ["h1", "h2", "h3", "h4", "h5", "h6"]:
        tags = soup.find_all(tag)
        h[tag] = len(tags)
        if tags:
            levels.append(tag)
            # Capture text for H1
            if tag == "h1":
                h["h1_texts"] = [t.get_text(strip=True)[:80] for t in tags]
    r["headings"] = h

    # Checks
    if h["h1"] == 0:
        r["issues"].append("Missing H1 tag")
    elif h["h1"] > 1:
        r["warnings"].append(f"Multiple H1 tags ({h['h1']}) -- should have exactly one")
    else:
        r["passes"].append("Single H1 tag present")

    if h["h2"] == 0:
        r["warnings"].append("No H2 tags found -- content may lack structure")

    # Check heading hierarchy (skipped levels)
    if levels:
        expected = ["h1", "h2", "h3", "h4", "h5", "h6"]
        for i, tag in enumerate(levels):
            actual_idx = expected.index(tag)
            if i > 0:
                prev_idx = expected.index(levels[i-1])
                if actual_idx > prev_idx + 1:
                    r["warnings"].append(f"Heading level skipped: {levels[i-1]} to {tag}")


def _analyze_content(r: dict, soup, html: str):
    # Get main content text
    for junk in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
        junk.decompose()

    body = soup.find("body")
    text = body.get_text(separator=" ", strip=True) if body else ""
    words = text.split()
    word_count = len(words)

    # Paragraph count
    paragraphs = soup.find_all("p")
    para_count = len(paragraphs)

    # Text-to-HTML ratio
    html_size = len(html)
    text_size = len(text)
    ratio = round(text_size / html_size * 100, 1) if html_size else 0

    r["content"] = {
        "word_count": word_count,
        "paragraph_count": para_count,
        "text_html_ratio_pct": ratio,
    }

    if word_count < 300:
        r["warnings"].append(f"Thin content -- only {word_count} words (aim for 300+)")
    elif word_count > 1500:
        r["passes"].append(f"Substantial content ({word_count} words)")
    else:
        r["passes"].append(f"Adequate content ({word_count} words)")

    if ratio < 10:
        r["warnings"].append(f"Low text-to-HTML ratio ({ratio}%) -- may indicate heavy markup or thin content")


def _analyze_images(r: dict, soup, base_url: str):
    imgs = soup.find_all("img")
    total = len(imgs)
    missing_alt = 0
    empty_alt = 0
    no_alt_examples = []

    for img in imgs:
        alt = img.get("alt")
        if alt is None:
            missing_alt += 1
            src = img.get("src", "")
            if len(no_alt_examples) < 5:
                no_alt_examples.append(src[:60])
        elif alt.strip() == "":
            empty_alt += 1

    r["images"] = {
        "total": total,
        "missing_alt": missing_alt,
        "empty_alt": empty_alt,
        "examples": no_alt_examples,
    }

    if missing_alt > 0:
        r["issues"].append(f"{missing_alt} image(s) missing alt text (of {total} total)")
    elif total > 0:
        r["passes"].append(f"All {total} images have alt text")


def _analyze_links(r: dict, soup, base_url: str):
    links = soup.find_all("a", href=True)
    base_domain = urlparse(base_url).netloc
    internal = 0
    external = 0
    nofollow = 0
    external_examples = []

    for a in links:
        href = a.get("href", "")
        rel = a.get("rel", [])
        if isinstance(rel, str):
            rel = rel.split()
        if "nofollow" in rel:
            nofollow += 1

        parsed = urlparse(href)
        if not parsed.netloc or parsed.netloc == base_domain:
            internal += 1
        else:
            external += 1
            if len(external_examples) < 5:
                external_examples.append(href[:60])

    r["links"] = {
        "total": len(links),
        "internal": internal,
        "external": external,
        "nofollow": nofollow,
        "external_examples": external_examples,
    }

    if len(links) == 0:
        r["warnings"].append("No links found on page")
    if external > 0 and nofollow == 0:
       	r["warnings"].append(f"{external} external links, none marked nofollow")


def _analyze_structured_data(r: dict, soup):
    sd = []
    # JSON-LD
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string)
            if isinstance(data, dict):
                sd.append({"format": "json-ld", "type": data.get("@type", "unknown")})
            elif isinstance(data, list):
                for item in data:
                    if isinstance(item, dict):
                        sd.append({"format": "json-ld", "type": item.get("@type", "unknown")})
        except (json.JSONDecodeError, TypeError):
            sd.append({"format": "json-ld", "type": "parse_error"})

    # Microdata (itemscope)
    microdata = soup.find_all(attrs={"itemscope": True})
    if microdata:
        mtypes = [m.get("itemtype", "unknown") for m in microdata]
        sd.append({"format": "microdata", "types": mtypes[:5]})

    r["structured_data"] = {"detected": sd, "count": len(sd)}

    if not sd:
        r["warnings"].append("No structured data (schema.org) detected")
    else:
        types = [s.get("type", "?") for s in sd if "type" in s]
        r["passes"].append(f"Structured data found: {', '.join(types)}")


def _analyze_technical(r: dict, soup, url: str):
    tech = {}

    # HTTPS
    tech["https"] = url.startswith("https://")
    if not tech["https"]:
        r["issues"].append("Not using HTTPS")

    # Redirect check
    if url != r.get("final_url", url):
        r["warnings"].append(f"URL redirects to: {r['final_url']}")

    # Hreflang
    hreflangs = soup.find_all("link", rel="alternate", hreflang=True)
    tech["hreflang_tags"] = len(hreflangs)
    if hreflangs:
        r["passes"].append(f"Hreflang tags present ({len(hreflangs)})")

    # AMP
    amp = soup.find("link", rel="amphtml")
    tech["amp"] = bool(amp)

    # RSS / feeds
    feeds = soup.find_all("link", type=lambda v: bool(v and ("rss" in v or "atom" in v)))
    tech["feeds"] = len(feeds)

    # Favicon
    favicon = soup.find("link", rel=lambda v: v and "icon" in v)
    tech["favicon"] = bool(favicon)

    # Inline CSS check (rough)
    inline_styles = len(soup.find_all(style=True))
    if inline_styles > 10:
        r["warnings"].append(f"Heavy inline styling ({inline_styles} elements)")

    # Load time
    lt = r.get("load_time_ms", 0)
    tech["load_time_ms"] = lt
    if lt and lt > 3000:
        r["warnings"].append(f"Slow page load ({lt}ms -- aim for under 2s)")

    # Page size
    ps = r.get("page_size_kb", 0)
    tech["page_size_kb"] = ps
    if ps and ps > 500:
        r["warnings"].append(f"Large page size ({ps}KB)")

    r["technical"] = tech


# -- Output formatters ------------------------------------

def format_markdown(r: dict) -> str:
    """Single-page markdown report."""
    if r.get("error"):
        return f"## SEO Audit: {r['url']}\n\n**Error:** {r['error']}\n"

    lines = [
        f"## SEO Audit: {r['url']}",
        f"",
        f"**Status:** HTTP {r['status_code']} | **HTTPS:** {'Yes' if r.get('https') else 'No'} | **Load:** {r.get('load_time_ms', '?')}ms | **Size:** {r.get('page_size_kb', '?')}KB",
        f"",
    ]

    # Issues
    if r["issues"]:
        lines.append("### Issues")
        for i in r["issues"]:
            lines.append(f"- [FAIL] {i}")
        lines.append("")

    # Warnings
    if r["warnings"]:
        lines.append("### Warnings")
        for w in r["warnings"]:
            lines.append(f"- [WARN] {w}")
        lines.append("")

    # Passes
    if r["passes"]:
        lines.append("### Passed")
        for p in r["passes"]:
            lines.append(f"- [OK] {p}")
        lines.append("")

    # Meta
    lines.append("### Meta Tags")
    m = r["meta"]
    lines.append(f"- **Title:** `{m.get('title', '')}` ({m.get('title_length', 0)} chars)")
    lines.append(f"- **Description:** `{m.get('description', '')}` ({m.get('description_length', 0)} chars)")
    lines.append(f"- **Robots:** `{m.get('robots', 'not set')}`")
    lines.append(f"- **Canonical:** `{m.get('canonical', 'not set')}`")
    lines.append(f"- **Viewport:** `{m.get('viewport', 'not set')}`")
    if m.get("og"):
        og = m["og"]
        lines.append(f"- **OG Title:** `{og.get('title', 'none')}`")
        lines.append(f"- **OG Image:** `{og.get('image', 'none')}`")
    if m.get("twitter_card"):
        lines.append(f"- **Twitter Card:** `{m['twitter_card']}`")

    # Headings
    lines.append("")
    lines.append("### Heading Structure")
    h = r["headings"]
    for tag in ["h1", "h2", "h3", "h4", "h5", "h6"]:
        count = h.get(tag, 0)
        if count > 0:
            lines.append(f"- **{tag}:** {count}")
    if "h1_texts" in h:
        for t in h["h1_texts"]:
            lines.append(f"  - H1: \"{t}\"")

    # Content
    c = r["content"]
    lines.append("")
    lines.append("### Content")
    lines.append(f"- **Words:** {c.get('word_count', 0)}")
    lines.append(f"- **Paragraphs:** {c.get('paragraph_count', 0)}")
    lines.append(f"- **Text/HTML Ratio:** {c.get('text_html_ratio_pct', 0)}%")

    # Images
    img = r["images"]
    lines.append("")
    lines.append(f"### Images ({img.get('total', 0)} total)")
    if img.get("missing_alt", 0) > 0:
        lines.append(f"- **Missing alt:** {img['missing_alt']}")
    if img.get("empty_alt", 0) > 0:
        lines.append(f"- **Empty alt:** {img['empty_alt']}")

    # Links
    lk = r["links"]
    lines.append("")
    lines.append(f"### Links ({lk.get('total', 0)} total)")
    lines.append(f"- Internal: {lk.get('internal', 0)} | External: {lk.get('external', 0)} | Nofollow: {lk.get('nofollow', 0)}")

    # Structured data
    sd = r["structured_data"]
    lines.append("")
    if sd.get("detected"):
        lines.append("### Structured Data")
        for s in sd["detected"]:
            if s.get("format") == "json-ld":
                lines.append(f"- JSON-LD: {s.get('type', '?')}")
            elif s.get("format") == "microdata":
                lines.append(f"- Microdata: {s.get('types', [])}")
    else:
        lines.append("### Structured Data: None detected")

    # Score
    total_checks = len(r["issues"]) + len(r["warnings"]) + len(r["passes"])
    score = round(len(r["passes"]) / total_checks * 100) if total_checks else 0
    lines.append("")
    lines.append(f"### Overall Score: {score}%")
    lines.append(f"- Issues: {len(r['issues'])} | Warnings: {len(r['warnings'])} | Passing: {len(r['passes'])}")

    return "\n".join(lines)


def format_batch_summary(results: list) -> str:
    """Summary for batch CSV processing."""
    total = len(results)
    errors = [r for r in results if r.get("error")]
    non200 = [r for r in results if r.get("status_code") and r["status_code"] >= 400]
    with_issues = [r for r in results if r.get("issues")]
    passing = [r for r in results if not r.get("issues") and not r.get("error")]

    lines = [
        f"# Batch SEO Audit -- {total} URLs",
        f"",
        f"| Metric | Count |",
        f"|--------|-------|",
        f"| Total | {total} |",
        f"| Errors | {len(errors)} |",
        f"| Non-200 | {len(non200)} |",
        f"| With Issues | {len(with_issues)} |",
        f"| Clean | {len(passing)} |",
        f"",
    ]

    if with_issues:
        lines.append("## Pages With Issues")
        lines.append("")
        for r in with_issues:
            lines.append(f"- **{r['url']}** ({r.get('status_code', '?')}): {', '.join(r['issues'][:3])}")

    return "\n".join(lines)


# -- Main -------------------------------------------------

def is_url(s: str) -> bool:
    return s.startswith(("http://", "https://"))

def is_csv_path(s: str) -> bool:
    return s.endswith(".csv")

def read_urls_from_csv(path: str) -> list:
    urls = []
    with open(path, "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        for row in reader:
            if row and row[0].strip():
                val = row[0].strip()
                if "url" in val.lower() and ("http" not in val.lower()):
                    continue  # Skip header rows
                urls.append(val)
    return urls


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python inspector.py <url|csv_path> [--json]")
        sys.exit(1)

    target = sys.argv[1]
    fmt = "json" if "--json" in sys.argv else "markdown"

    if is_csv_path(target):
        urls = read_urls_from_csv(target)
        results = []
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(inspect_page, u): u for u in urls}
            for future in as_completed(futures):
                results.append(future.result())
        if fmt == "json":
            print(json.dumps(results, indent=2))
        else:
            print(format_batch_summary(results))
    elif is_url(target):
        result = inspect_page(target)
        if fmt == "json":
            print(json.dumps(result, indent=2))
        else:
            print(format_markdown(result))
    else:
        # Treat as single URL and add https://
        result = inspect_page(f"https://{target}")
        if fmt == "json":
            print(json.dumps(result, indent=2))
        else:
            print(format_markdown(result))
