# CivitasOne Suite — Performance & Scalability Design (1,000 → 5,000 TPS)

**Status:** Binding performance architecture.
**Companion docs:** [ARCHITECTURE.md](ARCHITECTURE.md), [MASTER_BUILD_BRIEF.md](MASTER_BUILD_BRIEF.md) §17, [product_prompts/vol_13_Product _Quality _scalabity _check.md](product_prompts/vol_13_Product%20_Quality%20_scalabity%20_check.md).

---

## 0. Non-negotiable laws

1. **Write-through-queue.** Every state-changing operation accepted by an API returns `202 Accepted` after enqueuing a durable command; the actual DB write is performed by an idempotent consumer. Synchronous DB writes are allowed **only** for: auth/session issuance, idempotency-key registration, and admin break-glass. Everything else is queue-first.
2. **Read-from-cache.** Every read path is cache-first. On cache miss, fall back to DB, then **repopulate the cache** before responding. Direct DB reads without going through the cache wrapper are a build-failing violation (Semgrep + code review).
3. **Cache failure ≠ outage.** If Redis is unreachable, the read wrapper logs `cache.unavailable`, increments a metric, and reads directly from the read-replica DB. The platform stays up; SLO budget is consumed, alerts fire.
4. **Dead-Letter Queue (DLQ).** Every consumer has retry policy + DLQ. No message is silently dropped. DLQ has UI + replay tooling in `queue-service`.
5. **API versioning.** All public endpoints are `/v{N}/…`. Breaking changes require a new major version, a deprecation window (≥ 6 months), and a sunset header.
6. **Idempotency.** Every non-GET endpoint requires an `Idempotency-Key` header; duplicate keys within the TTL return the cached prior response.
7. **3-second whole-platform budget.** End-to-end p95 ≤ 3,000 ms, decomposed as: View ≤ 1,000 ms · Business logic ≤ 1,000 ms · Database/cache ≤ 1,000 ms. Anything beyond is a release blocker.

Target scale: **1,000 TPS baseline, 5,000 TPS peak**, 10 M users, 99.9% availability per service.

---

## 1. End-to-end latency budget (3,000 ms p95)

```
Client ─────────────────────────► Server returns 202 / response
   ▲                                  ▲
   │  T1 View tier  ≤ 1,000 ms        │
   │  T2 Business   ≤ 1,000 ms        │
   │  T3 Data tier  ≤ 1,000 ms        │
   ▼                                  ▼
```

### T1 — View tier ≤ 1,000 ms (p95)

| Sub-budget | Target | How |
|---|---|---|
| TLS + edge (CloudFront/CDN) | ≤ 80 ms | Edge cache for static; HTTP/2 + Brotli; Keep-Alive |
| First byte of HTML/JSON to client | ≤ 200 ms | Next.js streaming SSR; ALB→pod p95 ≤ 50 ms |
| JS hydration / interactive paint | ≤ 600 ms | Route-level code-splitting; React Server Components for shells; defer non-critical |
| LCP for primary content | ≤ 800 ms | Skeletons within 100 ms; image `priority` + AVIF/WebP; ≤ 200 KB JS per route |
| INP (interaction latency) | ≤ 200 ms | Suspense around mutations; optimistic UI on queue-write 202s |
| API client → server round trip | ≤ 250 ms intra-region | HTTP/2 multiplex; per-host connection pool 64; gzip/br |
| Total view-tier budget | **≤ 1,000 ms** | Tracked as RUM `view_tier_latency` |

**Enforcement:** Next.js bundle budget `≤ 200 KB` per route (CI), Lighthouse perf ≥ 90, Playwright + Web Vitals capture, RUM via OpenTelemetry browser SDK.

### T2 — Business logic tier ≤ 1,000 ms (p95)

