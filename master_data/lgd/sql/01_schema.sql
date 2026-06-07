-- ============================================================================
-- location-service — schema (PostgreSQL 16)
-- LGD (Local Government Directory) based India address master.
-- Owner: location-service. Table prefix: location_. No cross-service joins.
-- Source of truth: Ministry of Panchayati Raj LGD, Govt. of India.
-- ============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- 1. Countries (kept minimal; LGD only covers India = IN)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS location_countries (
  iso2            CHAR(2)      PRIMARY KEY,           -- 'IN'
  iso3            CHAR(3)      NOT NULL UNIQUE,        -- 'IND'
  name            TEXT         NOT NULL,
  dialing_code    TEXT,
  created_at      TIMESTAMPTZ  NOT NULL DEFAULT now(),
  updated_at      TIMESTAMPTZ  NOT NULL DEFAULT now()
);

INSERT INTO location_countries (iso2, iso3, name, dialing_code)
VALUES ('IN', 'IND', 'India', '+91')
ON CONFLICT (iso2) DO NOTHING;

-- ---------------------------------------------------------------------------
-- 2. States / Union Territories (LGD state code = 2-digit numeric, e.g. 28, 35)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS location_states (
  lgd_state_code     INTEGER      PRIMARY KEY,         -- canonical LGD code
  country_iso2       CHAR(2)      NOT NULL DEFAULT 'IN' REFERENCES location_countries(iso2),
  version            INTEGER      NOT NULL DEFAULT 1,
  name               TEXT         NOT NULL,
  name_local         TEXT,                              -- Hindi / local script
  census_2001_code   INTEGER,
  census_2011_code   INTEGER,
  type               TEXT         NOT NULL CHECK (type IN ('STATE','UT')),
  is_active          BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at         TIMESTAMPTZ  NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_location_states_name      ON location_states (lower(name));
CREATE INDEX IF NOT EXISTS idx_location_states_census11  ON location_states (census_2011_code);

-- ---------------------------------------------------------------------------
-- 3. Districts (LGD district code is globally unique)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS location_districts (
  lgd_district_code  INTEGER      PRIMARY KEY,
  lgd_state_code     INTEGER      NOT NULL REFERENCES location_states(lgd_state_code) ON DELETE RESTRICT,
  name               TEXT         NOT NULL,
  census_2001_code   INTEGER,
  census_2011_code   INTEGER,
  is_active          BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at         TIMESTAMPTZ  NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_location_districts_state  ON location_districts (lgd_state_code);
CREATE INDEX IF NOT EXISTS idx_location_districts_name   ON location_districts (lower(name));
CREATE INDEX IF NOT EXISTS idx_location_districts_c11    ON location_districts (census_2011_code);

-- ---------------------------------------------------------------------------
-- 4. Blocks / sub-districts (LGD block code is globally unique)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS location_blocks (
  lgd_block_code     INTEGER      PRIMARY KEY,
  lgd_district_code  INTEGER      NOT NULL REFERENCES location_districts(lgd_district_code) ON DELETE RESTRICT,
  lgd_state_code     INTEGER      NOT NULL REFERENCES location_states(lgd_state_code)       ON DELETE RESTRICT,
  version            INTEGER      NOT NULL DEFAULT 1,
  name               TEXT         NOT NULL,
  name_local         TEXT,
  is_active          BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at         TIMESTAMPTZ  NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_location_blocks_district  ON location_blocks (lgd_district_code);
CREATE INDEX IF NOT EXISTS idx_location_blocks_state     ON location_blocks (lgd_state_code);
CREATE INDEX IF NOT EXISTS idx_location_blocks_name      ON location_blocks (lower(name));

-- ---------------------------------------------------------------------------
-- 5. Addresses (canonical, tenant-scoped, LGD-linked)
--    Other services (hrms, finance, procurement, …) DO NOT join this table.
--    They store `address_id` (opaque UUID) and call the location-service API.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS location_addresses (
  id                 UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id          UUID         NOT NULL,
  -- Free-form lines
  line1              TEXT         NOT NULL,
  line2              TEXT,
  landmark           TEXT,
  -- Administrative hierarchy via LGD codes (state/district mandatory, block optional)
  country_iso2       CHAR(2)      NOT NULL DEFAULT 'IN' REFERENCES location_countries(iso2),
  lgd_state_code     INTEGER      NOT NULL REFERENCES location_states(lgd_state_code),
  lgd_district_code  INTEGER      NOT NULL REFERENCES location_districts(lgd_district_code),
  lgd_block_code     INTEGER               REFERENCES location_blocks(lgd_block_code),
  -- Postal + geo
  postal_code        TEXT         NOT NULL,                              -- 6-digit PIN for India
  latitude           NUMERIC(9,6),
  longitude          NUMERIC(9,6),
  -- Lineage / audit
  source             TEXT         NOT NULL DEFAULT 'manual',             -- manual | import | geocoded
  verified_at        TIMESTAMPTZ,
  version            INTEGER      NOT NULL DEFAULT 1,
  created_at         TIMESTAMPTZ  NOT NULL DEFAULT now(),
  created_by         UUID,
  updated_at         TIMESTAMPTZ  NOT NULL DEFAULT now(),
  updated_by         UUID,
  CONSTRAINT chk_pin_in CHECK (country_iso2 <> 'IN' OR postal_code ~ '^[1-9][0-9]{5}$')
);

CREATE INDEX IF NOT EXISTS idx_location_addresses_tenant   ON location_addresses (tenant_id);
CREATE INDEX IF NOT EXISTS idx_location_addresses_state    ON location_addresses (lgd_state_code);
CREATE INDEX IF NOT EXISTS idx_location_addresses_district ON location_addresses (lgd_district_code);
CREATE INDEX IF NOT EXISTS idx_location_addresses_block    ON location_addresses (lgd_block_code);
CREATE INDEX IF NOT EXISTS idx_location_addresses_pin      ON location_addresses (postal_code);

-- ---------------------------------------------------------------------------
-- 6. Office address linkage (illustrative; lives in *consumer* service schema).
--    Shown here for clarity — the actual table is owned by tenant-service or
--    hrms-service, NOT location-service. The consumer holds only the opaque
--    address_id and resolves details by calling location-service.
--
--    Example shape (DO NOT create here in production):
--
--    CREATE TABLE tenant_offices (
--      id                 UUID PRIMARY KEY,
--      tenant_id          UUID NOT NULL,
--      code               TEXT NOT NULL,        -- 'HQ-DEL', 'BRH-MUM-01'
--      name               TEXT NOT NULL,
--      address_id         UUID NOT NULL,        -- → location-service.location_addresses.id
--      -- denormalized cache (refreshed by event on address change):
--      lgd_state_code     INTEGER NOT NULL,
--      lgd_district_code  INTEGER NOT NULL,
--      lgd_block_code     INTEGER,
--      …
--    );
-- ---------------------------------------------------------------------------

COMMIT;
