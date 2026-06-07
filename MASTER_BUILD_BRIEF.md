# MASTER_BUILD_BRIEF.md
# CivitasOne Suite

**Binding specification for every design, engineering, architecture, security, QA, deployment, and operations decision.**
**Volumes 1–15 are the governing source of truth. Nothing in this product may violate them.**

---

## 1. Product Overview

| Field | Value |
|---|---|
| Product Name | CivitasOne Suite |
| Product Type | Multi-tenant enterprise SaaS + self-hosted installable product |
| One-Line Summary | Unified enterprise suite for Government, PSU, and small offices — secure, multi-tenant, installable, API-first, zero duplication. |
| Vision Statement | Empower government departments, PSUs, and small offices with one unified, transparent, and duplication-free digital operating system built to world-class multi-tenant enterprise standards. |
| Why This Product Exists | Government and public sector organizations run fragmented, duplicate, opaque systems with no single source of truth. CivitasOne Suite replaces that with one governed, auditable, multi-tenant platform. |
| Primary Business Goal | Enterprise adoption across Govt departments, PSUs, and small offices in India and globally — available as managed SaaS, AWS private cloud, and on-prem self-hosted. |

---

## 2. Product Scope

| Field | Value |
|---|---|
| Current Phase | Greenfield MVP Design and Build |
| Priority Right Now | Foundation: monorepo scaffold, service boundaries, auth, tenant model, install flow, then domain modules in order |
| Definition of MVP | Finance core, procurement, HR basic, helpdesk, CRM, install bootstrap, audit trail, role-based access, developer portal — deployed on both AWS and on-prem, fully auditable. |

### In Scope for Phase 1 (Foundation)
- Monorepo scaffold with all service directories
- Identity service: auth, sessions, MFA, SSO
- Tenant service: lifecycle, org hierarchy, settings
- Audit service: immutable event log
- Install service: guided bootstrap wizard
- Queue abstraction layer: SQS / Kafka / RabbitMQ adapter model
- Next.js application shell with role-based routing
- Flutter mobile shell

### In Scope for Phase 2 (ERP Core)
- Finance service: GL, AP, AR, budget pre-check, payments
- Procurement service: PR, RFQ, PO, goods receipt, contracts
- Inventory service: stock, warehouse, items
- Asset service: asset lifecycle, AMC, disposal
- Project service: projects, tasks, milestones

### In Scope for Phase 3 (Domain Apps)
- HRMS service: employee, leave, attendance, payroll
- CRM service: leads, pipeline, deals
- Helpdesk service: tickets, SLA, agents, queues
- Telephony service: call logs, CTI

### In Scope for Phase 4 (Platform Completeness)
- Plugin service: manifest, sandbox, lifecycle, marketplace foundation
- Theme service: token-based, preview, publish, rollback
- Report service: MIS, compliance, executive dashboards
- Developer portal: API reference, sandbox, webhooks, SDK
- Public website: trust, legal, privacy, security, install, status pages

### Out of Scope for Phase 1
- Plugin marketplace monetization
- Advanced AI/ML classification
- Cross-region automated failover

---

## 3. Target Users

| Type | Users |
|---|---|
| Primary | Finance Officers, Procurement Officers, HR Officers, Helpdesk Agents, CRM Executives, Department Heads/Approvers, Field Officers |
| Secondary | Auditors, Compliance Officers, IT Admins, Developers/Integrators, Implementation Partners |
| Buyer / Decision Maker | CIO, CTO, CISO, Secretary/HOD, VP Finance, DG/ADG for PSU, IT Committee for Govt |

---

## 4. Core User Roles

