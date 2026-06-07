# CivitasOne Suite — Execution Plan

**Status:** Binding execution plan
**Owner:** Programme lead
**Companion docs:** `MASTER_BUILD_BRIEF.md` (what to build), this doc (how to build it, in what order, with what tools)

---

## 0. Why this plan

The scaffold proves the structure. This plan answers:

1. **How does design get produced and shipped?** — Figma Make pipeline
2. **How is code actually written at speed?** — Claude Code prompt system + agent rules
3. **What is built in what order?** — 12 sprints × 2 weeks = 24-week MVP roadmap
4. **How do we know it is enterprise-grade at each step?** — Gates per sprint

Every decision here is bound to a volume from `product_prompts/vol_1` through `vol_15` and to `MASTER_BUILD_BRIEF.md`.

---

## 1. Execution model — three parallel tracks

We run three tracks in lockstep, one sprint behind each other so design feeds code feeds QA.

```
Sprint N         Sprint N+1        Sprint N+2
─────────────    ──────────────    ──────────────
[Design]    ──►  [Build]       ──► [Harden + QA]
Figma Make       Claude Code        Test, audit, release
```

| Track | Owner | Tools | Output per sprint |
|---|---|---|---|
| Design | Product designer + 1 reviewer | Figma Make, Figma Library, design tokens repo | Approved screens + Storybook entries + token diff |
| Build | Engineering (one squad per service group) | Claude Code, VS Code Copilot, GitHub | Merged PRs against `main` behind feature flag |
| Harden | QA + SRE + security | Playwright, k6, Semgrep, Trivy, OWASP ZAP | Sprint exit report, readiness score delta |

---

## 2. Design track — Figma Make pipeline

### 2.1 Why Figma Make and not "draw screens manually"

Figma Make is Figma's AI-assisted product design surface. It can:

- Generate functional, interactive prototype screens from a written brief
- Produce code-ready components that line up with a design token system
- Iterate on layouts with prompts (not by dragging rectangles)
- Export to React-style code that maps cleanly to a Next.js + Tailwind app

For a 19-service, multi-edition suite like CivitasOne, hand-drawing every flow is the schedule killer. Figma Make compresses screen production by ~4×, **provided** every output is constrained by:

- A locked design token set (colors, type, spacing, radius, shadow) — owned by `theme-service`
- A locked component library (buttons, fields, tables, drawers, dialogs, empty states, error states, loading states)
- Accessibility rules (WCAG 2.2 AA per Vol 7, contrast ratios, focus order, keyboard nav)
- Tenant theming rules (Vol 7 — theme tokens are runtime, not baked)

### 2.2 Design token system (foundation — must exist before any Figma Make run)

Token categories (single source of truth, generated from JSON in `packages/ui-kit/tokens/`):

| Category | Examples |
|---|---|
| Color — semantic | `surface.canvas`, `surface.raised`, `text.primary`, `text.muted`, `border.subtle`, `intent.success`, `intent.warning`, `intent.danger`, `intent.info`, `intent.primary` |
| Color — brand | `brand.primary`, `brand.secondary`, `brand.accent` (tenant-overridable per Vol 7) |
| Typography | `font.sans`, `font.mono`, `text.display`, `text.h1..h4`, `text.body`, `text.body-sm`, `text.caption`, `text.code` |
| Spacing | `space.1..16` (4px scale) |
| Radius | `radius.sm`, `radius.md`, `radius.lg`, `radius.pill` |
| Shadow | `shadow.sm`, `shadow.md`, `shadow.lg`, `shadow.focus` |
| Motion | `motion.fast` (120ms), `motion.base` (200ms), `motion.slow` (320ms) |
| Density | `density.compact`, `density.comfortable` (Govt vs SMB default) |

Tokens flow:

```
packages/ui-kit/tokens/*.json
        │
        ├──► Figma Variables (synced via Figma Tokens plugin)
        └──► Tailwind config (generated at build time)
```