| Sub-budget | Target | How |
|---|---|---|
| Auth (JWT verify, JWKS cached) | ≤ 5 ms | Local JWKS cache, 10-min TTL |
| Authz (policy-service) | ≤ 10 ms | Redis-cached decisions, 60s TTL; cold ≤ 50 ms |
| Tenant context resolution | ≤ 2 ms | In-process AsyncLocalStorage |
| zod input validation | ≤ 5 ms | Pre-compiled schemas |
| Idempotency lookup | ≤ 10 ms | Redis SETNX with response cache |
| Domain logic (pure TS) | ≤ 50 ms | Pure functions; no I/O |
| Cache + DB I/O (T3) | ≤ 800 ms | See T3 |
| Event publish (queue) | ≤ 50 ms | Async-fire; durable confirm before 202 |
| Serialization + response | ≤ 20 ms | `fast-json-stringify` schemas |
| Service-to-service hop (if needed) | budget 200 ms total | At most 1 hop in critical path |
| Total business-tier budget | **≤ 1,000 ms** | Per-route SLO |

**Enforcement:** Fastify plugin records `phase_*` durations; route fails SLO if any phase exceeds budget on > 5% of requests in a 5-min window.

### T3 — Data tier ≤ 1,000 ms (p95)

| Sub-budget | Target | How |
|---|---|---|
| Redis GET (cache hit path) | ≤ 5 ms | Same-AZ; pipelining; connection pool 100 |
| Redis miss → DB read | ≤ 200 ms | Read-replica; indexed query; `EXPLAIN` regression-tested |
| Cache repopulation write | ≤ 5 ms | Pipeline `SET … EX TTL` |
| DB read fallback (Redis down) | ≤ 300 ms | Primary or replica direct |
| Queue enqueue (durable) | ≤ 50 ms | Producer confirm; batch flush ≤ 10 ms |
| Object storage read (signed URL) | ≤ 100 ms (client streams) | Pre-signed; CDN-fronted |
| Search query (Meilisearch/OpenSearch) | ≤ 150 ms | Per-tenant index sharding |
| Total data-tier budget | **≤ 1,000 ms** | Per-query SLO |

**Hard limits:** any single SQL query > 200 ms p95 trips an alert; queries > 1 s fail CI's `query-budget` test against seeded load.

---

## 2. Capacity & throughput sizing (1k–5k TPS)

| Tier | 1,000 TPS baseline | 5,000 TPS peak | Notes |
|---|---|---|---|
| Edge (ALB / CloudFront) | 5,000 RPS headroom | 25,000 RPS headroom | 5× scale headroom; ALB scales automatically |
| API pods per service (avg) | 6 pods × 4 vCPU / 8 GB | 30 pods × 4 vCPU / 8 GB | HPA: CPU 60% + custom RPS metric |
| Total cluster vCPU (all 19 svcs) | ~150 vCPU | ~750 vCPU | EKS managed node groups, mixed on-demand + spot for workers |
| Redis | 1× primary + 1 replica, cache.r6g.xlarge | Cluster mode, 6 shards × (1+1), r6g.2xlarge | Hot-tenant key sharding |
| PostgreSQL | db.r6g.2xlarge primary + 1 replica | db.r6g.8xlarge primary + 3 replicas | PgBouncer; read replicas behind a read DNS |
| Queue (Kafka/MSK) | 3 brokers, 6 partitions per topic | 6 brokers, 24 partitions per topic | Consumers scale per partition count |
| Object store | S3 (effectively unlimited) | S3 | Multipart uploads, transfer acceleration |
| Search | OpenSearch 3 data nodes | 9 data nodes, 3 master | Tenant-isolated indices |

**Per-service TPS distribution (5k peak budget):**

| Service | Peak TPS | Notes |
|---|---|---|
| identity | 1,500 | Auth heavy; JWT verify is local |
| policy | 1,000 | Authz checks, mostly cached |
| finance | 500 | Most writes go through queue |
| procurement | 300 | |
| inventory | 400 | |
| hrms | 300 | |
| crm + helpdesk | 600 combined | |
| report (read-only) | 200 | |
| audit (write-only sink) | 1,500 events/s | Append-only |
| all others combined | 200 | |

HPA targets: CPU 60%, custom `requests_per_second` per pod = 50 (so 5k TPS = 100 pods cluster-wide for a hot service).

---

## 3. Write path — write-through-queue

