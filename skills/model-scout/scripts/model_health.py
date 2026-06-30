#!/usr/bin/env python3
"""
Model Health Tracker — tracks model reliability and re-orders fallbacks
======================================================================
Records failures/successes per model, promotes healthy models,
demotes consistently failing ones.

Usage:
  python model_health.py report-failure ollama/gemma4 --error timeout
  python model_health.py report-success ollama/gemma4
  python model_health.py consolidate          # recover healthy models, calc order
  python model_health.py order                # print recommended fallback order
  python model_health.py stats                # print health summary
"""

import json
import sys
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
HEALTH_FILE = DATA_DIR / "model_health.json"

FAILURE_THRESHOLD = 3       # consecutive failures before demotion
RECOVERY_HOURS = 24        # hours without failure = auto-recover
ERROR_TYPES = {"timeout", "rate_limit", "error", "bad_output", "empty_response"}


def ensure_health_file():
    """Create health file if it doesn't exist."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not HEALTH_FILE.exists():
        write_health({
            "models": {},
            "last_consolidated": None,
        })


def read_health() -> dict:
    ensure_health_file()
    try:
        return json.loads(HEALTH_FILE.read_text())
    except (json.JSONDecodeError, FileNotFoundError):
        return {"models": {}, "last_consolidated": None}


def write_health(data: dict):
    HEALTH_FILE.write_text(json.dumps(data, indent=2))


def get_timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def cmd_report_failure(model_id: str, error_type: str = "error"):
    """Record a model failure."""
    if error_type not in ERROR_TYPES:
        print(f"[WARN] Unknown error type '{error_type}'. Valid: {', '.join(sorted(ERROR_TYPES))}")
    
    data = read_health()
    if model_id not in data["models"]:
        data["models"][model_id] = {
            "state": "healthy",
            "consecutive_failures": 0,
            "total_failures": 0,
            "total_successes": 0,
            "last_failure": None,
            "last_success": None,
            "error_log": [],
        }
    
    m = data["models"][model_id]
    m["consecutive_failures"] = m.get("consecutive_failures", 0) + 1
    m["total_failures"] = m.get("total_failures", 0) + 1
    m["last_failure"] = get_timestamp()
    
    # Keep last 20 errors
    log = m.get("error_log", [])
    log.append({"time": get_timestamp(), "type": error_type})
    m["error_log"] = log[-20:]
    
    # Update state based on consecutive failures
    if m["consecutive_failures"] >= FAILURE_THRESHOLD:
        m["state"] = "unhealthy"
    elif m["consecutive_failures"] >= 2:
        m["state"] = "degraded"
    
    write_health(data)
    print(f"[OK] Recorded failure for {model_id} (consecutive: {m['consecutive_failures']}, state: {m['state']})")


def cmd_report_success(model_id: str):
    """Record a model success (resets consecutive failure counter)."""
    data = read_health()
    if model_id not in data["models"]:
        data["models"][model_id] = {
            "state": "healthy",
            "consecutive_failures": 0,
            "total_failures": 0,
            "total_successes": 0,
            "last_failure": None,
            "last_success": None,
            "error_log": [],
        }
    
    m = data["models"][model_id]
    m["consecutive_failures"] = 0
    m["total_successes"] = m.get("total_successes", 0) + 1
    m["last_success"] = get_timestamp()
    m["state"] = "healthy"
    
    write_health(data)
    print(f"[OK] Recorded success for {model_id} (state: healthy)")


def cmd_consolidate():
    """Recover models that have been healthy for RECOVERY_HOURS, clean old errors."""
    data = read_health()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=RECOVERY_HOURS)
    now_ts = get_timestamp()
    
    changed = False
    for model_id, m in data["models"].items():
        # Auto-recover if no failures in RECOVERY_HOURS
        if m.get("state") in ("degraded", "unhealthy") and m.get("last_failure"):
            try:
                last_fail = datetime.fromisoformat(m["last_failure"].replace("Z", "+00:00"))
                if last_fail < cutoff:
                    m["state"] = "healthy"
                    m["consecutive_failures"] = 0
                    # Keep recent errors but mark recovered
                    m["error_log"] = [e for e in m.get("error_log", []) 
                                      if datetime.fromisoformat(e["time"].replace("Z", "+00:00")) > cutoff]
                    changed = True
                    print(f"[RECOVER] {model_id} — no failures in {RECOVERY_HOURS}h, restored to healthy")
            except (ValueError, TypeError):
                pass
    
    data["last_consolidated"] = now_ts
    write_health(data)
    
    if not changed:
        print("[OK] Consolidation complete — no models recovered this run")


def cmd_order():
    """Print recommended fallback order based on health + cost heuristic."""
    data = read_health()
    
    healthy = []
    degraded = []
    unhealthy = []
    unknown = []
    
    for model_id, m in data["models"].items():
        state = m.get("state", "healthy")
        if state == "healthy":
            healthy.append(model_id)
        elif state == "degraded":
            degraded.append(model_id)
        elif state == "unhealthy":
            unhealthy.append(model_id)
        else:
            unknown.append(model_id)
    
    order = healthy + degraded + unknown
    
    print("=" * 60)
    print("  Model Health — Fallback Order")
    print("=" * 60)
    print()
    for i, mid in enumerate(order):
        m = data["models"].get(mid, {})
        state = m.get("state", "unknown")
        fails = m.get("consecutive_failures", 0)
        status_icon = {"healthy": "OK", "degraded": "! ", "unhealthy": "XX"}.get(state, "??")
        print(f"  {i+1}. [{status_icon}] {mid}  (fails: {fails})")
    
    if unhealthy:
        print(f"\n  [UNHEALTHY] {len(unhealthy)} models excluded:")
        for mid in unhealthy:
            m = data["models"].get(mid, {})
            print(f"    - {mid} ({m.get('consecutive_failures', 0)} consecutive failures)")
    
    print("=" * 60)
    print(f"  Last consolidated: {data.get('last_consolidated', 'never')}")


def cmd_stats():
    """Print health summary for all known models."""
    data = read_health()
    
    if not data["models"]:
        print("No model health data yet.")
        return
    
    print(f"{'Model':<50} {'State':<12} {'Fails':<6} {'Last Fail':<22} {'Errors'}")
    print("-" * 100)
    for mid, m in sorted(data["models"].items()):
        state = m.get("state", "?")
        fails = m.get("consecutive_failures", 0)
        last_fail = (m.get("last_failure") or "-")[:20]
        err_count = len(m.get("error_log", []))
        print(f"{mid:<50} {state:<12} {fails:<6} {last_fail:<22} {err_count}")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    
    cmd = sys.argv[1]
    
    if cmd == "report-failure":
        if len(sys.argv) < 3:
            print("Usage: model_health.py report-failure <model_id> [--error <type>]")
            return
        model_id = sys.argv[2]
        error_type = "error"
        for i, a in enumerate(sys.argv[3:], 3):
            if a == "--error" and i + 1 < len(sys.argv):
                error_type = sys.argv[i + 1]
        cmd_report_failure(model_id, error_type)
    
    elif cmd == "report-success":
        if len(sys.argv) < 3:
            print("Usage: model_health.py report-success <model_id>")
            return
        cmd_report_success(sys.argv[2])
    
    elif cmd == "consolidate":
        cmd_consolidate()
    
    elif cmd == "order":
        cmd_order()
    
    elif cmd == "stats":
        cmd_stats()
    
    else:
        print(f"Unknown command: {cmd}")
        print(__doc__)


if __name__ == "__main__":
    main()