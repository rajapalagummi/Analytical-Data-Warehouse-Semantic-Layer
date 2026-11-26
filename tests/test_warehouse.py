import os
import sys
import duckdb

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.data_generator import generate_buildings, generate_time_dim, generate_energy_readings, generate_ll97_compliance, load_to_duckdb


def test_buildings_unique_ids_and_valid_types():
    b = generate_buildings(50)
    assert b["building_id"].is_unique
    assert len(b) == 50
    assert b["total_sqft"].between(5000, 500000).all()


def test_time_dim_covers_three_years():
    t = generate_time_dim()
    assert len(t) == 1096
    assert t["date_id"].is_unique
    assert set(t["season"]) == {"Winter", "Spring", "Summer", "Fall"}


def test_readings_reference_known_buildings_and_dates():
    b = generate_buildings(5)
    t = generate_time_dim()
    r = generate_energy_readings(b, t)
    assert len(r) == 5 * 500
    assert set(r["building_id"]) <= set(b["building_id"])
    assert set(r["date_id"]) <= set(t["date_id"])
    assert (r["kwh_consumed"] > 0).all()
    assert set(r["data_quality_flag"]) <= {"VALID", "ESTIMATED", "MISSING"}


def test_compliance_penalty_only_when_over_limit():
    c = generate_ll97_compliance(generate_buildings(20))
    assert len(c) == 60
    assert (c.loc[c["compliant"], "penalty_usd"] == 0).all()
    assert (c.loc[~c["compliant"], "carbon_over_kg"] > 0).all()


def test_load_to_duckdb_creates_raw_tables(tmp_path):
    db = str(tmp_path / "w.duckdb")
    stats = load_to_duckdb(db)
    con = duckdb.connect(db)
    tables = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
    assert {"raw_buildings", "raw_time_dim", "raw_weather", "raw_energy_readings", "raw_ll97_compliance"} <= tables
    assert con.execute("SELECT COUNT(*) FROM raw_energy_readings").fetchone()[0] == stats["readings"]
    con.close()