| Role | Responsibility |
|---|---|
| Platform Admin | Operates global platform, manages tenants, infrastructure, and all environments |
| Tenant Admin | Manages tenant setup, users, permissions, branding, and settings |
| Org / Department Admin | Manages department-level configuration, users, and workflows |
| Security Admin | Manages SSO, MFA, sessions, break-glass policy, and sensitive access |
| Finance Officer | GL, AP/AR, budget, payments, audit evidence |
| Procurement Officer | Purchase requests, RFQ, PO, goods receipt, contract management |
| HR Officer | Employee lifecycle, leave, attendance, payroll |
| CRM Executive | Leads, pipeline, deals — CRM app only |
| Helpdesk Agent | Tickets, SLA, call logs — Helpdesk + Telephony only |
| Department Head / Approver | Approval inbox, approval reports across Finance, HR, Procurement |
| Compliance / Audit Admin | Audit trail, evidence exports, compliance reports |
| Developer / Integrator | API credentials, service accounts, webhooks, SDK |
| Field Officer (Mobile) | Approvals, MIS, limited operations via Flutter app |

---

## 5. Top 10 Must-Have Features

1. Multi-tenant isolation with department and org hierarchy — every record is tenant-scoped
2. Finance core: GL, AP/AR, budget pre-check before every financial commit, payment and audit trail
3. Procurement core: end-to-end PR → RFQ → PO → goods receipt with maker-checker approvals
4. HR and Payroll: employee lifecycle, leave, attendance, payroll run
5. Helpdesk: ticket lifecycle, SLA enforcement, agent management
6. CRM: lead, pipeline, deal management — canonical owner, no ERP CRM duplication
7. Guided install bootstrap: CDN, PostgreSQL, S3/MinIO, Redis, SQS/Kafka/RabbitMQ wizard
8. Immutable audit trail with export for compliance evidence
9. Role-based access with RBAC + ABAC, maker-checker approvals, and least-privilege enforcement
10. Developer portal: API reference, sandbox, versioned webhooks, service accounts

---

## 6. Main User Journeys

### Journey 1 — Procurement Cycle
**Goal:** Department raises a purchase, gets approved, goods received, invoice paid, fully auditable.
**Steps:**
1. Store officer creates Material Request
2. Procurement officer creates RFQ, captures supplier quotes
3. Comparative statement prepared; PO approved by HOD/Finance
4. Goods received; stock updated
5. Invoice matched; AP posted; payment approved and executed
6. Full audit trail exported on demand

### Journey 2 — HR and Payroll Run
**Goal:** Monthly payroll processed accurately with attendance, leave deductions, and statutory compliance.
**Steps:**
1. Attendance and leave finalized for the month
2. HR officer runs payroll compute
3. Payroll checker reviews payslips
4. Finance approver releases bank payment
5. Payroll register and statutory reports generated

### Journey 3 — Helpdesk Ticket and Resolution
**Goal:** Citizen or internal staff raises an issue; it is tracked, escalated, resolved within SLA.
**Steps:**
1. Ticket created via web form, email, or API
2. Agent assigned; SLA clock starts
3. Escalation triggers if SLA breached
4. Resolution recorded; ticket closed
5. Satisfaction and SLA reports generated

### Journey 4 — Tenant Onboarding
**Goal:** New Govt department or PSU is fully provisioned as a tenant with baseline config.
**Steps:**
1. Platform admin creates tenant, assigns plan/entitlements
2. Department admin logs in, completes org setup
3. Masters configured: chart of accounts, departments, cost centers, employees, items
4. Roles and approvals configured
5. First transaction posted and audit verified

### Journey 5 — Install and Bootstrap
**Goal:** On-prem IT admin installs CivitasOne Suite and goes live.
**Steps:**
1. Download installer or Helm chart
2. Guided wizard: answer business-first sizing questions
3. Adapter validation: PostgreSQL, S3/MinIO, Redis, Queue, CDN
4. Admin account and SSO baseline
5. Enterprise Readiness Score reviewed; go-live authorized

---

## 7. Main Screens and Product Surfaces

