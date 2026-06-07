# CivitasOne Suite — Architecture (Execution + Cloud + Microservice + Service)

**Status:** Binding architecture reference.
**Companion docs:** `MASTER_BUILD_BRIEF.md` (what), `EXECUTION_PLAN.md` (how & when), `product_prompts/volume_03_system_design_specification.md` (system design baseline).

> **Inviolable rule:** No microservice may read or write another service's database directly. All cross-service interaction MUST be one of:
> 1. **Synchronous request/response** — internal HTTP/REST API on the owning service.
> 2. **Asynchronous domain event / job** — through the platform queue/event bus (`queue-service` adapter over SQS / Kafka / RabbitMQ).
>
> SQL JOINs across service prefixes are **forbidden**. Shared FKs across services are **forbidden**. Read models for cross-domain views must be materialized via events into `report-service`.

---

## 1. Execution Plan (condensed)

12 sprints × 2 weeks → MVP GA. Three parallel tracks run one sprint apart: **Design (Figma Make) → Build (Claude Code + Copilot) → Harden (QA + SRE + Security)**.

| Phase | Sprints | Outcome |
|---|---|---|
| A. Foundation | 1–3 | Monorepo, `ui-kit`, identity, tenant, audit, policy, theme, queue, install wizard (full), Readiness Score ≥ 85 on reference deploy |
| B. Finance backbone | 4–6 | finance-service (GL, budgets, payments), procurement-service (PR→RFQ→PO→GRN three-way match) |
| C. Workforce + Ops | 7–9 | hrms-service, inventory-service, asset-service, project-service |
| D. Citizen surfaces | 10–11 | crm-service, helpdesk-service, report-service, notification-service, Flutter mobile |
| E. Hardening + GA | 12 | k6 1,000 TPS / 10M users, ZAP/Semgrep/axe clean, DR drill, Readiness Score ≥ 90 |

Sprint exit gates (must all pass): design tokens compliant · WCAG 2.2 AA · ≥80% test coverage · zero cross-prefix joins · audit on every mutation · Semgrep/Trivy/npm-audit clean · p95 within SLO · readiness score non-regressing.

Detail: [EXECUTION_PLAN.md](EXECUTION_PLAN.md)

---

## 2. Logical Architecture — 5 layers (Vol 3)

```mermaid
flowchart TB
  subgraph EXP["1. Experience layer"]
    WEB["Next.js Web (App Router)"]
    MOB["Flutter Mobile"]
    PUB["Public Website"]
    DEV["Developer Portal"]
    CLI["CLI / Installer UI"]
  end

  subgraph CP["2. Control plane"]
    GW["API Gateway (ALB/NGINX) + WAF"]
    BFF["BFF / Edge Composer (per app)"]
    AUTHZ["Tenant Context Resolver"]
  end

  subgraph DS["3. Domain services (each = own DB schema, own API, own events)"]
    direction LR
    IDN[identity] --- TNT[tenant] --- POL[policy] --- AUD[audit] --- INS[install]
    QUE[queue] --- NOT[notification] --- THM[theme] --- PLG[plugin] --- RPT[report]
    FIN[finance] --- PROC[procurement] --- INV[inventory] --- AST[asset] --- PRJ[project]
    HR[hrms] --- CRM[crm] --- HD[helpdesk] --- TEL[telephony]
  end

  subgraph BUS["Event Bus (queue-service adapter)"]
    EVT(("SQS / Kafka / RabbitMQ"))
  end

  subgraph IA["4. Infrastructure adapters"]
    DB[(PostgreSQL 16)]
    OBJ[(S3 / MinIO)]
    CACHE[(Redis)]
    SRCH[(Meilisearch/OpenSearch)]
    KMS[(Vault / Secrets Mgr)]
    CDN[(CloudFront / Cloudflare)]
    MAIL[(SMTP / SMS)]
  end

  subgraph OPS["5. Ops / Security plane"]
    OBS["Prometheus + Grafana + Loki + Tempo"]
    SIEM["SIEM / Audit Export"]
    BCK["Backups + DR Orchestrator"]
  end

  EXP --> GW --> BFF --> DS
  DS <--> EVT
  DS --> IA
  DS --> OBS
  AUD --> SIEM
```