### 2.3 Component library — what must exist before screen design

These ship in `packages/ui-kit` and mirror in Figma. Built once, referenced everywhere.

**Atoms:** Button, IconButton, Input, Textarea, Select, Combobox, Checkbox, Radio, Switch, Slider, DatePicker, TimePicker, NumberInput, FileUpload, Badge, Chip, Avatar, Tag, Tooltip, Skeleton

**Molecules:** FormField (label + input + help + error), SearchBar, FilterBar, Pagination, Breadcrumb, Tabs, Stepper, Toast, Banner, EmptyState, ErrorState, LoadingState

**Organisms:** DataTable (sortable, filterable, paginated, density-aware), DetailDrawer, Dialog/Modal, ConfirmDialog, ListPage shell, DetailPage shell, FormPage shell, DashboardCard, KPIWidget, ChartWrapper, ApprovalCard, AuditTrailViewer, ActivityFeed

**Templates:** AppShell (sidebar + topbar + content), AuthShell (centered card), InstallerShell (wizard), ReportShell, PublicSiteShell

**States every component must have:** default, hover, focus, active, disabled, loading, error, success, empty, RTL, dark mode

### 2.4 Figma Make workflow per screen

```
1. Designer opens issue with screen brief
   (purpose, primary actor role, data model link, success criteria)

2. Designer drafts Figma Make prompt using the standard prompt template (§2.5)

3. Figma Make generates v1 → designer iterates with refinement prompts

4. Designer constrains output to ui-kit components + tokens (manual swap pass)

5. Reviewer checks: token compliance, a11y, RTL, dark mode, empty/error states

6. Approved screen exported as:
     - PNG/PDF for spec doc
     - React/JSX scaffold for engineering reference
     - Figma frame link in the GitHub issue

7. Engineering picks up screen in following sprint with the same issue
```

### 2.5 Standard Figma Make prompt template

Every screen design must use this template. No freeform prompts allowed.

```
PRODUCT: CivitasOne Suite
EDITION: [Small Office | PSU | Govt Department]
ROLE: [the primary actor role from Vol 1 role matrix]
MODULE: [Finance | Procurement | HRMS | CRM | Helpdesk | Audit | Install | ...]
SCREEN PURPOSE: [one sentence]
DATA MODEL: [link to schema or list key entities + fields]
PRIMARY ACTIONS: [up to 3 — e.g. Approve, Reject, Reassign]
SECONDARY ACTIONS: [optional, max 5]
EMPTY STATE: [what to show when no data]
ERROR STATE: [what to show on API failure]
LOADING STATE: [skeleton | spinner | progressive]

CONSTRAINTS:
- Use ONLY components from CivitasOne UI Kit (link)
- Use ONLY tokens from CivitasOne Design Tokens (link)
- Density: comfortable (default) — show compact toggle if list view
- A11y: WCAG 2.2 AA — every interactive element keyboard-reachable
- Dark mode + RTL must work without layout breakage
- Mobile breakpoint at 768px — responsive collapse to single column
- Tenant brand color must override `brand.primary` token at runtime

OUT OF SCOPE:
- Custom illustrations (use ui-kit empty-state slot)
- Decorative animation beyond motion tokens
- Any color outside the token set
```

### 2.6 Figma deliverable per sprint

Each sprint must publish:

1. **Sprint design board** in Figma with all approved screens for the sprint
2. **Token diff** — any new or changed tokens (PR against `packages/ui-kit/tokens/`)
3. **Component diff** — any new ui-kit components (PR against `packages/ui-kit/src/`)
4. **Accessibility report** — contrast, focus order, screen-reader notes per screen
5. **Edition matrix** — which screens apply to which edition (Small Office / PSU / Govt)

---

## 3. Build track — Claude Code prompt system

### 3.1 Why a prompt system, not ad-hoc requests

