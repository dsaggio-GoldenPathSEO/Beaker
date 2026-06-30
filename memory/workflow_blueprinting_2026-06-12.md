## 🧠 PROJECT WORKFLOW MEMORY UPDATE (Lead Funnel Blueprinting)

**Workflow Name:** Lead $\rightarrow$ Website Generation Pipeline
**Purpose:** To formalize and automate the process of taking raw research into deployable, customer-facing code. This workflow converts leads found by Scooter into a fully structured codebase managed by Walter.

**Stages & Agents Involved:**
1.  **Scooter (Research):** Input: Target Industry/Geo. Output: Raw lead data (e.g., company names, rough locations).
2.  **Data Compilation (Manual/Scripted):** Manual review or scripting to consolidate raw output into a standardized spreadsheet format. **Required Fields:** Name, Address, Services Offered, Key Information for Website Copy.
3.  **Piggy (Contextualization):** Input: Completed Spreadsheet Data. Output: A structured business file (e.g., formatted JSON/Markdown) that maps company data points to the specific required fields of the website template (`website_config_template.md`). This bridges raw data to creative direction.
4.  **Walter (Code Generation):** Input: The Piggy-formatted Business File + The `website_config_template.md` Blueprint. Output: A self-contained, deployable codebase in `/goldenpathseo_website`.

**Key Takeaway for Future Projects:** Complex, multi-stage assets should be modeled as a Skill or Process (like TaskFlow) rather than being handled by sequential chat commands alone. Always define the data handoff contract between specialized agents.