---

## 3. Cloud Architecture — AWS reference (managed SaaS)

```mermaid
flowchart LR
  USR[Users] --> R53[Route 53]
  R53 --> CF[CloudFront + WAF + Shield]
  CF --> ALB[Application Load Balancer]
  ALB --> APIGW[API Gateway / Fastify edges]

  subgraph VPC["VPC (multi-AZ, private subnets for data)"]
    APIGW --> EKS{{"EKS / ECS Fargate cluster — one Deployment per service"}}
    EKS --> RDS[(RDS PostgreSQL Multi-AZ<br/>logical DB per service)]
    EKS --> EC[(ElastiCache Redis<br/>per-service keyspace prefix)]
    EKS --> MSK[(MSK / SQS / MQ — event bus)]
    EKS --> OSS[(OpenSearch Service)]
    EKS --> S3[(S3 buckets per data class)]
    EKS --> SM[(Secrets Manager + KMS)]
  end

  EKS --> CW[CloudWatch + X-Ray]
  S3 --> BCK[(Backup Vault + cross-region replica)]
```

**Self-hosted / on-prem equivalent**

```mermaid
flowchart LR
  USR2[Users] --> NGX[NGINX HA + ModSecurity]
  NGX --> K8S{{Kubernetes (kubeadm/Rancher) or VMs}}
  K8S --> PG[(PostgreSQL HA — Patroni)]
  K8S --> RD[(Redis Sentinel)]
  K8S --> KFK[(Kafka / RabbitMQ)]
  K8S --> MNO[(MinIO)]
  K8S --> MS[(Meilisearch)]
  K8S --> VLT[(HashiCorp Vault)]
  K8S --> PRM[Prometheus + Grafana + Loki + Tempo]
```

| Concern | AWS | On-prem |
|---|---|---|
| Ingress + WAF | CloudFront + ALB + AWS WAF | NGINX HA + ModSecurity |
| Compute | EKS or ECS Fargate | Kubernetes / VMs (Ansible) |
| Database | RDS PostgreSQL Multi-AZ | Patroni-managed PG HA |
| Cache | ElastiCache Redis | Redis Sentinel |
| Queue/Events | SQS + MSK (Kafka) | RabbitMQ or Kafka |
| Object store | S3 (versioned, lifecycle) | MinIO erasure-coded |
| Secrets/KMS | Secrets Manager + KMS | Vault |
| Search | OpenSearch | Meilisearch |
| Observability | CloudWatch + X-Ray | Prometheus + Loki + Tempo |
| IaC | Terraform | Ansible + Helm |

**Tenant isolation in storage** — single physical DB cluster, single logical DB **per service**, every row carries `tenant_id`, all queries scoped by middleware. Premium tenants may be promoted to dedicated DB instances via the install adapter without code changes.

---

## 4. Microservice Architecture — 19 services, hard boundaries

```mermaid
flowchart TB
  classDef plat fill:#dbeafe,stroke:#1d4ed8;
  classDef erp fill:#dcfce7,stroke:#15803d;
  classDef ws fill:#fef9c3,stroke:#a16207;
  classDef ext fill:#fce7f3,stroke:#be185d;

  subgraph "Platform (always-on)"
    IDN[identity]:::plat
    TNT[tenant]:::plat
    POL[policy]:::plat
    AUD[audit]:::plat
    INS[install]:::plat
    QUE[queue]:::plat
    NOT[notification]:::plat
    THM[theme]:::plat
    PLG[plugin]:::plat
    RPT[report]:::plat
  end

  subgraph "ERP core"
    FIN[finance]:::erp
    PROC[procurement]:::erp
    INV[inventory]:::erp
    AST[asset]:::erp
    PRJ[project]:::erp
  end

  subgraph "Workforce + Customer"
    HR[hrms]:::ws
    CRM[crm]:::ws
    HD[helpdesk]:::ws
    TEL[telephony]:::ext
  end
```

