"""
lead-email-enricher v2 — Scrape real websites, then use Bing search for remaining.
"""
import json, re, time, os, sys
from datetime import datetime, timezone

# Allow import from customer-tools shared utilities
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'customer-tools', 'scripts'))
from sanitize_email import sanitize_email  # noqa: E402
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup

LEADS_FILE = r'C:\Users\Dave\.openclaw\workspace\customer-tools\data\leads.json'
MAX_PER_RUN = 50
DELAY_SEC = 15
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'

EMAIL_RE = re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+', re.IGNORECASE)
SKIP_DOMAINS = {'gmail.com','yahoo.com','hotmail.com','outlook.com','aol.com','mail.com',
                'protonmail.com','facebook.com','twitter.com','instagram.com','linkedin.com',
                'yelp.com','youtube.com','reddit.com','pinterest.com'}

session = requests.Session()
session.headers.update({'User-Agent': USER_AGENT, 'Accept-Language': 'en-US,en;q=0.9'})

def log(msg):
    ts = datetime.now().strftime('%H:%M:%S')
    print(f'[{ts}] {msg}')
    sys.stdout.flush()

def load_state():
    p = r'C:\Users\Dave\.openclaw\workspace\customer-tools\data\enrichment-state.json'
    if os.path.exists(p):
        with open(p) as f:
            return json.load(f)
    return {'lastIndex': 0, 'totalFound': 0, 'startedAt': None, 'completedAt': None, 'mode': 'scrape'}

def save_state(state):
    p = r'C:\Users\Dave\.openclaw\workspace\customer-tools\data\enrichment-state.json'
    with open(p, 'w') as f:
        json.dump(state, f, indent=2)

def is_generic_email(email):
    domain = email.split('@')[-1].lower()
    return domain in SKIP_DOMAINS and not any(x in email.lower() for x in ['info','contact','support','sales','book','hello','team','admin'])

def extract_emails(html):
    emails = set()
    for a in re.finditer(r'href=["\']mailto:([^"\']+)["\']', html.lower()):
        addr = a.group(1).strip()
        if addr and EMAIL_RE.match(addr):
            emails.add(addr.lower())
    for m in EMAIL_RE.finditer(html):
        addr = m.group(0).lower()
        if addr.startswith('x@') or len(addr) > 60:
            continue
        if not is_generic_email(addr):
            emails.add(addr)
    return emails

def scrape_website(url):
    """Fetch a business website and extract emails."""
    url = url.strip()
    if not url.startswith('http'):
        url = 'https://' + url
    try:
        resp = session.get(url, timeout=15, allow_redirects=True)
        resp.raise_for_status()
        emails = extract_emails(resp.text)
        log(f'  Scraped {url} — found {len(emails)} email(s): {", ".join(sorted(emails)[:3])}')
        return emails
    except Exception as e:
        log(f'  Scrape error for {url}: {type(e).__name__}')
        return set()

def bing_search(query):
    """Search Bing HTML and extract emails from results."""
    url = f'https://www.bing.com/search?q={quote_plus(query)}&count=10'
    try:
        resp = session.get(url, timeout=15)
        resp.raise_for_status()
        html = resp.text
        emails = extract_emails(html)
        # Also parse snippets
        soup = BeautifulSoup(html, 'html.parser')
        for snippet in soup.select('.b_caption p, .b_algoSlug, .b_algo a'):
            if snippet:
                emails.update(extract_emails(snippet.get_text(separator=' ')))
        return emails
    except Exception as e:
        log(f'  Search error: {type(e).__name__}')
        return set()

