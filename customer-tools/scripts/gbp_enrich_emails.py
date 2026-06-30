"""
Email Enrichment - finds email addresses for leads missing them.

Two-pass approach with Google-safe rate limiting:
  Pass 1: Website scrape + directory lookup (safe, no browser)
  Pass 2: Google search via Playwright (batch + long delays)

Usage:
    python scripts/gbp_enrich_emails.py                    # Pass 1 + Pass 2 (batch)
    python scripts/gbp_enrich_emails.py --pass web         # Website scrape + directories only
    python scripts/gbp_enrich_emails.py --pass google      # Google search only (resume)
    python scripts/gbp_enrich_emails.py --limit 30         # Process 30 leads
    python scripts/gbp_enrich_emails.py --dry-run --limit 10

Safeguards:
    - Google search pass: 15-second delay between searches
    - Max 25 leads per Google batch (--google-batch N to override)
    - Saves after every lead
    - Resumes from where it left off using lastSearchAt timestamps

Dependencies:
    pip install requests beautifulsoup4
    playwright install chromium
"""

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime
from urllib.parse import quote_plus, urljoin, urlparse

sys.stdout.reconfigure(line_buffering=True)

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    print("[ERR] Missing dependencies. Run: pip install requests beautifulsoup4")
    sys.exit(1)

# --- Paths ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, '..', 'data')
from sanitize_email import sanitize_email

LEADS_FILE = os.path.join(DATA_DIR, 'leads.json')
MEMO_DIR = os.path.join(SCRIPT_DIR, '..', '..', 'memory')
STATS_FILE = os.path.join(MEMO_DIR, 'leads-discovery-stats.json')
RESUME_FILE = os.path.join(DATA_DIR, 'email-enrichment-progress.json')

# Rate limits
GOOGLE_DELAY = 15          # Seconds between Google searches (safe)
GOOGLE_BATCH_MAX = 25      # Max searches per run
SITE_DELAY = 1.5           # Seconds between website page loads

EMAIL_REGEX = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'

# --- Helpers ---

