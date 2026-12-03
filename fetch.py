"""Day 4 data: the Fantasy Premier League API (players, prices, expected points, per-gameweek history)."""
import json, time
from pathlib import Path
import requests
OUT = Path(__file__).parent / "data"; OUT.mkdir(exist_ok=True)
S = requests.Session(); S.headers["User-Agent"] = "whytrustthenumbers research (github.com/c0rm1)"
b = S.get("https://fantasy.premierleague.com/api/bootstrap-static/", timeout=60).json()
(OUT / "bootstrap.json").write_text(json.dumps(b))
(OUT / "fixtures.json").write_text(json.dumps(S.get("https://fantasy.premierleague.com/api/fixtures/", timeout=60).json()))
hist = []
players = [e for e in b["elements"] if e["minutes"] > 0]
for i, e in enumerate(players):
    for tries in range(3):
        try:
            h = S.get(f"https://fantasy.premierleague.com/api/element-summary/{e['id']}/", timeout=30).json()["history"]; break
        except Exception:
            time.sleep(2)
    else:
        continue
    hist += h; time.sleep(0.15)
    if i % 100 == 0: print(i, "/", len(players), flush=True)
(OUT / "history.json").write_text(json.dumps(hist))
print("FPL done:", len(b["elements"]), "players,", len(hist), "player-gameweeks")