A 19-service, multi-track build will collapse into inconsistency if developers prompt Claude Code freeform. Every prompt must enforce the same rules from `MASTER_BUILD_BRIEF.md` so the output is mergeable on the first or second pass.

We use three kinds of prompts:

| Type | When | Stored in |
|---|---|---|
| **Workflow prompts** | Per task type (build endpoint, build screen, write migration, write test, do code review) | `.claude/prompts/` |
| **Skill prompts** | Per domain (finance double-entry, procurement workflows, RBAC rules) | `.claude/skills/` |
| **Guardrail rules** | Always-on house rules (no cross-service joins, table prefixes, audit on every mutation) | `.claude/AGENTS.md` + `CLAUDE.md` |

### 3.2 Repo-level always-on rules — `CLAUDE.md`

Every Claude Code session reads `CLAUDE.md` automatically. It contains:

```
# CivitasOne Suite — Coding Rules (always enforced)

ARCHITECTURE
- Greenfield only. No Frappe/Python references in code.
- One service owns one prefix. Never write a SQL JOIN across prefixes.
- All cross-service reads go through HTTP APIs.
- All cross-service writes go through the queue (services/queue-service).

STACK
- Backend: Node 20+, Fastify, Drizzle ORM, TypeScript strict
- Web: Next.js 14 App Router, React 18, Tailwind, ui-kit components only
- Mobile: Flutter 3.22+, Riverpod, go_router, Dio
- DB: PostgreSQL 16. No ORM-bypass raw SQL except in migrations.

SECURITY (Vol 4, Vol 5)
- Every endpoint authenticated unless explicitly public.
- Every mutation emits an audit event via @civitasone/events.
- Every input validated with zod at the route boundary.
- No secrets in code. Use process.env + Vault/Secrets Manager.

DATA (Vol 3)
- Every entity has: id, tenantId, createdAt, updatedAt, createdBy, updatedBy, version
- All timestamps stored UTC, displayed in tenant locale.
- All money stored as bigint minor units + ISO currency code.

OBSERVABILITY
- Every request has correlationId. Propagate to downstream calls + events.
- Every service exposes /health and /metrics.

TESTING
- Unit: vitest. Integration: vitest + supertest. E2E: Playwright.
- No PR merged without tests covering the happy path + at least one failure path.

FORBIDDEN
- console.log in production code (use server.log)
- any-typed exports
- direct DB access from web or mobile (always through service API)
- mutation in a GET handler
- cross-tenant data access without an explicit support-mode break-glass flag
```

### 3.3 Standard workflow prompts (the 8 we use most)

Stored as files at `.claude/prompts/<name>.md`. Each one is a complete, repeatable prompt with placeholders.

**1. `build-endpoint.md`** — adds a new Fastify route to an existing service
```
Add endpoint to {service}: {METHOD} {PATH}
Purpose: {one sentence}
Inputs (zod schema): {fields with types and validation}
Auth: required roles = {roles}
Mutation: yes/no — if yes, emit audit event with action={action}, resourceType={type}
Persistence: writes to {service_prefix}_{table}. Idempotency key required.
Response: {success shape}. Errors must use ApiError envelope.
Tests: vitest covering 200, 400 validation, 401 unauth, 403 forbidden, 409 duplicate.
```

**2. `build-screen.md`** — implements an approved Figma Make screen
```
Implement screen: {screen name} at route {next route}
Figma frame: {link}
Uses components: {list from ui-kit}
Server actions called: {list of service endpoints}
Empty state: {component slot}
Error state: {component slot}
Loading state: {skeleton variant}
Tests: Playwright covering happy path + error path + a11y axe check.
```

**3. `write-migration.md`** — generates a Drizzle migration
```
Service: {service}
Table: {prefix}_{name}
Purpose: {what it stores}
Columns: {list with types, nullable, defaults, unique, fk}
Indexes: {list}
Tenant scoped: yes (every row has tenant_id)
Audit columns: yes (createdAt, updatedAt, createdBy, updatedBy, version)
```

