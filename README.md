# These Premier League players are overpriced

**What a club or a data team would do with this:** the same build serves a recruitment department, from raw API to star schema, cube and value model: a warehouse that answers "points by club by position by price band" in one query, plus a model that separates output from luck. Here the "market" is Fantasy Premier League prices. In a club it would be transfer fees and wages.

## Question

FPL prices are set by the game and drift with demand. After 13 gameweeks of the 2026-27 season, which popular players cost more than their underlying numbers (xG, xA, expected goals conceded, minutes) justify, and who is a bargain?

## Data

The public FPL API (`fetch.py`):
- `bootstrap-static`: 675 players, 20 clubs, prices, ownership
- `element-summary`: per-gameweek history for the 464 players with minutes, 5,955 player-gameweeks
- `fixtures`

## Method

**ETL → star schema** (SQLite, `fpl_warehouse.sqlite`):

| Table | Grain / content |
| --- | --- |
| `fact_player_gw` | one row per player per fixture: points, minutes, goals, assists, xG, xA, xGC, saves, price at the time, price band |
| `dim_player` | name, position, club (club → `dim_team` is the snowflake arm) |
| `dim_team`, `dim_position` | club and position lookups |
| `dim_gameweek` | concept hierarchy: round → month → half of the season |
| `dim_price_band` | concept hierarchy by binning: budget / mid-range / premium, per position |

**OLAP** (`olap_queries.sql`, one query per operation):
- roll-up: player → club → all
- drill-down: the top club's midfield, player by player
- slice: home games only
- dice: MID and FWD × mid-range and premium × GW 1-10
- pivot: position × price band

**Value model:**
1. **xPts.** Within each position, regress FPL points per appearance on xG, xA, xGC and a 60-minute flag. Goalkeepers use xGC and saves instead. This strips out finishing luck, and xPts correlates 0.59 with actual points per appearance.
2. **Shrinkage.** 13 gameweeks is a small sample, so each player's xPts per appearance is shrunk towards his position's mean by its reliability: between-player variance / (between + within / appearances). That's about 0.5 for defenders and 0.75 for midfielders.
3. **Fair price.** Within each position, regress xPts per appearance on price. Price goes on the x-axis because it's set in advance and measured without error. The other way round flattens the line and makes every premium look overpriced. Fair price = the price at which the market line delivers that player's xPts. Overpriced by = price − fair price. Minimum 450 minutes.
4. **The XIs.** The Overpriced XI only considers players owned by at least 5% of managers: the question is which popular picks you're overpaying for.

## Results (`python run.py`)

![Overpriced and bargain XIs](figures/overpriced_map.png)

**Overpriced XI**, a 4-3-3 (price, overpriced by):

| Position | Players |
| --- | --- |
| GK | Pickford £5.5m (+1.1) |
| DEF | Tarkowski £6.1m (+1.8) · O'Reilly £6.2m (+1.6) · Gvardiol £5.5m (+1.0) · Guéhi £5.9m (+0.6) |
| MID | Semenyo £8.1m (+2.7) · Cunha £7.7m (+2.4) · Palmer £9.7m (+1.7) |
| FWD | Haaland £15.7m (+1.7) · Havertz £7.4m (+1.2) · Wissa £5.8m (+0.8) |

Semenyo is the clearest case: 4.75 points per appearance, from underlying numbers worth 3.15.

**Bargain XI**, a 4-3-3:

| Position | Players |
| --- | --- |
| GK | Tzolakis £4.7m (−2.0) |
| DEF | Bogle £4.9m (−5.5) · De Cuyper £5.6m (−3.8) · Van Hecke £5.3m (−3.2) · Silva £5.1m (−2.4) |
| MID | Le Fée £5.7m (−4.1) · Groß £6.4m (−3.3) · Tavernier £6.9m (−3.3) |
| FWD | Barry £5.7m (−7.5) · Brobbey £5.6m (−4.7) · Calvert-Lewin £6.1m (−3.9) |

Players are drawn as plain shirts in their club's home colours (no crests or photos).

**From the cube** (`figures/cube_pivot.png`):
- Points per appearance rise with price band in every position except goalkeeper. Budget keepers (3.46) out-score mid-range ones (3.39).
- Premium forwards return 6.36 per appearance, against 4.47 for premium midfielders. That's the biggest gap the cube shows.
- Brighton have the most FPL points of any club, led by Groß (79).

### Hidden gems: a rating built on Opta events (`figures/hidden_gems.png`)

Opta's own player ratings are licensed, so this uses the closest free thing. FPL's **BPS** (bonus points system) is scored from Opta event data: tackles, recoveries, key passes, successful dribbles, saves, clearances and so on. I take each player's BPS and **remove the parts FPL points already pay for** (the BPS for goals, assists and clean sheets). What's left is an "underlying play" score per 90 that's blind to the scoreline. A centre-back who defends well in a 4-3 defeat still scores well.

Then, within each position (minimum 450 minutes):
- **Points vs play:** FPL points per 90 against what the underlying play predicts. Negative means the points undersell how well he's playing.
- **Play vs price:** underlying play per 90 against what his price predicts. Positive means he plays better than he costs.
- **Gem score** = play vs price − points vs play (both in SDs).

| Hidden gems | Overrated |
|---|---|
| Grealish £6.5m · Marmoush £7.0m · Kerkez £5.2m · Anderson £6.2m · Khusanov £5.3m · Henderson £4.9m · Van den Berg £4.9m · Tielemans £5.6m · Tzolakis £4.7m · N.Jackson £7.3m | Calafiori £5.8m · O'Brien £4.8m · Ndoye £5.5m · Barnes £6.1m · Schade £6.0m · Thiago £7.7m |

How much underlying play tracks points per 90 varies a lot by position: forwards 0.88, defenders and keepers 0.62, midfielders only 0.26. So midfield is where points and play disagree most.

## Limitations

- BPS isn't Opta's rating, only a public score built from the same events. It overweights some actions (passing volume for centre-backs, for example) and FPL's weights are FPL's choice.

- The pound figures are big because FPL prices span £4m to £16m while xPts per appearance only spans about 3 to 5.5. A small xPts edge is worth a lot of money on that line. Read the ranking, not the decimals.
- xG ignores finishing skill. A genuinely elite finisher (Haaland) will keep beating his xG, so some of his "overprice" is skill, not luck.
- Minutes risk, fixtures and set pieces aren't in the model. Rotation-prone bargains are cheap for a reason.
- 13 gameweeks. The shrinkage helps but doesn't make it a season.

## Exam corner (COMP40370)

- **Star vs snowflake:** the fact table holds measures at one grain (player × fixture). The dimensions describe it. Normalising `dim_player.team_id` → `dim_team` is the snowflake.
- **Concept hierarchies:** gameweek → month → half-season is schema-defined. Price → band is built by binning, with different edges per position.
- **OLAP:** roll-up climbs a hierarchy, drill-down descends it, slice fixes one dimension, dice fixes several, pivot rotates the axes. SQLite has no `GROUP BY ROLLUP`, so `olap.roll_up` unions the three levels by hand, which is what ROLLUP computes.
- **Residuals as a finding:** an outlier from a regression line is the product, so the direction of the regression matters (see Method, step 3).

## Run it

```
pip install -r requirements.txt
python fetch.py    # once, needs internet (~2 min)
python run.py      # warehouse, cube, figures, player_value.csv
pytest
```
