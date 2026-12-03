import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[1])); sys.path.insert(0, str(Path(__file__).parent))
import synth
from fplwh import etl, olap, value


def test_star_schema_loads_and_joins(tmp_path):
    synth.write(tmp_path / "d"); b, h = etl.extract(tmp_path / "d"); t = etl.transform(b, h)
    con = etl.load(t, tmp_path / "w.sqlite")
    n = con.execute("SELECT COUNT(*) FROM fact_player_gw f JOIN dim_player p USING(player_id) JOIN dim_team USING(team_id)").fetchone()[0]
    assert n == len(t["fact_player_gw"]) == 120 * 12


def test_roll_up_totals_agree(tmp_path):
    synth.write(tmp_path / "d"); b, h = etl.extract(tmp_path / "d"); t = etl.transform(b, h); con = etl.load(t, tmp_path / "w.sqlite")
    ru = olap.roll_up(con)
    total = ru[(ru.club == "ALL")].points.iloc[0]
    assert total == t["fact_player_gw"].total_points.sum() == ru[(ru.position == "ALL") & (ru.club != "ALL")].points.sum()


def test_price_bands_are_a_concept_hierarchy():
    assert etl.band("MID", 5.5) == "budget" and etl.band("MID", 7.5) == "mid-range" and etl.band("MID", 12.0) == "premium"


def test_xpts_recovers_the_generating_weights(tmp_path):
    synth.write(tmp_path / "d", n=400); b, h = etl.extract(tmp_path / "d"); t = etl.transform(b, h)
    f, coefs = value.xpts_model(t["fact_player_gw"], t["dim_player"])
    assert abs(coefs["FWD"]["expected_goals"] - 4) < 1.0 and abs(coefs["MID"]["expected_assists"] - 3) < 1.0


def test_run_end_to_end(tmp_path, monkeypatch):
    import run
    synth.write(tmp_path / "data"); monkeypatch.setattr(run, "DATA", tmp_path / "data"); monkeypatch.setattr(run, "FIG", tmp_path)
    monkeypatch.setattr(run, "ROOT", tmp_path); run.main()
    assert (tmp_path / "overpriced_map.png").exists()
