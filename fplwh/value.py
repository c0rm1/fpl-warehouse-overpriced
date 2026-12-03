"""Overpriced or underpriced?

1. Expected points (xPts) per appearance: regress FPL points on the underlying numbers (xG, xA, xGC,
   a 60-minute flag) within each position, so luck (a deflected goal, a missed penalty) is stripped out.
2. Fair price: within each position, regress price on xPts per appearance.
3. Overpriced = actual price - fair price > 0: you're paying for points the underlying numbers don't support.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

TERMS = ["expected_goals", "expected_assists", "expected_goals_conceded", "played_60", "played"]
# goalkeepers almost never have xG or xA (the columns are near-empty and the fit explodes); saves earn them points instead
TERMS_GKP = ["expected_goals_conceded", "saves", "played_60", "played"]


def xpts_model(fact: pd.DataFrame, players: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    f = fact.merge(players[["player_id", "position"]], on="player_id", suffixes=("", "_p"))
    f = f[f.minutes > 0].copy()
    f["played_60"] = (f.minutes >= 60).astype(float); f["played"] = 1.0
    coefs = {}
    f["xpts"] = np.nan
    for pos, g in f.groupby("position"):
        terms = TERMS_GKP if pos == "GKP" else TERMS
        X = g[terms].to_numpy(float); y = g.total_points.to_numpy(float)
        w, *_ = np.linalg.lstsq(X, y, rcond=None)          # no separate intercept: 'played' is the appearance points
        coefs[pos] = dict(zip(terms, np.round(w, 3)))
        f.loc[g.index, "xpts"] = X @ w
    return f, coefs


def fair_prices(f: pd.DataFrame, players: pd.DataFrame, min_minutes: int = 450) -> pd.DataFrame:
    """Within each position, regress xPts per appearance on price (price is set in advance and measured
    without error, so it belongs on the x-axis; regressing price on the noisy xPts instead flattens the
    line and makes every premium player look overpriced). The fair price of a player is the price at
    which the market line delivers his xPts: fair = (xPts - a) / b."""
    agg = f.groupby("player_id").agg(apps=("minutes", "size"), minutes=("minutes", "sum"), points=("total_points", "sum"), xpts=("xpts", "sum")).reset_index()
    agg = agg[agg.minutes >= min_minutes].merge(players, on="player_id")
    agg["pts_per_app"] = agg.points / agg.apps
    # empirical-Bayes shrinkage: 13 gameweeks is a small sample, so each player's xPts per appearance is pulled
    # towards his position's mean in proportion to how noisy it is (reliability = between / (between + within / apps))
    raw = agg.xpts / agg.apps; agg["xpts_raw"] = raw; agg["xpts_per_app"] = raw
    within = f.groupby("player_id").xpts.var().reindex(agg.player_id).to_numpy()
    agg["within_var"] = within
    for pos, g in agg.groupby("position"):
        w = np.nanmean(g.within_var); between = max(np.var(g.xpts_raw) - np.mean(w / g.apps), 1e-6)
        rel = between / (between + w / g.apps)
        agg.loc[g.index, "reliability"] = rel
        agg.loc[g.index, "xpts_per_app"] = g.xpts_raw.mean() + rel * (g.xpts_raw - g.xpts_raw.mean())
    agg["fair_price"] = np.nan; agg["market_xpts"] = np.nan
    for pos, g in agg.groupby("position"):
        A = np.c_[np.ones(len(g)), g.price_now]; (a, b), *_ = np.linalg.lstsq(A, g.xpts_per_app, rcond=None)
        agg.loc[g.index, "market_xpts"] = a + b * g.price_now
        fair = (g.xpts_per_app - a) / b if b > 0 else np.nan
        agg.loc[g.index, "fair_price"] = np.clip(fair, g.price_now.min(), None)   # nobody is worth less than the cheapest player
    agg["overpriced_by"] = agg.price_now - agg.fair_price
    return agg.sort_values("overpriced_by", ascending=False)


def pick_xi(v: pd.DataFrame, overpriced: bool, shape=(("GKP", 1), ("DEF", 4), ("MID", 4), ("FWD", 2))) -> pd.DataFrame:
    """The most over- (or under-) priced 1-4-4-2. The overpriced side only considers players owned by at
    least 5% of managers: the question is which popular picks you're overpaying for."""
    out = []
    for pos, n in shape:
        g = v[v.position == pos]
        if overpriced:
            g = g[pd.to_numeric(g.selected_by_percent, errors="coerce") >= 5]
        g = g.sort_values("overpriced_by", ascending=not overpriced)
        out.append(g.head(n))
    return pd.concat(out)