**4. `write-event-handler.md`** — adds a queue consumer
```
Service: {service}
Consumes event: {eventType from @civitasone/events}
Action on receive: {description}
Idempotency: deduplicate on {key}
Retry policy: {max attempts}, DLQ on final failure.
Tests: vitest covering successful consume, retry, DLQ path.
```

**5. `write-rbac-rule.md`** — adds permission to policy-service
```
Permission key: {service}.{resource}.{action}
Allowed roles: {list}
Conditions: {tenant scope, owner-only, status checks}
Cached: yes (Redis, 60s TTL)
Tests: vitest covering allow, deny, condition match, condition miss.
```

**6. `write-installer-step.md`** — adds a bootstrap wizard step
```
Step: {step name}
Stage: {Vol 11 stage 1..10}
Inputs: {form fields}
Validation: {checks performed, e.g. DB connect test, S3 upload test}
Failure remediation: {clear text shown on failure}
Updates readiness score: yes — contribution = {points}
Tests: vitest covering pass + fail + remediation surfaces correctly.
```

**7. `code-review.md`** — Claude reviews a PR
```
Review the diff for:
1. Cross-service DB joins — reject if found
2. Missing tenantId scoping on queries
3. Missing audit events on mutations
4. Missing input validation
5. Missing tests
6. Forbidden patterns from CLAUDE.md
Output: structured review with file:line refs and severity.
```

**8. `release-gate.md`** — final pre-merge check
```
For the sprint's merged PRs, produce:
- Schema diff per service
- New endpoints + auth requirements
- New events emitted + consumed
- Test coverage delta
- Bundle size delta (web)
- Readiness score delta
Block release if any blocker per Vol 6 release exit criteria.
```

### 3.4 Skill prompts — `.claude/skills/`

Long-form domain knowledge. Used when a workflow prompt needs deeper context.

| Skill | Covers |
|---|---|
| `finance-double-entry.md` | GL posting rules, debit/credit invariants, fiscal year, period close |
| `procurement-workflows.md` | RFQ → PO → GRN → invoice three-way match |
| `rbac-policy-language.md` | How to express conditions in policy-service rules |
| `audit-event-spec.md` | What every audit event must contain, retention rules |
| `multi-tenant-isolation.md` | tenantId scoping, support-mode break-glass, cross-tenant forbidden patterns |
| `installer-readiness-score.md` | Vol 11 scoring rubric (target ≥ 85/100) |
| `queue-message-design.md` | Idempotency, schema versioning, retry/DLQ patterns |
| `accessibility-wcag-22.md` | WCAG 2.2 AA checks the codebase must pass |
| `localisation-i18n.md` | Bidi support, ICU message format, locale-aware dates/money |

### 3.5 Per-developer day-to-day flow

```
1. Pick a sprint issue from GitHub Projects board
2. Open the corresponding workflow prompt file (e.g. build-endpoint.md)
3. Fill the placeholders with issue details
4. Run Claude Code with that prompt — it produces the diff
5. Run tests locally — fix anything red
6. Open PR — Claude code-review prompt runs as PR check
7. Human review — squad lead signs off
8. Merge to main behind feature flag
9. Demo at sprint end
```

### 3.6 GitHub Actions wiring

- `.github/workflows/ci.yml` — lint, typecheck, unit + integration tests per affected service (Turborepo filtered)
- `.github/workflows/e2e.yml` — Playwright on web, integration suite on services
- `.github/workflows/security.yml` — Semgrep, Trivy, npm audit, OSV scan
- `.github/workflows/claude-review.yml` — runs `code-review.md` on every PR
- `.github/workflows/release-gate.yml` — runs `release-gate.md` at sprint end

---

## 4. Sprint roadmap — 12 sprints, 24 weeks to MVP

Each sprint is 2 weeks. Each ends with a demo and a readiness score update.

