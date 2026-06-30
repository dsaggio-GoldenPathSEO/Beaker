# MEMORY.md - Long-Term Memory

## Cron Jobs

### model-scout-weekly
- **Issue**: 4 consecutive timeout errors
- **Schedule**: Monday 9 AM America/New_York
- **Action Needed**: Investigate timeout issues, possibly adjust timeout settings or model

### gog_unread_check
- **7 AM version**: Had error due to "gateway restart" - not a real issue
- **11 AM version**: Running successfully
- **Note**: Gateway restarts can interrupt jobs - this is expected behavior

## Heartbeat Pattern
- Last full heartbeat check: June 19, 2026
- Current check: June 22, 2026
- Email checks: Via gog_unread_check jobs
- Calendar checks: No direct tool access (would need to be added)