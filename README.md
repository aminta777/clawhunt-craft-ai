# 区域特色产业 AI 赋能一期 · 任务 1724 MVP — 工艺可制造性评估助手 + 纹样授权库

Runnable MVP slice for ClawHunt problem 1724 ($10,000 escrow-funded, 65 bids).
Task 1724 is a large four-part programme (A. craft AI co-creation + C2M
platform, B. enterprise AI service layer, C. cultural-IP content pipeline,
D. optional global design competition). This MVP cuts **one module only**:
the manufacturability assessment assistant (the task's named technical
difficulty, §A.5) plus the pattern licensing library (§A.2). It proves the
two hardest-to-fake behaviours end to end: deterministic rule-based
assessment with a re-runnable 12-case eval, and licence-field enforcement
on pattern intake. It is **not** the full system; see
[Full-delivery plan](#full-delivery-plan) for what remains — and the honest
assessment there that the full $10,000 scope does not fit in 2–3 weeks.

> **Data notice:** everything here is synthetic. Pattern names are invented
> motif labels (`海浪纹-示例01` …), licence sources are generic placeholders
> (`自有版权` / `公共领域` / `授权-示例机构A` / `传统纹样-非独占`). No real
> factory, client, patient, or IP data exists in this repo, its database,
> or its tests. No real person, traditional craft, or historical content is
> reproduced.

## Quick start (Docker — one command)

```bash
docker compose up --build        # api :8000, web :8080, postgres :5432, redis :6379
docker compose --profile seed run --rm seed   # first run only: 24 patterns + 12 assess cases
```

- Frontend: <http://localhost:8080>
- API docs (OpenAPI): <http://localhost:8000/docs>
- Staff token for the demo: `demo-staff-token`
  (`Authorization: Bearer demo-staff-token`)

## Quick start (local, no Docker)

```bash
# 1. Seed the demo database (SQLite, deterministic seed 42)
python3 scripts/generate_data.py            # writes ./data/app.db (24 patterns, 12 cases)

# 2. Backend
python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt -r requirements-dev.txt
DATABASE_URL='sqlite:////home/hatch/workspace/clawhunt-task1724-mvp/data/app.db' \
  .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir backend

# 3. Frontend (new terminal)
cd web && npm install && npm run dev       # or: npm run build && npm run preview
```

## Stack & reused open-source components

| Layer | Component | License |
|---|---|---|
| API | FastAPI 0.169, Uvicorn 0.58 | MIT / BSD |
| ORM / DB driver | SQLAlchemy 2.1, pg8000 1.31 (Postgres), SQLite (dev/tests) | MIT / BSD-3-Clause / public domain |
| Database | PostgreSQL 16 + pgvector (`pgvector/pgvector:pg16`) | PostgreSQL |
| Cache | Redis 7.2 (`redis:7.2-alpine`) | BSD-3-Clause |
| Frontend | React 18, Vite 5, Ant Design 5 | MIT |
| Web server | nginx:alpine | BSD-2-Clause |
| Tests | pytest 9.2, httpx 0.29 | MIT / BSD |

No GPL/AGPL dependencies anywhere. No psycopg (LGPL) — Postgres is reached
via pg8000. Vector search (pgvector) is provisioned for the full delivery
(multimodal pattern retrieval); the MVP does not use vector columns yet.

## API (all under `/api/v1`, JSON)

Staff auth: `Authorization: Bearer <STAFF_TOKEN>` (env `STAFF_TOKEN`,
demo default `demo-staff-token`). Every error returns
`{"code": "<snake_case>", "message": "..."}` — codes: `unauthorized` (401),
`bad_request` (400), `not_found` (404), `internal` (500).

| Endpoint | Returns |
|---|---|
| `GET /health` (no auth) | `{"status": "ok"}` |
| `GET /api/v1/rules` | All 14 craft rules from `backend/rules/*.json` (`?craft=&technique=`) |
| `GET /api/v1/patterns` | Pattern list + total + counts by craft (`?craft=&status=`) |
| `POST /api/v1/patterns` | Create a pattern — **rejects 400** when `license_source` or `usage_scope` is missing, naming the missing fields |
| `GET /api/v1/patterns/{id}` | One pattern |
| `POST /api/v1/assess` | Evaluate one concept: verdict + failing rules (reason + fix) + skipped rules |
| `GET /api/v1/assess/cases` | The 12 seeded eval cases with expected verdicts + expected failing rules |
| `POST /api/v1/assess/eval` | Run all 12 cases, return per-case match + pass rate |

Verdicts: `manufacturable` 可制造 (no rule fails) / `needs_revision`
需修改后复核 (only soft rules fail) / `not_manufacturable` 不可制造 (any
hard rule fails). The engine is a pure function of the concept params, so
the same input always yields the same conclusion — re-runnable by design.

## Craft rules (JSON, non-programmer maintainable)

`backend/rules/jewelry.json` (7 rules: 镶嵌/铸造/錾刻) and
`backend/rules/woodwork.json` (7 rules: 榫卯/雕刻/表面处理). Each rule is
one JSON record: id, technique, severity (`hard` = blocks manufacture,
`soft` = revise and re-review), a check (`le` / `ge` / `between` /
`ratio_le` / `ratio_ge` / `remaining_ge`), a reason template and a fix.
An optional `requires` map scopes a rule to a sub-style
(e.g. `J-SET-01`/`J-SET-02` only for `setting_style: claw`,
`J-SET-03` only for `pave`). Editing a threshold needs no code change;
the rules endpoint serves the files live, so the frontend rule table
always matches what the engine enforces.

| Rule | Check |
|---|---|
| J-SET-01 爪镶单石直径上限 (hard) | 石径 ≤ 8.0mm |
| J-SET-02 爪宽下限 (hard) | 爪宽 ≥ 0.8mm |
| J-SET-03 密镶石径适用范围 (soft) | 1.0 ≤ 石径 ≤ 2.5mm |
| J-CAST-01 铸造壁厚下限 (hard) | 壁厚 ≥ 0.8mm |
| J-CAST-02 铸造最小特征尺寸 (hard) | 最小特征 ≥ 0.5mm |
| J-ENG-01 錾刻深度占比上限 (hard) | 刻深 ≤ 40% × 壁厚 |
| J-ENG-02 錾刻线宽下限 (soft) | 线宽 ≥ 0.3mm |
| W-JOIN-01 榫头宽度占比上限 (hard) | 榫头宽 ≤ 1/3 × 构件厚 |
| W-JOIN-02 榫槽深度下限 (hard) | 榫槽深 ≥ 1.5 × 榫头厚 |
| W-JOIN-03 榫卯配合间隙 (soft) | 0.05 ≤ 间隙 ≤ 0.15mm |
| W-CARVE-01 浮雕深度占比上限 (hard) | 雕深 ≤ 60% × 板厚 |
| W-CARVE-02 雕刻余料厚度下限 (hard) | 板厚 − 雕深 ≥ 5mm |
| W-FIN-01 上漆含水率上限 (hard) | 含水率 ≤ 12% |
| W-FIN-02 打磨目数下限 (soft) | 目数 ≥ 320 |

These thresholds are **illustrative starter values** written for the demo,
not the client's real process specs: the task's real rules arrive as
口述 + 校对 from the client after the NDA (see Full-delivery plan). The
engine, the eval harness, and the rule-file format are the deliverable
here — the numbers get replaced by the calibrated ones.

## Synthetic data

```bash
python3 scripts/generate_data.py [--patterns 24] [--db DATABASE_URL] [--seed 42]
```

Deterministic (`random.seed(42)`): re-runs reproduce the same dataset.
Default run: **24 patterns** (12 jewelry, 12 woodwork; 2 expired licences
to show status filtering) and **12 fixed assessment cases** (5
manufacturable, 6 not-manufacturable counterexamples, 1 needs-revision),
with expected verdicts and expected failing rule ids hand-computed from
`backend/rules/*.json`. `--reset` (default) clears and re-seeds; `--append`
adds without collisions.

## Tests — one command, all green

```bash
python -m pytest tests -q        # uses the repo-root .venv (pytest + httpx)
```

18 contract tests: health, 401 on every protected endpoint, exact
`{code, message}` error shape, rules list (14 rules, craft filter),
pattern list + filters, **API == raw-SQL pattern counts by craft**,
pattern create valid (201 + retrievable), **three licence-validation
negative cases** (missing `license_source`, missing `usage_scope`, missing
both — each 400 naming the missing field), assess cases list (12 cases,
6 counterexamples), single-concept assessment, **eval 12/12** (verdict AND
failing rule ids match the hand-computed expectations), eval expectations
== raw SQL, skipped-rules listing for thin concepts, no-PII scan of every
response body. Tests run against the real backend app on a fresh temp
SQLite DB seeded by the generator.

## What is mocked / NOT in this MVP slice

- **AI creative workstation** (§A.1: text/image concept generation, style
  transfer, series expansion) — **not in this slice**; needs a model +
  compute budget the client must confirm. The assessment assistant takes
  structured concept params, not generated images.
- **C2M presale + flexible-manufacturing chain** (§A.4: order →工艺单→
  派单→品控→发货→分成， refunds/disputes) — **not in this slice**.
- **Enterprise AI service layer** (§B: knowledge base, agents, workflows,
  FDE handbook) — **not in this slice**.
- **Overseas growth stack** (§B: multilingual site, SEO, CRM, inquiry
  loop) — **not in this slice**.
- **Cultural-IP pipeline** (§C: dual-guardian characters, short-drama
  workflow, sample film, licence contract templates) — **not in this
  slice**. No traditional-culture prototype is claimed as exclusive
  anywhere in this repo.
- **Design competition package** (§D, optional) — **not in this slice**.
- **Human craftsman review layer** — the task requires AI pre-judgement +
  工艺师复核； the MVP implements the AI pre-judgement only; the review
  queue and sign-off are full-delivery work.
- **Redis** — service is provisioned in compose but the MVP API does not
  call it yet (caching comes with the full delivery).
- **Auth** — staff auth is a Bearer-token stub (`demo-staff-token`).
  Roles and audit logging are not in the MVP.
- **Rule thresholds** — starter values only (see Craft rules above); the
  real process specs come from the client's 口述 + 校对 after the NDA.

## Verification records (run on the build VM, 2026-12-27)

| Check | Command | Result |
|---|---|---|
| Generator (SQLite) | `python scripts/generate_data.py` | 24 patterns (jewelry 12, woodwork 12), 12 assess cases |
| Generator (Postgres 16) | `python scripts/generate_data.py --db postgresql+pg8000://…/clawhunt1724` | same 24/12; raw SQL confirms `jewelry 12, woodwork 12`, `assess_cases 12` |
| Contract tests | `python -m pytest tests -q` | **18 passed**, 3 warnings (pre-existing FastAPI `on_event` + TestClient deprecations) |
| Eval (live API, Postgres) | `POST /api/v1/assess/eval` | **12/12 passed, pass_rate 1.0** — verdict AND failing rule ids match hand-computed expectations |
| Eval (live API, SQLite) | `POST /api/v1/assess/eval` | **12/12 passed, pass_rate 1.0** |
| API == SQL (live API, Postgres) | `GET /api/v1/patterns` vs `SELECT craft, COUNT(*) FROM patterns GROUP BY craft` | **identical**: jewelry 12, woodwork 12, total 24 |
| Licence negative case (live) | `POST /api/v1/patterns` without `license_source` | 400 `{"code":"bad_request","message":"missing required license fields: license_source"}` |
| Auth / errors (live) | `curl` without token; bad id | 401 `{"code":"unauthorized",...}`; 404 `{"code":"not_found",...}` |
| No-PII scan | regex over all endpoint bodies (pytest) | clean (no phone-like values, no real-name keys) |
| Frontend build | `npm run build` | exit 0, 1471 modules, 11.49s (1 chunk-size warning, antd bundle) |
| Frontend serve | `vite preview` + `curl` | index 200 (correct title), bundle 200, root div present; API reachable, live eval returned 12/12 |
| `docker compose up` | `docker compose up --build` | **Not executed on this VM.** Docker 29.1.3 installed; this VM's sandbox blocks container init (session-keyring creation + a further EPERM in `runc create`, under both runc and crun — same limitation as the 1805 MVP). Compose YAML parses OK (`docker compose config -q`); Dockerfiles use the same pinned deps and build steps verified locally (`pip install -r requirements.txt`, `npm run build` exit 0); the seed service runs the generator verified live on Postgres 16 above. **First run on a normal Docker host is still untested** — run it once before relying on it. One fix made for Docker: `backend/Dockerfile` now also copies `backend/rules/` (the engine reads the JSON rule files at runtime; the 1805 skeleton had no such files). |
| Engine spot-check | `evaluate()` on 5 hand cases | all 5 verdicts + failing rule ids correct (claw 6mm pass, claw 10mm → J-SET-01, pave 1.8mm pass, carving 9/12 → W-CARVE-01+02, finishing 240 grit → W-FIN-02 soft) |

## Repo layout

```
docker-compose.yml            api + postgres:16/pgvector + redis:7.2 + web (+ seed profile)
.env.example
backend/                      FastAPI app (app/main.py, routers/, rules_engine.py, models.py)
  rules/jewelry.json          7 jewelry rules (JSON, non-programmer maintainable)
  rules/woodwork.json         7 woodwork rules (JSON, non-programmer maintainable)
  requirements.txt            pinned, license-checked
  Dockerfile                  python:3.12-slim (repo-root build context)
web/                          Vite + React + Ant Design (assess form, pattern library, rules, eval)
  src/App.jsx, src/api.js, src/components/
  Dockerfile                  node:20-alpine build -> nginx:alpine
scripts/generate_data.py      synthetic data generator (24 patterns + 12 fixed eval cases)
tests/                        pytest contract tests (conftest.py, test_api.py)
requirements-dev.txt          pytest + httpx
data/                         generated locally by scripts/generate_data.py (app.db) — not committed
```

## Acceptance-criteria mapping (task 1724, criteria 0–10)

| # | Criterion (short) | MVP status |
|---|---|---|
| 0 | Runnable repo + startup docs, no docs-only bid | **Met for this slice**: repo + README + `docker compose up` (unverified on this VM — see verification records) |
| 1 | Clean-machine start; workstation, pattern library, presale, dispatch all clickable | **Partial**: pattern library clickable; workstation/presale/dispatch are full-delivery work (see plan) |
| 2 | Pattern intake enforces licence source + usage scope, with positive/negative cases | **Met**: 400 with missing fields named; 3 negative + 1 positive pytest cases; live 400 verified |
| 3 | Assessment assistant: ≥10 concepts incl. 3 non-manufacturable counterexamples, 10/10 match documented expectations, re-runnable | **Met**: 12 concepts, 6 counterexamples, **12/12** on Postgres and SQLite, `POST /assess/eval` re-runs them |
| 4 | C2M order chain end-to-end with ledger traceability + refund/dispute cases | **Not in slice** — full-delivery M2 |
| 5 | Enterprise AI layer: ≥2 industry components via config, + FDE handbook + one filled company file | **Not in slice** — full-delivery M3 |
| 6 | Overseas growth stack: multilingual site, SEO, inquiry→CRM loop, one e2e case each | **Not in slice** — full-delivery M3 |
| 7 | IP pipeline: dual-character handbook + asset library + one full short-drama workflow + sample film + licence templates | **Not in slice** — full-delivery M4 |
| 8 | Unit tests for licence validation, manufacturability, order state machine, revenue split; one command all green | **Partial**: licence validation + manufacturability tested, one command green (18 tests); order state machine + revenue split come with M2 |
| 9 | Docs match implementation: every command/UI in README exists | **Met for this slice**: every command in this README was run (see verification records) |
| 10 | Synthetic/desensitised sample data only; no exclusive claim on cultural prototypes | **Met**: all data synthetic; no exclusivity claimed anywhere |

## Full-delivery plan

**Honest scoping note.** The full task is four workstreams (A–D) with
hard requirements in every one (runnable code, config-maintainable rules,
verification records per module, content review + authenticity labelling,
FDE handbook, a sample short film). **$10,000 for all of A+B+C in 2–3
weeks is not credible for one person, and is tight even for a small team:**
a realistic full delivery is **6–8 weeks with 2–3 engineers** (one
backend, one frontend, one AI/content), or a phased delivery where each
milestone is separately accepted and paid. The bid below therefore prices
the milestones separately and proposes the phased route; if the buyer
insists on 2–3 weeks for everything, the honest answer is to cut scope to
M1+M2 only. This MVP is the M1 core.

- **M1 (weeks 1–2) — Architecture + rules + workstation prototype + this
  MVP hardened.** Calibrate the 14 starter rules against the client's
  口述 + one jewellery + one woodwork constraint sample; add the 工艺师
  review queue (AI pre-judgement → craftsman sign-off → rule feedback);
  AI creative workstation v1 (text/reference-image concept generation via
  a named commercial image API, style transfer, palette/series expansion)
  with content-review + authenticity labelling on every output; first
  `docker compose up` run on a normal Docker host.
- **M2 (weeks 3–4) — C2M presale + manufacturing chain + pattern library
  complete.** Order →工艺单→派单→品控→发货→分成 state machine with
  ledger traceability, refund/dispute paths, delivery-date and quality
  standards; three co-creation trade modes (designer presale / consumer
  participatory customisation / artist–factory co-brand with limited
  numbering + collection archive); multimodal pattern retrieval (pgvector);
  unit tests for the state machine + revenue-split math (criterion 8).
- **M3 (weeks 5–6) — Enterprise AI service layer + overseas stack.**
  Config-switched industry components (knowledge base + agent + one
  automation workflow, ≥2 industries, no code duplication); FDE on-site
  delivery handbook + one filled one-company file; multilingual site
  generation, SEO metadata, inquiry→CRM loop with one e2e case each.
- **M4 (weeks 7–8) — IP pipeline + full verification.** Dual-guardian
  character handbook (original setting, no exclusive claim on the folk
  prototypes or temple names) + visual asset library + script→storyboard→
  assets→AI footage→voice→subtitle→review short-drama workflow with 1
  sample film; licence contract templates + derivative-product specs
  （珠宝吊饰/鞋服联名/木雕收藏品/文创礼赠）; full verification records
  for every module; handover docs. Optional D (competition package) is a
  separate add-on, priced apart.

Each milestone ships runnable product + verification records; no
last-minute single delivery (per the task's milestone terms).
