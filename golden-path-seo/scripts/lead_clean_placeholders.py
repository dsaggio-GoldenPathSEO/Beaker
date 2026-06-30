"""
Phase A: Clean placeholder emails from leads.json.
"""
import json, re

LEADS_FILE = r'C:\Users\Dave\.openclaw\workspace\customer-tools\data\leads.json'

with open(LEADS_FILE, encoding='utf-8') as f:
    leads = json.load(f)

EMAIL_RE = re.compile(r'^[\w.+-]+@[\w-]+\.[\w.]+$', re.IGNORECASE)

cleared = 0
kept = 0
for l in leads:
    e = (l.get('email') or '').strip()
    if not e:
        continue
    # Check if it's a valid email
    if EMAIL_RE.match(e):
        kept += 1
    else:
        # It's a placeholder or garbage - clear it
        l['email'] = ''
        l['emailType'] = ''
        cleared += 1

with open(LEADS_FILE, 'w', encoding='utf-8') as f:
    json.dump(leads, f, indent=2, ensure_ascii=False)

no_email = len([l for l in leads if not l.get('email') or not l['email'].strip()])
with_email = len([l for l in leads if l.get('email') and l['email'].strip()])

print(f'Placeholder emails cleared: {cleared}')
print(f'Real emails kept: {kept}')
print(f'Leads with email: {with_email}')
print(f'Leads without email: {no_email}')
print(f'Total: {len(leads)}')