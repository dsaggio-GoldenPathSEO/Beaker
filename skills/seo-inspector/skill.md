---
name: seo-inspector
description: "Full on-page SEO audit + branded HTML reports for Golden Path SEO. Inspect meta tags, headings, content, images, links, structured data, and technical factors. All local Python -- zero tokens, zero APIs."
---

# SEO Inspector

Full on-page SEO audit + branded report generation. Local Python only.

## Quick Audit

```bash
python inspector.py <url>           # Markdown report to terminal
python inspector.py <url> --json    # JSON for programmatic use
python inspector.py urls.csv        # Batch from CSV
```

## Full Report (File + HTML + DB)

```bash
python report.py <url> --client <slug>
python report.py goldenpathseo.com --client golden-path-seo
```

Generates:
- Markdown report -> `clients/<slug>/reports/YYYY-MM-DD-seo-audit.md`
- Branded HTML report -> `clients/<slug>/reports/YYYY-MM-DD-seo-audit.html`
- Database entry in goldenpath.db

## What It Checks

Meta: title, description, robots, canonical, viewport, OG, Twitter Card
Content: word count, paragraphs, text-to-HTML ratio
Headings: H1-H6 hierarchy, skipped levels, multiple H1
Images: total count, missing/empty alt text
Links: internal vs external, nofollow
Structured Data: JSON-LD, Microdata
Technical: HTTPS, redirects, hreflang, load time, page size, inline CSS

## Requirements

```bash
pip install beautifulsoup4 lxml requests
```
