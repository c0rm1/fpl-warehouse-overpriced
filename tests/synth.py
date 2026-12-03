"""A tiny FPL API in the real shapes, for tests."""
import json
import numpy as np


def write(d, seed=0, n=120, gws=12):
    rng = np.random.default_rng(seed); d.mkdir(parents=True, exist_ok=True)
    types = [{"id": i, "singular_name_short": s} for i, s in enumerate(["GKP", "DEF", "MID", "FWD"], 1)]
    teams = [{"id": i, "name": f"Club {i}", "short_name": f"C{i:02d}", "strength": 3, "strength_attack_home": 1100, "strength_defence_home": 1100} for i in range(1, 21)]
    els, hist = [], []
    for pid in range(1, n + 1):
        et = 1 + pid % 4; talent = rng.uniform(0, 1)
        base = {1: 4.5, 2: 4.5, 3: 5.5, 4: 6.0}[et] + 6 * talent + rng.normal(0, .4)
        price = round(base * 2) / 2
        els.append({"id": pid, "web_name": f"P{pid}", "first_name": "F", "second_name": f"P{pid}", "team": 1 + pid % 20, "element_type": et,
                    "now_cost": int(price * 10), "selected_by_percent": "1.0", "status": "a", "minutes": 900})
        for gw in range(1, gws + 1):
            xg = rng.gamma(1, .1 + .4 * talent) if et > 2 else rng.gamma(1, .03); xa = rng.gamma(1, .05 + .2 * talent); xgc = rng.gamma(2, .6)
            pts = 2 + {1: 6, 2: 6, 3: 5, 4: 4}[et] * xg + 3 * xa - (0.5 * xgc if et <= 2 else 0) + rng.normal(0, 1.5)
            hist.append({"element": pid, "fixture": gw * 100 + pid % 10, "round": gw, "opponent_team": 1 + (pid + gw) % 20, "was_home": bool(gw % 2),
                         "kickoff_time": f"2026-0{1 + gw // 5}-1{gw % 9}T15:00:00Z", "minutes": 90, "total_points": int(round(pts)), "goals_scored": 0,
                         "assists": 0, "clean_sheets": 0, "goals_conceded": 1, "bonus": 0, "bps": 10, "saves": 2, "expected_goals": f"{xg:.2f}",
                         "expected_assists": f"{xa:.2f}", "expected_goals_conceded": f"{xgc:.2f}", "starts": 1, "value": int(price * 10)})
    events = [{"id": i, "deadline_time": (np.datetime64("2026-08-10") + np.timedelta64(7 * i, "D")).astype(str) + "T10:00:00Z", "finished": i <= gws} for i in range(1, 39)]
    (d / "bootstrap.json").write_text(json.dumps({"element_types": types, "teams": teams, "elements": els, "events": events}))
    (d / "history.json").write_text(json.dumps(hist))
