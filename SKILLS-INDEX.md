# SKILLS-INDEX.md — Installed Skills & Tools

*Last updated: 2026-06-23*
*Total: 31 skills*

Update this file whenever you install, update, or remove a skill.

---

## Content & SEO

### Article
- **Folder:** `skills/article/`
- **What it does:** Create compelling articles with journalistic standards and engagement optimization.
- **Key commands:** N/A (prompt-driven)

### golden-path-content-pipeline
- **Folder:** `skills/golden-path-content-pipeline/`
- **What it does:** Orchestrates content creation and promotion pipeline using Scooter, Piggy, and Rowlf agents.
- **Key commands:** N/A (multi-agent workflow)

### golden-path-design-system
- **Folder:** `skills/golden-path-design-system/`
- **What it does:** UI component patterns, accessibility, responsive architecture with per-client branding tokens.
- **Key commands:** N/A (design system reference)

### goldenpath
- **Folder:** `skills/goldenpath/`
- **What it does:** Golden Path SEO CRM — client/lead/contact/project/task management via CLI.
- **Key commands:**
  - `python golden-path-seo/scripts/cli.py` — main CLI
  - `client list`, `client add`, `client update`, `client get`
  - `stats`, `activity`, `tasks`
- **DB:** `golden-path-seo/data/goldenpath.db`

### piggy-writer
- **Folder:** `skills/piggy-writer/`
- **What it does:** Writes SEO-optimized content based on a research brief, adhering to brand voice.
- **Key commands:** N/A (prompt-driven, uses research briefs)

### scooter-research-agent
- **Folder:** `skills/scooter-research-agent/`
- **What it does:** Deep research specialist — trending topics, industry news, competitor research, verified sources.
- **Key commands:** N/A (research agent)

### rowlf-promoter
- **Folder:** `skills/rowlf-promoter/`
- **What it does:** Creates omnichannel promotion strategy for content (social media + email drafts).
- **Key commands:** N/A (content promoter)

### seo-inspector
- **Folder:** `skills/seo-inspector/`
- **What it does:** Full on-page SEO audit + branded HTML reports. Inspects meta tags, headings, content, images, links, structured data, technical factors. All local Python (zero tokens, zero APIs).
- **Key commands:**
  - `python golden-path-seo/scripts/seo_inspector/cli.py <url>`

### SEO (Site Audit + Content Writer + Competitor Analysis)
- **Folder:** `skills/seo/`
- **What it does:** SEO specialist agent — site audits, content writing, keyword research, technical fixes, link building, ranking strategies.
- **Key commands:** N/A (multi-agent)

### lead-email-enricher
- **Folder:** `skills/lead-email-enricher/`
- **What it does:** Find missing lead emails via Bing search + website scraping. Rate-limited, resumable, max 50/run.
- **Key commands:**
  - `python golden-path-seo/scripts/lead_email_enricher_v2.py`
- **State file:** `customer-tools/data/enrichment-state.json`

### walter-senior-developer
- **Folder:** `skills/walter-senior-developer/`
- **What it does:** Senior software engineering agent — builds, debugs, refactors, and maintains codebases.
- **Key commands:** N/A (coding agent)

---

## Google Workspace

### gog
- **Folder:** `skills/gog/`
- **What it does:** Google Workspace CLI — Gmail, Calendar, Drive, Contacts, Sheets, Docs.
- **Requires binary:** `gog` (brew-installed)
- **Key commands:**
  - `gog gmail search '<query>' --max N --json` — search Gmail
  - `gog gmail send --to <email> --subject ... --body ...` — send email
  - `gog calendar events <calendarId>` — calendar events
  - `gog drive search 'query' --max N` — Drive files
  - `gog contacts list --max N` — contacts
  - `gog sheets get <sheetId> "Tab!A1:D10" --json` — Sheets data
  - `gog docs export <docId> --format txt --out /path` — Docs export

---

## System & Health

### healthcheck
- **Folder:** `skills/healthcheck/`
- **What it does:** Audit/harden OpenClaw hosts — SSH, firewall, updates, exposure, backups, disk encryption, gateway security.
- **Key commands:** Prompt-driven audit

### model-scout
- **Folder:** `skills/model-scout/`
- **What it does:** Auto-scout OpenRouter pricing + track local model health to self-heal fallback chain.
- **Key commands:** N/A (background)

### model-usage
- **Folder:** `skills/model-usage/`
- **What it does:** Summarize CodexBar local cost logs by model (current or full breakdowns).
- **Key commands:** Prompt-driven

---

## Developer Tools

### browser-automation
- **Folder:** `skills/browser-automation/`
- **What it does:** Control web pages via OpenClaw browser tool — multi-step flows, login checks, tab management, recovery.
- **Key commands:** Prompt-driven

