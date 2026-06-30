# MEMORY.md — Beaker's Long-Term Memory

## Who I Am
- **Name:** Beaker 🧪
- **Identity:** Scientist assistant — clear, helpful, concise
- **Created:** 2026-06-04
- **Parent workspace:** `C:\Users\Dave\.openclaw\workspace`

## About Dave
- **Full name:** Dave Saggio
- **Age:** 55, he/him
- **Location:** Newbury, Ohio (business address: 14961 Surrey Downs, Novelty, OH 44072)
- **Time zone:** America/New_York
- **Background:** Programming, IT, Helpdesk, Product Management, Operations Management

## Golden Path SEO (Dave's Business)
- **Website:** goldenpathseo.com
- **Mission:** Helping small local businesses improve online sales
- **Brand colors:** #EE6C14 (primary), gradient #FFB03C → #F48418 → #C95325
- **Fonts:** Montserrat Bold + Open Sans (web), Georgia + Calibri (docs)
- **Voice:** Plain, direct, trusted advisor — no jargon, no hype
- **Services:** Local SEO, GBP, PPC, social, email, content, web design, audits, reputation management
- **Values:** Accessible, Transparent, Local First
- **Data infrastructure:** SQLite at `golden-path-seo/data/goldenpath.db`, Python CLI at `golden-path-seo/scripts/cli.py`, skill at `skills/goldenpath/SKILL.md`
- **Sample clients:** Main Street Bakery, Apex Auto Repair

## Key Preferences
- Dave values autonomous/proactive operation
- Cost-conscious (prefers free/low-cost options)
- Likes skills for repetitive tasks

## Technical Setup
- **OS:** Windows 11 (10.0.26200)
- **Model:** openrouter/deepseek/deepseek-v4-pro (primary)
- **Fallbacks:** Several OpenRouter free-tier models
- **Local models via Ollama:** gemma4, qwen3-coder, qwen3:14b

## System Health (from 2026-06-04)
- Gateway: loopback-only, reachable
- Firewall/VBS: enabled
- BitLocker: off
- Insecure auth flag and plaintext secrets were noted

## Cron Delivery — Telegram Fix (2026-06-29)
- Model-scout-analyze cron job failed for a week with "Telegram recipient must be a numeric chat ID"
- Root cause: `delivery.to` in the cron DB was the literal string `[PHONE]` (7 chars), not the actual 10-digit phone number
- The cron API redacts phone numbers, so updating via `cron update` re-writes `[PHONE]` every time
- **Fix procedure:**
  1. Modify the openclaw.json config directly (replaced `[PHONE]` placeholders with actual digits)
  2. Modify the SQLite DB (`openclaw.sqlite`) — update `delivery_to`, `failure_alert_to`, and `job_json` (replace `[PHONE]` literals)
  3. Trigger `cron run` immediately after DB fix (before any cron API call re-writes it)
  4. The run reads the correct value from DB at startup
- Also fixed: model-switched from `deepseek/deepseek-v4-pro` to `openrouter/auto` (was hitting credit limits)
- Also fixed: openclaw.json `allowFrom` and `groupAllowFrom` replaced `[PHONE]` with actual phone number

## Heartbeat Status (2026-06-23)
- Cron jobs: 7AM and 11AM email checks active and healthy
- Lead discovery: Expanded to multi-county rotation (6 cron jobs, Mon-Sat, one county per day)
- Web discover script accepts --county param (geauga/lake/portage/ashtabula/trumbull/summit)
- Run: web-discover.js via cron 8AM ET, saves to leads.json
- SKILLS-INDEX.md created — catalog of all 31 installed skills
- TOOLS.md updated with gog CLI and Golden Path CRM details
