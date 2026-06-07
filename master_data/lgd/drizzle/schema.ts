// ============================================================================
// location-service — Drizzle schema (TypeScript)
// LGD (Local Government Directory) based India address master.
// Mirrors master_data/lgd/sql/01_schema.sql exactly.
// ============================================================================
import {
  pgTable,
  integer,
  text,
  uuid,
  timestamp,
  boolean,
  numeric,
  char,
  index,
  check,
} from "drizzle-orm/pg-core";
import { sql } from "drizzle-orm";

export const locationCountries = pgTable("location_countries", {
  iso2: char("iso2", { length: 2 }).primaryKey(),
  iso3: char("iso3", { length: 3 }).notNull().unique(),
  name: text("name").notNull(),
  dialingCode: text("dialing_code"),
  createdAt: timestamp("created_at", { withTimezone: true }).notNull().defaultNow(),
  updatedAt: timestamp("updated_at", { withTimezone: true }).notNull().defaultNow(),
});

export const locationStates = pgTable(
  "location_states",
  {
    lgdStateCode: integer("lgd_state_code").primaryKey(),
    countryIso2: char("country_iso2", { length: 2 })
      .notNull()
      .default("IN")
      .references(() => locationCountries.iso2),
    version: integer("version").notNull().default(1),
    name: text("name").notNull(),
    nameLocal: text("name_local"),
    census2001Code: integer("census_2001_code"),
    census2011Code: integer("census_2011_code"),
    type: text("type").notNull(), // 'STATE' | 'UT'
    isActive: boolean("is_active").notNull().default(true),
    createdAt: timestamp("created_at", { withTimezone: true }).notNull().defaultNow(),
    updatedAt: timestamp("updated_at", { withTimezone: true }).notNull().defaultNow(),
  },
  (t) => ({
    nameIdx: index("idx_location_states_name").on(sql`lower(${t.name})`),
    census11Idx: index("idx_location_states_census11").on(t.census2011Code),
    typeChk: check("chk_states_type", sql`${t.type} IN ('STATE','UT')`),
  })
);

export const locationDistricts = pgTable(
  "location_districts",
  {
    lgdDistrictCode: integer("lgd_district_code").primaryKey(),
    lgdStateCode: integer("lgd_state_code")
      .notNull()
      .references(() => locationStates.lgdStateCode),
    name: text("name").notNull(),
    census2001Code: integer("census_2001_code"),
    census2011Code: integer("census_2011_code"),
    isActive: boolean("is_active").notNull().default(true),
    createdAt: timestamp("created_at", { withTimezone: true }).notNull().defaultNow(),
    updatedAt: timestamp("updated_at", { withTimezone: true }).notNull().defaultNow(),
  },
  (t) => ({
    stateIdx: index("idx_location_districts_state").on(t.lgdStateCode),
    nameIdx: index("idx_location_districts_name").on(sql`lower(${t.name})`),
    c11Idx: index("idx_location_districts_c11").on(t.census2011Code),
  })
);

export const locationBlocks = pgTable(
  "location_blocks",
  {
    lgdBlockCode: integer("lgd_block_code").primaryKey(),
    lgdDistrictCode: integer("lgd_district_code")
      .notNull()
      .references(() => locationDistricts.lgdDistrictCode),
    lgdStateCode: integer("lgd_state_code")
      .notNull()
      .references(() => locationStates.lgdStateCode),
    version: integer("version").notNull().default(1),
    name: text("name").notNull(),
    nameLocal: text("name_local"),
    isActive: boolean("is_active").notNull().default(true),
    createdAt: timestamp("created_at", { withTimezone: true }).notNull().defaultNow(),
    updatedAt: timestamp("updated_at", { withTimezone: true }).notNull().defaultNow(),
  },
  (t) => ({
    distIdx: index("idx_location_blocks_district").on(t.lgdDistrictCode),
    stateIdx: index("idx_location_blocks_state").on(t.lgdStateCode),
    nameIdx: index("idx_location_blocks_name").on(sql`lower(${t.name})`),
  })
);

export const locationAddresses = pgTable(
  "location_addresses",
  {
    id: uuid("id").primaryKey().defaultRandom(),
    tenantId: uuid("tenant_id").notNull(),
    line1: text("line1").notNull(),
    line2: text("line2"),
    landmark: text("landmark"),
    countryIso2: char("country_iso2", { length: 2 })
      .notNull()
      .default("IN")
      .references(() => locationCountries.iso2),
    lgdStateCode: integer("lgd_state_code")
      .notNull()
      .references(() => locationStates.lgdStateCode),
    lgdDistrictCode: integer("lgd_district_code")
      .notNull()
      .references(() => locationDistricts.lgdDistrictCode),
    lgdBlockCode: integer("lgd_block_code").references(() => locationBlocks.lgdBlockCode),
    postalCode: text("postal_code").notNull(),
    latitude: numeric("latitude", { precision: 9, scale: 6 }),
    longitude: numeric("longitude", { precision: 9, scale: 6 }),
    source: text("source").notNull().default("manual"),
    verifiedAt: timestamp("verified_at", { withTimezone: true }),
    version: integer("version").notNull().default(1),
    createdAt: timestamp("created_at", { withTimezone: true }).notNull().defaultNow(),
    createdBy: uuid("created_by"),
    updatedAt: timestamp("updated_at", { withTimezone: true }).notNull().defaultNow(),
    updatedBy: uuid("updated_by"),
  },
  (t) => ({
    tenantIdx: index("idx_location_addresses_tenant").on(t.tenantId),
    stateIdx: index("idx_location_addresses_state").on(t.lgdStateCode),
    distIdx: index("idx_location_addresses_district").on(t.lgdDistrictCode),
    blockIdx: index("idx_location_addresses_block").on(t.lgdBlockCode),
    pinIdx: index("idx_location_addresses_pin").on(t.postalCode),
    pinChk: check(
      "chk_pin_in",
      sql`${t.countryIso2} <> 'IN' OR ${t.postalCode} ~ '^[1-9][0-9]{5}$'`
    ),
  })
);