def read_json(fp):
    if not os.path.exists(fp):
        return []
    if fp.endswith('.json'):
        with open(fp, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def write_json(fp, data):
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    with open(fp, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)

def extract_emails(text):
    if not text:
        return set()
    found = re.findall(EMAIL_REGEX, text)
    cleaned = set()
    for e in found:
        e = e.strip().lower()
        if any(skip in e for skip in ['example.com', '.png', '.jpg', '.gif', '.svg', 'noreply', 'no-reply']):
            continue
        if len(e) > 5 and len(e) < 100:
            cleaned.add(e)
    return cleaned

def is_valid_email(email):
    return bool(re.match(EMAIL_REGEX, email))

def load_stats():
    if os.path.exists(STATS_FILE):
        with open(STATS_FILE) as f:
            return json.load(f)
    return {"runs": []}

def save_stats(stats):
    write_json(STATS_FILE, stats)
    if len(stats.get("runs", [])) > 50:
        stats["runs"] = stats["runs"][-50:]
        write_json(STATS_FILE, stats)

# --- Pass 1: Website Scrape + Directories ---

def scrape_website_for_emails(website_url):
    found = set()
    if not website_url or website_url.startswith(('http://google.com', 'https://google.com')):
        return found

    pages_to_check = [website_url]
    parsed = urlparse(website_url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    for path in ['/contact', '/contact-us', '/about', '/about-us', '/contactus']:
        pages_to_check.append(urljoin(base, path))

    for url in pages_to_check[:4]:
        try:
            resp = requests.get(url,
                headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'},
                timeout=10
            )
            if resp.status_code != 200:
                continue

            emails = extract_emails(resp.text)
            for e in emails:
                found.add(e)

            soup = BeautifulSoup(resp.text, 'html.parser')
            for a in soup.find_all('a', href=re.compile(r'mailto:', re.I)):
                mailto = a['href'].replace('mailto:', '').split('?')[0].strip()
                if is_valid_email(mailto):
                    found.add(mailto.lower())

            for script in soup(['script', 'style']):
                script.decompose()
            text_emails = extract_emails(soup.get_text())
            for e in text_emails:
                found.add(e)

        except Exception:
            pass
        time.sleep(SITE_DELAY)

    return found


def search_directory_for_emails(biz_name, city):
    """Check all three directories for contact info."""
    found = set()
    dirs = [
        ("Geauga News", f"https://www.geauganews.com/business-directory/?q={quote_plus(f'{biz_name} {city}')}"),
    ]

    for src_name, url in dirs:
        try:
            resp = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=15)
            if resp.status_code != 200:
                continue
            emails = extract_emails(resp.text)
            for e in emails:
                found.add(e)
            time.sleep(1.0)
        except Exception:
            pass

    return found


# --- Pass 2: Google Search (rate-limited, batched) ---

def google_search_for_emails(biz_name, city, page):
    """Search Google via Playwright. Single search, open top result."""
    found = set()
    if not city or city.lower() in ('geauga county', 'oh', ''):
        city = "Geauga County"

    query = f'"{biz_name}" {city} Ohio email'
    search_url = f"https://www.google.com/search?q={quote_plus(query)}&num=5"

    try:
        page.goto(search_url, timeout=25000)
        time.sleep(2.0)

        # Extract from search snippets
        snippet = page.locator('body').inner_text()
        emails = extract_emails(snippet)
        for e in emails:
            found.add(e)

        # Open top organic result
        for result_link in page.locator('a[href*="http"]').all():
            href = result_link.get_attribute('href') or ''
            if href.startswith('http') and 'google.com' not in href:
                try:
                    page.goto(href, timeout=15000)
                    time.sleep(2.0)
                    body = page.locator('body').inner_text()
                    page_emails = extract_emails(body)
                    for e in page_emails:
                        found.add(e)
                except Exception:
                    pass
                break  # Only open first result

    except Exception as e:
        pass

    return found


# --- Main ---

def main():
    parser = argparse.ArgumentParser(description="Email Enrichment")
    parser.add_argument('--limit', '-l', type=int, help='Max leads to process')
    parser.add_argument('--dry-run', '-n', action='store_true', help='Preview only')
    parser.add_argument('--pass-type', choices=['all', 'web', 'google'], default='all')
    parser.add_argument('--google-batch', type=int, default=GOOGLE_BATCH_MAX,
                        help=f'Max Google searches per run (default: {GOOGLE_BATCH_MAX})')
    args = parser.parse_args()

    leads = read_json(LEADS_FILE)
    if not leads:
        print("[ERR] No leads found.")
        return

    # Load resume state
    resume = read_json(RESUME_FILE) if os.path.exists(RESUME_FILE) else {}
    last_processed = resume.get("lastProcessedIndex", -1)

    to_enrich = [l for l in leads if not l.get('email')]
    if args.limit:
        to_enrich = to_enrich[:args.limit]

    print(f"\n  Email Enrichment", flush=True)
    print(f"  ----------------", flush=True)
    print(f"  Leads missing email: {len(to_enrich)} / {len(leads)} total", flush=True)
    print(f"  Pass: {args.pass_type}", flush=True)
    print(f"  Dry run: {args.dry_run}", flush=True)
    print(f"  Google batch limit: {args.google_batch}", flush=True)
    if last_processed >= 0:
        print(f"  Resume from index: {last_processed}", flush=True)

    if not to_enrich:
        print("\n  Nothing to enrich!")
        return

    if args.dry_run:
        print("\n  Leads that would be searched:", flush=True)
        for l in to_enrich[:20]:
            ws = l.get('website', '') or '(no site)'
            print(f"    {l.get('businessName','?')[:40]:40s} website: {ws[:40]}", flush=True)
        if len(to_enrich) > 20:
            print(f"    ... and {len(to_enrich) - 20} more", flush=True)
        return

    # --- Enrich ---
    enriched_count = 0
    web_hits = 0
    google_hits = 0
    dir_hits = 0
    google_count = 0  # Track google searches for batch limit

    # Playwright for Google search pass
    playwright_available = False
    browser = None
    page = None
    pw = None

    if args.pass_type in ('all', 'google'):
        try:
            from playwright.sync_api import sync_playwright as sp
            pw = sp()
            browser_obj = pw.__enter__()
            browser = browser_obj.chromium.launch(
                headless=False,
                args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
            )
            context = browser.new_context(viewport={"width": 1280, "height": 800})
            page = context.new_page()
            playwright_available = True
        except ImportError:
            print("[WARN] Playwright not available.")
            args.pass_type = 'web'

    try:
        for idx, lead in enumerate(to_enrich):
            absolute_idx = idx
            if last_processed >= 0 and absolute_idx <= last_processed:
                continue  # Skip already-processed leads

            name = lead.get("businessName", "")
            city = lead.get("city", "Geauga County")
            lid = lead.get("id", "?")
            emails_found = set()

            print(f"\n  [{absolute_idx+1}/{len(to_enrich)}] {name[:50]} ({city})", flush=True)

            # Pass 1: Website scrape + directories
            if args.pass_type in ('all', 'web'):
                website = lead.get("website", "")
                if website:
                    ws_emails = scrape_website_for_emails(website)
                    if ws_emails:
                        emails_found.update(ws_emails)
                        web_hits += len(ws_emails)

                if not emails_found:
                    dir_emails = search_directory_for_emails(name, city)
                    if dir_emails:
                        emails_found.update(dir_emails)
                        dir_hits += len(dir_emails)
                        print(f"      [DIR] Found: {', '.join(dir_emails)}", flush=True)
                    else:
                        print(f"      [DIR] No email in directories", flush=True)

            # Pass 2: Google search (only if no email yet, under batch limit)
            if not emails_found and args.pass_type in ('all', 'google') and page:
                if google_count >= args.google_batch:
                    print(f"      [SKIP] Google batch limit reached ({args.google_batch})", flush=True)
                else:
                    g_emails = google_search_for_emails(name, city, page)
                    google_count += 1
                    if g_emails:
                        emails_found.update(g_emails)
                        google_hits += len(g_emails)
                        print(f"      [GOOGLE] Found: {', '.join(g_emails)[:60]}", flush=True)
                    else:
                        print(f"      [GOOGLE] No email found", flush=True)

                    # Long delay between Google searches
                    if google_count < args.google_batch:
                        print(f"      [WAIT] {GOOGLE_DELAY}s delay before next search...", flush=True)
                        time.sleep(GOOGLE_DELAY)

            if not emails_found:
                print(f"      [SKIP] No email found", flush=True)
                # Update resume
                write_json(RESUME_FILE, {"lastProcessedIndex": absolute_idx, "runId": datetime.now().isoformat()})
                continue

            # Pick best email
            business_emails = [e for e in emails_found
                               if not e.endswith(('@gmail.com', '@yahoo.com', '@hotmail.com',
                                                  '@outlook.com', '@aol.com', '@msn.com'))]
            if business_emails:
                best_email = business_emails[0]
                email_type = "business"
            else:
                best_email = list(emails_found)[0]
                email_type = "personal"

            lead["email"] = sanitize_email(best_email)
            lead["emailType"] = email_type if lead["email"] else ''
            lead["lastChecked"] = datetime.now().isoformat()
            enriched_count += 1

            print(f"      [UPDATE] email: '{best_email}' ({email_type})", flush=True)

            # Save progress after each lead
            write_json(LEADS_FILE, leads)
            write_json(RESUME_FILE, {"lastProcessedIndex": absolute_idx, "runId": datetime.now().isoformat()})

            # If Google batch limit hit, stop
            if google_count >= args.google_batch and args.pass_type in ('all', 'google'):
                print(f"\n  Google batch limit reached ({args.google_batch}).", flush=True)
                print(f"  Resume later with: python scripts/gbp_enrich_emails.py --pass google", flush=True)
                break

    finally:
        if browser:
            browser.close()
        if pw:
            pw.__exit__(None, None, None)

    # Save final state
    write_json(LEADS_FILE, leads)

    remaining = sum(1 for l in leads if not l.get('email'))
    print(f"\n\n  ----------------", flush=True)
    print(f"  Email Enrichment Complete", flush=True)
    print(f"  Leads processed (this run): {enriched_count}", flush=True)
    print(f"  Website scrape hits: {web_hits}", flush=True)
    print(f"  Directory hits: {dir_hits}", flush=True)
    print(f"  Google search hits: {google_hits}", flush=True)
    print(f"  Remaining without email: {remaining}", flush=True)

    if google_count >= args.google_batch:
        print(f"\n  ⚠  Google batch of {args.google_batch} used up.", flush=True)
        print(f"     Run again tomorrow with: python scripts/gbp_enrich_emails.py --pass google", flush=True)

    stats = load_stats()
    stats["runs"].append({
        "ranAt": datetime.now().isoformat(),
        "type": "email-enrichment",
        "passType": args.pass_type,
        "processed": enriched_count,
        "webHits": web_hits,
        "googleHits": google_hits,
        "dirHits": dir_hits,
        "googleBatchUsed": google_count,
        "remainingNoEmail": remaining,
        "googleBatchLimit": args.google_batch,
    })
    save_stats(stats)


if __name__ == "__main__":
    main()