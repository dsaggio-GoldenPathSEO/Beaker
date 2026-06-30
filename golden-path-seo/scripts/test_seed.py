import sys
sys.path.insert(0, 'golden-path-seo/scripts')
from db import *

init()

# Add a sample client
cid = add_client(
    business_name='Main Street Bakery',
    contact_name='Sarah Johnson',
    email='[EMAIL]',
    phone='555-0100',
    city='Newbury',
    state='OH',
    website='https://mainstreetbakery.example.com',
    industry='Food & Beverage',
    niche='Local Bakery',
    status='lead',
    source='Referral',
    notes='Referred by Tom. Needs GBP optimization and local SEO basics.'
)
print(f'Added client id={cid}')

# Add a contact
add_contact(cid, 'Sarah Johnson', role='Owner', email='[EMAIL]', is_primary=1)

# Add a project
pid = add_project(cid, 'GBP Optimization', description='Google Business Profile setup and optimization', status='planned')
print(f'Added project id={pid}')

# Add a task
tid = add_task(cid, 'Claim GBP listing', priority='high', due_date='2026-06-12')
print(f'Added task id={tid}')

# Add a report
rid = add_report(cid, 'Initial SEO Audit', report_type='seo_audit', summary='Baseline audit for Main Street Bakery')
print(f'Added report id={rid}')

# List clients
print('\n--- Clients ---')
for c in list_clients():
    print(f'  [{c["status"]}] {c["business_name"]} - {c["city"]}, {c["state"]}')

# Stats
print('\n--- Stats ---')
for k, v in stats().items():
    print(f'  {k}: {v}')

# Recent activity
print('\n--- Recent Activity ---')
for a in get_activity():
    print(f'  {a["created_at"]} | {a["action"]} | {a["business_name"]}')