### Application Screens
- Login / SSO with tenant-aware routing
- Platform admin console
- Tenant admin console
- Org / department admin console
- Finance workspace: GL, AP/AR, budget, payments
- Procurement workspace: PR, RFQ, PO, goods receipt, invoices
- Inventory workspace: stock, warehouse, items
- Assets workspace: asset register, AMC, disposal
- Projects workspace
- HRMS workspace: employees, leave, attendance, payroll
- CRM workspace: leads, pipeline, deals
- Helpdesk workspace: tickets, SLA, agents
- Telephony workspace: call logs
- Approval inbox (cross-module)
- Executive MIS dashboard
- Audit trail browser and export
- Developer portal: API reference, service accounts, webhooks, sandbox
- Plugin registry and lifecycle management
- Theme management: preview, publish, rollback
- Installation and bootstrap wizard
- Queue/async operations visibility
- Enterprise Readiness Score dashboard

### Public Website Screens
- Home
- Product overview
- Security page
- Compliance and Trust page
- Installation page
- Developer portal entry
- Privacy Policy
- Terms of Service
- Cookie Policy
- Legal hub
- Contact
- Status page
- Release notes

---

## 8. Deployment Model

| Field | Value |
|---|---|
| Supported Models | Managed SaaS (AWS), AWS Private Cloud, On-Prem Self-Hosted |
| Primary for Phase 1 | SaaS-first, with self-hosted-aware design from day one |
| Installation in V1 | Yes — guided bootstrap wizard is a Phase 1 product surface |
| Operator Experience | Guided wizard (UI + CLI) → adapter validation → readiness score → go-live |
| AWS Stack | ALB + ECS/EKS + RDS PostgreSQL + ElastiCache Redis + S3 + SQS/MSK + CloudWatch + Secrets Manager |
| On-Prem Stack | NGINX HA + Kubernetes/VMs + MariaDB/PostgreSQL HA + Redis Sentinel + MinIO + Kafka/RabbitMQ + Prometheus + Vault |
| Supported Artifacts | Docker Compose (dev), Helm chart (K8s), Terraform (AWS), Ansible (on-prem), one-command installer, offline/air-gapped bundle |

---

## 9. Infrastructure Adapters

| Adapter | Supported Options | Selection Point |
|---|---|---|
| Database | PostgreSQL (primary), MySQL (secondary) | Install-time selection |
| Object Storage | AWS S3, S3-compatible, MinIO for on-prem | Install-time selection |
| Cache | Redis (Redis Sentinel or ElastiCache) | Install-time configuration |
| Queue / Messaging | AWS SQS, Apache Kafka, RabbitMQ | Install-time selection |
| CDN | CloudFront (AWS), Cloudflare, configurable base URL | Install-time configuration |
| Search | Meilisearch or OpenSearch | Optional, per edition |
| Email / SMS | SMTP adapter + SMS gateway adapter | Optional, configured post-install |
| Secrets / KMS | AWS Secrets Manager, HashiCorp Vault | Environment-specific |
| Observability | Prometheus + Grafana + Loki (on-prem), CloudWatch (AWS) | Post-install |
| Auth / SSO | Keycloak (self-hosted), OIDC/SAML provider | Tenant-level configuration |

**Adapter rule (Vol 3 + Vol 11):** Core business logic must never hardcode a specific provider. Every adapter wraps behind a stable internal contract interface. Unsupported adapter combinations must fail at validation time, never silently at runtime.

---

## 10. API and Developer Requirements

| Field | Value |
|---|---|
| API Style | REST-first, versioned, tenant-scoped on every endpoint |
| Error Envelope | All responses: `{ code, message, detail, correlationId, retryable, fieldErrors[] }` |
| Idempotency | All create/update/delete operations exposed to retries must support idempotency keys |
| Pagination | Cursor-based pagination on all list endpoints; max page size declared per endpoint |
| Webhooks | Versioned, signed (HMAC), retry-capable, delivery status visible in admin |
| Developer Portal | Mandatory in V1: API reference, auth guide, tenant context guide, changelog, error catalog, sandbox, starter kits |
| Service Accounts | Yes — scoped, rotatable, auditable machine identities |
| SDK | TypeScript SDK (primary), Python SDK (secondary) |
| Plugin SDK | Yes — foundation in Phase 4 |
| API Versioning | Breaking changes require migration guide, deprecation window, and sunset communication |