### Phase A — Foundation (Sprints 1–3)

**Sprint 1 — Platform shell**
- Design: AppShell, AuthShell, login, dashboard empty state, install wizard stages 1–3
- Build: `ui-kit` atoms + molecules, identity-service (login/refresh/logout/MFA), tenant-service (create/get/status), audit-service (consume from queue), queue-service (RabbitMQ adapter), install-service (stages 1–3)
- Exit: a person can install the platform, create a tenant, log in, see an empty dashboard

**Sprint 2 — RBAC + policy + theme**
- Design: tenant-admin home, role manager, theme manager, plugin manager (list only)
- Build: policy-service (RBAC + feature flags), theme-service (token override per tenant), plugin-service (registry list + manifest validation)
- Exit: roles editable, theme tokens overridable per tenant, plugin manifests can be uploaded and validated

**Sprint 3 — Installer completion + readiness score**
- Design: install wizard stages 4–10, readiness score screen, public site landing
- Build: install-service (stages 4–10 + adapter validations + Enterprise Readiness Score), public site shell
- Exit: full installer runs green on AWS + on-prem reference, readiness score ≥ 85 on reference deploy

### Phase B — Core financial backbone (Sprints 4–6)

**Sprint 4 — Finance core**
- Design: chart of accounts, journal entry, GL viewer, fiscal year setup
- Build: finance-service (COA, journal entries, GL posting with double-entry invariants, fiscal year)
- Exit: a clerk can post a balanced journal, GL viewer shows it, period close blocks edits

**Sprint 5 — Budgets + payments**
- Design: budget setup, budget consumption viewer, payment request, payment approval
- Build: finance-service (budgets, budget check on commit, payment requests with approval workflow)
- Exit: a budget breach blocks a payment with a clear error, approver sees pending queue

**Sprint 6 — Procurement core**
- Design: vendor master, purchase request, RFQ, PO, GRN
- Build: procurement-service (vendor, PR → RFQ → PO → GRN three-way match)
- Exit: a PO can flow end-to-end with finance commitment posted

### Phase C — Workforce + operations (Sprints 7–9)

**Sprint 7 — HRMS core**
- Design: employee master, leave application, leave approval, attendance
- Build: hrms-service (employee, leave, attendance)
- Exit: leave flow runs end-to-end, attendance posted

**Sprint 8 — Inventory + assets**
- Design: item master, warehouse, stock movement, fixed asset register, depreciation schedule
- Build: inventory-service (item, warehouse, stock ledger, transfers), asset-service (register, depreciation)
- Exit: stock ledger balances, asset depreciation posts to GL

**Sprint 9 — Projects + timesheets**
- Design: project board, task list, timesheet entry, milestone tracker
- Build: project-service (project, task, milestone, timesheet → finance integration)
- Exit: timesheet drives invoicing for project edition

### Phase D — Citizen / customer surfaces (Sprints 10–11)

**Sprint 10 — CRM + Helpdesk**
- Design: lead list, deal pipeline, ticket list, ticket detail with SLA, CSAT
- Build: crm-service (lead, contact, org, deal pipeline), helpdesk-service (ticket, SLA, CSAT)
- Exit: a citizen can raise a ticket from public site, SLA breach triggers notification

**Sprint 11 — Reports + notifications + mobile**
- Design: report center, dashboard builder, mobile approval inbox, mobile MIS
- Build: report-service (saved reports + scheduled exports), notification-service (email/SMS/push), mobile (approval inbox + MIS live)
- Exit: a Govt secretary can approve from phone, scheduled MIS lands in inbox at 8am

### Phase E — Hardening + GA (Sprint 12)

**Sprint 12 — Performance, security, accessibility, release**
- Design: error pages, empty states pass, dark mode QA, RTL QA
- Build: k6 load to 1,000 TPS / 10M users (Vol 13 target), ZAP scan clean, axe a11y clean, Semgrep clean, full DR drill, runbooks complete
- Exit: GA candidate signed off against Vol 6 release exit criteria, readiness score ≥ 90

