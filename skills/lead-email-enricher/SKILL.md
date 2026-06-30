---
name: "lead-email-enricher"
description: "Find missing lead emails via Bing search + website scraping. Rate-limited, resumable, max 50/run."
---

# lead-email-enricher

Find missing email addresses for leads in `customer-tools/data/leads.json` by website scraping and web searching (Bing).

## When to use

- After a lead discovery run when many leads are missing email addresses
- After the initial GBP enrichment pass to catch remaining gaps

## Requirements

- Python 3 with `requests` and `beautifulsoup4`
- `leads.json` at `customer-tools/data/leads.json`
- State file at `customer-tools/data/enrichment-state.json` (auto-created)
- Script at `golden-path-seo/scripts/lead_email_enricher_v2.py`

## Safety & Rate Limiting

- **Minimum 15-second delay** between searches (well within Bing/Google policy)
- **Max 50 searches per run** to keep execution time reasonable
- **Resume from state file** — no re-scanning already-checked leads
- **Never modify email field on leads with `rejected` status**
- Only update `email` and `emailType` fields; preserve all other fields

## Search Strategy (in order)

1. **Website scraping** — If lead has a real business website (not Facebook or tracking URL), fetch it and extract `mailto:` links and email patterns from the HTML
2. **Bing search by name + location** — `"{businessName}" {city} Ohio email`
3. **Bing search by phone number** — If no email found, try `"{phone}" email`

## Procedure

### Step 1: Check state

Load `enrichment-state.json`. If it doesn't exist or is complete, start fresh.

### Step 2: Find candidates

Load `leads.json`. Find leads where:
- `email` is empty/null/whitespace
- `status` is NOT `rejected`

### Step 3: For each candidate (starting at `lastIndex`):

1. Try website scrape (if applicable)
2. If no email, try Bing search by business name + city
3. If no email, try Bing search by phone
4. Wait 15 seconds between searches (delay is per search attempt, not per lead)
5. Save state after each lead
6. Save `leads.json` every 10 leads
7. Print progress

### Step 4: Completion

After all candidates processed or max per run reached:
- Final save of `leads.json`
- Update state file
- Print summary

## Running

From workspace root:
```
python golden-path-seo/scripts/lead_email_enricher_v2.py
```

The script auto-resumes from `enrichment-state.json`. To force a fresh run, delete the state file.

## Troubleshooting

- Some businesses genuinely have no public email — that's fine, just move on
- If the run is interrupted, just re-run — it reads `lastIndex` from state and resumes
- Bing rate limiting: if HTTP errors appear, the script handles them gracefully and continues
- Use `web_search` tool as a fallback for stubborn leads (one at a time)
