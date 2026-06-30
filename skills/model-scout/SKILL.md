---
name: model-scout
description: "Auto-scout OpenRouter pricing + track local model health to self-heal fallback chain"
metadata:
  openclaw:
    emoji: "🔎"
    requires:
      bins: ["python"]
---

# Model Scout — Cost Optimizer + Health Tracker

## What it does

Two scripts that work together to keep your model fallback chain optimized and self-healing:

- **`model_scout.py`** — Weekly: queries OpenRouter catalog (336+ models), discovers local Ollama models, ranks by cost + health, outputs config-ready recommendations
- **`model_health.py`** — Daily: tracks model failures/timeouts, auto-recovers after 24h, consolidates health state

## Files

| File | Purpose |
|------|---------|
| `scripts/model_scout.py` | Weekly OpenRouter + local model scanner |
| `scripts/model_health.py` | Model failure/success tracker |
| `data/model_health.json` | Persisted health state |
| `data/latest_report.json` | Last full scout report |

## Quick start

```bash
# Full scout report with local models
python {baseDir}/scripts/model_scout.py --with-local

# Config-ready output only
python {baseDir}/scripts/model_scout.py --with-local --format config

# Report a model failure (run when you notice a timeout)
python {baseDir}/scripts/model_health.py report-failure ollama/gemma4 --error timeout

# Mark a model as healthy again
python {baseDir}/scripts/model_health.py report-success ollama/gemma4

# Auto-recover models that have been fine for 24h
python {baseDir}/scripts/model_health.py consolidate

# Show health status of all models
python {baseDir}/scripts/model_health.py stats
```

## How it works

1. **Scout scans** OpenRouter + your local Ollama models
2. **Health data** demotes models with 3+ consecutive failures
3. **Recommendation** keeps local models first (healthy > degraded), then OpenRouter free, then cheapest paid
4. **Health tracker** auto-recovers models after 24h without failure

## Cron jobs

- **Daily health consolidate**: runs `model_health.py consolidate` at 6 AM
- **Weekly scout (two-phase)**:
  - **Phase 1 — Fetch** (`model-scout-fetch`): Mon 9:00 AM — runs both scripts, writes data files, no LLM analysis. 120s timeout. Silent delivery.
  - **Phase 2 — Analyze** (`model-scout-analyze`): Mon 9:15 AM — reads JSON reports, summarizes findings, recommends config changes. 600s timeout. Uses `openrouter/auto`. Announces results.

## Task mapping

| Category   | What it finds                          |
|------------|----------------------------------------|
| FREE       | $0 models (local Ollama + OpenRouter free) with tool support |
| CODING     | Lowest-cost code-capable models        |
| REASONING  | Best cheap reasoning/deep-think models |
| VISION     | Cheapest image-capable models          |
| FAST       | Lightweight models for quick tasks     |
| GENERAL    | Best-value all-rounders                |

## Data source

OpenRouter public API: `https://openrouter.ai/api/v1/models` (no API key needed). Local models read from `openclaw config get models.providers.ollama`.

## Notes

- Local models always rank first in fallback chain (they're free + you own them)
- Free OpenRouter models change frequently — the weekly scout catches churn
- After 3 consecutive failures, a model is marked "unhealthy" and demoted
- After 24h with no failures, it auto-recovers
- Two-phase split: Phase 1 runs scripts only (avoids LLM timeout risk), Phase 2 has 600s to analyze results