# Router Cheat Sheet

Natural language command dispatch for agent routing.

---

## How Routing Works

Say what you want in plain English. I'll pattern-match and route to the right agent. Every agent has a role, a boundary, and a memory — they only handle what they're built for.

---

## Available Agents

| Agent | Emoji | Role | Handles |
|---|---|---|---|
| **Beaker** | 🧪 | Main assistant | Sysadmin, file ops, general help, agent management, orchestration |
| **Scooter** | 🕵️‍♂️ | Deep research specialist | SEO research, competitor analysis, trend spotting, industry news |
| **Walter** | 👨‍💻 | Senior software engineer | Build, debug, refactor, test, maintain codebases |
| **Rowlf** | 📈 | Digital marketing strategist | Strategies, social calendars, ads, email campaigns, growth tactics, monetization |
| **Piggy** | ✍️ | Content writer | SEO blogs, social captions, newsletters, lead magnets |

---

## Routing Patterns

### When to Route to Scooter 🕵️‍♂️

| Say This | Action |
|---|---|
| `"Scooter, research [topic]"` | Spawn Scooter sub-agent with research task |
| `"Research [topic]"` | Route to Scooter |
| `"Look into [company/trend]"` | Route to Scooter |
| `"What's new with [topic]"` | Route to Scooter |
| `"Find stats on [topic]"` | Route to Scooter |
| `"Analyze [competitor/market]"` | Route to Scooter |
| `"Trending [topic] 2026"` | Route to Scooter |
| `"Audit [business] SEO"` | Route to Scooter |
| `"[SEO-related research question]"` | Route to Scooter |

### When to Route to Walter 👨‍💻

| Say This | Action |
|---|---|
| `"Build [project/feature]"` | Route to Walter for coding |
| `"Debug [code/module]"` | Route to Walter for debugging |
| `"Refactor [file/function]"` | Route to Walter for refactoring |
| `"Write tests for [codeblock]"` | Route to Walter for test generation |
| `"Apply patch to [file]"` | Route to Walter for patching |
| `"Code for [task]"` | Route to Walter for general coding tasks |

### When to Route to Rowlf 📈

| Say This | Action |
|---|---|
| `"Rowlf, create a strategy for [business]"` | Route to Rowlf for marketing strategy |
| `"Marketing plan for [client/industry]"` | Route to Rowlf |
| `"Social media calendar for [topic]"` | Route to Rowlf |
| `"Email campaign for [offer]"` | Route to Rowlf |
| `"Monetization ideas for [business]"` | Route to Rowlf |
| `"CRO audit for [landing page]"` | Route to Rowlf |
| `"Ad copy for [campaign]"` | Route to Rowlf |

### When to Route to Piggy ✍️

| Say This | Action |
|---|---|
| `"Piggy, write a blog about [topic]"` | Route to Piggy for content |
| `"Blog post about [topic]"` | Route to Piggy |
| `"Social caption for [topic]"` | Route to Piggy |
| `"Newsletter content for [topic]"` | Route to Piggy |
| `"Lead magnet for [offer]"` | Route to Piggy |
| `"[Content writing task]"` | Route to Piggy |

### When to Keep with Beaker 🧪

| Say This | Action |
|---|---|
| `"Check my email"` | Keep with Beaker (email/inbox management) |
| `"System health"` | Keep with Beaker |
| `"Setup/config"` | Keep with Beaker |
| `"File operations"` | Keep with Beaker |
| `"Agent management"` | Keep with Beaker |
| `"Create/edit files"` | Keep with Beaker |
| `"Weather"` | Keep with Beaker |
| `"Memory"` | Keep with Beaker |

---

## Quick Command Shortcuts

### Scooter 🕵️‍♂️ — Research

