"""
lead-email-enricher — Find missing lead emails via web search + site scraping.
Rate-limited (15s delay), resumable, max 50 per run.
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
MAX_PER_RUN = 50
DELAY_SEC = 15
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'

EMAIL_RE = re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+', re.IGNORECASE)
SKIP_DOMAINS = {'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'aol.com', 'mail.com', 'protonmail.com',
                'facebook.com', 'twitter.com', 'instagram.com', 'linkedin.com', 'yelp.com', 'youtube.com',
                'reddit.com', 'pinterest.com', 'tiktok.com', 'snapchat.com'}

session = requests.Session()
session.headers.update({'User-Agent': USER_AGENT})

def log(msg):
    ts = datetime.now().strftime('%H:%M:%S')
    print(f'[{ts}] {msg}')
    sys.stdout.flush()

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return json.load(f)
    return {'lastIndex': 0, 'totalFound': 0, 'startedAt': None, 'completedAt': None}

def save_state(state):
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f, indent=2)

def is_generic_email(email):
    """Check if an email is likely a personal/generic address, not a business contact."""
    domain = email.split('@')[-1].lower()
    return domain in SKIP_DOMAINS and not any(x in email.lower() for x in ['info', 'contact', 'support', 'sales', 'book', 'hello', 'team', 'admin'])

def extract_emails_from_html(html, base_url=''):
    """Extract business-looking emails from HTML content."""
    emails = set()
    # mailto: links
    for match in re.finditer(r'href=["\']mailto:([^"\']+)["\']', html.lower()):
        addr = match.group(1).strip()
        if addr and EMAIL_RE.match(addr):
            emails.add(addr.lower())
    # Plain text emails
    for match in EMAIL_RE.finditer(html):
        addr = match.group(0).lower()
        # Skip image filenames, hex garbage
        if addr.startswith('x@') or len(addr) > 60:
            continue
        if not is_generic_email(addr):
            emails.add(addr)
    return emails

def scrape_website(url):
    """Fetch a business website and extract emails."""
    if not url:
        return set()
    # Clean URL
    url = url.strip()
    if not url.startswith('http'):
        url = 'https://' + url
    # Remove Google tracking cruft
    if '/url?q=' in url:
        from urllib.parse import parse_qs, urlparse
        parsed = urlparse(url)
        qs = parse_qs(parsed.query)
        url = qs.get('q', [url])[0]
    try:
        resp = session.get(url, timeout=15, allow_redirects=True)
        resp.raise_for_status()
        html = resp.text
        emails = extract_emails_from_html(html, url)
        log(f'  Scraped {url} — found {len(emails)} email(s): {", ".join(sorted(emails)[:3])}')
        return emails
    except Exception as e:
        log(f'  Scrape error for {url}: {type(e).__name__}')
        return set()

def duckduckgo_search(query):
    """Search DuckDuckGo HTML for email addresses."""
    url = f'https://html.duckduckgo.com/html/?q={quote_plus(query)}'
    try:
        resp = session.get(url, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, 'html.parser')
        results_text = soup.get_text(separator=' ')
        emails = extract_emails_from_html(results_text)
        # Also check result links' snippets
        for link in soup.select('.result__body'):
            snippet = link.get_text(separator=' ')
            emails.update(extract_emails_from_html(snippet))
        return emails
    except Exception as e:
        log(f'  Search error: {type(e).__name__}')
        return set()

def enrich_lead(lead):
    """Try to find an email for a lead. Returns the email or None."""
    biz = lead['businessName']
    city = lead.get('city', '')
    website = lead.get('website', '')
    phone = lead.get('phone', '')

    # Strategy 1: Scrape website if available
    if website and website.strip() and not website.startswith('/url?'):
        emails = scrape_website(website)
        if emails:
            return sorted(emails)[0], 'Website Scrape'

    # Strategy 2: Web search with site operator
    if website and website.strip() and not website.startswith('/url?'):
        clean_domain = website.strip().lower().replace('https://','').replace('http://','').replace('www.','').split('/')[0]
        q = f'site:{clean_domain} email OR contact'
        log(f'  Searching: site:{clean_domain}')
        time.sleep(DELAY_SEC)
        emails = duckduckgo_search(q)
        if emails:
            return sorted(emails)[0], 'Web Search (site)'

    # Strategy 3: Web search business name + location + email
    loc = city if city else 'Geauga County Ohio'
    q = f'"{biz}" {loc} email OR contact'
    log(f'  Searching: "{biz}" {loc}')
    time.sleep(DELAY_SEC)
    emails = duckduckgo_search(q)
    if emails:
        return sorted(emails)[0], 'Web Search (name+location)'

    # Strategy 4: Broader search with phone
    if phone and phone.strip():
        q = f'"{phone}" email OR contact'
        log(f'  Searching: phone {phone}')
        time.sleep(DELAY_SEC)
        emails = duckduckgo_search(q)
        if emails:
            return sorted(emails)[0], 'Web Search (phone)'

    return None, None

def main():
    t0 = time.time()
    log('=== Lead Email Enricher ===')
    log(f'Max per run: {MAX_PER_RUN}, Delay: {DELAY_SEC}s')

    state = load_state()
    started_at = state.get('startedAt') or datetime.now(timezone.utc).isoformat()

    # Load leads
    with open(LEADS_FILE, encoding='utf-8') as f:
        leads = json.load(f)

    # Build candidate list (no email, not rejected)
    candidates = [
        (i, l) for i, l in enumerate(leads)
        if (not l.get('email') or not str(l.get('email','')).strip())
        and l.get('status') != 'rejected'
    ]
    log(f'Total leads: {len(leads)}')
    log(f'Candidates (no email, not rejected): {len(candidates)}')

    start_idx = state.get('lastIndex', 0)
    already_found = state.get('totalFound', 0)

    # Pick up where we left off
    active_candidates = [(i, l) for i, l in candidates if i >= start_idx]
    log(f'Resuming from index {start_idx}, {len(active_candidates)} remaining')

    processed = 0
    found = 0

    for idx, (lead_idx, lead) in enumerate(active_candidates):
        if processed >= MAX_PER_RUN:
            log(f'Reached max {MAX_PER_RUN} for this run.')
            break

        biz = lead['businessName']
        city = lead.get('city', '')
        log(f'[{processed+1}/{min(MAX_PER_RUN, len(active_candidates))}] {biz} ({city})')

        email, source = enrich_lead(lead)

        if email:
            lead['email'] = sanitize_email(email)
            lead['emailType'] = source if lead['email'] else ''
            log(f'  >> Found: {email} [{source}]')
            found += 1
        else:
            lead['emailType'] = 'Not Found After Search'
            log(f'  >> No email found')

        # Update state
        state['lastIndex'] = lead_idx + 1
        state['totalFound'] = already_found + found
        state['startedAt'] = started_at
        save_state(state)

        # Save leads.json every 10 leads
        if (processed + 1) % 10 == 0:
            with open(LEADS_FILE, 'w', encoding='utf-8') as f:
                json.dump(leads, f, indent=2, ensure_ascii=False)
            log(f'  [Auto-save] leads.json written')

        processed += 1

        # Final delay between candidates
        if processed < min(MAX_PER_RUN, len(active_candidates)):
            log(f'  Waiting {DELAY_SEC}s...')
            time.sleep(DELAY_SEC)

    # Final save
    with open(LEADS_FILE, 'w', encoding='utf-8') as f:
        json.dump(leads, f, indent=2, ensure_ascii=False)

    # Mark complete if we processed all
    if processed >= len(active_candidates) or len(active_candidates) == 0:
        state['completedAt'] = datetime.now(timezone.utc).isoformat()
        save_state(state)

    elapsed = time.time() - t0
    log('')
    log('=' * 50)
    log(f'Run complete!')
    log(f'  Processed: {processed}')
    log(f'  Emails found: {found}')
    log(f'  Total found this session: {state["totalFound"]}')
    log(f'  Remaining without email: {len(candidates) - (start_idx + processed)}')
    log('=' * 50)

if __name__ == '__main__':
    main()