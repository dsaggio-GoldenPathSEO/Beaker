#!/usr/bin/env python3
"""
Model Scout — OpenRouter Model Price Scout
===========================================
Fetches live model pricing from OpenRouter, discovers local Ollama models,
reads model health data, and recommends the most cost-effective fallback chain.

Usage:
  python model_scout.py                          # full report to stdout
  python model_scout.py --format config          # config-ready JSON
  python model_scout.py --with-local             # include local Ollama models
  python model_scout.py --with-local --format config --output data/report.json
"""

import json
import sys
import os
import re
import subprocess
import urllib.request
import urllib.error
from datetime import datetime, timezone
from dataclasses import dataclass, field, asdict
from typing import Optional
from pathlib import Path

API_URL = "https://openrouter.ai/api/v1/models"
FREE_MAX_PROMPT = 0.0
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
HEALTH_FILE = DATA_DIR / "model_health.json"


@dataclass
class ModelInfo:
    id: str
    name: str
    description: str
    context_length: int
    pricing: dict
    architecture: dict
    modalities: list[str]
    supports_tools: bool
    supports_reasoning: bool
    supports_vision: bool
    is_local: bool = False
    ollama_model: str = ""


def discover_local_models() -> list[dict]:
    """Read local Ollama models from OpenClaw config via CLI."""
    try:
        result = subprocess.run(
            "openclaw config get models.providers.ollama",
            capture_output=True, text=True, timeout=15, shell=True
        )
        if result.returncode != 0:
            print(f"[WARN] Could not read local models (exit {result.returncode})", file=sys.stderr)
            return []
        config = json.loads(result.stdout)
        config = json.loads(result.stdout)
        raw_models = config.get("models", [])
        models = []
        for m in raw_models:
            mid = m.get("id", "")
            inputs = [t.lower() for t in m.get("input", ["text"])]
            has_vision = "image" in inputs
            models.append({
                "id": mid,
                "name": m.get("name", mid),
                "description": f"Local Ollama model: {mid}",
                "context_length": m.get("contextWindow", 128000),
                "pricing": {"prompt": "0", "completion": "0"},
                "architecture": {
                    "modality": "text->text" if not has_vision else "text+image->text",
                    "input_modalities": ["text", "image"] if has_vision else ["text"],
                    "output_modalities": ["text"],
                },
                "supports_tools": m.get("compat", {}).get("supportsTools", True),
                "supports_reasoning": m.get("reasoning", False),
                "is_local": True,
                "ollama_model": mid,
                "score_bonus": -100,  # huge bonus for being free + local
            })
        print(f"[LOCAL] Found {len(models)} local Ollama models", file=sys.stderr)
        return models
    except Exception as e:
        print(f"[WARN] Error discovering local models: {e}", file=sys.stderr)
        return []


def read_model_health() -> dict:
    """Read model health data from the health tracker."""
    try:
        if HEALTH_FILE.exists():
            return json.loads(HEALTH_FILE.read_text())
    except Exception as e:
        print(f"[WARN] Could not read health data: {e}", file=sys.stderr)
    return {"models": {}}


def fetch_models() -> list[dict]:
    """Fetch model catalog from OpenRouter API."""
    req = urllib.request.Request(
        API_URL,
        headers={"User-Agent": "ModelScout/1.0 (GoldenPathSEO; cost optimizer)"}
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode())
            return data.get("data", [])
    except Exception as e:
        print(f"[ERROR] Failed to fetch models: {e}", file=sys.stderr)
        return []


def is_paid(raw: str) -> bool:
    try:
        return float(raw) > 0
    except (ValueError, TypeError):
        return False


def is_free_model(model: dict) -> bool:
    """Model is free if prompt cost is exactly 0 (not -1 = variable/unavailable)."""
    p = model.get("pricing", {})
    prompt = p.get("prompt", "0")
    try:
        return float(prompt) == 0
    except (ValueError, TypeError):
        return False


def parse_modalities(arch: dict) -> list[str]:
    mods = ["text"]
    if arch:
        raw = (arch.get("input_modalities") or [])
        for m in raw:
            m_lower = m.lower()
            if m_lower == "image":
                mods.append("image")
            elif m_lower == "file":
                mods.append("file")
            elif m_lower == "audio":
                mods.append("audio")
    return mods


def has_vision(mods: list[str]) -> bool:
    return "image" in mods