---

## 11. Security and Compliance

### Required Security Features (Vol 5)
- MFA mandatory, enforceable at platform and tenant level
- SSO via SAML 2.0 and OIDC
- Step-up authentication for sensitive operations
- Session: idle timeout 15–30 min for admin, absolute timeout 8–12 hrs, revocable, device-aware
- Break-glass access: time-boxed, approval required, audited, post-use reviewed
- Encryption at rest and in transit for all supported deployments
- Secrets centrally managed (Vault/KMS), never exposed to plugins or themes
- Secure SDLC: dependency scans, release gates, vulnerability remediation
- Living threat model maintained
- No public compliance claim without proof-path review

### Compliance Targets
- India IT Act 2000 and IT (Amendment) Act 2008
- DPDP Act 2023 (Digital Personal Data Protection)
- ISO 27001 alignment
- SOC 2 Type II alignment (for SaaS offering)
- GFR 2017 alignment for Govt procurement workflows
- GDPR-ready design for global deployments

### Public Trust Pages Required
Security, Compliance/Trust, Privacy Policy, Terms of Service, Cookie Policy, Legal, Contact, Status, Installation

### Security Definition of Done (Vol 5)
Every feature ships only when: auth enforced, authorization enforced at backend (never frontend-only), audit event emitted, encryption applied to sensitive fields, least privilege verified.

---

## 12. Plugin and Theme Requirements

| Field | Value |
|---|---|
| Themes in V1 | Yes — token-based, versioned, preview/publish/rollback |
| Branding Scope | Platform default theme, tenant theme, public website theme |
| Protected Zones | Legal footer, security warnings, auth cues — themes cannot override |
| Plugins in V1 | Foundation only: manifest schema, registry model, enable/disable lifecycle, permission model |
| Plugin Runtime | Sandboxed/isolated — cannot query other service DBs, cannot bypass policy |
| Plugin Manifest Required Fields | name, publisher, version, permissions, extensionPoints, supportedProductVersions, tenantScope |
| Marketplace | Phase 4 and beyond |
| Plugin Categories V1 | Workflow hooks, integration connectors, validation plugins, reporting/export plugins |

---

## 13. Integrations

### Required Integrations
- GST e-invoice and e-way bill gateway (EDI)
- Banking / payment gateway connectors
- Email (SMTP adapter)
- SMS gateway (OTP, notifications)
- Telephony / CTI providers (for Helpdesk + Telephony service)
- Keycloak SSO (self-hosted identity provider)
- Government digital identity where mandated

### Nice-to-Have Integrations
- PFMS (Public Financial Management System) API
- HRMS state government systems
- NIC cloud services
- Digilocker for document verification

---

## 14. Design Direction

| Field | Value |
|---|---|
| Brand Style | Premium enterprise, trust-first, operationally serious |
| Tone of Voice | Clear, secure, calm, precise, global |
| Design References | Okta, Datadog, Stripe, Linear, Atlassian |
| Accessibility | WCAG 2.1 AA mandatory |
| Localization | English primary; Hindi and regional Indian languages planned; multilingual-ready from day one; RTL-safe layout spacing |
| Dark Mode | Supported where applicable; validated in QA matrix |
| Design System | One shared token-based system: typography, spacing, colors, grid, icons, components, forms, tables, audit views, destructive action patterns |

---

## 15. Technical Stack

| Layer | Technology |
|---|---|
| Web frontend | Next.js (App Router) + TypeScript + Tailwind CSS |
| Mobile | Flutter |
| Backend services | Node.js + Fastify (per service) |
| Database | PostgreSQL (primary) |
| ORM / migrations | Drizzle ORM, per-service schema ownership |
| Queue / messaging | Abstraction layer over SQS / Kafka / RabbitMQ |
| Cache | Redis |
| Search | Meilisearch |
| Auth | Keycloak (OIDC/SAML), JWT tokens with role claims |
| Object storage | S3 / MinIO |
| Secret management | HashiCorp Vault (on-prem), AWS Secrets Manager (AWS) |
| Monitoring | Prometheus + Grafana + Loki (on-prem), CloudWatch (AWS) |
| Repo structure | Monorepo with pnpm workspaces + Turborepo |
| CI/CD | GitHub Actions |
| IaC | Terraform (AWS), Ansible + Helm (on-prem/K8s) |

