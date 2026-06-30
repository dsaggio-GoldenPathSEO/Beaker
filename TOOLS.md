# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## What Goes Here

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Examples

```markdown
### Cameras

- living-room → Main area, 180° wide angle
- front-door → Entrance, motion-triggered

### SSH

- home-server → 192.168.1.100, user: admin

### TTS

- Preferred voice: "Nova" (warm, slightly British)
- Default speaker: Kitchen HomePod
```

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

---

### CLI Tools

- **gog** — Google Workspace CLI (Gmail, Calendar, Drive, Contacts, Sheets, Docs)
  - Installed via: `brew install steipete/tap/gogcli`
  - Auth: `gog auth credentials /path/to/client_secret.json`
  - Key commands: `gog gmail search`, `gog gmail send`, `gog calendar events`
  - Default account: dsaggio@goldenpathseo.com
  
### DB & Data

- **Golden Path CRM:** `golden-path-seo/data/goldenpath.db` (SQLite)
  - CLI: `python golden-path-seo/scripts/cli.py`
  - Statuses: lead, active, paused, churned, contacted, rejected

---

Add whatever helps you do your job. This is your cheat sheet.

## Related

- [Agent workspace](/concepts/agent-workspace)
