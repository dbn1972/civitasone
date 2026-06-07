# LGD Address Master — `location-service`

Canonical India address master data, keyed by **LGD (Local Government Directory)** codes published by the Ministry of Panchayati Raj, Government of India. Owned by **`location-service`** (table prefix `location_`). All other services link to addresses by opaque UUID and resolve details over the location-service API — never by SQL join.

## Why LGD codes

| Code | Authority | Scope | Stability |
|---|---|---|---|
| **LGD state code** | MoPR | All 36 states/UTs | Stable; versioned |
| **LGD district code** | MoPR | All ~760 districts, globally unique | Stable; versioned |
| **LGD block code** | MoPR | All ~7,200 blocks/sub-districts, globally unique | Versioned per administrative change |
| Census 2001 / 2011 | RGI | Legacy | Kept as alternates for joins with older datasets |

LGD codes are the **primary key** because they:
- Are issued and maintained by the Government of India.
- Survive renames (only `name` + `version` change; code is stable).
- Are required for compliance reporting (GST, PFMS, e-invoice, GFR).
- Avoid the duplication/typo class of bugs in free-text city/state fields.

## Layout

```
master_data/lgd/
├── README.md                  ← you are here
├── scripts/
│   └── normalize_lgd.py       ← reads /LGD_Code/*.csv → JSON + SQL
├── sql/
│   └── 01_schema.sql          ← PostgreSQL DDL for location-service
├── drizzle/
│   └── schema.ts              ← Drizzle ORM mirror (TypeScript)
└── data/                      ← generated; safe to regenerate
    ├── lgd_states.json        (36 rows)
    ├── lgd_districts.json     (763 rows)
    ├── lgd_blocks.json        (7,233 rows)
    └── lgd_seed.sql           (idempotent INSERTs with ON CONFLICT)
```

Source CSVs live in [`LGD_Code/`](../../LGD_Code/) at the repo root: `1-state.csv`, `2-district.csv`, `blocks.csv`.

## Regenerate

```bash
python3 master_data/lgd/scripts/normalize_lgd.py
# → states=36 districts=763 blocks=7233
```

The script is idempotent. The SQL it emits is also idempotent (`ON CONFLICT … DO UPDATE`), so re-running the seed never duplicates rows.

## Apply schema + seed

```bash
psql "$DATABASE_URL_LOCATION" -f master_data/lgd/sql/01_schema.sql
psql "$DATABASE_URL_LOCATION" -f master_data/lgd/data/lgd_seed.sql
```

`$DATABASE_URL_LOCATION` is the location-service's own DB role — it has `USAGE` only on the `location_*` schema, per the platform's no-cross-service-DB rule.

## Tables (owned by location-service only)

| Table | PK | Purpose |
|---|---|---|
| `location_countries` | `iso2` | ISO 3166 country list (seeded with `IN`) |
| `location_states` | `lgd_state_code` | 36 states + UTs |
| `location_districts` | `lgd_district_code` | Districts, FK → states |
| `location_blocks` | `lgd_block_code` | Blocks/sub-districts, FK → districts + states |
| `location_addresses` | `id` (UUID) | Tenant-scoped addresses; line1/2, PIN, lat/lng, LGD hierarchy refs |

PIN code is validated by check constraint for India: `^[1-9][0-9]{5}$`.

## API surface (consumed by every other service)

Standard CivitasOne envelope, versioned, idempotent, tenant-scoped:

| Method + Path | Purpose |
|---|---|
| `GET  /v1/countries` | List supported countries |
| `GET  /v1/states?country=IN` | List 36 states/UTs |
| `GET  /v1/states/{lgdStateCode}` | One state |
| `GET  /v1/districts?stateCode={lgd}` | Districts of a state (cascading dropdown) |
| `GET  /v1/districts/{lgdDistrictCode}` | One district |
| `GET  /v1/blocks?districtCode={lgd}` | Blocks of a district (cascading dropdown) |
| `GET  /v1/blocks/{lgdBlockCode}` | One block |
| `GET  /v1/pincodes/{pin}/suggest` | Suggest state/district/block from PIN |
| `POST /v1/addresses` *(202)* | Create an address (write-through-queue) |
| `GET  /v1/addresses/{id}` | Fetch by UUID (cache-first) |
| `PATCH /v1/addresses/{id}` *(202)* | Update (versioned, idempotent) |
| `POST /v1/addresses/{id}:verify` | Mark verified (geocode + LGD match) |

All read endpoints are cache-first (Redis, TTL 24 h for reference data, 5 min for `addresses`). All write endpoints require `Idempotency-Key` and emit:
- `location.address.created` / `location.address.updated` / `location.address.verified` (versioned events).
- `location.address.audited` (consumed by audit-service).

