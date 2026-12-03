"""The five OLAP operations, each as one SQL query on the star schema."""

ROLL_UP = """-- roll-up: player -> club (sum points over the club's players), and position -> all
SELECT t.short_name AS club, p.position, SUM(f.total_points) AS points
FROM fact_player_gw f JOIN dim_player p USING (player_id) JOIN dim_team t USING (team_id)
GROUP BY ROLLUP_PLACEHOLDER"""

DRILL_DOWN = """-- drill-down: one club's midfield, player by player
SELECT p.web_name, SUM(f.total_points) AS points, ROUND(SUM(f.expected_goals), 2) AS xg, ROUND(SUM(f.expected_assists), 2) AS xa
FROM fact_player_gw f JOIN dim_player p USING (player_id) JOIN dim_team t USING (team_id)
WHERE t.short_name = :club AND p.position = 'MID'
GROUP BY p.web_name ORDER BY points DESC"""

SLICE = """-- slice: home games only
SELECT p.position, ROUND(AVG(f.total_points), 2) AS pts_per_appearance
FROM fact_player_gw f JOIN dim_player p USING (player_id)
WHERE f.was_home = 1 AND f.minutes > 0
GROUP BY p.position"""

DICE = """-- dice: midfielders and forwards, mid-range and premium, first ten gameweeks
SELECT p.position, f.price_band, COUNT(DISTINCT f.player_id) AS players, ROUND(AVG(f.total_points), 2) AS pts_per_appearance
FROM fact_player_gw f JOIN dim_player p USING (player_id)
WHERE p.position IN ('MID', 'FWD') AND f.price_band IN ('mid-range', 'premium') AND f.round <= 10 AND f.minutes > 0
GROUP BY p.position, f.price_band"""

PIVOT = """-- pivot input: points per appearance by position x price band (rotated in pandas)
SELECT p.position, f.price_band, ROUND(AVG(f.total_points), 2) AS pts
FROM fact_player_gw f JOIN dim_player p USING (player_id)
WHERE f.minutes > 0 GROUP BY p.position, f.price_band"""


def roll_up(con):
    """SQLite has no GROUP BY ROLLUP, so the three levels are unioned by hand (club x position, club, all)."""
    import pandas as pd
    base = ROLL_UP.replace("ROLLUP_PLACEHOLDER", "t.short_name, p.position")
    a = pd.read_sql(base, con)
    b = a.groupby("club", as_index=False).points.sum().assign(position="ALL")
    c = pd.DataFrame({"club": ["ALL"], "position": ["ALL"], "points": [a.points.sum()]})
    return pd.concat([a, b, c], ignore_index=True)