def find_email(lead):
    """Try to find an email for a lead. Returns (email, source) or (None, None)."""
    biz = lead['businessName']
    city = lead.get('city', '')
    website = lead.get('website', '')
    phone = lead.get('phone', '')

    # Phase 1: Real website scraping
    if website and website.strip() and not website.startswith('/url?'):
        # Skip Facebook links
        if 'facebook.com' not in website.lower():
            emails = scrape_website(website)
            if emails:
                return sorted(emails)[0], 'Website Scrape'

    # Phase 2: Bing search by name + location
    loc = city if city else 'Geauga County Ohio'
    q = f'"{biz}" {loc} email'
    log(f'  Search Bing: {biz} {loc}')
    if DELAY_SEC:
        time.sleep(DELAY_SEC)
    emails = bing_search(q)
    if emails:
        return sorted(emails)[0], 'Web Search (name+location)'

    # Phase 3: Bing search with phone
    if phone and phone.strip():
        q = f'"{phone}" email'
        log(f'  Search Bing by phone: {phone}')
        time.sleep(DELAY_SEC)
        emails = bing_search(q)
        if emails:
            return sorted(emails)[0], 'Web Search (phone)'

    return None, None

def main():
    t0 = time.time()
    log('=== Lead Email Enricher v2 (Bing) ===')
    log(f'Max per run: {MAX_PER_RUN}, Delay: {DELAY_SEC}s')

    state = load_state()
    started_at = state.get('startedAt') or datetime.now(timezone.utc).isoformat()
    mode = state.get('mode', 'scrape')

    with open(LEADS_FILE, encoding='utf-8') as f:
        leads = json.load(f)

    candidates = [
        (i, l) for i, l in enumerate(leads)
        if (not l.get('email') or not str(l.get('email','')).strip())
        and l.get('status') != 'rejected'
    ]
    log(f'Total leads: {len(leads)}')
    log(f'Candidates (no email, not rejected): {len(candidates)}')

    start_idx = state.get('lastIndex', 0)
    already_found = state.get('totalFound', 0)
    active = [(i, l) for i, l in candidates if i >= start_idx]
    log(f'Resuming from index {start_idx}, {len(active)} remaining, mode={mode}')

    processed = 0
    found = 0
    errors = 0

    for lead_idx, lead in active:
        if processed >= MAX_PER_RUN:
            log(f'Reached max {MAX_PER_RUN} for this run.')
            break

        biz = lead['businessName']
        log(f'[{processed+1}/{min(MAX_PER_RUN, len(active))}] {biz} ({lead.get("city","")})')

        try:
            email, source = find_email(lead)
        except Exception as e:
            log(f'  ERROR: {e}')
            errors += 1
            continue

        if email:
            lead['email'] = sanitize_email(email)
            lead['emailType'] = source if lead['email'] else ''
            log(f'  >> Found: {email} [{source}]')
            found += 1
        else:
            lead['emailType'] = 'Not Found After Search v2'
            log(f'  >> No email found')

        state['lastIndex'] = lead_idx + 1
        state['totalFound'] = already_found + found
        state['startedAt'] = started_at
        state['mode'] = mode
        save_state(state)

        if (processed + 1) % 10 == 0:
            with open(LEADS_FILE, 'w', encoding='utf-8') as f:
                json.dump(leads, f, indent=2, ensure_ascii=False)
            log(f'  [Auto-save] leads.json written')

        processed += 1

        if processed < min(MAX_PER_RUN, len(active)):
            log(f'  Waiting {DELAY_SEC}s...')
            time.sleep(DELAY_SEC)

    # Final save
    with open(LEADS_FILE, 'w', encoding='utf-8') as f:
        json.dump(leads, f, indent=2, ensure_ascii=False)

    if processed >= len(active) or len(active) == 0:
        state['completedAt'] = datetime.now(timezone.utc).isoformat()
        save_state(state)

    elapsed = time.time() - t0
    log('')
    log('=' * 50)
    log(f'Run complete!')
    log(f'  Processed: {processed}')
    log(f'  Emails found: {found}')
    log(f'  Errors: {errors}')
    log(f'  Total found: {state["totalFound"]}')
    log(f'  Remaining: {len(candidates) - (start_idx + processed)}')
    log(f'  Elapsed: {elapsed:.0f}s')
    log('=' * 50)

if __name__ == '__main__':
    main()