"""
Lead Enrichment - fills in missing address, phone, email, and social
links for existing leads using:
  1. Google Maps (Playwright browser - most reliable)
  2. Business directories (HTTP - Geauga News, ListingsUS, BizYab)

Usage:
    python scripts/gbp_enrich.py                          # All Tier 1 leads
    python scripts/gbp_enrich.py --limit 50               # First 50
    python scripts/gbp_enrich.py --lead lead_xxx          # Single lead
    python scripts/gbp_enrich.py --dry-run                # Preview without saving
    python scripts/gbp_enrich.py --source directory       # Directories only, skip GBP

Dependencies:
    pip install requests beautifulsoup4
    playwright already installed
"""

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime
from urllib.parse import quote_plus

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
LEADS_FILE = os.path.join(DATA_DIR, 'leads.json')
MEMO_DIR = os.path.join(SCRIPT_DIR, '..', '..', 'memory')

# Stats tracking
STATS_FILE = os.path.join(MEMO_DIR, 'leads-discovery-stats.json')

REQUEST_DELAY = 2.0  # Seconds between directory requests

# --- Helpers ---

def read_json(fp):
    if not os.path.exists(fp):
        return []
    with open(fp, 'r', encoding='utf-8') as f:
        return json.load(f)

def write_json(fp, data):
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    with open(fp, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)

def clean_phone(raw):
    """Extract digits and common phone chars from messy text."""
    if not raw:
        return ""
    raw = raw.strip()
    digits = re.sub(r'[^\d]', '', raw)
    if len(digits) == 10:
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    if len(digits) == 11 and digits[0] == '1':
        return f"({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
    return raw

def clean_email(raw):
    """Extract email from text."""
    if not raw:
        return ""
    match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', raw)
    return match.group(0) if match else ""

def normalize_name(name):
    return name.lower().replace("'", "").replace("&", "").replace(",", "").replace(".", "").strip()

def needs_enrichment(lead, fields=None):
    if fields is None:
        fields = ['phone', 'email', 'address']
    for f in fields:
        if not lead.get(f):
            return True
    return False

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

# --- Enrichment Sources ---

def enrich_from_gbp(biz_name, city, page):
    """Use Playwright to search Google Maps and extract business details."""
    query = f"{biz_name} {city} Ohio"
    result = {"phone": "", "address": "", "website": "", "email": "", "source": ""}

    try:
        page.goto(f"https://www.google.com/maps/search/{quote_plus(query)}", timeout=20000)
        time.sleep(2.0)

        # Click the first result
        first_anchor = page.locator('a[aria-label*="' + biz_name[:20] + '"]').first
        if first_anchor.is_visible():
            first_anchor.click()
            time.sleep(1.5)
        else:
            # Try clicking the first feed item
            feed_item = page.locator('div[role="feed"] a').first
            if feed_item.is_visible():
                feed_item.click()
                time.sleep(1.5)
            else:
                return result

        # Extract fields
        try:
            el = page.locator('button[data-item-id*="phone"]').first
            if el.is_visible():
                phone_raw = el.inner_text().strip()
                result["phone"] = clean_phone(phone_raw)
        except:
            pass

        try:
            el = page.locator('button[data-item-id*="address"]').first
            if el.is_visible():
                result["address"] = el.inner_text().strip()
        except:
            pass

        try:
            ws_link = page.locator('a[data-item-id*="authority"]').first
            if ws_link.is_visible():
                result["website"] = ws_link.get_attribute("href") or ""
        except:
            pass

        # Check for email in the business description/details
        try:
            desc = page.locator('.PYvSYb').first
            if desc.is_visible():
                text = desc.inner_text()
                email = clean_email(text)
                if email:
                    result["email"] = email
        except:
            pass

        # Also check the "About" tab area
        try:
            about = page.locator('[class*="section-about"]').first
            if about.is_visible():
                text = about.inner_text()
                email = clean_email(text)
                if email:
                    result["email"] = email
        except:
            pass

        result["source"] = "gbp"
        return result

    except Exception as e:
        print(f"      [GBP ERR] {e}", flush=True)
        return result