def detect_task_capability(info: ModelInfo) -> list[str]:
    """Detect what tasks this model is good for based on metadata."""
    tasks = []
    desc = (info.description or "").lower()
    mid = info.id.lower()
    name = info.name.lower()

    code_keywords = ["code", "coding", "programming", "developer", "coder",
                     "kimi-k2", "claude-sonnet", "deepseek-coder",
                     "qwen-coder", "codestral", "qwen3-coder"]
    if any(kw in mid or kw in name or kw in desc for kw in code_keywords):
        tasks.append("coding")

    reason_keywords = ["reasoning", "deepseek-r1", "deepseek-v3", "o1",
                       "o3", "thinking", "kimi-k2", "claude-opus",
                       "gemini-thinking"]
    if info.supports_reasoning or \
       any(kw in mid or kw in name or kw in desc for kw in reason_keywords):
        tasks.append("reasoning")

    gen_keywords = ["claude-sonnet", "claude-haiku", "gpt-4o", "gpt-4",
                    "gemini-2.0", "gemini-2.5", "llama-3", "llama-4",
                    "mixtral", "qwen", "deepseek", "mistral"]
    if any(kw in mid or kw in name for kw in gen_keywords):
        tasks.append("general")

    if info.supports_vision:
        tasks.append("vision")

    if info.supports_tools:
        tasks.append("agentic")

    cheap_keywords = ["mini", "small", "nano", "haiku", "flash", "light",
                      "8b", "7b", "3b", "1b", "nemotron"]
    if any(kw in mid or kw in name for kw in cheap_keywords):
        tasks.append("fast")

    return tasks


def build_model_info(model: dict) -> Optional[ModelInfo]:
    """Convert raw API model to structured ModelInfo."""
    try:
        model_id = model.get("id", "")
        arch = model.get("architecture", {})
        modalities = parse_modalities(arch)
        supports_params = model.get("supported_parameters", [])
        supp_tools = any(p in supports_params for p in ["tools", "tool_choice"])
        supp_reasoning = "reasoning" in supports_params or "include_reasoning" in supports_params

        return ModelInfo(
            id=model_id,
            name=model.get("name", ""),
            description=model.get("description", ""),
            context_length=model.get("context_length", 0),
            pricing=model.get("pricing", {}),
            architecture=arch,
            modalities=modalities,
            supports_tools=supp_tools,
            supports_reasoning=supp_reasoning,
            supports_vision=has_vision(modalities),
            is_local=model.get("is_local", False),
            ollama_model=model.get("ollama_model", ""),
        )
    except Exception as e:
        return None


def parse_cost(val: str) -> float:
    try:
        return float(val)
    except (ValueError, TypeError):
        return float('inf')


def get_health_score(model_id: str, health_data: dict, is_local: bool = False) -> float:
    """
    Return a health penalty. Higher = worse.
    0 = healthy or unknown, 1 = degraded, 5 = unhealthy.
    Local models are keyed with ollama/ prefix in health data.
    """
    lookup_id = f"ollama/{model_id}" if is_local else model_id
    m = health_data.get("models", {}).get(lookup_id, {})
    state = m.get("state", "healthy")
    fails = m.get("consecutive_failures", 0)
    if state == "unhealthy":
        return 5.0 + fails * 2
    elif state == "degraded":
        return 1.0 + fails
    return 0.0


def categorize_models(models: list[ModelInfo], health_data: dict) -> dict:
    """Categorize and rank models by task type, factoring health."""
    categories = {
        "free": {"label": "Free Models (local + OpenRouter)", "models": [], "note": "Zero-cost models, ideal for fallbacks"},
        "coding": {"label": "Best Cheap Coding Models", "models": [], "note": "Code-capable, lowest cost"},
        "reasoning": {"label": "Best Cheap Reasoning Models", "models": [], "note": "Deep reasoning, lowest cost"},
        "vision": {"label": "Best Cheap Vision Models", "models": [], "note": "Image-capable, lowest cost"},
        "fast": {"label": "Best Cheap Fast Models", "models": [], "note": "Lightweight for quick tasks"},
        "general": {"label": "Best Cheap General Purpose", "models": [], "note": "Best value all-rounders"},
    }

    seen = set()

    for info in models:
        if info.id in seen:
            continue
        seen.add(info.id)

        tasks = detect_task_capability(info)
        health_penalty = get_health_score(info.id, health_data, is_local=info.is_local)

        # Free models: local Ollama + OpenRouter free
        entry = {
            "id": info.id,
            "name": info.name,
            "context": info.context_length,
            "pricing": info.pricing,
            "supports_tools": info.supports_tools,
            "supports_vision": info.supports_vision,
            "context_length": info.context_length,
            "is_local": info.is_local,
            "ollama_model": info.ollama_model,
            "health_penalty": health_penalty,
        }

        if is_free_model({"pricing": info.pricing}) and not info.id.startswith("openrouter/"):
            score = parse_cost(info.pricing.get("prompt", "inf"))
            entry["score"] = score
            # Local models always rank first, sorted by health
            categories["free"]["models"].append(entry)

        # Paid task-specific (only non-free models)
        if info.is_local:
            continue  # local models already in free list

        prompt_cost = parse_cost(info.pricing.get("prompt", "inf"))
        completion_cost = parse_cost(info.pricing.get("completion", "inf"))

        if prompt_cost > 0 and prompt_cost != float('inf'):
            total_cost = prompt_cost + completion_cost
            for task in tasks:
                if task in categories and task != "free":
                    t_entry = {**entry, "prompt_cost": prompt_cost,
                               "completion_cost": completion_cost, "total_cost": total_cost}
                    categories[task]["models"].append(t_entry)

    # Sort free: local first, then by health, then by score
    def free_sort_key(m):
        local_penalty = 0 if m.get("is_local") else 1
        return (local_penalty, m.get("health_penalty", 0), m.get("score", 0))

    categories["free"]["models"].sort(key=free_sort_key)

    # Sort paid: by health, then total cost
    for cat_key, cat_data in categories.items():
        if cat_key != "free":
            cat_data["models"].sort(key=lambda m: (
                m.get("health_penalty", 0),
                m.get("total_cost", float('inf'))
            ))

    # Top 8 per category
    for cat_key in categories:
        categories[cat_key]["models"] = categories[cat_key]["models"][:8]

    return categories