---

## 5. Sprint exit gates — every sprint must pass

A sprint is not done unless ALL of these pass:

| Gate | Owner | Check |
|---|---|---|
| Design tokens compliant | Design reviewer | All new screens use only kit tokens, no hex literals |
| Component reuse | Design reviewer | No new one-off components without kit promotion plan |
| A11y (WCAG 2.2 AA) | QA | axe-core + manual screen-reader sweep on new screens |
| Tests | Squad lead | ≥ 80% line coverage on changed code, happy + at least one failure path |
| Cross-service rule | Claude code-review | Zero cross-prefix joins, zero direct cross-tenant access |
| Audit coverage | Squad lead | Every new mutation emits an audit event |
| Security scan | SRE | Semgrep + npm audit + Trivy zero high/critical |
| Performance | SRE | p95 latency under SLO for affected endpoints (Vol 13) |
| Docs | Tech writer | API docs auto-published, runbook updated for new ops surface |
| Readiness score | SRE | Score did not regress; ideally increased |

---

## 6. Edition-specific delivery

| Sprint | Small Office | PSU | Govt Department |
|---|---|---|---|
| 1–3 | ✅ All foundation | ✅ All foundation | ✅ All foundation |
| 4–6 | ✅ Finance + procurement | ✅ Finance + procurement | ✅ Finance + procurement |
| 7 | ✅ HRMS lite | ✅ HRMS full | ✅ HRMS full + payroll |
| 8 | Optional inventory | ✅ Inventory + assets | ✅ Inventory + assets |
| 9 | Optional projects | ✅ Projects | ✅ Projects + works contracts |
| 10 | ✅ CRM + helpdesk | ✅ CRM + helpdesk | ✅ Helpdesk (citizen grievance) |
| 11 | ✅ Reports + mobile | ✅ Reports + mobile | ✅ Reports + mobile + MIS to secretariat |
| 12 | ✅ GA | ✅ GA | ✅ GA |

Edition packaging is a **theme + entitlement bundle** at install time. The codebase is one — no per-edition forks.

---

## 7. Team shape (target for full velocity)

| Function | Headcount | Notes |
|---|---|---|
| Product lead | 1 | Owns roadmap, edition matrix |
| Designers | 2 | Lead + reviewer. Drive Figma Make output |
| Backend engineers | 6 | 3 squads of 2, each squad owns 6–7 services |
| Web engineers | 3 | Own Next.js app + ui-kit |
| Mobile engineer | 1 | Owns Flutter app |
| QA engineer | 2 | One full-stack QA, one a11y + security focus |
| SRE | 2 | One AWS, one on-prem/K8s |
| Tech writer | 1 | Docs + runbooks + change log |
| Programme lead | 1 | Drives sprint cadence + gates |

**Minimum viable team to start Sprint 1:** product lead, 1 designer, 2 backend, 1 web, 1 QA, 1 SRE = 7 people.

---

## 8. What to do this week (immediate)

1. Stand up the design tokens repo and seed `packages/ui-kit/tokens/` with the categories in §2.2
2. Create the Figma project + variables synced to the tokens repo
3. Create `.claude/` with `CLAUDE.md`, the 8 workflow prompts, and the 9 skill prompts
4. Create `.github/workflows/` with the 5 pipelines from §3.6
5. Open Sprint 1 issues against the scaffold at `/Users/debabratanayak_1/Documents/civitasone-suite`
6. Kick off Sprint 1 with the team — first demo in 2 weeks

---

## 9. Reference index

- `MASTER_BUILD_BRIEF.md` — binding what-to-build spec
- `product_prompts/vol_1` to `vol_15` — governing standards
- `civitasone-suite/` — the scaffold (root config, packages, services, apps, infra)
- `.claude/` — to be created — prompts and skills
- Figma project — to be created — design source of truth