---

## 16. Service Map and Table Naming Convention (Vol 3 — Non-Negotiable)

Every service owns its own tables. Table names are prefixed by service name. No cross-service SQL joins ever.

| Service | Table prefix examples | Canonical domain |
|---|---|---|
| identity-service | `identity_users`, `identity_sessions`, `identity_service_accounts` | Auth, MFA, SSO, sessions |
| tenant-service | `tenant_tenants`, `tenant_org_units`, `tenant_settings` | Tenant lifecycle, org, config |
| policy-service | `policy_policies`, `policy_bindings`, `policy_rules` | RBAC, ABAC, authorization |
| audit-service | `audit_events`, `audit_exports` | Immutable event log, compliance export |
| install-service | `install_bootstrap_runs`, `install_adapter_configs` | Bootstrap wizard, adapter validation |
| queue-service | `queue_messages`, `queue_consumers`, `queue_dead_letters` | Messaging abstraction |
| notification-service | `notification_templates`, `notification_deliveries` | Email, SMS, in-app alerts |
| finance-service | `finance_gl_entries`, `finance_accounts`, `finance_budgets`, `finance_payments` | GL, AP/AR, budget, payments |
| procurement-service | `procurement_requests`, `procurement_rfqs`, `procurement_orders`, `procurement_contracts` | PR, RFQ, PO, contracts |
| inventory-service | `inventory_items`, `inventory_warehouses`, `inventory_ledger` | Stock, warehouse, items |
| asset-service | `asset_register`, `asset_depreciation`, `asset_maintenance` | Asset lifecycle, AMC, disposal |
| project-service | `project_projects`, `project_tasks`, `project_milestones` | Projects, tasks, milestones |
| hrms-service | `hrms_employees`, `hrms_leave`, `hrms_attendance`, `hrms_payroll_runs` | HR, payroll |
| crm-service | `crm_leads`, `crm_deals`, `crm_contacts`, `crm_pipeline` | Leads, pipeline, deals |
| helpdesk-service | `helpdesk_tickets`, `helpdesk_sla`, `helpdesk_agents` | Tickets, SLA, agents |
| telephony-service | `telephony_calls`, `telephony_sessions` | Call logs, CTI |
| report-service | `report_snapshots`, `report_schedules` | MIS, compliance dashboards — read models only |
| plugin-service | `plugin_registry`, `plugin_installs`, `plugin_permissions` | Plugin lifecycle, marketplace |
| theme-service | `theme_themes`, `theme_revisions`, `theme_tokens` | Token-based themes, preview, rollback |

---

## 17. Scalability Standard (Vol 13 — Binding)

Target scale: 10 million users, 1,000 transactions per second, high availability, low latency.

**Read rule:** Cache-first on every read path. DB fallback only when cache misses. DB fallback must repopulate cache. Direct DB reads without cache are scalability violations.

**Write rule:** Queue-first for all high-volume writes. Direct DB writes are exceptions and must be justified and monitored. Idempotency on all queue consumers.

**Required monitoring per service:**
- Cache hit/miss rate, latency, eviction count
- Queue depth, lag, consumer error rate, DLQ count
- DB query latency, connection pool saturation
- API p95 latency, error rate, saturation

**Admin controls required:**
- View cache health, queue depth, DLQ messages
- Retry failed queue messages
- Configure cache TTL per module
- Configure retry limits and backoff settings
- View direct DB fallback counts

---

## 18. Installation Standard (Vol 11 — Binding)

Installation experience: **Download → Run installer → Answer questions → Receive recommended architecture → Validate adapters → Install → Verify health → Enterprise Readiness Score → Go live**