def enrich_from_geauganews(biz_name, city):
    """Check Geauga News Business Directory for contact info."""
    result = {"phone": "", "address": "", "email": "", "source": ""}
    query = quote_plus(f"{biz_name} {city}")

    try:
        url = f"https://www.geauganews.com/business-directory/?q={query}"
        resp = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=15)
        if resp.status_code != 200:
            return result

        soup = BeautifulSoup(resp.text, 'html.parser')

        # Find listing cards
        listings = soup.select('.wpbdp-listing, .listing-item, .entry-title a')
        for link in listings[:5]:
            href = link.get('href', '') if hasattr(link, 'get') else ''
            if href and 'business-directory' in str(href):
                listing_url = href if href.startswith('http') else f"https://www.geauganews.com{href}"
                details = _scrape_geauganews_detail(listing_url)
                if details.get("phone") or details.get("email"):
                    return {**result, **details, "source": "geauganews"}
                time.sleep(0.5)

    except Exception as e:
        pass

    return result


def _scrape_geauganews_detail(url):
    result = {"phone": "", "address": "", "email": ""}
    try:
        resp = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=15)
        if resp.status_code != 200:
            return result
        soup = BeautifulSoup(resp.text, 'html.parser')
        page_text = resp.text

        # Phone
        phone_match = re.search(r'(\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4})', page_text)
        if phone_match:
            result["phone"] = clean_phone(phone_match.group(1))

        # Email
        email_match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', page_text)
        if email_match:
            result["email"] = email_match.group(0)

        # Address - look for common address patterns
        addr_match = re.search(r'\d{1,5}\s+[A-Za-z0-9\s,.]+(?:Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Lane|Ln|Court|Ct|Way|Circle|Cir|Boulevard|Blvd)[^<]*', page_text)
        if addr_match:
            result["address"] = addr_match.group(0).strip()

        # Also check specific fields in wpbdp listings
        fields = soup.select('.field-name, .field-value, .wpbdp-field-label, .wpbdp-field-value')
        for f in fields:
            text = f.get_text(strip=True)
            if '@' in text:
                e = clean_email(text)
                if e:
                    result["email"] = e

    except:
        pass
    return result


def enrich_from_listingsus(biz_name, city):
    """Check ListingsUS directory."""
    result = {"phone": "", "address": "", "email": "", "source": ""}
    query = quote_plus(f"{biz_name} {city} Ohio")

    try:
        url = f"https://www.listingsus.com/search/{query}"
        resp = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=15)
        if resp.status_code not in (200, 301, 302):
            return result

        page_text = resp.text

        # Basic scraping - look for phone, email, address patterns
        phone_match = re.search(r'(\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4})', page_text)
        if phone_match:
            result["phone"] = clean_phone(phone_match.group(1))

        email_match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', page_text)
        if email_match:
            result["email"] = email_match.group(0)

        addr_match = re.search(r'\d{1,5}\s+[A-Za-z0-9\s,.]+(?:Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Lane|Ln|Court|Ct|Way|Circle|Cir|Boulevard|Blvd)[^<,]*', page_text)
        if addr_match:
            result["address"] = addr_match.group(0).strip()

    except:
        pass
    return result


def enrich_from_bizyab(biz_name, city):
    """Check BizYab directory."""
    result = {"phone": "", "address": "", "email": "", "source": ""}
    query = quote_plus(f"{biz_name} {city} Ohio")

    try:
        url = f"https://www.bizyab.com/search/{query}"
        resp = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=15)
        if resp.status_code != 200:
            return result

        page_text = resp.text

        phone_match = re.search(r'(\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4})', page_text)
        if phone_match:
            result["phone"] = clean_phone(phone_match.group(1))

        email_match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', page_text)
        if email_match:
            result["email"] = email_match.group(0)

        addr_match = re.search(r'\d{1,5}\s+[A-Za-z0-9\s,.]+(?:Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Lane|Ln|Court|Ct|Way|Circle|Cir|Boulevard|Blvd)[^<,]*', page_text)
        if addr_match:
            result["address"] = addr_match.group(0).strip()

    except:
        pass
    return result