def to_or_id(model_id: str, is_local: bool = False) -> str:
    """Convert a raw model ID to an OpenClaw model reference."""
    if is_local:
        return f"ollama/{model_id}"
    # OpenRouter models
    if model_id.endswith(":free"):
        return f"openrouter/{model_id}"
    return f"openrouter/{model_id}:free"


def to_or_id_paid(model_id: str) -> str:
    """Convert a paid OpenRouter model ID."""
    base = model_id.replace(":free", "")
    return f"openrouter/{base}"


def build_config_recommendation(categories: dict, health_data: dict) -> dict:
    """Build recommended OpenClaw config patches."""
    free_models = categories["free"]["models"]
    coding_models = categories["coding"]["models"]
    general_models = categories["general"]["models"]

    # Build fallback list: local healthy first, then OpenRouter free, then cheapest paid
    fallbacks = []

    # Score local models so useful ones float to top (skip embedding-only models)
    def local_priority(m):
        mid = m["id"]
        hp = m.get("health_penalty", 0)
        # Embedding models are not useful as chat fallbacks
        if "embed" in mid or "nomic" in mid:
            return (1, hp, 99)
        # Coding models rank highest
        if "coder" in mid:
            return (0, hp, 0)
        # Reasoning models next
        if "14b" in mid or "r1" in mid:
            return (0, hp, 1)
        # Rest
        return (0, hp, 2)

    # 1. Healthy local models, sorted by capability
    healthy_local = sorted(
        [m for m in free_models if m.get("is_local") and m.get("health_penalty", 0) == 0],
        key=local_priority
    )
    for m in healthy_local:
        if len(fallbacks) < 4:
            fallbacks.append(to_or_id(m["id"], is_local=True))

    # 2. Degraded local models
    for m in free_models:
        if m.get("is_local") and m.get("health_penalty", 0) > 0 and len(fallbacks) < 5:
            fallbacks.append(to_or_id(m["id"], is_local=True))

    # 3. Healthy OpenRouter free models
    for m in free_models:
        if not m.get("is_local") and m.get("health_penalty", 0) == 0 and len(fallbacks) < 7:
            fallbacks.append(to_or_id(m["id"]))

    # 4. Degraded OpenRouter free
    for m in free_models:
        if not m.get("is_local") and m.get("health_penalty", 0) > 0 and len(fallbacks) < 10:
            fallbacks.append(to_or_id(m["id"]))

    # Task-specific overrides
    overrides = {}
    coding_top = [(m["id"], m.get("is_local", False)) for m in coding_models[:3]]
    general_top = [(m["id"], m.get("is_local", False)) for m in general_models[:3]]

    if coding_top:
        overrides["coding"] = {
            "model": to_or_id_paid(coding_top[0][0]),
            "fallbacks": [to_or_id_paid(m[0]) for m in coding_top[1:]],
        }

    if general_top:
        overrides["general"] = {
            "model": to_or_id_paid(general_top[0][0]),
            "fallbacks": [to_or_id_paid(m[0]) for m in general_top[1:]],
        }

    return {
        "recommended_fallbacks": fallbacks[:8],
        "fallback_note": "Local > OpenRouter free > cheapest paid, sorted by health",
        "task_overrides": overrides,
        "updated": datetime.now(timezone.utc).isoformat(),
    }