**Installer must support:**
- Interactive guided setup (novice evaluator)
- Non-interactive from config file (DevOps)
- Docker Compose (developer/evaluation)
- Helm chart (Kubernetes/enterprise)
- Terraform modules (AWS infra automation)
- Ansible playbooks (on-prem config)
- Offline/air-gapped bundle (restricted-network Govt)

**Pre-install validation must check:** OS/runtime prerequisites, DB connectivity + migration readiness, object storage read/write, Redis connectivity, queue round-trip + DLQ, TLS posture, secrets model.

**Enterprise Readiness Score:** HTTPS, secure secrets, MFA/SSO configured, DB backup posture, queue alerting, audit logs enabled, HA posture, restore tested. Target: 85+/100 before production go-live.

**Secure defaults mandatory:** HTTPS required, secure cookies, strong auth baseline, dev/test defaults disabled in production mode, audit enabled by default, plugin/theme high-risk capabilities disabled until explicitly approved.

---

## 19. Quality Standard (Vol 12 — Binding)

**Quality definition of done:** A module ships only when:
- Functional scenarios defined and tested
- API contract verified (request schema, response schema, error envelope, permissions, idempotency)
- Schema integrity tested (migrations, tenant scoping, soft-delete rules)
- Frontend integration tested (loading, empty, error, success states)
- Responsive coverage: mobile portrait, tablet, desktop, wide screen
- Dark mode/theme validated
- Accessibility reviewed: keyboard nav, focus states, ARIA, contrast
- Automation test coverage added
- Release-blocking risks documented

**Release exit criteria:** Zero critical defects, zero API contract regressions, zero schema migration failures, mobile/tablet/desktop baseline passed, accessibility blockers zero, security regressions zero.

**Test environment matrix:**
- Mobile portrait/landscape, small tablet, large tablet, laptop, desktop, widescreen
- Chrome, Edge, Safari, Firefox
- Light mode, dark mode, tenant theme variation

**QA phases:**
- Phase 1: Core auth/admin/API tests + schema migration workflow
- Phase 2: Responsive smoke suite + theme/dark mode + contract validation automation
- Phase 3: Cross-browser depth + performance/reliability + release dashboard
- Phase 4: Module-by-module quality gates in CI/CD

---

## 20. Integration Testing Standard (Vol 14 — Binding)

Every module boundary must have integration tests covering:
- Module-to-module communication correctness
- API contract conformance (request/response schema, error envelope, auth, permissions)
- Database: real test DB, migrations, transactions, rollback, tenant scoping
- Cache: read/write, miss fallback, repopulation, invalidation after writes
- Queue/events: publish, consume, retry, DLQ, idempotency, duplicate handling
- Background jobs: execution, retry, failure, idempotency
- Admin actions: config changes, RBAC, audit logs, dangerous action confirmation
- Security: cross-module authorization, cross-tenant data isolation, permission change propagation
- Failure paths: DB failure, cache failure, queue failure, external API timeout, partial failure

**Integration readiness gate:** 90+/100 integration score required before GA release.

---

## 21. Product Quality Audit Standard (Vol 15 — Binding)

Before any release candidate is approved, a full product audit must be run across all 14 dimensions:

1. Product value and problem-solution fit
2. Core user flows
3. UX design and interaction quality
4. Content, copy, and user messaging
5. Error handling and recovery
6. Loading, empty, success, and edge states
7. Accessibility and inclusive design
8. Performance and responsiveness
9. Reliability and data integrity
10. Security, privacy, and trust
11. Admin, support, and operational readiness
12. Technical quality and maintainability
13. Scalability and future readiness
14. Business, launch, and market readiness

**Launch verdict gate:** Product scores 8+/10 on all 14 dimensions before production release. Any score below 7 is a release blocker.

---

## 22. No-Duplication Domain Ownership (Non-Negotiable)

