#!/usr/bin/env python3
"""
Golden Path SEO -- Report Generator
Runs the SEO inspector on a URL and produces:
  1. Markdown report saved to client folder
  2. Branded HTML report for client presentations
  3. Database entry in goldenpath.db

Usage:
  python report.py <url> --client <slug_or_id> [--type seo_audit]
  python report.py goldenpathseo.com --client golden-path-seo
"""

import sys
import os
import json
from pathlib import Path
from datetime import date

# Add parent to path for db import
WORKSPACE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(WORKSPACE / "golden-path-seo" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from db import init, add_report, get_client
from inspector import inspect_page, format_markdown


# ── Brand settings ───────────────────────────────────────
BRAND = {
    "primary": "#EE6C14",
    "gradient_start": "#FFB03C",
    "gradient_mid": "#F48418",
    "gradient_end": "#C95325",
    "dark": "#1A1A1A",
    "bg": "#FFFFFF",
    "callout": "#FFF5EE",
    "company": "Golden Path SEO",
    "website": "goldenpathseo.com",
}


def parse_args(argv):
    pos = []
    flags = {}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--"):
            key = a[2:]
            if i + 1 < len(argv) and not argv[i + 1].startswith("--"):
                flags[key] = argv[i + 1]
                i += 2
            else:
                flags[key] = True
                i += 1
        else:
            pos.append(a)
            i += 1
    return pos, flags


def generate_html(result: dict, report_date: str = None) -> str:
    """Generate a branded HTML report from inspection results."""
    if report_date is None:
        report_date = date.today().strftime("%B %d, %Y")

    url = result.get("url", "")
    status = result.get("status_code", "?")
    https = "Yes" if result.get("https") else "No"
    load = result.get("load_time_ms", "?")
    size = result.get("page_size_kb", "?")

    # Score
    total = len(result.get("issues", [])) + len(result.get("warnings", [])) + len(result.get("passes", []))
    score = round(len(result.get("passes", [])) / total * 100) if total else 0

    def badge(count):
        if count == 0:
            return f'<span class="badge ok">{count}</span>'
        return f'<span class="badge warn">{count}</span>'

    issues_html = "".join(f'<li class="issue">{i}</li>' for i in result.get("issues", []))
    warnings_html = "".join(f'<li class="warning">{w}</li>' for w in result.get("warnings", []))
    passes_html = "".join(f'<li class="pass">{p}</li>' for p in result.get("passes", []))

    meta = result.get("meta", {})
    h = result.get("headings", {})
    c = result.get("content", {})
    img = result.get("images", {})
    lk = result.get("links", {})
    sd = result.get("structured_data", {})

    # Structured data rows
    sd_rows = ""
    if sd.get("detected"):
        for s in sd["detected"]:
            if s.get("format") == "json-ld":
                sd_rows += f'<tr><td>JSON-LD</td><td>{s.get("type", "?")}</td></tr>'
            elif s.get("format") == "microdata":
                sd_rows += f'<tr><td>Microdata</td><td>{", ".join(s.get("types", []))}</td></tr>'
    if not sd_rows:
        sd_rows = '<tr><td colspan="2" class="none">None detected</td></tr>'

    # Missing alt examples
    alt_details = ""
    if img.get("missing_alt", 0) > 0:
        examples = "".join(f"<li>{ex}</li>" for ex in img.get("examples", [])[:3])
        alt_details = f'<p>{img["missing_alt"]} images missing alt text:</p><ul>{examples}</ul>'

    # Ext link examples
    ext_details = ""
    if lk.get("external_examples"):
        examples = "".join(f"<li>{ex}</li>" for ex in lk.get("external_examples", [])[:3])
        ext_details = f'<p>External links:</p><ul>{examples}</ul>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SEO Audit -- {url}</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ font-family: 'Open Sans', 'Segoe UI', sans-serif; color: #1A1A1A; background: #FFFFFF; line-height:1.6; }}
.container {{ max-width: 900px; margin: 0 auto; padding: 40px 24px; }}
.header {{ background: linear-gradient(135deg, #FFB03C, #F48418, #C95325); color: white; padding: 40px 24px; text-align: center; }}
.header h1 {{ font-family: 'Montserrat', 'Segoe UI', sans-serif; font-size: 2rem; margin-bottom: 8px; }}
.header p {{ opacity: 0.9; font-size: 0.95rem; }}
.score-card {{ background: #FFF5EE; border-left: 4px solid #EE6C14; padding: 24px; margin: 32px 0; border-radius: 4px; }}
.score-big {{ font-family: 'Montserrat', sans-serif; font-size: 3.5rem; color: #EE6C14; font-weight: 700; }}
.metrics {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 16px; margin: 24px 0; }}
.metric {{ background: #FFF5EE; padding: 16px; border-radius: 4px; text-align: center; }}
.metric-label {{ font-size: 0.8rem; text-transform: uppercase; color: #666; }}
.metric-value {{ font-size: 1.4rem; font-weight: 700; color: #1A1A1A; }}
h2 {{ font-family: 'Montserrat', sans-serif; color: #1A1A1A; border-bottom: 3px solid #EE6C14; padding-bottom: 8px; margin: 32px 0 16px; }}
.checklist {{ list-style: none; }}
.checklist li {{ padding: 8px 12px; margin: 4px 0; border-radius: 4px; }}
.issue {{ background: #fff0f0; border-left: 3px solid #d32f2f; }}
.warning {{ background: #fff8e1; border-left: 3px solid #EE6C14; }}
.pass {{ background: #e8f5e9; border-left: 3px solid #388e3c; }}
table {{ width: 100%; border-collapse: collapse; margin: 12px 0; }}
th, td {{ padding: 10px 14px; text-align: left; border-bottom: 1px solid #eee; }}
th {{ background: #1A1A1A; color: white; font-family: 'Montserrat', sans-serif; font-size: 0.85rem; }}
.none {{ color: #999; font-style: italic; }}
.badge {{ display: inline-block; padding: 2px 10px; border-radius: 12px; font-weight: 700; margin: 0 4px; }}
.badge.ok {{ background: #e8f5e9; color: #388e3c; }}
.badge.warn {{ background: #fff8e1; color: #EE6C14; }}
.footer {{ margin-top: 48px; padding: 24px 0; border-top: 1px solid #eee; text-align: center; color: #999; font-size: 0.85rem; }}
.footer a {{ color: #EE6C14; text-decoration: none; }}
</style>
</head>
<body>

<div class="header">
  <h1>SEO Audit Report</h1>
  <p>{url} -- {report_date}</p>
</div>

<div class="container">

  <div class="score-card">
    <div style="display:flex;align-items:center;gap:24px;">
      <span class="score-big">{score}%</span>
      <div>
        <p style="font-size:1.1rem;font-weight:600;">Overall Score</p>
        <p style="color:#666;">Issues: {badge(len(result.get('issues', [])))} Warnings: {badge(len(result.get('warnings', [])))} Passing: {badge(len(result.get('passes', [])))}</p>
      </div>
    </div>
  </div>

  <div class="metrics">
    <div class="metric"><div class="metric-label">Status</div><div class="metric-value">HTTP {status}</div></div>
    <div class="metric"><div class="metric-label">HTTPS</div><div class="metric-value">{https}</div></div>
    <div class="metric"><div class="metric-label">Load Time</div><div class="metric-value">{load}ms</div></div>
    <div class="metric"><div class="metric-label">Page Size</div><div class="metric-value">{size}KB</div></div>
  </div>

  <h2>Findings</h2>
  <ul class="checklist">{issues_html}{warnings_html}{passes_html}</ul>

  <h2>Meta Tags</h2>
  <table>
    <tr><th>Property</th><th>Value</th></tr>
    <tr><td>Title ({meta.get('title_length', 0)} chars)</td><td>{meta.get('title', 'N/A')}</td></tr>
    <tr><td>Description ({meta.get('description_length', 0)} chars)</td><td>{meta.get('description', 'N/A')}</td></tr>
    <tr><td>Robots</td><td>{meta.get('robots', 'Not set')}</td></tr>
    <tr><td>Canonical</td><td>{meta.get('canonical', 'Not set')}</td></tr>
    <tr><td>Viewport</td><td>{meta.get('viewport', 'Not set')}</td></tr>
    <tr><td>OG Title</td><td>{meta.get('og', {}).get('title', 'Not set')}</td></tr>
    <tr><td>OG Image</td><td style="max-width:300px;word-break:break-all;">{meta.get('og', {}).get('image', 'Not set')}</td></tr>
    <tr><td>Twitter Card</td><td>{meta.get('twitter_card', 'Not set')}</td></tr>
  </table>

  <h2>Heading Structure</h2>
  <table>
    <tr><th>Level</th><th>Count</th></tr>
    {"".join(f'<tr><td>{tag.upper()}</td><td>{h.get(tag, 0)}</td></tr>' for tag in ['h1','h2','h3','h4','h5','h6'] if h.get(tag, 0) > 0)}
  </table>

  <h2>Content</h2>
  <div class="metrics">
    <div class="metric"><div class="metric-label">Words</div><div class="metric-value">{c.get('word_count', 0)}</div></div>
    <div class="metric"><div class="metric-label">Paragraphs</div><div class="metric-value">{c.get('paragraph_count', 0)}</div></div>
    <div class="metric"><div class="metric-label">Text/HTML</div><div class="metric-value">{c.get('text_html_ratio_pct', 0)}%</div></div>
  </div>

  <h2>Images</h2>
  <table>
    <tr><th>Total</th><th>Missing Alt</th><th>Empty Alt</th></tr>
    <tr><td>{img.get('total', 0)}</td><td>{img.get('missing_alt', 0)}</td><td>{img.get('empty_alt', 0)}</td></tr>
  </table>
  {alt_details}

  <h2>Links</h2>
  <table>
    <tr><th>Total</th><th>Internal</th><th>External</th><th>Nofollow</th></tr>
    <tr><td>{lk.get('total', 0)}</td><td>{lk.get('internal', 0)}</td><td>{lk.get('external', 0)}</td><td>{lk.get('nofollow', 0)}</td></tr>
  </table>
  {ext_details}

  <h2>Structured Data</h2>
  <table>
    <tr><th>Format</th><th>Type</th></tr>
    {sd_rows}
  </table>

  <div class="footer">
    <p>Generated by <a href="https://goldenpathseo.com">Golden Path SEO</a> -- Internet Marketing Services to Unlock Your Online Success</p>
    <p>{report_date}</p>
  </div>

</div>

</body>
</html>"""


def run(url: str, client_slug: str = None, report_type: str = "seo_audit") -> dict:
    """Run the full pipeline: inspect, save MD, save HTML, log to DB."""
    init()  # ensure DB exists

    # Ensure URL has protocol
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    # 1. Inspect
    print(f"Inspecting {url}...")
    result = inspect_page(url)

    if result.get("error"):
        print(f"Error: {result['error']}")
        return result

    # 2. Determine output folder
    today = date.today().strftime("%Y-%m-%d")
    if client_slug:
        client_dir = WORKSPACE / "golden-path-seo" / "clients" / client_slug / "reports"
    else:
        # Extract domain for auto-naming
        from urllib.parse import urlparse
        domain = urlparse(url).netloc.replace("www.", "")
        client_dir = WORKSPACE / "golden-path-seo" / "reports" / domain

    client_dir.mkdir(parents=True, exist_ok=True)

    # 3. Save markdown
    md_path = client_dir / f"{today}-seo-audit.md"
    md_content = format_markdown(result)
    md_path.write_text(md_content, encoding="utf-8")
    print(f"Markdown: {md_path}")

    # 4. Save HTML
    html_path = client_dir / f"{today}-seo-audit.html"
    html_content = generate_html(result, date.today().strftime("%B %d, %Y"))
    html_path.write_text(html_content, encoding="utf-8")
    print(f"HTML: {html_path}")

    # 5. Log to database
    if client_slug:
        client = get_client(slug=client_slug)
        if client:
            rid = add_report(
                client["id"],
                f"SEO Audit -- {url}",
                report_type=report_type,
                file_path=str(md_path),
                summary=f"Score: {round(len(result.get('passes',[]))/max(len(result.get('issues',[]))+len(result.get('warnings',[]))+len(result.get('passes',[])),1)*100)}%. {len(result.get('issues',[]))} issues, {len(result.get('warnings',[]))} warnings.",
                report_date=today,
            )
            print(f"Database: report id={rid}")
        else:
            print(f"Client '{client_slug}' not found in database -- reports saved to files only.")

    return result


if __name__ == "__main__":
    pos, flags = parse_args(sys.argv[1:])
    if not pos:
        print("Usage: python report.py <url> --client <slug> [--type seo_audit]")
        sys.exit(1)

    url = pos[0]
    client = flags.get("client")
    rtype = flags.get("type", "seo_audit")

    run(url, client, rtype)
