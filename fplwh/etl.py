"""Extract (the FPL API's JSON) -> Transform (clean, conform, add concept hierarchies) -> Load (a star schema in SQLite).

Star schema
    fact_player_gw   one row per player per fixture: points, minutes, goals, assists, xG, xA, xGC, price at the time
    dim_player       name, position, club (the club also links out to dim_team: that link is the snowflake)
    dim_team         club name, short name, FPL strength ratings
    dim_position     GKP / DEF / MID / FWD
    dim_gameweek     round -> month -> half of the season          (a concept hierarchy)
    dim_price_band   price -> budget / mid-range / premium         (a concept hierarchy built by binning)
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd

BANDS = {"GKP": (4.5, 5.0), "DEF": (4.5, 5.5), "MID": (6.0, 8.5), "FWD": (6.5, 8.5)}   # upper edges of budget / mid


def band(pos: str, price: float) -> str:
    lo, hi = BANDS[pos]
    return "budget" if price <= lo else "mid-range" if price <= hi else "premium"


def extract(data: Path):
    b = json.loads((data / "bootstrap.json").read_text())
    hist = pd.DataFrame(json.loads((data / "history.json").read_text()))
    return b, hist


def transform(b, hist):
    pos = pd.DataFrame(b["element_types"])[["id", "singular_name_short"]].rename(columns={"id": "position_id", "singular_name_short": "position"})
    team = pd.DataFrame(b["teams"])[["id", "name", "short_name", "strength", "strength_attack_home", "strength_defence_home"]].rename(columns={"id": "team_id"})
    el = pd.DataFrame(b["elements"])
    player = el[["id", "web_name", "first_name", "second_name", "team", "element_type", "now_cost", "selected_by_percent", "status"]].rename(
        columns={"id": "player_id", "team": "team_id", "element_type": "position_id"})
    player["price_now"] = player.now_cost / 10
    player = player.merge(pos, on="position_id").drop(columns="now_cost")
    ev = pd.DataFrame(b["events"])[["id", "deadline_time", "finished"]].rename(columns={"id": "round"})
    ev["deadline_time"] = pd.to_datetime(ev.deadline_time, utc=True)
    ev["month"] = ev.deadline_time.dt.strftime("%Y-%m"); ev["half"] = ev["round"].map(lambda r: "first half" if r <= 19 else "second half")
    f = hist.rename(columns={"element": "player_id"}).copy()
    for c in ("expected_goals", "expected_assists", "expected_goal_involvements", "expected_goals_conceded", "influence", "creativity", "threat", "ict_index"):
        if c in f:
            f[c] = pd.to_numeric(f[c], errors="coerce").fillna(0.0)
    f["price"] = f["value"] / 10
    f = f.merge(player[["player_id", "position"]], on="player_id", how="left")
    f["price_band"] = [band(p, v) for p, v in zip(f.position, f.price)]
    keep = ["player_id", "fixture", "round", "opponent_team", "was_home", "kickoff_time", "minutes", "total_points", "goals_scored", "assists",
            "clean_sheets", "goals_conceded", "bonus", "bps", "saves", "tackles", "recoveries", "clearances_blocks_interceptions", "defensive_contribution", "influence", "creativity", "threat", "expected_goals", "expected_assists", "expected_goals_conceded", "starts", "price", "price_band"]
    fact = f[[c for c in keep if c in f.columns]]
    pb = pd.DataFrame([{"position": p, "price_band": k} for p in BANDS for k in ("budget", "mid-range", "premium")])
    return {"dim_position": pos, "dim_team": team, "dim_player": player, "dim_gameweek": ev, "dim_price_band": pb, "fact_player_gw": fact}


def load(tables: dict, db: Path) -> sqlite3.Connection:
    con = sqlite3.connect(db)
    for name, df in tables.items():
        d = df.copy()
        for c in d.columns:
            if pd.api.types.is_datetime64_any_dtype(d[c]):
                d[c] = d[c].astype(str)
        d.to_sql(name, con, if_exists="replace", index=False)
    con.execute("CREATE INDEX IF NOT EXISTS ix_fact_player ON fact_player_gw(player_id)")
    con.execute("CREATE INDEX IF NOT EXISTS ix_fact_round ON fact_player_gw(round)")
    con.commit(); return con