def format_report(categories: dict, recommendation: dict, health_data: dict) -> str:
    """Generate a human-readable report (ASCII-safe for Windows terminal)."""
    lines = []
    lines.append("=" * 70)
    lines.append("  [Model Scout] OpenRouter + Local Model Report")
    lines.append(f"  Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    lines.append("=" * 70)
    lines.append("")

    # Health summary
    health_models = health_data.get("models", {})
    if health_models:
        unhealthy = [m for m, d in health_models.items() if d.get("state") != "healthy"]
        if unhealthy:
            lines.append("  [HEALTH WARN] Unhealthy/degraded models:")
            for mid in unhealthy:
                d = health_models[mid]
                lines.append(f"    {mid} -> {d.get('state')} ({d.get('consecutive_failures', 0)} failures)")
            lines.append("")

    for cat_key, cat_data in categories.items():
        models = cat_data["models"]
        icon = {"free": "[FREE]", "coding": "[CODE]", "reasoning": "[BRAIN]",
                "vision": "[EYE]", "fast": "[FAST]", "general": "[GEN]"}.get(cat_key, "[*]")
        lines.append(f"  {icon} {cat_data['label']}")
        lines.append(f"     {cat_data['note']}")
        lines.append(f"     ({len(models)} models)")
        lines.append("")

        if not models:
            lines.append("     (none found)")
            lines.append("")
            continue

        lines.append(f"  {'Rank':<6} {'Model ID':<50} {'Cost':<14} {'Tools':<6} {'Status':<12}")
        lines.append(f"  {'-'*4:<6} {'-'*48:<50} {'-'*12:<14} {'-'*5:<6} {'-'*10:<12}")

        for i, m in enumerate(models[:5]):
            rank = f"#{i + 1}"
            mid = m["id"][:48]
            is_local = m.get("is_local", False)
            hp = m.get("health_penalty", 0)
            status = "LOCAL OK" if is_local and hp == 0 else \
                     "LOCAL !" if is_local and hp > 0 else \
                     "HEALTHY" if hp == 0 else \
                     "DEGRADED" if hp < 5 else "UNHEALTHY"

            if is_local or cat_key == "free":
                p_cost_val = "FREE"
            else:
                pc = m.get("prompt_cost", float('inf'))
                p_cost_val = f"${pc:.6f}" if pc < 1 else "?"

            tools = "Y" if m.get("supports_tools") else "N"
            lines.append(f"  {rank:<6} {mid:<50} {p_cost_val:<14} {tools:<6} {status:<12}")
        lines.append("")

    lines.append("-" * 70)
    lines.append("  [TARGET] Recommended Fallback Chain")
    lines.append("-" * 70)
    lines.append("")

    for i, fb in enumerate(recommendation["recommended_fallbacks"]):
        mark = "OK" if "ollama" in fb else "OR"
        lines.append(f"    {i + 1}. [{mark}] {fb}")

    lines.append("")
    lines.append("-" * 70)
    lines.append("  To apply: openclaw config set agents.defaults.model.fallbacks")
    lines.append("     [array-json] --replace")
    lines.append("-" * 70)

    return "\n".join(lines)


def main():
    args = sys.argv[1:]
    output_format = "report"
    output_file = None
    with_local = False

    for i, arg in enumerate(args):
        if arg == "--format" and i + 1 < len(args):
            output_format = args[i + 1]
        elif arg == "--output" and i + 1 < len(args):
            output_file = args[i + 1]
        elif arg == "--with-local":
            with_local = True

    print("[INFO] Fetching models from OpenRouter...", file=sys.stderr)
    raw_models = fetch_models()
    if not raw_models:
        print("[ERROR] No models fetched.", file=sys.stderr)
        sys.exit(1)

    if with_local:
        local_models = discover_local_models()
        raw_models = local_models + raw_models

    health_data = read_model_health()

    print(f"[INFO] Processing {len(raw_models)} models...", file=sys.stderr)

    infos = []
    for m in raw_models:
        info = build_model_info(m)
        if info:
            infos.append(info)

    print(f"[INFO] Built {len(infos)} model records.", file=sys.stderr)
    local_count = sum(1 for i in infos if i.is_local)
    if local_count:
        print(f"[INFO] Including {local_count} local models.", file=sys.stderr)

    categories = categorize_models(infos, health_data)
    recommendation = build_config_recommendation(categories, health_data)

    result = {
        "scanned_at": datetime.now(timezone.utc).isoformat(),
        "total_models": len(infos),
        "local_models": local_count,
        "health_status": {
            mid: d.get("state", "unknown")
            for mid, d in health_data.get("models", {}).items()
        },
        "categories": {
            k: {
                "label": v["label"],
                "note": v["note"],
                "count": len(v["models"]),
                "top_picks": v["models"][:5],
            }
            for k, v in categories.items()
        },
        "config_recommendation": recommendation,
    }

    if output_format == "config":
        output = json.dumps(recommendation, indent=2)
    elif output_format == "json":
        output = json.dumps(result, indent=2)
    else:
        output = format_report(categories, recommendation, health_data)

    if output_file:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(output_file, "w") as f:
            f.write(output)
        print(f"[OK] Written to {output_file}", file=sys.stderr)
    else:
        print(output)


if __name__ == "__main__":
    main()