| Domain | Canonical Owner | All Other Entry Points Must Be Hidden |
|---|---|---|
| Lead and opportunity pipeline | CRM service | Hide ERP CRM workspace |
| Ticket and SLA | Helpdesk service | Hide ERP Support workspace |
| Call logs and CTI | Telephony service | Hide ERP Telephony workspace |
| Employee and payroll | HRMS service | No duplicate HR entry in ERP navigation |
| Finance, procurement, stock, assets, projects | ERP core services | Single entry point only |

---

## 23. Edition Configuration (Entitlements — Not Code Forks)

| Edition | Enabled modules | Default hidden |
|---|---|---|
| Small Office | Finance, Buying, Selling (light), Stock, Assets, Projects, HRMS basic, CRM, Helpdesk, Telephony optional | Manufacturing, Subcontracting, Quality, Maintenance |
| PSU | Small Office + Manufacturing, Maintenance, Quality, EDI, Bulk Transaction, strict approval chains | Advanced integrations unless required |
| Govt Department | Finance, Buying, Assets, Projects, HRMS, Helpdesk, EDI, Regional, Bulk Transaction, CRM optional | Manufacturing, Selling-heavy, commercial modules |

**Packaging rule (Vol 2):** Plan, entitlement, configuration, and authorization are 4 separate concerns. Downgrade must never cause silent data loss.

---

## 24. Governing Volumes Reference

| Volume | What it governs |
|---|---|
| Vol 1 | Platform laws: tenant isolation, secure by default, service ownership, auditability, messaging governance, public trust |
| Vol 2 | Product behavior: editions, lifecycle, journeys, packaging, developer portal, plugin/theme ecosystem |
| Vol 3 | System design: 5-layer architecture, service-prefixed tables, no cross-service SQL joins, adapter contracts, SLIs |
| Vol 4 | API contracts: versioned REST, tenant-aware endpoints, error envelope, idempotency, webhooks, developer portal |
| Vol 5 | Security controls: SSO/MFA, encryption, break-glass, compliance matrix, evidence cadence |
| Vol 6 | Installation and operations: bootstrap wizard, adapter validation, runbooks, DR, upgrade/rollback |
| Vol 7 | Extension model: sandboxed plugins with manifest, token-based themes, protected zones, marketplace governance |
| Vol 8 / Doc 8 | Execution method: MASTER_BUILD_BRIEF first, then design, then mocks, then implementation |
| Vol 10 | MASTER_BUILD_BRIEF template and filled examples (this document uses that template) |
| Vol 11 | Enterprise install: one-command installer, Helm, Terraform, Ansible, air-gapped bundle, readiness score |
| Vol 12 | QA and release readiness: device matrix, schema QA, API contract QA, module-by-module quality gates |
| Vol 13 | Scalability audit: cache-first reads, queue-first writes, 10M users / 1,000 TPS target, admin observability |
| Vol 14 | Deep integration testing: module boundaries, contract tests, cache/queue/DB integration, failure paths |
| Vol 15 | Product quality audit: 14-dimension scoring, launch verdict gate, evidence-based release approval |

---

## 25. Build Process Rules

Every sprint, every PR, every service, every feature must:

1. Pass service boundary check — no cross-service SQL joins
2. Pass tenant isolation check — every DB row, cache key, queue message, audit event is tenant-scoped
3. Pass auth/authz check — auth before access, authorization before every action, backend-enforced only
4. Pass audit check — every business-critical mutation emits an audit event
5. Pass adapter check — no hardcoded provider SDK in business logic
6. Pass quality check — module QA checklist completed before merge
7. Pass scalability check — reads cache-first, writes queue-first, no direct DB violations
8. Pass security check — least privilege, secrets in vault, no sensitive data in logs
9. Pass integration test check — new integration points have tests before merge
10. Pass release exit criteria — zero critical defects, zero contract regressions before release

---

## 26. Approval

| Field | Value |
|---|---|
| Prepared By | CivitasOne Suite Build Team |
| Date | 23 May 2026 |
| Governing Standard | Volumes 1–15 as the binding source of truth |
| Version | v1.0 |
| Next Update | Before each major phase kickoff |
