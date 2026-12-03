-- roll-up: player -> club (sum points over the club's players), and position -> all
SELECT t.short_name AS club, p.position, SUM(f.total_points) AS points
FROM fact_player_gw f JOIN dim_player p USING (player_id) JOIN dim_team t USING (team_id)
GROUP BY t.short_name, p.position  -- + club, + all (unioned in olap.roll_up)

-- drill-down: one club's midfield, player by player
SELECT p.web_name, SUM(f.total_points) AS points, ROUND(SUM(f.expected_goals), 2) AS xg, ROUND(SUM(f.expected_assists), 2) AS xa
FROM fact_player_gw f JOIN dim_player p USING (player_id) JOIN dim_team t USING (team_id)
WHERE t.short_name = :club AND p.position = 'MID'
GROUP BY p.web_name ORDER BY points DESC

-- slice: home games only
SELECT p.position, ROUND(AVG(f.total_points), 2) AS pts_per_appearance
FROM fact_player_gw f JOIN dim_player p USING (player_id)
WHERE f.was_home = 1 AND f.minutes > 0
GROUP BY p.position

-- dice: midfielders and forwards, mid-range and premium, first ten gameweeks
SELECT p.position, f.price_band, COUNT(DISTINCT f.player_id) AS players, ROUND(AVG(f.total_points), 2) AS pts_per_appearance
FROM fact_player_gw f JOIN dim_player p USING (player_id)
WHERE p.position IN ('MID', 'FWD') AND f.price_band IN ('mid-range', 'premium') AND f.round <= 10 AND f.minutes > 0
GROUP BY p.position, f.price_band

-- pivot input: points per appearance by position x price band (rotated in pandas)
SELECT p.position, f.price_band, ROUND(AVG(f.total_points), 2) AS pts
FROM fact_player_gw f JOIN dim_player p USING (player_id)
WHERE f.minutes > 0 GROUP BY p.position, f.price_band