### Per-service ownership matrix

| Service | Table prefix | Owns (canonical) | Publishes (event topics) | Consumes |
|---|---|---|---|---|
| identity | `identity_` | users, sessions, MFA, service accounts | `identity.user.*`, `identity.session.*` | `tenant.created` |
| tenant | `tenant_` | tenants, org units, settings | `tenant.created/updated/suspended` | — |
| policy | `policy_` | RBAC + ABAC rules, bindings | `policy.binding.changed` | `identity.user.*` |
| audit | `audit_` | immutable event log, exports | — (sink) | `*.audited` from all services |
| install | `install_` | bootstrap runs, adapter configs, readiness score | `install.stage.completed` | — |
| queue | `queue_` | message metadata, DLQ catalogue | — (infrastructure) | — |
| notification | `notification_` | templates, deliveries | `notification.delivered/failed` | many: `*.notify` events |
| theme | `theme_` | tokens, revisions | `theme.published` | `tenant.created` |
| plugin | `plugin_` | registry, installs, permissions | `plugin.installed/enabled/disabled` | `tenant.created` |
| report | `report_` | snapshots, schedules, **read models** | `report.snapshot.ready` | events from all domain services |
| finance | `finance_` | COA, GL, budgets, payments | `finance.journal.posted`, `finance.budget.consumed`, `finance.payment.released` | `procurement.po.approved`, `hrms.payroll.posted`, `project.invoice.requested` |
| procurement | `procurement_` | PR, RFQ, PO, GRN, contracts | `procurement.pr.*`, `procurement.po.*`, `procurement.grn.posted` | `inventory.item.changed`, `finance.budget.checked` |
| inventory | `inventory_` | items, warehouses, stock ledger | `inventory.stock.moved`, `inventory.item.changed` | `procurement.grn.posted` |
| asset | `asset_` | register, depreciation, AMC | `asset.depreciation.posted` | `procurement.po.received` |
| project | `project_` | projects, tasks, milestones, timesheets | `project.invoice.requested`, `project.milestone.met` | `hrms.timesheet.approved` |
| hrms | `hrms_` | employees, leave, attendance, payroll | `hrms.payroll.posted`, `hrms.leave.approved`, `hrms.timesheet.approved` | `tenant.created` |
| crm | `crm_` | leads, contacts, deals | `crm.deal.won` | — |
| helpdesk | `helpdesk_` | tickets, SLA, agents, CSAT | `helpdesk.ticket.*`, `helpdesk.sla.breached` | `crm.contact.created` |
| telephony | `telephony_` | call logs, CTI sessions | `telephony.call.completed` | `helpdesk.ticket.opened` |

### Boundary enforcement (CI-checked)

1. **Static analysis** — Semgrep rule rejects any SQL/Drizzle query string referencing a table prefix outside the service's own.
2. **Schema separation** — each service uses its own PostgreSQL role; the role has `USAGE` only on its own schema. Cross-schema grants are denied at install time.
3. **No shared FKs** — cross-service references use opaque external IDs (`finance_journal.source_ref = "procurement_po:UUID"`) — never an FK constraint.
4. **Code review prompt** (`.claude/prompts/code-review.md`) — Claude reviews every PR for cross-prefix joins and rejects.
5. **Runtime guard** — each service's DB user lacks privileges to even SELECT outside its schema, so a violation fails immediately.

---

## 5. Service Architecture — internal anatomy (uniform across all 19)

Every service is the same shape so engineers move freely between them.

```mermaid
flowchart TB
  subgraph SVC["one microservice"]
    direction TB
    HTTP["Fastify HTTP (REST, zod-validated)"]
    GRPC["Internal RPC handlers (service-to-service)"]
    BUSIN["Domain layer (pure TS, no I/O)"]
    REPO["Repository layer (Drizzle ORM) — OWN SCHEMA ONLY"]
    EVTPUB["Event publisher (@civitasone/events)"]
    EVTSUB["Event consumer workers"]
    CACHE["Cache adapter (Redis, prefixed key: svc:tenant:resource:id)"]
    OBJ["Object store adapter"]
    OBS["Logger + Metrics + Tracer"]
    HC["/health, /metrics, /ready"]
  end

  HTTP --> BUSIN
  GRPC --> BUSIN
  BUSIN --> REPO
  BUSIN --> CACHE
  BUSIN --> EVTPUB
  EVTSUB --> BUSIN
  BUSIN --> OBJ
  BUSIN --> OBS
```