# --- Main ---

def main():
    parser = argparse.ArgumentParser(description="Lead Enrichment")
    parser.add_argument('--limit', '-l', type=int, help='Max leads to process')
    parser.add_argument('--lead', help='Process single lead by ID')
    parser.add_argument('--dry-run', '-n', action='store_true', help='Preview only')
    parser.add_argument('--source', choices=['gbp', 'directory', 'all'], default='all',
                        help='Which sources to use (default: all)')
    args = parser.parse_args()

    leads = read_json(LEADS_FILE)
    if not leads:
        print("[ERR] No leads found.")
        return

    # Filter to leads needing enrichment
    target_fields = ['phone', 'email', 'address']
    to_enrich = []
    for l in leads:
        if args.lead and l.get("id") != args.lead:
            continue
        if needs_enrichment(l, target_fields):
            to_enrich.append(l)
        elif args.lead:
            print(f"  Lead {args.lead}: no missing fields, skipping")

    if args.limit:
        to_enrich = to_enrich[:args.limit]

    print(f"\n  Lead Enrichment", flush=True)
    print(f"  ---------------", flush=True)
    print(f"  Leads needing enrichment: {len(to_enrich)} / {len(leads)} total", flush=True)
    print(f"  Sources: {args.source}", flush=True)
    print(f"  Dry run: {args.dry_run}", flush=True)

    if not to_enrich:
        print("\n  Nothing to enrich!")
        return

    if args.dry_run:
        print("\n  Leads that would be enriched:", flush=True)
        for l in to_enrich[:20]:
            missing = [f for f in target_fields if not l.get(f)]
            print(f"    {l.get('businessName','?')[:40]:40s} missing: {', '.join(missing)}", flush=True)
        if len(to_enrich) > 20:
            print(f"    ... and {len(to_enrich) - 20} more", flush=True)
        return

    # --- Enrich ---

    enriched_count = 0
    per_source_hits = {"gbp": 0, "geauganews": 0, "listingsus": 0, "bizyab": 0}

    # Only import Playwright if we're using GBP source
    playwright_available = False
    if args.source in ('gbp', 'all'):
        try:
            from playwright.sync_api import sync_playwright
            playwright_available = True
        except ImportError:
            print("[WARN] Playwright not available. Run: playwright install chromium")
            args.source = 'directory'

    browser = None
    page = None
    if args.source in ('gbp', 'all') and playwright_available:
        from playwright.sync_api import sync_playwright as sp
        pw = sp()
        browser_obj = pw.__enter__()
        browser = browser_obj.chromium.launch(
            headless=False,
            args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
        )
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()

    try:
        for idx, lead in enumerate(to_enrich):
            name = lead.get("businessName", "")
            city = lead.get("city", "Geauga County")
            lid = lead.get("id", "?")

            print(f"\n  [{idx+1}/{len(to_enrich)}] {name[:50]} ({city})", flush=True)

            enriched = False
            fields_before = {f: lead.get(f, "") for f in target_fields}
            gbp_details = {}

            # Source 1: Google Maps (most reliable)
            if args.source in ('gbp', 'all') and page:
                gbp_details = enrich_from_gbp(name, city, page)
                if gbp_details.get("phone") or gbp_details.get("address"):
                    print(f"      [GBP] phone={gbp_details.get('phone','')[:20]:20s} addr={gbp_details.get('address','')[:30]:30s}", flush=True)
                    if gbp_details.get("email"):
                        print(f"      [GBP] email={gbp_details['email']}", flush=True)
                    per_source_hits["gbp"] += 1
                    time.sleep(0.5)

            # Source 2-4: Directories (fallback for missing fields)
            if args.source in ('directory', 'all'):
                still_missing = [f for f in target_fields if not gbp_details.get(f) and not lead.get(f)]
                if still_missing:
                    for source_fn, source_name, key in [
                        (enrich_from_geauganews, "Geauga News", "geauganews"),
                        (enrich_from_listingsus, "ListingsUS", "listingsus"),
                        (enrich_from_bizyab, "BizYab", "bizyab"),
                    ]:
                        still_missing = [f for f in target_fields
                                         if not gbp_details.get(f) and not lead.get(f)]
                        if not still_missing:
                            break

                        dir_result = source_fn(name, city)
                        if dir_result.get("phone") or dir_result.get("email") or dir_result.get("address"):
                            print(f"      [{source_name}] phone={dir_result.get('phone','')[:20]:20s} email={dir_result.get('email','')[:25]:25s}", flush=True)
                            per_source_hits[key] += 1
                            # Merge into gbp_details (dir results are fallback)
                            for f in target_fields:
                                if not gbp_details.get(f) and dir_result.get(f):
                                    gbp_details[f] = dir_result[f]

                        time.sleep(REQUEST_DELAY)

            # Update lead
            updated = False
            for f in target_fields:
                if not lead.get(f) and gbp_details.get(f):
                    lead[f] = gbp_details[f]
                    updated = True

            if updated:
                enriched_count += 1
                lead["lastChecked"] = datetime.now().isoformat()
                enriched = True

            # Show change
            for f in target_fields:
                before = fields_before.get(f, "")
                after = lead.get(f, "")
                if before != after:
                    print(f"      [UPDATE] {f}: '{before}' -> '{after[:50]}'", flush=True)

            if not enriched:
                missing = [f for f in target_fields if not lead.get(f)]
                print(f"      [SKIP] still missing: {', '.join(missing)}", flush=True)

    finally:
        if browser:
            browser.close()
        if args.source in ('gbp', 'all') and playwright_available and 'pw' in dir():
            pw.__exit__(None, None, None)

    # Save
    write_json(LEADS_FILE, leads)

    t1 = len([l for l in leads if l.get("tier") == 1])
    t2 = len([l for l in leads if l.get("tier") == 2])

    print(f"\n\n  ---------------", flush=True)
    print(f"  Enrichment Complete", flush=True)
    print(f"  Leads processed: {len(to_enrich)}", flush=True)
    print(f"  Leads enriched: {enriched_count}", flush=True)
    print(f"  Total in DB: {len(leads)}", flush=True)
    print(f"  Tier 1: {t1}", flush=True)
    print(f"  Tier 2: {t2}", flush=True)
    print(f"  Source hits:", flush=True)
    for src, count in per_source_hits.items():
        print(f"    {src}: {count}", flush=True)

    # Count remaining gaps
    no_phone = sum(1 for l in leads if not l.get("phone"))
    no_email = sum(1 for l in leads if not l.get("email"))
    no_address = sum(1 for l in leads if not l.get("address"))
    print(f"\n  Remaining gaps:", flush=True)
    print(f"    No phone: {no_phone}", flush=True)
    print(f"    No email: {no_email}", flush=True)
    print(f"    No address: {no_address}", flush=True)

    # Stats
    stats = load_stats()
    stats["runs"].append({
        "ranAt": datetime.now().isoformat(),
        "type": "lead-enrichment",
        "processed": len(to_enrich),
        "enriched": enriched_count,
        "sourceHits": per_source_hits,
        "remainingNoPhone": no_phone,
        "remainingNoEmail": no_email,
        "remainingNoAddress": no_address,
    })
    save_stats(stats)


if __name__ == "__main__":
    main()