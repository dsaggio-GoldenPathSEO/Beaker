# Golden Path SEO

Local-first client & project management for Golden Path SEO (goldenpathseo.com).
All CRUD runs as local Python — zero tokens, zero API calls.

## Commands

Run from workspace root (`C:\Users\Dave\.openclaw\workspace`):

```
python golden-path-seo/scripts/cli.py client add "Business Name" --city Kent --state OH --status lead
python golden-path-seo/scripts/cli.py client list [--status active] [--search "bakery"]
python golden-path-seo/scripts/cli.py client get <id|slug>
python golden-path-seo/scripts/cli.py client update <id> --status active
python golden-path-seo/scripts/cli.py contact add <client_id> "Name" --role "Owner"
python golden-path-seo/scripts/cli.py contact list <client_id>
python golden-path-seo/scripts/cli.py project add <client_id> "Name" --status planned
python golden-path-seo/scripts/cli.py project list [--client <id>]
python golden-path-seo/scripts/cli.py task add <client_id> "Title" --priority high --due 2026-06-15
python golden-path-seo/scripts/cli.py task list [--client <id>]
python golden-path-seo/scripts/cli.py task done <task_id>
python golden-path-seo/scripts/cli.py report add <client_id> "Title" --type monthly
python golden-path-seo/scripts/cli.py report list [--client <id>]
python golden-path-seo/scripts/cli.py stats
python golden-path-seo/scripts/cli.py activity [--client <id>]
```

## Statuses

Clients: `lead` | `active` | `paused` | `churned`
Report types: `seo_audit` | `ranking` | `competitor` | `gbp` | `website` | `monthly` | `custom`
Task priorities: `low` | `medium` | `high` | `urgent`

## Files

- `golden-path-seo/scripts/db.py` — schema + CRUD module
- `golden-path-seo/scripts/cli.py` — CLI wrapper
- `golden-path-seo/data/goldenpath.db` — SQLite database
- `golden-path-seo/clients/` — per-client document folders