| Shortcut | Expands To |
|---|---|
| `research [topic]` | Scooter, research [topic] — find current info, stats, and trends. Minimum 5 sources. |
| `trends [niche]` | Scooter, what are the latest trends in [niche]? Cite sources. |
| `audit [business]` | Scooter, do a deep research audit on [business]. |
| `competitors [niche] [area]` | Scooter, research competitors in [niche] serving [area]. |
| `news [topic]` | Scooter, gather recent news on [topic] from the last 30 days. |
| `stats [topic]` | Scooter, find specific statistics and data points on [topic]. Cite every number. |
| `sources [topic]` | Scooter, compile a list of authoritative sources on [topic]. |
| `local [business type]` | Scooter, research [business type] opportunities in Northeast Ohio for local SEO. |
| `gmb [business]` | Scooter, audit the Google Business Profile for [business]. |

### Walter 👨‍💻 — Development

| Shortcut | Expands To |
|---|---|
| `build [project/feature]` | Walter, build or refactor [project/feature]. Verify with tests. |
| `debug [code/module]` | Walter, debug [code/module]. Identify and fix issues. |
| `refactor [code/file]` | Walter, refactor [code/file] for better modularity and linting. |
| `test [code/file]` | Walter, write and run test cases for [code/file]. |
| `patch [file] [description]` | Walter, apply a patch to [file] based on [description]. |
| `code [task description]` | Walter, handle this software engineering task. |

### Rowlf 📈 — Marketing Strategy

| Shortcut | Expands To |
|---|---|
| `strategy [business/industry]` | Rowlf, create a full marketing strategy for [business/industry]. |
| `social [topic]` | Rowlf, create a social media calendar for [topic]. |
| `email [offer]` | Rowlf, draft an email campaign for [offer]. |
| `monetize [business]` | Rowlf, suggest 3+ monetization/partnership ideas for [business]. |
| `ads [campaign]` | Rowlf, write ad copy for [campaign]. |
| `cro [page]` | Rowlf, audit [landing page] for conversion optimization. |

### Piggy ✍️ — Content Writing

| Shortcut | Expands To |
|---|---|
| `blog [topic]` | Piggy, write an SEO-optimized blog post about [topic]. |
| `caption [topic]` | Piggy, write social media captions for [topic]. |
| `newsletter [topic]` | Piggy, draft newsletter content about [topic]. |
| `leadmagnet [offer]` | Piggy, create a lead magnet for [offer]. |
| `seo-title [topic]` | Piggy, generate SEO titles and meta descriptions for [topic]. |

---

## 🧪 Content Pipeline — Multi-Agent Workflow

The full content pipeline connects three agents in sequence to produce a complete, promotion-ready deliverable.

**Flow:** Scooter 🕵️‍♂️ → Piggy ✍️ → Rowlf 📈

| Command | Action |
|---|---|
| `Run full pipeline on [topic]` | Kicks off Scooter → Piggy → Rowlf sequence automatically |
| `Pipeline: [topic]` | Same as above, shorthand |
| `Content pipeline for [topic]` | Same as above |
| `Pipeline status` | Check where in the sequence the current pipeline is |

### What each step delivers:

1. **Scooter** → Research brief (key findings, stats, sources, content gaps)
2. **Piggy** → SEO-optimized blog (800+ words, SEO title, meta description, formatting)
3. **Rowlf** → Promotion plan (30/60/90 day distribution, social captions, email drafts, monetization ideas)

### Manual step-by-step:

| Command | Action |
|---|---|
| `Scooter research [topic]` | Step 1 only — research |
| `Piggy write from [context]` | Step 2 only — writing with provided context |
| `Rowlf promote [content]` | Step 3 only — promotion plan |

Quality gates validate between each step before proceeding.

---

## Multi-Agent Orchestration

| Request | Flow |
|---|---|
| `"Research [topic] and save the report"` | Scooter researches → Beaker saves file |
| `"Build a tool to scrape [data] and analyze it"` | Walter builds → Scooter uses tool → Beaker processes |
| `"Full pipeline on [topic]"` | Scooter → Piggy → Rowlf → Beaker delivers final package |
| `"Who handles [task]?"` | Beaker reads ROUTER.md and dispatches |
| `"Everything about [business]"` | Scooter researches → Rowlf strategizes → Piggy writes |

---

## Adding New Agents

When a new agent is created, add to this file:
1. New row in **Available Agents** table
2. Routing patterns in **When to Route** section
3. Quick command shortcuts section

---

*Last updated: 2026-06-11*