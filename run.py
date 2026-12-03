"""Rebuild the warehouse, the cube and the map from data/ (run fetch.py once first).   python run.py"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Arc, Circle, Rectangle

from fplwh import etl, olap, value
from fplwh.kits import shirt

ROOT = Path(__file__).parent; DATA = ROOT / "data"; FIG = ROOT / "figures"; FIG.mkdir(exist_ok=True)
NAVY, NIGHT, CHALK, ORANGE, BLUE, GREY, PITCH = "#10223a", "#0c1522", "#e8edf5", "#ff5a1f", "#5aa9ff", "#8a97ab", "#1d4d36"
POSCOL = {"GKP": "#ffd23f", "DEF": BLUE, "MID": ORANGE, "FWD": "#c77dff"}
plt.rcParams.update({"figure.facecolor": NIGHT, "axes.facecolor": NAVY, "axes.edgecolor": GREY, "axes.labelcolor": CHALK,
                     "xtick.color": CHALK, "ytick.color": CHALK, "text.color": CHALK, "font.size": 11,
                     "axes.titleweight": "bold", "legend.frameon": False, "savefig.dpi": 160})


def pitch(ax):
    ax.add_patch(Rectangle((0, 0), 68, 105, color=PITCH, zorder=0))
    for k in range(0, 105, 15):
        ax.add_patch(Rectangle((0, k), 68, 7.5, color="#21573d", zorder=0))
    lw = dict(color=CHALK, lw=1.2, alpha=.7, fill=False)
    ax.add_patch(Rectangle((0, 0), 68, 105, **lw)); ax.plot([0, 68], [52.5, 52.5], color=CHALK, lw=1.2, alpha=.7)
    ax.add_patch(Circle((34, 52.5), 9.15, **lw))
    for y0, s in ((0, 1), (105, -1)):
        ax.add_patch(Rectangle((13.84, y0 if s == 1 else y0 - 16.5), 40.32, 16.5, **lw)); ax.add_patch(Rectangle((24.84, y0 if s == 1 else y0 - 5.5), 18.32, 5.5, **lw))
    ax.set_xlim(-2, 70); ax.set_ylim(-2, 107); ax.set_aspect("equal"); ax.axis("off")


def xi_on_pitch(ax, xi, title, colour, clubs):
    pitch(ax)
    rows = {"GKP": 16, "DEF": 38, "MID": 64, "FWD": 90}
    for pos, y in rows.items():
        g = xi[xi.position == pos]; xs = np.linspace(68 / (len(g) + 1), 68 - 68 / (len(g) + 1), len(g))
        for x, r in zip(xs, g.itertuples()):
            shirt(ax, x, y + 1, 7.2, clubs.get(r.team_id, ""))
            ax.text(x, y - 3.8, r.web_name, ha="center", va="top", fontsize=9, fontweight="bold", zorder=4)
            ax.text(x, y - 7.4, f"£{r.price_now:.1f}m ({r.overpriced_by:+.1f})", ha="center", va="top", fontsize=8, color=CHALK, zorder=4)
    ax.set_title(title, fontsize=13)


def main():
    b, hist = etl.extract(DATA)
    t = etl.transform(b, hist)
    con = etl.load(t, ROOT / "fpl_warehouse.sqlite")
    res = {"warehouse": {k: int(len(v)) for k, v in t.items()}, "gameweeks_played": int(t["fact_player_gw"]["round"].max())}

    # OLAP
    ru = olap.roll_up(con)
    top_club = ru[(ru.position == "ALL") & (ru.club != "ALL")].sort_values("points", ascending=False).iloc[0].club
    dd = pd.read_sql(olap.DRILL_DOWN, con, params={"club": top_club})
    sl = pd.read_sql(olap.SLICE, con); dc = pd.read_sql(olap.DICE, con)
    pv = pd.read_sql(olap.PIVOT, con).pivot(index="position", columns="price_band", values="pts").reindex(columns=["budget", "mid-range", "premium"])
    res["olap"] = {"top_club_by_points": top_club, "drill_down_top3": dd.head(3).to_dict("records"), "slice_home": sl.to_dict("records"),
                   "dice": dc.to_dict("records"), "pivot_pts_per_appearance": pv.round(2).to_dict()}
    (ROOT / "olap_queries.sql").write_text("\n\n".join([olap.ROLL_UP.replace("ROLLUP_PLACEHOLDER", "t.short_name, p.position  -- + club, + all (unioned in olap.roll_up)"),
                                                        olap.DRILL_DOWN, olap.SLICE, olap.DICE, olap.PIVOT]) + "\n")

    # value
    f, coefs = value.xpts_model(t["fact_player_gw"], t["dim_player"])
    res["xpts_coefficients"] = coefs
    corr = float(np.corrcoef(f.xpts, f.total_points)[0, 1])
    res["xpts_vs_points_corr_per_appearance"] = round(corr, 3)
    v = value.fair_prices(f, t["dim_player"])
    over, under = value.pick_xi(v, True), value.pick_xi(v, False)
    res["overpriced_xi"] = over[["web_name", "position", "price_now", "fair_price", "overpriced_by", "pts_per_app", "xpts_per_app"]].round(2).to_dict("records")
    res["underpriced_xi"] = under[["web_name", "position", "price_now", "fair_price", "overpriced_by", "pts_per_app", "xpts_per_app"]].round(2).to_dict("records")
    res["players_rated"] = int(len(v))
    v.round(3).to_csv(ROOT / "player_value.csv", index=False)

    # headline: two pitches
    fig, axs = plt.subplots(1, 2, figsize=(13, 10.5))
    clubs = dict(zip(t["dim_team"].team_id, t["dim_team"].short_name))
    xi_on_pitch(axs[0], over, "Overpriced XI: paying for points the numbers don't back", ORANGE, clubs)
    xi_on_pitch(axs[1], under, "Bargain XI: the numbers say they're worth more", BLUE, clubs)
    fig.text(.5, .02, f"FPL, gameweeks 1-{res['gameweeks_played']} · (+x.x) = price minus fair price from expected points (xG, xA, xGC, minutes) · whytrustthenumbers",
             ha="center", fontsize=9, color=GREY)
    fig.tight_layout(rect=(0, .04, 1, 1)); fig.savefig(FIG / "overpriced_map.png"); plt.close(fig)

    # price vs xPts
    fig, ax = plt.subplots(figsize=(10, 6.2))
    for pos, g in v.groupby("position"):
        ax.scatter(g.xpts_per_app, g.price_now, s=22, color=POSCOL[pos], alpha=.75, label=pos)
        o = np.argsort(g.price_now.to_numpy()); ax.plot(g.market_xpts.to_numpy()[o], g.price_now.to_numpy()[o], color=POSCOL[pos], lw=1.8)
    for r in pd.concat([v.head(5), v.tail(5)]).itertuples():
        ax.annotate(r.web_name, (r.xpts_per_app, r.price_now), fontsize=8, xytext=(4, 3), textcoords="offset points")
    ax.set_xlabel("Expected points per appearance (from xG, xA, xGC, minutes)"); ax.set_ylabel("Price now (£m)")
    ax.set_title("Price vs what the underlying numbers are worth"); ax.legend(); ax.grid(color=GREY, alpha=.15)
    fig.tight_layout(); fig.savefig(FIG / "price_vs_xpts.png"); plt.close(fig)

    # cube heatmap
    fig, ax = plt.subplots(figsize=(6.5, 4))
    im = ax.imshow(pv.to_numpy(float), cmap="magma"); ax.set_xticks(range(3), pv.columns); ax.set_yticks(range(len(pv)), pv.index)
    for i in range(pv.shape[0]):
        for j in range(pv.shape[1]):
            val = pv.iloc[i, j]
            if pd.notna(val):
                ax.text(j, i, f"{val:.2f}", ha="center", va="center", color=NIGHT if val > np.nanmean(pv.to_numpy()) else CHALK, fontweight="bold")
    ax.set_title("Cube slice: points per appearance"); fig.tight_layout(); fig.savefig(FIG / "cube_pivot.png"); plt.close(fig)

    (ROOT / "results.json").write_text(json.dumps(res, indent=2, default=float))
    print(json.dumps({k: res[k] for k in ("warehouse", "gameweeks_played", "players_rated", "xpts_vs_points_corr_per_appearance")}, indent=1))
    print("OVER:", [(r["web_name"], r["price_now"], round(r["overpriced_by"], 1)) for r in res["overpriced_xi"]])
    print("UNDER:", [(r["web_name"], r["price_now"], round(r["overpriced_by"], 1)) for r in res["underpriced_xi"]])


if __name__ == "__main__":
    main()