```mermaid
sequenceDiagram
  participant C as Client
  participant API as Service API (Fastify)
  participant IDM as Redis (idempotency)
  participant Q as Event Bus (Kafka/SQS/RabbitMQ)
  participant W as Consumer Worker
  participant DB as PostgreSQL
  participant CA as Redis (cache)
  participant AUD as audit-service

  C->>API: POST /v1/resource (Idempotency-Key, body)
  API->>API: auth + authz + zod validate
  API->>IDM: SETNX idem:{tenant}:{key} → status=pending, TTL 24h
  alt key already exists & completed
    IDM-->>API: cached response
    API-->>C: 200/202 (replay)
  else fresh
    API->>Q: produce command "resource.create.requested" (durable, with idem key + correlationId)
    Q-->>API: ack
    API-->>C: 202 Accepted { jobId, status:"queued", pollUrl:"/v1/jobs/{jobId}" }
    Q-->>W: deliver command (partition by tenantId)
    W->>DB: BEGIN; INSERT/UPDATE; COMMIT (idempotent on idem key)
    W->>CA: SET cache:{tenant}:resource:{id} (TTL)
    W->>Q: emit domain event "resource.created" v1
    W->>Q: emit audit event "resource.audited" v1
    Q-->>AUD: append to audit_events
    W->>IDM: update idem:{key} → status=done, response, TTL 24h
  end
```

**Why 202 not 200:** Allows the consumer to retry and dedupe, decouples client latency from DB write contention, and is what gets us linear scale to 5k TPS without DB write hot spots.

**Synchronous read-after-write:** For UX consistency, the API includes `pollUrl` and emits a `resource.created` event the client subscribes to via SSE/WebSocket from a thin gateway (`stream-service`). For most flows the optimistic UI shows the resource immediately based on the request body; the consumer's event confirms it.

**Producer guarantees:**
- Kafka: `acks=all`, `enable.idempotence=true`, `max.in.flight=5`, retries=∞ (bounded by delivery timeout 30s).
- SQS: standard queue + message dedup ID = idempotency key (FIFO where strict order is required).
- RabbitMQ: publisher confirms, durable queues, mandatory routing.

**Partition / shard key:** `tenantId` (preserves per-tenant ordering; spreads load).

---

## 4. Read path — cache-first with safe fallback

```mermaid
flowchart LR
  REQ[GET /v1/resource/:id] --> AUTH[auth + tenant + authz]
  AUTH --> CHK[Cache key: svc:{tenant}:resource:{id}]
  CHK -->|HIT| RESP[Serialize + return]
  CHK -->|MISS| RDB[(Read replica DB)]
  CHK -->|Redis down| RDB
  RDB --> POP[SET cache TTL]
  POP --> RESP
  RDB -.error.-> ERR[Return 503 with retry-after if DB also fails]
```

### Cache layering

| Layer | Where | TTL | Use |
|---|---|---|---|
| L0 CDN | CloudFront/Cloudflare | 60s–24h | Public assets, anonymous pages, signed-URL objects |
| L1 Browser HTTP cache | `Cache-Control: private, max-age=…` | 30–300s | Per-user safe responses (e-tag revalidated) |
| L2 In-process LRU | Node `lru-cache` | 5–30s | Per-pod hot keys (auth/JWKS, policy decisions) |
| L3 Redis (primary cache) | ElastiCache / Redis cluster | 60s–24h | Domain entities, list pages, computed read models |
| L4 DB read replica | PG read replica | — | Last resort; always indexed |
| L5 DB primary | PG primary | — | Only if replica lag > threshold |

### Key conventions
- Format: `{service}:{tenant}:{resource}:{id}` (single record), `{service}:{tenant}:list:{resource}:{filterHash}:{cursor}` (lists).
- Versioned: include schema version in key (`v1`) to allow zero-downtime invalidation on shape change.
- **Owner-only invalidation:** only the service that owns the key may invalidate. Cross-service invalidation = forbidden.

### Cache failure semantics (Redis down or degraded)

1. Cache client uses circuit breaker (resilience4j-style). On open, all calls short-circuit to DB.
2. Read path: DB read-replica only; **no cache repopulation attempts** (avoid thundering herd).
3. Metric `cache.unavailable_total` increments; alert at > 1% of requests for 2 min.
4. Hot keys auto-promote to L2 in-process LRU for the duration (10s TTL) to absorb load.
5. Once Redis recovers and breaker closes, a backfill warmer (rate-limited) repopulates top-N keys.