**Mandatory per service:**
- `src/routes/*.ts` — Fastify route plugins, all wrapped in `withTenantContext` + `withAuth(roles[])` + `withIdempotency`.
- `src/domain/*.ts` — pure functions, no DB/HTTP/queue references; unit-tested with vitest.
- `src/repo/*.ts` — Drizzle queries; **only** tables for this service.
- `src/events/publish.ts` — typed publishers; every mutation emits both a domain event and an audit event.
- `src/events/consume/*.ts` — handlers with idempotency dedupe (by `messageId` in Redis), retry with exponential backoff, DLQ on final failure.
- `src/cache/*.ts` — read-through pattern; invalidation on every successful write.
- `migrations/` — Drizzle migrations, prefixed tables only.
- `tests/` — vitest unit, vitest+supertest integration, contract tests against `@civitasone/contracts`.
- `Dockerfile`, `helm/`, `openapi.yaml`, `service.yaml` (ownership metadata).

**Standard endpoints every service exposes:**
- `GET /health` (liveness) · `GET /ready` (readiness incl. dep checks) · `GET /metrics` (Prometheus)
- `GET /openapi.json` (served by Fastify Swagger)
- All business endpoints under `/v1/{resource}` with cursor pagination + idempotency keys.

**Standard cross-cutting middleware order:** correlationId → traceId → tenantContext → auth → authz (policy check) → idempotency → zod validate → handler → audit publish → response envelope.

---

## 6. Event Bus & API Contracts

### Event envelope (always)
```json
{
  "id": "evt_01HV…",
  "type": "procurement.po.approved",
  "version": 1,
  "occurredAt": "2026-05-23T08:21:09.412Z",
  "tenantId": "tnt_…",
  "actorId": "usr_…",
  "correlationId": "cor_…",
  "causationId": "evt_…",
  "payload": { /* schema versioned in @civitasone/events */ }
}
```

### API error envelope (always)
```json
{ "code": "VALIDATION_FAILED", "message": "…", "detail": "…", "correlationId": "cor_…", "retryable": false, "fieldErrors": [{"field": "amount", "code": "min", "message": "must be > 0"}] }
```

### Communication-pattern decision matrix

| Need | Pattern | Channel |
|---|---|---|
| Single-record read for a UI page | Sync API on owning service | REST `/v1/{resource}/{id}` |
| Cross-service aggregation for a page | BFF in the web app fans out to multiple service APIs (no service-to-service DB query) | REST + parallel fetch |
| Cross-domain reporting / analytics | Event-driven read model in `report-service` | Event bus |
| State change that affects others (e.g. PO approved) | Owning service emits domain event; others consume | Event bus |
| Fire-and-forget side effect (notification, audit) | Event bus; consumer idempotent | Event bus |
| Bulk / long-running work | Job queue topic; worker pool | Event bus (jobs channel) |
| Hard sync need (auth/policy check) | Sync internal API, with Redis cache, short TTL | REST |

### Forbidden patterns (CI/code review will block)
- A service opening a DB connection with credentials of another service.
- `JOIN` between `finance_*` and `procurement_*` (or any cross-prefix combo).
- A service importing another service's repo / Drizzle schema files.
- Shared `tenant_id` FK constraint across schemas.
- Reading another service's Redis keyspace.
- Synchronous loops (A→B→A) — must be broken via events.

### Saga / orchestration example — Procurement → Finance commitment

