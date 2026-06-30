"""
lead-email-enricher-playwright — Browser-based email finder using Playwright + Chromium.
Visits websites and searches Google via real browser (bypasses JS-rendering issues).
"""
import json, re, time, os, sys
from datetime import datetime
from urllib.parse import quote

# Allow import from customer-tools shared utilities
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'customer-tools', 'scripts'))
from sanitize_email import sanitize_email  # noqa: E402

LEADS_FILE = r'C:\Users\Dave\.openclaw\workspace\customer-tools\data\leads.json'
STATE_FILE = r'C:\Users\Dave\.openclaw\workspace\customer-tools\data\enrichment-state.json'
MAX_PER_RUN = 50
DELAY_SEC = 20

# Stricter email regex: requires proper TLD (2-6 alpha chars after last dot)
EMAIL_RE = re.compile(r'[\w.+-]+@[\w-]+\.[a-zA-Z]{2,6}', re.IGNORECASE)

def log(msg):
    ts = datetime.now().strftime('%H:%M:%S')
    print(f'[{ts}] {msg}')
    sys.stdout.flush()

def is_bogus(email):
    """Check if an extracted string is a real business email, not junk."""
    d = email.split('@')[-1].lower()
    # Skip if domain looks like a path or has slashes
    if '/' in d or '\\' in d:
        return True
    # Skip if email is absurdly long
    if len(email) > 50:
        return True
    # Skip if it has query params attached
    if '?' in email:
        return True
    # Accept personal domains - small businesses often use gmail/yahoo
    return False

def extract_emails(text):
    """Extract real email addresses from text, filtering out junk."""
    emails = set()
    # Mailto links
    for m in re.finditer(r'href=["\']mailto:([^"\'>]+)["\'>]', text.lower()):
        addr = m.group(1).strip().lower()
        if '?' in addr:
            addr = addr.split('?')[0]
        if EMAIL_RE.match(addr) and not is_bogus(addr):
            emails.add(addr)
    # Plain text emails
    for m in EMAIL_RE.finditer(text):
        addr = m.group(0).lower()
        if addr.startswith('x@') or addr.count('@') != 1:
            continue
        if not is_bogus(addr):
            emails.add(addr)
    return emails

def scrape_site(page, url):
    """Visit a business website and extract emails from rendered content."""
    if not url or url.startswith('/url?') or 'facebook.com' in url.lower():
        return set()
    if not url.startswith('http'):
        url = 'https://' + url
    try:
        page.goto(url, timeout=15000, wait_until='domcontentloaded')
        page.wait_for_timeout(2000)
        text = page.inner_text('body')
        html = page.content()
        emails = extract_emails(text) | extract_emails(html)
        if emails:
            log(f'  Site scrape: found {len(emails)}')
        return emails
    except Exception as e:
        log(f'  Scrape error: {type(e).__name__}')
        return set()

def google_search(page, query):
    """Search Google via browser and extract emails from rendered results."""
    url = f'https://www.google.com/search?q={quote(query)}&num=10'
    try:
        page.goto(url, timeout=15000, wait_until='domcontentloaded')
        page.wait_for_timeout(3000)
        text = page.inner_text('body')
        emails = extract_emails(text)
        html = page.content()
        emails.update(extract_emails(html))
        return emails
    except Exception as e:
        return set()

def find_email(page, lead):
    biz = lead['businessName']
    city = lead.get('city', '')
    website = lead.get('website', '')
    phone = lead.get('phone', '')

    # Phase 1: Website scrape (if lead has a real site)
    if website and website.strip() and not website.startswith('/url?') and 'facebook.com' not in website.lower():
        emails = scrape_site(page, website)
        if emails:
            return sorted(emails)[0]

    # Phase 2: Google search
    loc = city if city else 'Geauga County Ohio'
    
    # Search by name + location
    q = f'"{biz}" {loc} email'
    log(f'  Google search...')
    time.sleep(DELAY_SEC)
    emails = google_search(page, q)
    if emails:
        return sorted(emails)[0]
    
    # Try with phone
    if phone.strip():
        q = f'"{phone}" email'
        log(f'  Google by phone...')
        time.sleep(DELAY_SEC)
        emails = google_search(page, q)
        if emails:
            return sorted(emails)[0]

    return None

def main():
    log('=== Lead Email Enricher (Playwright) ===')
    log(f'Max: {MAX_PER_RUN}/run, Delay: {DELAY_SEC}s')

    state = {}
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            state = json.load(f)
    started_at = state.get('startedAt') or datetime.now().isoformat()

    with open(LEADS_FILE, encoding='utf-8') as f:
        leads = json.load(f)

    candidates = [(i, l) for i, l in enumerate(leads) 
                  if (not l.get('email') or not str(l.get('email','')).strip())
                  and l.get('status') != 'rejected']
    log(f'Candidates: {len(candidates)}')

    start_idx = state.get('lastIndex', 0)
    already_found = state.get('totalFound', 0)
    active = [(i, l) for i, l in candidates if i >= start_idx]
    log(f'Resuming from index {start_idx}, {len(active)} remaining')

    if not active:
        log('No candidates to process.')
        return

    from playwright.sync_api import sync_playwright
    
    processed = 0
    found = 0

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page()
        page.set_viewport_size({'width': 1280, 'height': 800})

        for lead_idx, lead in active:
            if processed >= MAX_PER_RUN:
                break
            biz = lead['businessName']
            log(f'[{processed+1}/{min(MAX_PER_RUN, len(active))}] {biz}')

            try:
                email = find_email(page, lead)
                if email and EMAIL_RE.match(email) and not is_bogus(email):
                    lead['email'] = sanitize_email(email)
                    log(f'  >> FOUND: {email}')
                    found += 1
                else:
                    log(f'  >> No email found')
            except Exception as e:
                log(f'  ERROR: {e}')
                continue

            state['lastIndex'] = lead_idx + 1
            state['totalFound'] = already_found + found
            state['startedAt'] = started_at
            with open(STATE_FILE, 'w') as f:
                json.dump(state, f, indent=2)

            if (processed + 1) % 10 == 0:
                with open(LEADS_FILE, 'w', encoding='utf-8') as f:
                    json.dump(leads, f, indent=2, ensure_ascii=False)
                log(f'  [Auto-save] leads.json written')

            processed += 1

        browser.close()

    with open(LEADS_FILE, 'w', encoding='utf-8') as f:
        json.dump(leads, f, indent=2, ensure_ascii=False)

    if processed >= len(active):
        state['completedAt'] = datetime.now().isoformat()
        with open(STATE_FILE, 'w') as f:
            json.dump(state, f, indent=2)

    log(f'\n=== Done ===')
    log(f'Processed: {processed} | Found: {found} | Total found: {state["totalFound"]} | Remaining: {len(candidates) - (start_idx + processed)}')

if __name__ == '__main__':
    main()