### Stampede protection
- `cache.getOrLoad(key, ttl, loader)` uses Redis `SET NX` lock with 5s expiry so only one pod loads a missed key; others wait on a short poll.
- Negative caching for `404` results (TTL 30s) to prevent repeated DB hits.

### Invalidation on write
- Consumer worker writes DB then `cache.invalidate(key)` + `cache.set(key, new value)` in the same pipeline.
- For lists: write a `lastMutationAt:{resource}` epoch key; list responses include it; client revalidates if changed.

---

## 5. Queue, retry, and DLQ design

### Topics (Kafka) / Queues (SQS/RMQ)

| Channel | Pattern | Partitions (1k/5k) | Retention |
|---|---|---|---|
| `<svc>.commands.<resource>` | Job/command (queue) | 6 / 24 | 7 days |
| `<svc>.events.<resource>` | Domain events (pub-sub) | 6 / 24 | 30 days |
| `audit.events` | Append-only sink | 12 / 48 | 365 days |
| `notification.outbox` | Email/SMS/push | 6 / 24 | 7 days |
| `<svc>.dlq` | DLQ per service | 1 / 3 | 30 days |

### Retry policy (per consumer)
- Attempts: **5**
- Backoff: exponential with jitter — `min(2^n × 500ms, 60s)` + ±20% jitter
- Retryable errors: 5xx downstream, timeouts, DB serialization failure, cache miss-then-fail
- Non-retryable: validation errors, authz failures, schema mismatch → straight to DLQ
- After final failure: publish to `<svc>.dlq` with original message + failure chain + correlationId

### DLQ controls (in `queue-service` admin UI)
- List, search, filter (by tenant, type, age).
- Inspect message + full failure trace.
- **Replay** single or batch (with optional payload edit; audited).
- **Discard** (audited, requires reason).
- Alerts: DLQ depth > threshold per topic, DLQ growth rate > 10 msgs/min.

### Idempotent consumers (mandatory pattern)
```ts
// pseudocode shape every consumer follows
async function handle(msg) {
  const dedupKey = `dedup:${service}:${msg.type}:${msg.idempotencyKey}`;
  const fresh = await redis.set(dedupKey, "1", { NX: true, EX: 24 * 3600 });
  if (!fresh) return ack(msg);          // already processed
  try {
    await db.transaction(async (tx) => {
      await applyChange(tx, msg);
      await cache.invalidateAndSet(...);
      await events.publish(domainEvent);
    });
    ack(msg);
  } catch (err) {
    if (isRetryable(err)) nack(msg);    // back to queue with backoff
    else toDLQ(msg, err);
  }
}
```

### Poison-pill protection
- Max message size 1 MB (large payloads use S3 + reference URL).
- Schema validated at consume time; schema mismatch → DLQ immediately.
- Per-message processing timeout = 30 s; exceeded → DLQ with `TIMEOUT`.

---

## 6. API versioning

| Rule | Detail |
|---|---|
| URI prefix | `/v1/`, `/v2/` — major version only in URL |
| Header | `X-Api-Version: 2026-05-23` (date-pinned minor) for additive changes |
| Lifecycle | `active` → `deprecated` (≥ 6 month sunset window) → `sunset` |
| Deprecation signal | `Deprecation: true` + `Sunset: <RFC 1123 date>` + `Link: <docs>; rel="deprecation"` |
| Breaking change | New major version only; old version stays live during window |
| Discovery | `/openapi.json` per service + aggregated at developer portal |
| Schema versioning (events) | `version` field in event envelope; consumers handle ≥ N versions |
| SDK | Auto-generated per major version; semver matches API major |

**Breaking change examples:** removing a field, narrowing a type, changing pagination shape, changing error code semantics. Adding optional fields is backward-compatible (minor).

---

## 7. Idempotency

### Required for every non-GET endpoint