```mermaid
sequenceDiagram
  participant U as User (Procurement Officer)
  participant P as procurement-service
  participant Q as Event Bus
  participant F as finance-service
  participant A as audit-service
  participant N as notification-service

  U->>P: POST /v1/purchase-orders (approve)
  P->>P: validate, persist procurement_orders, idempotency
  P->>Q: emit procurement.po.approved (v1)
  P-->>U: 200 OK { id, status: approved }
  Q-->>F: deliver procurement.po.approved
  F->>F: write finance_commitments (source_ref=procurement_po:UUID)
  F->>Q: emit finance.budget.consumed
  Q-->>A: audit log (both events)
  Q-->>N: notify HOD via email/SMS
  Note over P,F: finance-service NEVER reads procurement_orders directly
```

---

## 7. Security, Tenancy, Observability cross-cuts

- **Auth:** Keycloak (OIDC/SAML) → JWT with `tid` (tenant), `sub` (user), `roles[]`, `scopes[]`. All services validate JWKS-signed tokens locally.
- **Authorization:** policy-service evaluates RBAC + ABAC; results cached in Redis (60s TTL); policy change emits `policy.binding.changed` which invalidates caches.
- **Tenant scoping:** `withTenantContext` middleware extracts `tid`, attaches to AsyncLocalStorage; Drizzle base query helper auto-adds `where tenantId = $tid`. Direct repo calls without the helper fail TypeScript.
- **Secrets:** Vault / Secrets Manager; never in code, env files, or logs.
- **Audit:** every mutation emits `*.audited` consumed by audit-service into append-only `audit_events` (immutable, hash-chained).
- **Observability:** OpenTelemetry SDK in every service — trace, metrics, log correlated by `correlationId`. SLOs per service: availability 99.9%, p95 latency by endpoint class, queue lag < 5s p95, DLQ rate < 0.1%.
- **DR:** RPO ≤ 15 min, RTO ≤ 1 h for SaaS; nightly full + WAL-streaming for on-prem. Quarterly restore drills are a release gate.

---

## 8. Deployment topology summary

| Topology | Use | Notes |
|---|---|---|
| Managed SaaS, single region | Default | Shared control plane, logical isolation |
| Managed SaaS, multi-region | Data residency / premium | Region-bound data planes; control plane coordinated |
| Private cloud (customer AWS) | Regulated / enterprise | Same code, customer-owned VPC, operator boundary |
| Self-hosted on-prem | Govt / air-gapped | Helm + Ansible; offline bundle; readiness score ≥ 85 required |

Editions (Small Office / PSU / Govt) are **entitlement + theme bundles at install time** — never code forks.

---

## 9. Where each rule lives in code

| Rule | Enforcement point |
|---|---|
| No cross-service joins | Semgrep rule + DB role grants + Claude `code-review.md` |
| Tenant scoping on every query | Drizzle base helper + Semgrep + integration test in every service |
| Audit on every mutation | Lint rule on route handlers + integration test |
| Idempotency on every POST | Fastify plugin `withIdempotency` (required) |
| Input validation | zod schema at every route boundary |
| Event schema versioning | `@civitasone/events` package — contract tests on publish + consume |
| Cache invalidation on write | Repo wrapper enforces `cache.invalidate()` after every mutation |
| OpenAPI freshness | CI fails if `openapi.yaml` ≠ generated spec |

---

## 10. Quick index

- Build order, gates, team shape → [EXECUTION_PLAN.md](EXECUTION_PLAN.md)
- What to build, scope, edition matrix → [MASTER_BUILD_BRIEF.md](MASTER_BUILD_BRIEF.md)
- System design baseline → [product_prompts/volume_03_system_design_specification.md](product_prompts/volume_03_system_design_specification.md)
- API & developer platform → [product_prompts/volume_04_api_and_developer_platform_specification.md](product_prompts/volume_04_api_and_developer_platform_specification.md)
- Install / ops automation → [product_prompts/volume_11_enterprise_installation_deployment_automation_and_readiness_specification.md](product_prompts/volume_11_enterprise_installation_deployment_automation_and_readiness_specification.md)
- Scalability standard → [product_prompts/vol_13_Product _Quality _scalabity _check.md](product_prompts/vol_13_Product%20_Quality%20_scalabity%20_check.md)
