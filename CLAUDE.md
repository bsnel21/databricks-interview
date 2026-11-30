# CLAUDE.md

Instructions for working in this repository.

`docs/databricks-project-playbook.md` is this repo's guide for the concepts and patterns (landing volume, medallion layers, pipeline, bundle, Genie agent, dashboard, agent skills) and the phased plan for building the project: a 4-hour prototype on Databricks Free Edition. Production-only patterns are listed in its section 6 as the roadmap, not built.

**The plan is a starting point, not a script.** The playbook, the skeleton, the phases and the deck template exist so the project doesn't start from scratch. When the scenario arrives, go for the best solution for it, regardless of the plan:
- Before building, judge whether the planned approach is the best fit and tell the user. If there is a better way, say what to change, why, and its cost in time and risk, with a recommendation. The user decides.
- Keep raising better options during the build if the data or the business problem points to one.
- Design rules here and in the playbook (layers, where joins go, Genie and dashboard, phase order and timings) are defaults; say so when departing from one. The tested skeleton saves time, so an alternative must be clearly better to replace it.
- This does not loosen the security rules, the ask-first rules (deletes, grants, anything outside the project), the commit rule, the deploy rules or the accuracy rule below.

## Project overview

Not started. The business problem, sources and users are decided in Phase 0 of the playbook's build plan (section 4), when the scenario arrives. Fill in this section from the CLAUDE.md skeleton in playbook section 5.1 as the project is built.

