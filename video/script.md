# Day 4 · These Premier League players are overpriced

## Short (~55 s)

| # | Time | Camera | On screen | Line |
| --- | --- | --- | --- | --- |
| 1 | 0-4s | HEAD | – | Deadline's Saturday. Half your FPL team is overpriced. Here's the proof. |
| 2 | 4-12s | SCREEN | the star schema diagram, tables filling in | I pulled every player-gameweek from the FPL API into a proper data warehouse. Six thousand rows, one fact table. |
| 3 | 12-20s | SCREEN | price_vs_xpts.png | Then I took luck out. Points from what you should have scored, xG, xA, clean sheets, not what went in off someone's shin. |
| 4 | 20-32s | SCREEN | overpriced_map.png, left pitch | Line up price against that and these are the popular picks you're paying too much for. Semenyo's scoring off numbers worth three points a game. Haaland's elite, but you're still paying a premium on top. |
| 5 | 32-45s | SCREEN | right pitch | And the bargains. Barry, Bogle, Le Fée, Groß. The numbers say they're worth pounds more than they cost. |
| 6 | 45-55s | HEAD | – | It's thirteen gameweeks, so it's a nudge, not a guarantee. Full warehouse in my bio. |

## Walkthrough (~3.5 min)
1. **ETL (0:00-0:40).** The three API endpoints; what gets cleaned; the star schema and its concept hierarchies.
2. **The cube (0:40-1:20).** One query per OLAP operation; the pivot heatmap; premium forwards vs premium midfielders.
3. **Removing luck (1:20-2:00).** The xPts regression by position; why goalkeepers need their own terms.
4. **Fair price (2:00-2:45).** Shrinkage, and why price goes on the x-axis (regression to the mean, shown on the chart).
5. **The two XIs (2:45-3:30).** Who, why, and the caveats (finishing skill, minutes, fixtures).
