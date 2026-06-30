---
name: "golden-path-content-pipeline"
description: "Orchestrates content creation and promotion pipeline using separate Scooter, Piggy, and Rowlf agents."
---

# Golden Path Content Pipeline (Orchestrated)

> Multi-agent supervisor flow: Scooter researches → Piggy writes → Rowlf promotes.
> Triggerable as a full automatic pipeline or step-by-step orchestration.

---

## Overview

This pipeline connects three specialized agents in sequence to produce and promote SEO-optimized content. Each agent receives the output of the previous one, building a complete deliverable from research through publication strategy. The pipeline supervisor (Beaker) manages the flow by spawning and coordinating these agents.

**Pipeline Flow:** Scooter 🕵️‍♂️ → Piggy ✍️ → Rowlf 📈

---

## Pipeline Sequence

### Step 1: Scooter Researches the Topic

**Trigger:** Topic selected by user or command.

**Scooter's task (managed by the orchestrator):**
- Use web search and research tools to identify key statistics, trends, authoritative sources, and content gaps related to the topic.
- Note uncertainties or old data.
- Output: Structured research brief.

**Output passed to Piggy:** Research brief containing topic, key findings, statistics, sources, content gaps, audience notes, and suggested keywords.

### Step 2: Piggy Writes the Content

**Invocation:** Orchestrator spawns `piggy-writer` agent, passing Scooter's research brief.

**Piggy's role (as defined in `piggy-writer` skill):**
- Writes an SEO-optimized blog post (800+ words minimum).
- Implements proper headings, subheadings, and scannable structure.
- Incorporates keywords and adheres to brand voice.
- Generates SEO title and meta description.
- Crafts a clear call to action.

**Output passed to Rowlf:** Completed blog draft, SEO metadata, and CTA.

### Step 3: Rowlf Creates Promotion Plan

**Invocation:** Orchestrator spawns `rowlf-promoter` agent, passing Piggy's content and the original research brief.

**Rowlf's role (as defined in `rowlf-promoter` skill):**
- Analyzes content for promotional opportunities.
- Creates an omnichannel promotion strategy (social media, email).
- Includes a 30/60/90 day distribution plan.
- Suggests monetization or partnership angles.

**Final output delivered to user:** Complete package with research brief, blog content, promotion plan, and drafts.

---

## Trigger Commands

### Automatic Full Pipeline

| Command | Action |
|---|---|
| `Run full pipeline on [topic]` | Initiates Scooter, then Piggy, then Rowlf sequence. Orchestrator manages agent spawning. |
| `Pipeline: [topic]` | Same as above, shorthand. |
| `Content pipeline for [topic]` | Same as above. |

---

## Pipeline State Tracking

The pipeline maintains state across its lifecycle:

| State | Meaning |
|---|---|
| `idle` | No pipeline active |
| `researching` | Scooter agent is running |
| `writing` | Piggy agent is running |
| `promoting` | Rowlf agent is running |
| `complete` | All agents executed, final package delivered |

---

## Quality Gates

Between each step, the orchestrator (Beaker) validates:

1.  **Scooter → Piggy gate:** Research brief contains essential elements (e.g., keyword, sources).
2.  **Piggy → Rowlf gate:** Content draft meets minimum requirements (e.g., word count, SEO elements).
3.  **Final delivery gate:** Rowlf's promotion plan is comprehensive.

If any gate fails, the pipeline pauses and requests clarification or re-runs the previous step (agent).

---

## Example Pipeline Execution

```
User: Run full pipeline on why local SEO matters for Northeast Ohio bakeries

Orchestrator:
  1. Spawns Scooter agent with task: "Research why local SEO matters for Northeast Ohio bakeries."
  2. Receives research brief from Scooter.
  3. Spawns Piggy agent with task: "Write content based on research brief."
  4. Receives blog content from Piggy.
  5. Spawns Rowlf agent with task: "Create promotion plan for content on local SEO for NE Ohio bakeries."
  6. Receives promotion plan from Rowlf.
  7. Assembles and delivers final package to user.
```

---

## Pipeline Output Package

When complete, the user receives:

```
📦 Content Pipeline Package — [Topic]
├── 🕵️ Research Brief
│   ├── Key findings
│   ├── Statistics
│   └── Sources
├── ✍️ Blog Content
│   ├── SEO Title
│   ├── Meta Description
│   ├── Full blog body
│   └── CTA
└── 📈 Promotion Plan
    ├── 30/60/90 day schedule
    ├── Social media captions
    ├── Email newsletter draft
    ├── Paid advertising ideas
    └── Partnership/monetization opportunities
```

---

## Notes

- The orchestrator manages agent spawning and state.
- Each agent (Scooter, Piggy, Rowlf) operates independently with defined inputs/outputs.
- Agents update their respective memory files at the end of their task execution.
