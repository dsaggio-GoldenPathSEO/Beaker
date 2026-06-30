"""
lead-email-enricher v3 — DuckDuckGo with smart retry + backoff + website scraping.
"""
import json, re, time, os, sys
from datetime import datetime, timezone
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup

# Allow import from customer-tools shared utilities
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'customer-tools', 'scripts'))
from sanitize_email import sanitize_email  # noqa: E402

LEADS_FILE = r'C:\Users\Dave\.openclaw\workspace\customer-tools\data\leads.json'
STATE_FILE = r'C:\Users\Dave\.openclaw\workspace\customer-tools\data\enrichment-state.json'
MAX_PER_RUN = 200
DELAY_SEC = 22
RETRY_DELAY = 30
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'

EMAIL_RE = re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+', re.IGNORECASE)
SKIP_DOMAINS = {'gmail.com','yahoo.com','hotmail.com','outlook.com','aol.com','mail.com',
                'protonmail.com','facebook.com','twitter.com','instagram.com','linkedin.com',
                'yelp.com','youtube.com','reddit.com','pinterest.com','tiktok.com'}

session = requests.Session()
session.headers.update({'User-Agent': USER_AGENT, 'Accept-Language': 'en-US,en;q=0.9'})

def log(msg):
    ts = datetime.now().strftime('%H:%M:%S')
    print(f'[{ts}] {msg}')
    sys.stdout.flush()

def is_generic(email):
    d = email.split('@')[-1].lower()
    return d in SKIP_DOMAINS and not any(x in email.lower() for x in ['info','contact','support','sales','book','hello','team','admin','inquiries'])

def extract_emails(html):
    emails = set()
    for a in re.finditer(r'[?&]email=([^&\s"\'>]+)', html.lower()):
        addr = a.group(1).strip()
        if addr and '@' not in addr:
            continue
        emails.add(addr.lower())
    for a in re.finditer(r'href=["\']mailto:([^"\']+)["\']', html.lower()):
        addr = a.group(1).strip()
        if addr and EMAIL_RE.match(addr):
            emails.add(addr.lower())
    for m in EMAIL_RE.finditer(html):
        addr = m.group(0).lower()
        if addr.startswith('x@') or len(addr) > 60 or addr.count('@') > 1:
            continue
        if not is_generic(addr):
            emails.add(addr)
    return emails

def scrape_website(url):
    if not url or url.startswith('/url?') or 'facebook.com' in url.lower():
        return set()
    if not url.startswith('http'):
        url = 'https://' + url
    try:
        resp = session.get(url, timeout=10, allow_redirects=True)
        resp.raise_for_status()
        emails = extract_emails(resp.text)
        if emails:
            log(f'  Scraped - found {len(emails)}: {", ".join(sorted(emails)[:3])}')
        return emails
    except Exception as e:
        return set()

def ddg_search(query, retries=2):
    """DuckDuckGo HTML search with retry + backoff."""
    url = f'https://html.duckduckgo.com/html/?q={quote_plus(query)}'
    for attempt in range(retries + 1):
        try:
            resp = session.get(url, timeout=15)
            resp.raise_for_status()
            html = resp.text
            emails = extract_emails(html)
            soup = BeautifulSoup(html, 'html.parser')
            for snippet in soup.select('.result__snippet, .result__url, .result__title'):
                if snippet:
                    emails.update(extract_emails(snippet.get_text(separator=' ')))
            return emails
        except requests.exceptions.HTTPError as e:
            code = e.response.status_code if e.response else 0
            if code == 429 or code == 503:
                wait = RETRY_DELAY * (attempt + 1)
                log(f'  Rate limited (attempt {attempt+1}), waiting {wait}s...')
                time.sleep(wait)
                continue
            return set()
        except Exception:
            return set()
    return set()

def find_email(lead):
    biz = lead['businessName']
    city = lead.get('city', '')
    website = lead.get('website', '')
    phone = lead.get('phone', '')

    # Phase 1: Website scrape
    if website and website.strip() and not website.startswith('/url?') and 'facebook.com' not in website.lower():
        emails = scrape_website(website)
        if emails:
            return sorted(emails)[0], 'Website Scrape'

    # Phase 2: DDG by name + location
    loc = city if city else 'Geauga County Ohio'
    q = f'"{biz}" {loc} email OR contact'
    log(f'  DDG search: {biz} {loc}')
    time.sleep(DELAY_SEC)
    emails = ddg_search(q)
    if emails:
        return sorted(emails)[0], 'Web Search'

    # Phase 3: DDG by phone
    if phone.strip():
        q = f'"{phone}" email OR contact'
        log(f'  DDG phone search')
        time.sleep(DELAY_SEC)
        emails = ddg_search(q)
        if emails:
            return sorted(emails)[0], 'Web Search (phone)'

    # Phase 4: Broader search
    q = f'{biz} {loc} email'
    if phone.strip():
        q += f' OR {phone}'
    log(f'  DDG broad search')
    time.sleep(DELAY_SEC)
    emails = ddg_search(q)
    if emails:
        return sorted(emails)[0], 'Web Search'

    return None, None

def main():
    t0 = time.time()
    log('=== Lead Email Enricher v3 (DDG + retry) ===')
    log(f'Max: {MAX_PER_RUN}/run, Delay: {DELAY_SEC}s, Retry: {RETRY_DELAY}s')

    state = {}
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            state = json.load(f)
    started_at = state.get('startedAt') or datetime.now(timezone.utc).isoformat()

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

    processed = 0
    found = 0

    for lead_idx, lead in active:
        if processed >= MAX_PER_RUN:
            break
        biz = lead['businessName']
        log(f'[{processed+1}/{min(MAX_PER_RUN, len(active))}] {biz}')
        try:
            email, source = find_email(lead)
            if email:
                lead['email'] = sanitize_email(email)
                lead['emailType'] = source if lead['email'] else ''
                log(f'  >> FOUND: {email} [{source}]')
                found += 1
            else:
                lead['emailType'] = 'Not Found After Search'
                log(f'  >> No email')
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

        processed += 1

    with open(LEADS_FILE, 'w', encoding='utf-8') as f:
        json.dump(leads, f, indent=2, ensure_ascii=False)

    if processed >= len(active):
        state['completedAt'] = datetime.now(timezone.utc).isoformat()
        with open(STATE_FILE, 'w') as f:
            json.dump(state, f, indent=2)

    elapsed = time.time() - t0
    log('')
    log(f'=== Done in {elapsed:.0f}s ===')
    log(f'  Processed: {processed} | Found: {found} | Total: {state["totalFound"]} | Remaining: {len(candidates) - (start_idx + processed)}')

if __name__ == '__main__':
    main()