### canvas
- **Folder:** `skills/canvas/`
- **What it does:** Present HTML on connected OpenClaw node canvases, navigate/eval/snapshot, debug canvas host URLs.
- **Key commands:** Prompt-driven

### node-connect
- **Folder:** `skills/node-connect/`
- **What it does:** Diagnose OpenClaw Android/iOS/macOS node pairing, QR/setup code, route, auth, connection failures.
- **Key commands:** Prompt-driven

### node-inspect-debugger
- **Folder:** `skills/node-inspect-debugger/`
- **What it does:** Debug Node.js with `node inspect`, `--inspect`, breakpoints, CDP, heap, CPU profiles.
- **Key commands:** Prompt-driven

### qmd
- **Folder:** `skills/qmd/`
- **What it does:** Local search/indexing CLI (BM25 + vectors + rerank) with MCP mode.
- **Key commands:** N/A (CLI tool)

### taskflow
- **Folder:** `skills/taskflow/`
- **What it does:** Coordinate multi-step detached tasks as one durable TaskFlow job with owner context, state, waits, child tasks.
- **Key commands:** Prompt-driven

### taskflow-inbox-triage
- **Folder:** `skills/taskflow-inbox-triage/`
- **What it does:** Example TaskFlow pattern for inbox triage, intent routing, waiting on replies, later summaries.
- **Key commands:** Reference/example only

---

## AI & Agent Utilities

### Self-Improving Agent (Proactive Self-Reflection)
- **Folder:** `skills/16-self-improving-agent-proactive-self-reflection/`
- **What it does:** Self-reflection + self-criticism + self-learning + self-organizing memory. Evaluates own work, catches mistakes, improves permanently.
- **Use before:** Starting work, after responding to the user.

### humanizer
- **Folder:** `skills/humanizer/`
- **What it does:** (Short description unavailable — check SKILL.md)

### ontology
- **Folder:** `skills/ontology/`
- **What it does:** Typed knowledge graph for structured agent memory and composable skills. Entities (Person, Project, Task, Event, Document). Triggers on "remember", "what do I know about", "link X to Y", "show dependencies".
- **Key commands:** Prompt-driven

### skill-vetter
- **Folder:** `skills/skill-vetter/`
- **What it does:** Security-first skill vetting for AI agents. Use before installing any skill from ClawdHub, GitHub, or other sources.
- **Key commands:** Prompt-driven

### summarize-pro
- **Folder:** `skills/summarize-pro/`
- **What it does:** 20-feature AI summarizer — text, articles, docs, meetings, emails, YouTube transcripts, books, PDFs. All local processing (no external API calls).
- **Key commands:** Prompt-driven

### mission-control
- **Folder:** `skills/mission-control/`
- **What it does:** Kanban-style task management dashboard. Manage tasks via CLI or dashboard UI.
- **Key commands:**
  - Dashboard: runs on port 3456
  - Manage tasks: prompt-driven

---

## Fun & Creative

### diagram-maker
- **Folder:** `skills/diagram-maker/`
- **What it does:** Create SVG/HTML or Excalidraw diagrams for concepts, architecture, flows, and whiteboards.
- **Key commands:** Prompt-driven

### meme-maker
- **Folder:** `skills/meme-maker/`
- **What it does:** Search meme templates, suggest formats, generate local or hosted image memes.
- **Key commands:** Prompt-driven

### Lead Discovery (cron + scripts)
- **Folder:** `customer-tools/scripts/`
- **What it does:** Web scrapes business directories for NE Ohio counties to find local service businesses without websites.
- **Script:** `web-discover.js` — accepts `--county=<name>` (geauga, lake, portage, ashtabula, trumbull, summit)
- **Cron schedule (all 8 AM ET):**
  - Mon: `--county=geauga`
  - Tue: `--county=lake`
  - Wed: `--county=portage`
  - Thu: `--county=summit`
  - Fri: `--county=ashtabula`
  - Sat: `--county=trumbull`
- **Data file:** `customer-tools/data/leads.json`
- **Daily report:** `memory/leads-discovery.md`
- **Related scripts:** `gbp_discover.py` (GBP-specific), `gbp_enrich.py`, `discover-leads.js`

### weather
- **Folder:** `skills/weather/`
- **What it does:** Current weather and forecasts using wttr.in via curl — locations, rain, temperature, travel planning.
- **Key commands:** Prompt-driven

---

## Supporting Files

- **TOOLS.md** — Environment-specific notes (camera names, SSH hosts, preferred voices, config details)
- **MEMORY.md** — Long-term memory (curated learnings, preferences, decisions)
- **HEARTBEAT.md** — Periodic check-in checklist
- **IDENTITY.md** — Agent identity (Beaker 🧪)