## How **Offices** (and any consumer) link

Offices, employees, vendors, customers, tickets — anything with an address — store **only**:

```sql
address_id UUID NOT NULL    -- → location_addresses.id (no FK across services)
```

Plus a **denormalized cache** that the consumer keeps in sync via the event bus:

```sql
-- example: tenant-service owns tenant_offices
CREATE TABLE tenant_offices (
  id                 UUID PRIMARY KEY,
  tenant_id          UUID NOT NULL,
  code               TEXT NOT NULL,           -- 'HQ-DEL', 'BRH-MUM-01'
  name               TEXT NOT NULL,
  type               TEXT NOT NULL,           -- HEAD_OFFICE | BRANCH | WAREHOUSE | SITE | …
  address_id         UUID NOT NULL,           -- → location-service (opaque)
  -- denormalized snapshot, refreshed on location.address.* events
  pin_code           TEXT NOT NULL,
  lgd_state_code     INTEGER NOT NULL,
  lgd_district_code  INTEGER NOT NULL,
  lgd_block_code     INTEGER,
  state_name         TEXT NOT NULL,
  district_name      TEXT NOT NULL,
  block_name         TEXT,
  address_version    INTEGER NOT NULL,        -- version of the snapshot
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (tenant_id, code)
);
```

### Flow when creating an Office

```mermaid
sequenceDiagram
  participant UI as Web UI
  participant T as tenant-service
  participant L as location-service
  participant Q as Event Bus
  UI->>L: POST /v1/addresses (line1, pin, lgdState, lgdDistrict, lgdBlock?)
  L-->>UI: 202 { addressId }
  UI->>T: POST /v1/offices { code, name, type, addressId }
  T->>L: GET /v1/addresses/{addressId}  (cache-first)
  L-->>T: { pin, lgdState, lgdDistrict, lgdBlock, names }
  T->>T: insert tenant_offices with denormalized snapshot
  T->>Q: emit tenant.office.created
  Q-->>L: (no action)
  Note over T,L: If address later changes,<br/>location.address.updated event<br/>triggers T to refresh its snapshot.
```

### Cascading dropdown shape (UI)

```
Country [India ▾]
  → State    [select from /v1/states]            (36 options)
    → District [select from /v1/districts?stateCode=…]
      → Block  [select from /v1/blocks?districtCode=…]   (optional)
```

Cache TTLs on these endpoints: 24 h on Redis + 1 h on browser `Cache-Control` — the lists move only a few times a year.

### PIN auto-fill

`GET /v1/pincodes/{pin}/suggest` returns the most likely `lgdStateCode` / `lgdDistrictCode` (and block if known) for an Indian PIN, derived from an internal PIN ↔ LGD mapping table populated from India Post + LGD data. The UI uses it to pre-select the cascading dropdowns; the user can override.

## Boundary rules (enforced)

1. **Only `location-service`** writes to `location_*` tables. Postgres role grants make any other DB role unable to even `SELECT` them.
2. Consumers store **only** the opaque `address_id` plus a denormalized snapshot. **No** SQL FK across services.
3. Cross-service reads → `GET /v1/addresses/{id}` (cache-first; p95 ≤ 150 ms; see [PERFORMANCE_DESIGN.md](../../PERFORMANCE_DESIGN.md)).
4. Cross-service invalidation → consume `location.address.updated` events, refresh the local denormalized snapshot. Never write back into `location_*`.
5. LGD reference tables (states/districts/blocks) are **append-or-version**, never deleted — historic transactions must remain resolvable.

## Versioning & updates from MoPR

LGD publishes periodic updates (new district carve-outs, renames). To refresh:

1. Drop new CSVs into `LGD_Code/` (same filenames).
2. Re-run `python3 master_data/lgd/scripts/normalize_lgd.py`.
3. Apply the regenerated `lgd_seed.sql` — `ON CONFLICT … DO UPDATE` upserts changed rows, leaves unchanged ones.
4. Bump the `version` column where MoPR bumps the LGD version; emit `location.state.updated` / `location.district.updated` / `location.block.updated` events so consumers refresh denormalized snapshots.

## Stats (current snapshot)

- **States/UTs:** 36
- **Districts:** 763
- **Blocks:** 7,233
- **Coverage:** all 28 states + 8 UTs of India

---

**See also:** [ARCHITECTURE.md](../../ARCHITECTURE.md) (service boundaries), [PERFORMANCE_DESIGN.md](../../PERFORMANCE_DESIGN.md) (cache-first + write-through-queue), [MASTER_BUILD_BRIEF.md](../../MASTER_BUILD_BRIEF.md) §16 (service map).
