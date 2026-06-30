# Golden Path SEO Skill

Local-first client & project management for Golden Path SEO (goldenpathseo.com).
All CRUD operations run as local Python scripts — zero tokens, zero API calls.

## When to Use

- Dave asks to add, list, search, or update a client
- Dave asks about tasks, projects, reports, or activity
- Dave wants stats or a summary of the business pipeline
- Any repetitive CRUD on the Golden Path database

## How It Works

Every operation delegates to `scripts/cli.py` which talks to a local SQLite database at `data/goldenpath.db`. No network calls. No tokens burned on boilerplate.

## Commands

### Clients
```
python scripts/cli.py client add "Business Name" --city Kent --state OH --status lead
python scripts/cli.py client list [--status active] [--search "bakery"]
python scripts/cli.py client get <id|slug>
python scripts/cli.py client update <id> --status active --notes "Signed"
```

### Contacts
```
python scripts/cli.py contact add <client_id> "Name" --role "Owner" --email [EMAIL]
python scripts/cli.py contact list <client_id>
```

### Projects
```
python scripts/cli.py project add <client_id> "Project Name" --status planned --fee 500
python scripts/cli.py project list [--client <id>] [--status active]
```

### Tasks
```
python scripts/cli.py task add <client_id> "Task title" --priority high --due 2026-06-15
python scripts/cli.py task list [--client <id>] [--status todo]
python scripts/cli.py task done <task_id>
```

### Reports
```
python scripts/cli.py report add <client_id> "Report Title" --type monthly --summary "..."
python scripts/cli.py report list [--client <id>] [--type seo_audit]
```

### Overview
```
python scripts/cli.py stats
python scripts/cli.py activity [--client <id>] [--limit 20]
```

## Client Statuses
- `lead` — prospect, not yet signed
- `active` — paying client, work in progress
- `paused` — temporarily on hold
- `churned` — no longer a client

## Report Types
`seo_audit`, `ranking`, `competitor`, `gbp`, `website`, `monthly`, `custom`

## Task Priorities
`low`, `medium`, `high`, `urgent`

## Database

SQLite at `data/goldenpath.db`. Schema managed automatically by `scripts/db.py`.
To inspect directly:
```
python -c "import sqlite3; conn = sqlite3.connect('golden-path-seo/data/goldenpath.db'); ..."
```

## Related Files

- `scripts/db.py` — database module (schema, CRUD functions)
- `scripts/cli.py` — CLI wrapper for terminal use
- `data/goldenpath.db` — SQLite database file
- `clients/` — per-client document folders
- `reports/` — cross-client report storage
- `templates/` — report templates
