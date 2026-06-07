"""
Normalize LGD (Local Government Directory) raw CSVs into clean reference data.

Inputs (relative to repo root /LGD_Code):
  1-state.csv      — 36 states/UTs
  2-district.csv   — districts
  blocks.csv       — blocks (sub-districts)

Outputs (written under master_data/lgd/data/):
  lgd_states.json
  lgd_districts.json
  lgd_blocks.json
  lgd_seed.sql           — idempotent INSERT … ON CONFLICT for PostgreSQL

The LGD code is the *primary* key for India government master data.
Census 2001 / Census 2011 codes are kept as alternates for legacy joins.
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
LGD_RAW = REPO_ROOT / "LGD_Code"
OUT_DIR = REPO_ROOT / "master_data" / "lgd" / "data"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _int_or_none(value: str) -> int | None:
    value = (value or "").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _title(value: str) -> str:
    # Reference data is shouting-case; normalize to Title Case while
    # preserving acronyms like UT, NCT, NCR.
    cleaned = re.sub(r"\s+", " ", (value or "").strip())
    parts = []
    for token in cleaned.split(" "):
        if token.upper() in {"UT", "NCT", "NCR", "AP", "MP", "UP", "HP", "JK", "TN", "WB"}:
            parts.append(token.upper())
        else:
            parts.append(token.capitalize())
    return " ".join(parts)


def load_states() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with (LGD_RAW / "1-state.csv").open(encoding="utf-8-sig") as fh:
        reader = csv.reader(fh)
        next(reader)  # header
        for row in reader:
            if len(row) < 8:
                continue
            sno, code, version, name_en, name_local, c2001, c2011, kind = row[:8]
            rows.append(
                {
                    "lgd_state_code": int(code),
                    "version": _int_or_none(version) or 1,
                    "name": _title(name_en),
                    "name_local": (name_local or name_en).strip() or None,
                    "census_2001_code": _int_or_none(c2001),
                    "census_2011_code": _int_or_none(c2011),
                    "type": "UT" if (kind or "").strip().upper() == "U" else "STATE",
                }
            )
    rows.sort(key=lambda r: r["lgd_state_code"])
    return rows


def load_districts() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with (LGD_RAW / "2-district.csv").open(encoding="utf-8-sig") as fh:
        reader = csv.reader(fh)
        next(reader)  # header
        for row in reader:
            if len(row) < 6:
                continue
            state_code, _state_name, dist_code, dist_name, c2001, c2011 = row[:6]
            rows.append(
                {
                    "lgd_state_code": int(state_code),
                    "lgd_district_code": int(dist_code),
                    "name": _title(dist_name),
                    "census_2001_code": _int_or_none(c2001),
                    "census_2011_code": _int_or_none(c2011),
                }
            )
    rows.sort(key=lambda r: (r["lgd_state_code"], r["lgd_district_code"]))
    return rows


def load_blocks() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with (LGD_RAW / "blocks.csv").open(encoding="utf-8-sig") as fh:
        reader = csv.reader(fh)
        next(reader)  # header
        for row in reader:
            if len(row) < 8:
                continue
            (
                _sno,
                state_code,
                _state_name,
                dist_code,
                _dist_name,
                block_code,
                version,
                block_name_en,
                *rest,
            ) = row
            block_name_local = rest[0] if rest else ""
            rows.append(
                {
                    "lgd_state_code": int(state_code),
                    "lgd_district_code": int(dist_code),
                    "lgd_block_code": int(block_code),
                    "version": _int_or_none(version) or 1,
                    "name": _title(block_name_en),
                    "name_local": (block_name_local or block_name_en).strip() or None,
                }
            )
    rows.sort(
        key=lambda r: (r["lgd_state_code"], r["lgd_district_code"], r["lgd_block_code"])
    )
    return rows


def _sql_str(value: Any) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, (int, float)):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


def emit_sql(states, districts, blocks) -> str:
    lines: list[str] = [
        "-- Generated from LGD_Code by master_data/lgd/scripts/normalize_lgd.py",
        "-- Source: Local Government Directory, MoPR, Government of India.",
        "-- Idempotent: safe to re-run.",
        "BEGIN;",
        "",
    ]

    lines.append("-- States and UTs (36 rows)")
    for r in states:
        lines.append(
            "INSERT INTO location_states "
            "(lgd_state_code, version, name, name_local, census_2001_code, census_2011_code, type) "
            "VALUES ("
            f"{r['lgd_state_code']}, {r['version']}, {_sql_str(r['name'])}, "
            f"{_sql_str(r['name_local'])}, {_sql_str(r['census_2001_code'])}, "
            f"{_sql_str(r['census_2011_code'])}, {_sql_str(r['type'])}"
            ") ON CONFLICT (lgd_state_code) DO UPDATE SET "
            "version = EXCLUDED.version, name = EXCLUDED.name, "
            "name_local = EXCLUDED.name_local, "
            "census_2001_code = EXCLUDED.census_2001_code, "
            "census_2011_code = EXCLUDED.census_2011_code, "
            "type = EXCLUDED.type;"
        )

    lines.append("")
    lines.append(f"-- Districts ({len(districts)} rows)")
    for r in districts:
        lines.append(
            "INSERT INTO location_districts "
            "(lgd_district_code, lgd_state_code, name, census_2001_code, census_2011_code) "
            "VALUES ("
            f"{r['lgd_district_code']}, {r['lgd_state_code']}, {_sql_str(r['name'])}, "
            f"{_sql_str(r['census_2001_code'])}, {_sql_str(r['census_2011_code'])}"
            ") ON CONFLICT (lgd_district_code) DO UPDATE SET "
            "lgd_state_code = EXCLUDED.lgd_state_code, name = EXCLUDED.name, "
            "census_2001_code = EXCLUDED.census_2001_code, "
            "census_2011_code = EXCLUDED.census_2011_code;"
        )

    lines.append("")
    lines.append(f"-- Blocks / sub-districts ({len(blocks)} rows)")
    for r in blocks:
        lines.append(
            "INSERT INTO location_blocks "
            "(lgd_block_code, lgd_district_code, lgd_state_code, version, name, name_local) "
            "VALUES ("
            f"{r['lgd_block_code']}, {r['lgd_district_code']}, {r['lgd_state_code']}, "
            f"{r['version']}, {_sql_str(r['name'])}, {_sql_str(r['name_local'])}"
            ") ON CONFLICT (lgd_block_code) DO UPDATE SET "
            "lgd_district_code = EXCLUDED.lgd_district_code, "
            "lgd_state_code = EXCLUDED.lgd_state_code, "
            "version = EXCLUDED.version, name = EXCLUDED.name, "
            "name_local = EXCLUDED.name_local;"
        )

    lines.append("")
    lines.append("COMMIT;")
    return "\n".join(lines) + "\n"


def main() -> None:
    states = load_states()
    districts = load_districts()
    blocks = load_blocks()

    (OUT_DIR / "lgd_states.json").write_text(json.dumps(states, indent=2, ensure_ascii=False))
    (OUT_DIR / "lgd_districts.json").write_text(json.dumps(districts, indent=2, ensure_ascii=False))
    (OUT_DIR / "lgd_blocks.json").write_text(json.dumps(blocks, indent=2, ensure_ascii=False))
    (OUT_DIR / "lgd_seed.sql").write_text(emit_sql(states, districts, blocks))

    print(f"states={len(states)} districts={len(districts)} blocks={len(blocks)}")
    print(f"wrote → {OUT_DIR}")


if __name__ == "__main__":
    main()