| Element | Detail |
|---|---|
| Header | `Idempotency-Key: <ULID or UUID>` (mandatory; 400 if missing on POST/PUT/PATCH/DELETE) |
| Scope | Keyed by `{tenantId}:{userOrServiceAccountId}:{routePattern}:{key}` |
| Storage | Redis `idem:<scope>` → `{ status, statusCode, body, hash(reqBody) }` |
| TTL | 24 hours (configurable per route) |
| Body integrity | Stored `hash(reqBody)`; same key + different body → `409 IDEMPOTENCY_KEY_REUSED` |
| In-flight | If status=`pending` and within 30s → client polls or receives 425 `IDEMPOTENCY_IN_FLIGHT` |
| Completed | Replay the stored response verbatim with `Idempotency-Replayed: true` header |
| Queue messages | Idempotency key propagates as `messageId` for consumer dedupe (§5) |

### Cross-cutting flow
```
POST /v1/payments
Idempotency-Key: 01HVZ…
└─► Redis SETNX idem:<scope> → fresh? proceed : replay
    └─► enqueue command with messageId=idempotencyKey
        └─► consumer dedup on messageId
            └─► DB write only happens once
```

---

## 8. Per-route SLO matrix (samples)

| Route | Type | p50 | p95 | p99 | TPS target |
|---|---|---|---|---|---|
| `GET /v1/users/me` | read, cached | 30 ms | 120 ms | 300 ms | 1,500 |
| `POST /v1/auth/login` | write-sync | 150 ms | 400 ms | 800 ms | 500 |
| `GET /v1/finance/journals/:id` | read, cached | 40 ms | 150 ms | 400 ms | 800 |
| `POST /v1/finance/journals` | write-queue (202) | 50 ms | 180 ms | 400 ms | 500 |
| `GET /v1/procurement/pos?status=open` | read, list, cached | 80 ms | 300 ms | 600 ms | 300 |
| `POST /v1/procurement/pos:approve` | write-queue (202) | 60 ms | 200 ms | 450 ms | 200 |
| `GET /v1/reports/mis/exec` | read, materialized | 150 ms | 500 ms | 900 ms | 100 |

**Every service publishes** these SLOs and a Grafana dashboard. SLO burn-rate alerts: fast (1h, 14.4× budget) + slow (6h, 6× budget).

---

## 9. Database design for scale

- **PgBouncer** in transaction-pooling mode; max client conns 1000, max server conns 100 per service.
- **Read replicas:** 1 (1k TPS) → 3 (5k TPS); reads fan out via a read-router using `pg-pool` with replica DNS.
- **Replication lag guard:** if lag > 500 ms, route the affected tenant's reads to primary for 30 s.
- **Indexes:** every query path must have a supporting index; CI runs `EXPLAIN (ANALYZE, BUFFERS)` against seed data and fails if cost > threshold or seq-scan detected on hot tables.
- **Connection budgets:** per service ≤ 100 DB conns at peak; HPA caps pod count to keep total within DB max conns.
- **Partitioning:** `audit_events`, `*_ledger`, `notification_deliveries` partitioned monthly by `created_at`.
- **Hot-tenant isolation:** tenants > 5% of platform TPS get a dedicated logical DB or schema; promotion is an install-time action.
- **No N+1:** Drizzle relation queries reviewed; tests fail if a single API call issues > 5 SQL statements.

---

## 10. Load test plan (k6)

- **Smoke** (every CI): 50 VUs, 5 min, all happy paths.
- **Baseline** (nightly): 1,000 TPS sustained 30 min; SLO must hold.
- **Peak** (weekly): 5,000 TPS for 15 min ramp + 30 min hold.
- **Soak** (pre-release): 1,000 TPS for 8 h; watch memory, conn leaks, DLQ.
- **Spike** (pre-release): 0 → 5,000 TPS in 60 s; recovery ≤ 2 min.
- **Chaos**: Redis killed mid-load (cache failure path); DB replica killed; broker killed. Platform must stay up at degraded latency.

Gates: p95 within budget per route, error rate < 0.1%, DLQ growth = 0 (except injected failures), cache hit rate ≥ 90% on hot paths, CPU < 70% steady-state.

---

## 11. Observability for the budget

