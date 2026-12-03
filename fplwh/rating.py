"""An Opta-based performance rating without paying for Opta: FPL's Bonus Points System.

BPS is FPL's per-match score built from Opta event data: tackles, clearances/blocks/interceptions,
recoveries, key passes, big chances created, shots on target, saves... and also goals, assists and clean
sheets. Those last three already earn FPL points directly, so they are taken back out:

    underlying BPS = BPS - goal BPS (24 GK/DEF, 18 MID, 12 FWD) - 9 per assist - 12 per clean sheet (GK/DEF)

What's left is the rest of a player's game: the work that FPL points mostly don't pay for. Per 90
minutes, within position, it gives two gaps:

    points gap  = actual FPL points per 90 - what his underlying play predicts   (negative: points undersell him)
    price gap   = underlying play per 90 - what his price predicts               (positive: cheap for how he plays)

Hidden gems are players both gaps favour; both gaps are in standard deviations so positions compare.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

GOAL_BPS = {"GKP": 24, "DEF": 24, "MID": 18, "FWD": 12}


def underlying(fact: pd.DataFrame, players: pd.DataFrame, min_minutes: int = 450) -> pd.DataFrame:
    f = fact.merge(players[["player_id", "position"]], on="player_id", suffixes=("", "_p"))
    f = f[f.minutes > 0].copy()
    for c in ("tackles", "recoveries", "clearances_blocks_interceptions", "goals_scored", "assists", "clean_sheets"):
        if c not in f:
            f[c] = 0                                   # older seasons' API rows lack the defensive columns
    f["goal_bps"] = f.goals_scored * f.position.map(GOAL_BPS)
    f["cs_bps"] = np.where(f.position.isin(["GKP", "DEF"]), 12 * f.clean_sheets, 0)
    f["underlying_bps"] = f.bps - f.goal_bps - 9 * f.assists - f.cs_bps
    a = f.groupby("player_id").agg(minutes=("minutes", "sum"), points=("total_points", "sum"), bps=("bps", "sum"),
                                   ubps=("underlying_bps", "sum"), tackles=("tackles", "sum"), recoveries=("recoveries", "sum"),
                                   cbit=("clearances_blocks_interceptions", "sum")).reset_index()
    a = a[a.minutes >= min_minutes].merge(players, on="player_id")
    per90 = 90 / a.minutes
    a["pts90"], a["ubps90"] = a.points * per90, a.ubps * per90
    return a


def gaps(a: pd.DataFrame) -> pd.DataFrame:
    a = a.copy()
    for pos, g in a.groupby("position"):
        X = np.c_[np.ones(len(g)), g.ubps90]; w, *_ = np.linalg.lstsq(X, g.pts90, rcond=None)
        r_pts = g.pts90 - X @ w
        X2 = np.c_[np.ones(len(g)), g.price_now]; w2, *_ = np.linalg.lstsq(X2, g.ubps90, rcond=None)
        r_price = g.ubps90 - X2 @ w2
        a.loc[g.index, "points_gap_z"] = (r_pts / r_pts.std()).to_numpy()
        a.loc[g.index, "price_gap_z"] = (r_price / r_price.std()).to_numpy()
        a.loc[g.index, "pts90_expected"] = X @ w
    a["gem_score"] = a.price_gap_z - a.points_gap_z            # cheap for how he plays AND his points undersell him
    return a.sort_values("gem_score", ascending=False)