**Current state: a tested skeleton on dummy data.** One `orders` source (`data/orders.csv`, local only) flows through the landing volume to `bronze.bronze_orders`, `silver.silver_orders` and `gold.gold_daily_revenue` (each table's grain is in its pipeline comment). A Genie agent and a dashboard sit on the gold table. On the day, the skeleton's SQL, Genie configuration and dashboard are replaced with the scenario's.

## Syncing with Databricks

- Workspace: Free Edition, default CLI profile. Catalog `databricks_interview`, created once with SQL (README step 5), not by the bundle.
- Bundle `databricks_interview`, target `prod`, deployed to `/Workspace/Users/<user>/.bundle/databricks_interview/prod`. It creates the schemas `raw`, `bronze`, `silver`, `gold`, the volume `raw.landing` and the pipeline.
- Pipeline: key `databricks_interview_pipeline`, id `da84d6bc-98f9-434d-85d0-0fd78a39ced6`. Run with `databricks bundle run databricks_interview_pipeline -t prod`.
- SQL warehouse: `Serverless Starter Warehouse` (looked up by name in `databricks.yml`).
- Dashboard: bundle key `regional_revenue`, "Regional Revenue", id `01f1e91160f511239e6ae604b05c73f7`, from `dashboards/regional_revenue.lvdash.json`. A one-page executive template: KPIs vs prior 7 days, daily trend, waterfall by region (version 3, not the skill's version 1), US state map (states assigned to regions by Census region, an assumption, not source data), scorecard, theme, and Ask Genie linked to the agent below. The headline text is static, so rewrite it whenever the data changes.
- Visual reference: `dashboards/reference/` (generator and `visual_gallery.json`, one example of every visual on synthetic data). Not in the bundle and not synced. The live copy is the unpublished draft "Visual Gallery (reference, synthetic data)", id `01f1eba389ba1474bcfb95f7f943b475`, in `/Workspace/Users/<user>/databricks_interview_demo`. **Keep it: never delete, trash or overwrite the gallery, its pages or `dashboards/reference/`** (the user will point to its visuals during the real project). It is not part of the dummy-skeleton cleanup. To change it, read the live version first and edit that, so UI edits survive.
- Alert: bundle key `regional_revenue_drop`, "Regional revenue drop over 20%", id `3915272616904734`, from `resources/databricks_interview.alert.yml`. For showing only: no subscribers, paused schedule, example threshold (-20%). It reads `gold_daily_revenue`, so replace it with the scenario's. How to get a state on it: playbook 2.10. **On interview day, remind the user of the alert → dashboard → Genie demo moment and put its line in the demo script** (playbook section 4, step 18).
- **Lineage is a key demo moment: remind the user on interview day.** Show the lineage of the gold table behind the headline number (data as received → cleaned → shaped → dashboard, Genie and alert), in plain language. Name those assets in business terms, and have them read the same gold table where the scenario allows. Script and pre-demo check: playbook section 4, step 18.
- Genie agent: "Regional Revenue", space id `01f1e9112d2d1e8db262657920132c4c`, in `/Workspace/Users/<user>/databricks_interview_demo`, from `genie/genie_agent.json` (outside the bundle; update with `databricks genie update-space`).
- Commands for deploy, upload and run are in the README.

## Security and data

- Never hard-code secrets. On Databricks, use `dbutils.secrets`. Locally, use `.env`, which is gitignored.
- Data files (`*.csv`, `*.parquet`, `*.xlsx`) are gitignored and must not be committed.
- The Databricks CLI is configured locally in `~/.databrickscfg`, which is gitignored. Never commit it, and never print tokens.
- Commits and pushes: see the working rules below.

## Working rules

- **Accuracy over confidence: this project is for a job interview.** Work through each problem step by step before giving the final answer. Answer only what you are very sure of, and say plainly when you don't know or are unsure. Never present a guess as fact. Keep "tested" apart from "expected to work", and label anything untested.

- The user commits and pushes. Never commit or push. Suggest a commit at each milestone (silver works, gold works, before the demo), so there are points to roll back to.
- Inside the project (its catalog, bundle, Genie agent and dashboard), deploy, run the pipeline and change tables, the Genie agent and the dashboard without asking, then report what was done.
- Ask first before deleting anything (tables, schemas, volumes, files, the Genie agent, the dashboard, or a deploy that would delete or recreate a resource), before changing grants, and before touching anything outside the project.
- **Pre-approved: removing the dummy skeleton** once the scenario's replacements exist. This covers only: `pipeline/transformations/*/{bronze_orders,silver_orders,gold_daily_revenue}.sql` and their tables, `data/orders.csv` and `/Volumes/databricks_interview/raw/landing/orders/`, the `regional_revenue` dashboard (its bundle resource and `.lvdash.json`), the `regional_revenue_drop` alert (id `3915272616904734`; its bundle resource), and the "Regional Revenue" Genie agent (`01f1e9112d2d1e8db262657920132c4c`). Report what was removed. Everything else still needs a question.
- **Pre-approved: `databricks bundle deploy --force -t prod`** only right after `databricks bundle generate dashboard --resource <key> --force -t prod` pulled the UI version into the repo, so local and remote match. A deploy refuses without `--force` whenever a dashboard was edited in the UI since the last deploy, and that blocks the whole deploy, including pipeline changes. Never use `--force` in any other case without asking.
- `databricks bundle generate dashboard --resource <key>` always writes to the resource's own `.lvdash.json` in the repo, even with `--dashboard-dir`. Don't use it just to look at the remote version.
- Deploy from the local files; they don't need to be pushed first. Run `databricks bundle validate --strict -t prod` before every deploy.
- Never edit deployed code in the workspace UI: change the repo, then redeploy. Scratch notebooks for exploring the data or trying Genie Code are fine; anything worth keeping moves into the repo. The Genie agent and the dashboard may be changed in the UI; copy Genie changes back into `genie/genie_agent.json`, and pull dashboard changes back with `databricks bundle generate dashboard --resource <key> --force` before the next deploy.
- Coding subagents run on Sonnet.
- **When the data arrives** (by email: any mix of CSVs, JSON, Excel, archives), follow the intake steps and format table in playbook section 2.2 before writing SQL. Joins happen only where playbook 2.3 says (no joins in bronze; same-entity unions and key standardization in silver; business joins in gold by default, moved into an enriched silver table only when two or more gold tables repeat the same join, decided per scenario). If a join key, grain or match rule is in any doubt, ask the user before building it.

## Databricks agent skills

Databricks' agent skills are installed per project with `databricks aitools` (project scope, skills version **0.2.47**). The files are in `.databricks/aitools/skills/`, with links in `.claude/skills/`, and are not committed. Install and update steps are in `docs/databricks-project-playbook.md` section 2.8.

Installed skills: `databricks-core`, `databricks-pipelines`, `databricks-dabs`, `databricks-serverless`, `databricks-jobs`, `databricks-unity-catalog`, `databricks-metric-views`, `databricks-genie-agents`, `databricks-aibi-dashboards`.

**The skills win by default.** Follow a skill's guidance even where it differs from older habits or examples in this repo, except for the exceptions below, which only the user can lift. If the user says not to follow a skill in a specific case, do what the user says.

Exceptions (CLAUDE.md wins):
- **Ask before deleting or reaching outside the project:** inside the project, deploy and run, then report, as the serverless skill does. Whatever a skill says, ask before deleting anything, changing grants, or touching anything outside the project (see the working rules).
- **Genie:** the agent is built outside the bundle, in the UI or with the skill's `create-space` / `update-space` from `genie/genie_agent.json`. Keep that file current: copy UI changes back into it. Never run `trash-space` without asking. Databricks now calls Genie spaces "Genie Agents".
- **Dashboards:** the dashboard is a bundle resource. Change `dashboards/<name>.lvdash.json` and deploy with `databricks bundle deploy`. Don't run the skill's `lakeview create`, `update` or `publish` on it, and never run `lakeview trash` without asking. Dataset SQL uses bare table names, resolved by `dataset_catalog` and `dataset_schema` in the resource file.
- **One instruction file and our layout:** CLAUDE.md is the only agent instructions file. Never run `databricks bundle init`, and never create `AGENTS.md`. Keep this folder layout (`pipeline/transformations/<layer>/`, `resources/`, `genie/`, `dashboards/`, `docs/`, plus `ingest/` only if a source is an API).
- **Profile:** use the default CLI profile (the one `databricks auth profiles` marks as Default). Don't ask the user to pick one.
- **Job tags and compute mode:** don't add `aidevkit_project` tags (or any other tags), and don't add or change `performance_target` without asking.

Following the skills means, for example:
- **Pipelines:** an existing pipeline keeps its language. A new pipeline is SQL by default, and Python is fine when SQL can't do the job or fails.
- **New datasets:** one dataset per file, named after the dataset. Use schema-qualified names only when publishing outside the pipeline's default schema, as the medallion layers do.
- **Bundles:** run `databricks bundle validate --strict -t prod` after configuration changes and before every deploy.