Every span carries `correlationId` + `tenantId`. Per-request OTel spans named `phase:auth`, `phase:authz`, `phase:cache`, `phase:db`, `phase:enqueue`, `phase:serialize` so the 3-second budget is decomposable in Grafana.

**Required dashboards per service:**
- RED (Rate / Errors / Duration) per route
- Cache hit rate, miss rate, eviction rate
- Queue depth, consumer lag, DLQ depth, retry count
- DB connection pool saturation, replication lag
- p95/p99 latency split by phase (view/business/data)
- Idempotency cache hit / replay count

**Alerts:**
- p95 > budget for 5 min (per route)
- Cache hit < 80% for 10 min
- DLQ depth > N for 5 min
- DB replica lag > 1 s for 2 min
- 5xx error rate > 0.5% for 5 min
- SLO budget burn rate > 14.4× (fast) or > 6× (slow)

---

## 12. Enforcement summary (where each rule lives)

| Rule | Enforcement |
|---|---|
| Write-through-queue | Semgrep rule: `db.insert/update/delete` outside `consumers/**` → fail; route lint requires `enqueue()` |
| Cache-first read | Repo wrapper `read(key, loader)` mandatory; direct repo `select` outside this wrapper → fail |
| Cache failure → DB | Built into wrapper with circuit breaker; integration test injects Redis down |
| DLQ on every consumer | Consumer factory mandates `retryPolicy` + `dlqTopic`; CI checks |
| API versioning | URL must match `/v\d+/`; OpenAPI lint; SDK gen pinned per major |
| Idempotency | Fastify plugin `withIdempotency` required on every non-GET; missing → CI fail |
| 3-second budget | k6 gates + per-route SLO config in `service.yaml`; release gate compares actuals |
| Phase budgets (1s each) | OTel span budgets in service.yaml; nightly report; alert on regression |
| Cross-service DB joins (still forbidden) | Postgres role grants + Semgrep + Claude code-review |

---

## 13. Reference: service-level boilerplate

```ts
// every Fastify route looks like this
app.post('/v1/resource', {
  schema: { body: createSchema, response: { 202: jobAccepted } },
  preHandler: [withTenantContext, withAuth(['role.x']), withIdempotency()],
}, async (req, reply) => {
  const start = req.startSpan('phase:business');
  const cmd = toCommand(req);                                  // pure
  await queue.publish('finance.commands.journal', cmd, {
    messageId: req.idempotencyKey,
    partitionKey: req.tenantId,
  });
  start.end();
  return reply.code(202).send({
    jobId: cmd.id, status: 'queued',
    pollUrl: `/v1/jobs/${cmd.id}`,
  });
});
```

```ts
// every read goes through this wrapper
export const getJournal = (id: string) =>
  cache.getOrLoad(
    `finance:${ctx.tenantId}:journal:v1:${id}`,
    300,
    () => repo.findJournal(id),         // hits replica
  );
```

```ts
// every consumer follows this skeleton
queue.consume('finance.commands.journal', {
  retries: 5, backoff: 'expoJitter', dlq: 'finance.dlq',
  idempotencyFrom: 'messageId',
  handle: async (msg, tx) => {
    await repo.insertJournal(tx, msg.payload);
    await cache.invalidateAndSet(`finance:${msg.tenantId}:journal:v1:${msg.payload.id}`, msg.payload);
    await events.publish('finance.events.journal.posted', toEvent(msg));
  },
});
```

---

## 14. Quick checklist (release gate)

- [ ] All non-GET routes require `Idempotency-Key`
- [ ] All writes use `queue.publish` (Semgrep clean)
- [ ] All reads use `cache.getOrLoad` (Semgrep clean)
- [ ] All consumers declare `retries`, `backoff`, `dlq`
- [ ] All routes have OpenAPI under `/v1/` (or higher) with deprecation metadata where applicable
- [ ] k6 baseline (1k TPS) + peak (5k TPS) green
- [ ] p95 end-to-end ≤ 3,000 ms; view ≤ 1s, business ≤ 1s, data ≤ 1s
- [ ] Chaos drill: Redis down → reads still served from DB; DLQ shows zero loss
- [ ] DR drill: replay last hour from event log into a clean DB → state matches
- [ ] Dashboards + alerts deployed per service
