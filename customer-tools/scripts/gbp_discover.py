"""
GBP Discovery - Find Geauga County businesses on Google Maps
that have a GBP listing but NO website. These are high-value
leads for Golden Path SEO.

Usage:
    python scripts/gbp_discover.py                    # All categories
    python scripts/gbp_discover.py --category Roofing  # One category
    python scripts/gbp_discover.py --dry-run           # Print without saving

Dependencies:
    pip install playwright
    playwright install chromium
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime

sys.stdout.reconfigure(line_buffering=True)

from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

# --- Config ---

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, '..', 'data')
LEADS_FILE = os.path.join(DATA_DIR, 'leads.json')
MEMO_DIR = os.path.join(SCRIPT_DIR, '..', '..', 'memory')

LOCATION = "Geauga County, OH"

CATEGORIES = [
    "Roofing", "Plumber", "HVAC", "Electrician",
    "Tree Service", "Landscaping", "Concrete Contractor",
    "Excavation", "Septic Service", "Painter", "Handyman",
    "Remodeling Contractor", "Masonry", "Flooring",
    "Pest Control", "Junk Removal", "Home Inspector",
    "Cleaning Service",
    "Lawyer", "Accountant", "Bookkeeper",
    "Dentist", "Chiropractor",
    "Auto Mechanic", "Hair Salon", "Barber",
    "Real Estate Agent", "Lawn Care",
]

MAX_RESULTS_PER_CATEGORY = 40

# --- I/O ---

def read_json(fp):
    if not os.path.exists(fp):
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with open(fp, 'w') as f:
            json.dump([], f)
        return []
    with open(fp, 'r') as f:
        return json.load(f)

def write_json(fp, data):
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    with open(fp, 'w') as f:
        json.dump(data, f, indent=2)

def normalize_name(name):
    return name.lower().replace("'", "").replace("&", "").replace(",", "").replace(".", "").strip()

def is_duplicate(leads, name, city):
    n = normalize_name(name)
    c = (city or "").lower().strip()
    for l in leads:
        ln = normalize_name(l.get("businessName", ""))
        if ln == n or ln in n or n in ln:
            return True
    return False

def load_stats():
    fp = os.path.join(MEMO_DIR, 'leads-discovery-stats.json')
    if os.path.exists(fp):
        with open(fp) as f:
            return json.load(f)
    return {"runs": []}

def save_stats(stats):
    fp = os.path.join(MEMO_DIR, 'leads-discovery-stats.json')
    write_json(fp, stats)
    if len(stats.get("runs", [])) > 30:
        stats["runs"] = stats["runs"][-30:]
        write_json(fp, stats)

# --- Industry mapping ---

CATEGORY_INDUSTRY = {
    "roofing": "Roofing", "plumber": "Plumbing", "hvac": "HVAC",
    "electrician": "Electrical", "tree service": "Tree & Landscape",
    "landscaping": "Tree & Landscape",
    "concrete contractor": "Concrete & Paving", "excavation": "Excavation & Septic",
    "septic service": "Excavation & Septic", "painter": "Painting",
    "handyman": "Handyman Services",
    "remodeling contractor": "Remodeling & Construction",
    "masonry": "Masonry", "flooring": "Flooring",
    "pest control": "Pest Control", "junk removal": "Junk Removal",
    "home inspector": "Home Inspection", "cleaning service": "Cleaning Services",
    "lawyer": "Legal Services", "accountant": "Accounting & Tax",
    "bookkeeper": "Accounting & Tax", "dentist": "Dental",
    "chiropractor": "Chiropractic", "veterinarian": "Veterinary",
    "auto mechanic": "Auto Repair", "hair salon": "Salon & Beauty",
    "barber": "Salon & Beauty",
    "real estate agent": "Real Estate", "lawn care": "Lawn Care",
}

def guess_industry(category):
    key = category.lower().strip()
    return CATEGORY_INDUSTRY.get(key, "Home Services")

def guess_city(text):
    if not text:
        return ""
    lower = text.lower()
    cities = ['chardon','middlefield','chesterland','newbury','burton',
              'novelty','hambden','montville','parkman','thompson','troy',
              'munson','huntsburg','chagrin','bainbridge','aurora','solon',
              'twinsburg','hudson','kirtland','willoughby','mentor','ashtabula',
              'geneva','brecksville','bedford','mayfield','wadsworth','ravenna']
    for c in cities:
        if c in lower:
            return c.capitalize()
    return ""

CHAIN_KEYWORDS = [
    'ace hardware', 'pnc bank', 'napa', 'goodwill', 'mr.', 'giant eagle',
    'circle k', 'state farm', 'geico', 'mcdonald', 'burger king', 'subway',
    'dunkin', 'starbucks', 'wal-mart', 'walmart', 'target', 'kroger',
    'home depot', 'lowes', 'menards', 'aldi', 'dollar general', 'dollar tree',
    'cvs', 'walgreens', 'rite aid', 'verizon', 'at&t', 'tmobile', 'comcast',
]

NON_BIZ_KEYWORDS = ['county', 'township', 'village of', 'park district']

# Domains that indicate minimal web presence (Facebook, directory, etc.)
BASIC_DOMAINS = [
    'facebook.com', 'fb.com', 'yelp.com', 'angieslist.com',
    'angi.com', 'nextdoor.com', 'thumbtack.com', 'mapquest.com',
    'superpages.com', 'yellowpages.com', 'manta.com',
    'merchantcircle.com', 'hotfrog.com', 'cylex.us.com',
    'brownbook.net', 'tupalo.com', 'trustpilot.com',
    'bbb.org', 'chamberofcommerce.com', 'ezlocal.com',
    'foursquare.com', 'citysearch.com', 'kudzu.com',
]

SKIP_WORDS = {'photos', 'videos', 'review', 'web result', 'results', 'result summary'}

# --- Browser Scraper ---

def scrape_maps_category(category, page):
    query = f"{category} in {LOCATION}"
    results = []

    print(f"  [SEARCH] Searching: {query}", flush=True)
    page.goto(f"https://www.google.com/maps/search/{query}", timeout=30000)

    try:
        page.wait_for_selector('div[role="feed"]', timeout=15000)
    except PWTimeout:
        print(f"     [WARN] No results panel for '{category}'", flush=True)
        return results

    feed = page.locator('div[role="feed"]')

    # Scroll to load more names
    prev_count = 0
    for _ in range(8):
        names = page.locator('.fontHeadlineSmall').all()
        biz_set = set()
        for n in names:
            if n.is_visible():
                t = n.inner_text().strip()
                if t and len(t) > 3 and t.lower() not in SKIP_WORDS and not any(s in t.lower() for s in SKIP_WORDS):
                    biz_set.add(t)
        current = len(biz_set)
        if current >= MAX_RESULTS_PER_CATEGORY:
            break
        if current > prev_count:
            prev_count = current
        feed.evaluate("el => el.scrollTop = el.scrollHeight")
        time.sleep(1.5)

    # Final list
    names = page.locator('.fontHeadlineSmall').all()
    biz_names = []
    seen = set()
    for n in names:
        if n.is_visible():
            t = n.inner_text().strip()
            if t and len(t) > 3 and t.lower() not in SKIP_WORDS and not any(s in t.lower() for s in SKIP_WORDS):
                if t not in seen:
                    seen.add(t)
                    biz_names.append(t)

    print(f"     Found {len(biz_names)} unique businesses", flush=True)
    if not biz_names:
        return results

    # Click each and check website
    for idx, biz_name in enumerate(biz_names[:MAX_RESULTS_PER_CATEGORY]):
        try:
            anchor = page.locator(f'a[aria-label="{biz_name}"]').first
            if not anchor.is_visible():
                anchor = page.locator(f'a[href*="maps/place"][aria-label*="{biz_name[:30]}"]').first
            anchor.click()
            time.sleep(1.0)

            # --- Website detection ---
            has_website = False
            website_url = ""
            website_type = "none"  # "none", "basic", "full"

            # Check for actual website link element
            try:
                ws_link = page.locator('a[data-item-id*="authority"]').first
                if ws_link.is_visible():
                    href = ws_link.get_attribute("href") or ""
                    if href and href != "#":
                        has_website = True
                        website_url = href
                        domain = href.lower()
                        if any(bd in domain for bd in BASIC_DOMAINS):
                            website_type = "basic"
                        else:
                            website_type = "full"
            except:
                pass

            # Fallback: Copy website button
            if not has_website:
                try:
                    ws_btn = page.locator('button[aria-label="Copy website"]').first
                    if ws_btn.is_visible():
                        has_website = True
                        website_type = "unknown"
                        for link in page.locator('a[href*="http"]').all():
                            if link.is_visible():
                                href = link.get_attribute("href") or ""
                                if "google.com" not in href and "maps" not in href.lower():
                                    website_url = href
                                    break
                except:
                    pass

            # Address and phone
            address = ""
            try:
                el = page.locator('button[data-item-id*="address"]').first
                if el.is_visible():
                    address = el.inner_text().strip()
            except:
                pass

            phone = ""
            try:
                el = page.locator('button[data-item-id*="phone"]').first
                if el.is_visible():
                    phone = el.inner_text().strip()
                    # Clean phone - remove icon characters, keep digits and dashes/parens
                    phone = ''.join(c for c in phone if c.isdigit() or c in '()-+ ').strip()
            except:
                pass

            city = guess_city(address) or guess_city(biz_name)
            industry = guess_industry(category)
            name_lower = biz_name.lower()
            is_chain = any(kw in name_lower for kw in CHAIN_KEYWORDS)
            is_non_biz = any(kw in name_lower for kw in NON_BIZ_KEYWORDS)

            results.append({
                "name": biz_name,
                "address": address,
                "phone": phone,
                "website": website_url if has_website else None,
                "has_website": has_website,
                "website_type": website_type,
                "has_gbp": True,
                "category": category,
                "industry": industry,
                "city": city,
                "is_chain": is_chain,
                "is_non_business": is_non_biz,
            })

            tag = "[NO SITE]" if not has_website else ("[BASIC]" if website_type == "basic" else "[SITE]")
            site_info = f" ({website_url[:50]})" if has_website else ""
            print(f"     [{idx+1}/{len(biz_names)}] {tag} {biz_name[:50]}{site_info}", flush=True)

        except Exception as e:
            print(f"     [{idx+1}/{len(biz_names)}] [WARN] {biz_name[:30]}: {e}", flush=True)
            continue

    return results


def main():
    parser = argparse.ArgumentParser(description="GBP Discovery")
    parser.add_argument('--category', '-c', help='Single category only')
    parser.add_argument('--dry-run', '-n', action='store_true', help='Print without saving')
    args = parser.parse_args()

    categories = [args.category] if args.category else CATEGORIES

    print("\n  GBP Discovery - Google Maps Scrape", flush=True)
    print("  -------------------------------------", flush=True)
    print(f"  Location: {LOCATION}", flush=True)
    print(f"  Categories: {len(categories)}", flush=True)

    all_new_leads = []
    per_category_counts = []

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,
            args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
        )
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/[IP_ADDRESS] Safari/537.36",
            locale="en-US",
        )
        page = context.new_page()

        for cat in categories:
            print(f"\n  -- {cat} --", flush=True)
            results = scrape_maps_category(cat, page)

            no_site = [r for r in results if not r["has_website"] and not r["is_chain"] and not r["is_non_business"]]
            basic = [r for r in results if r["website_type"] == "basic" and not r["is_chain"] and not r["is_non_business"]]
            full = [r for r in results if r["website_type"] == "full" and not r["is_chain"] and not r["is_non_business"]]
            skipped = [r for r in results if r["is_chain"] or r["is_non_business"]]

            print(f"\n     Results: {len(results)} total -> {len(no_site)} NO site, {len(basic)} Facebook/basic, {len(full)} full website, {len(skipped)} chain/non-biz", flush=True)

            per_category_counts.append({
                "category": cat,
                "total": len(results),
                "no_website": len(no_site),
                "basic_presence": len(basic),
                "full_site": len(full),
                "skipped": len(skipped),
            })
            all_new_leads.extend(no_site)
            all_new_leads.extend(basic)  # Facebook-only are opportunities too

        browser.close()

    # Deduplicate
    seen = set()
    unique_leads = []
    for r in all_new_leads:
        key = normalize_name(r["name"])
        if key not in seen:
            seen.add(key)
            unique_leads.append(r)

    print(f"\n\n  -------------------------------------", flush=True)
    print(f"  GBP Discovery Summary", flush=True)
    print(f"  Total leads (no site + basic): {len(all_new_leads)}", flush=True)
    print(f"  Unique (across categories): {len(unique_leads)}", flush=True)
    print(f"\n  Per-category:", flush=True)
    for pc in per_category_counts:
        print(f"    {pc['category']:25s} {pc['total']:3d} total -> {pc['no_website']:2d} no site, {pc['basic_presence']:2d} basic", flush=True)

    if args.dry_run:
        print("\n  Dry run - no data saved", flush=True)
        if unique_leads:
            print("\n  Leads found:", flush=True)
            for l in unique_leads:
                ws = l["website_type"] if l["website_type"] != "none" else "NONE"
                print(f"    [{ws:5s}] {l['name'][:50]} phone={l['phone'] or '':15s} city={l['city'] or '':15s}", flush=True)
        return

    # Save to DB
    leads = read_json(LEADS_FILE)
    new_count = 0
    for r in unique_leads:
        city = r["city"] or "Geauga County, OH"
        if is_duplicate(leads, r["name"], city):
            continue

        if r["website_type"] == "none":
            notes = "Has GBP but NO website at all - high-value lead."
        elif r["website_type"] == "basic":
            notes = f"Has GBP but only {r['website']} - needs proper website."
        else:
            notes = "Has GBP - needs review."

        lead = {
            "id": "lead_" + datetime.now().strftime("%y%m%d%H%M%S") + os.urandom(3).hex(),
            "businessName": r["name"],
            "industry": r["industry"] or "Home Services",
            "category": r["category"],
            "city": city,
            "address": r["address"] or f"Serving {city}, OH",
            "phone": r["phone"] or "",
            "website": r["website"] if r["website_type"] in ("basic", "unknown") else None,
            "email": "",
            "emailType": "",
            "websiteQuality": "None" if not r["has_website"] else "Basic/Outdated",
            "score": 10 if not r["has_website"] else 8,
            "tier": 1 if not r["has_website"] else 2,
            "businessType": "Local Service",
            "gbpUrl": f"https://www.google.com/maps/search/{r['name']} {city} OH",
            "platform": "google",
            "status": "new",
            "contactDate": "",
            "discoveredAt": datetime.now().isoformat(),
            "lastChecked": datetime.now().isoformat(),
            "notes": notes,
            "source": "gbp-discovery",
            "discoveryCategory": r["category"],
            "website_type": r["website_type"],
        }
        leads.append(lead)
        new_count += 1
        tag = "[NO SITE]" if not r["has_website"] else "[BASIC]"
        print(f"    {tag} Saved: {r['name'][:50]} ({r['category']})", flush=True)

    write_json(LEADS_FILE, leads)

    t1 = len([l for l in leads if l.get("tier") == 1])
    t2 = len([l for l in leads if l.get("tier") == 2])

    print(f"\n  [DONE] {new_count} new leads saved", flush=True)
    print(f"  Total in DB: {len(leads)}", flush=True)
    print(f"  Tier 1: {t1}", flush=True)
    print(f"  Tier 2: {t2}", flush=True)

    stats = load_stats()
    stats["runs"].append({
        "ranAt": datetime.now().isoformat(),
        "type": "gbp-discovery",
        "newLeadsCount": new_count,
        "totalLeads": len(leads),
        "perCategory": per_category_counts,
    })
    save_stats(stats)


if __name__ == "__main__":
    main()