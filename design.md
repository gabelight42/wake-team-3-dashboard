# Design

How the dashboard looks: each screen as drawn, and the style rules every
chart follows. `/dashkit:design` draws the screens from `spec.md` and builds
`mockup.py`; `/dashkit:review-dashboard` checks the finished app against this
file. The rules live in code in `dashboard/charts.py` and
`.streamlit/config.toml`; change a rule here and there together. Once the
dashboard is finished, the team makes the look its own in Make it yours
(`/dashkit:make-it-yours`).

---

## Screens

### Charts (agreed 2026-11-30, Kylie Judy, Design Lead)

All numbers are 2024 with no filter, from the acceptance criteria in `spec.md`.

| Screen | # | Framed question | Chart | Why |
|---|---|---|---|---|
| 1 Where the money goes | 1 | Fuel share of spend and of energy | Percentage bars, spend and energy side by side | Four parts of a whole; spend 69.7% gas vs. energy 67.9% reads at a glance |
| 1 | 2 | Top 10 state-and-fuel by spend | Ranked bars | Items ranked by size; headline gives the 44.8% running total |
| 1 | 3 | Paying above the going rate | Ranked bars of $ above (top 10), plus a table of prices | Ranked by dollars; table gives exact prices ($3.64 vs. $2.77) |
| 2 Gas vs. coal, and prices | 4 | Has gas overtaken coal? | Line of fuel share by year, plus a table by state | Change over time; the 2018 crossover is visible |
| 2 | 5 | Price vs. 2015, by fuel | Ranked bars of % change, plus a table by state | Ranked by size; table answers "in each state" |
| 2 | 6 | Price vs. fuel-mix effect | Ranked bars: price effect, mix effect, total | Three items by size (–$0.023, +$0.053, +$0.030) |
| 3 Suppliers | 7 | Top suppliers | Percentage bars, top 10; Unattributed on its own line | Ranked shares; spec requires the separate line |
| 3 | 8 | How concentrated, and rising? | Line of the concentration score for coal, gas and petroleum, 2015–2024, plus a table of all four fuels | Petroleum coke (6,688) would flatten the others; the headline names it separately |
| 3 | 9 | If the top supplier had a bad year | Table: fuel, supplier, energy, spend, dependent plants | Exact values he will quote |
| 4 Contract vs. spot | 10 | Is contract cheaper than spot? | Ranked bars of the contract-minus-spot gap by fuel, plus a table of contract, spot and tolling prices | Petroleum (~$19) would flatten side-by-side price bars; the gap answers the question directly |
| 4 | 11 | Plants paying more on contract | Table, top 10 by dollars | Exact plants and prices to look up |
| 4 | 12 | Saving, and price swings | Ranked bars of saving by plant; table of swings (contract vs. spot) | Ranked by size; exact swing figures |
| 5 Fuel cost vs. customer prices | 13 | Indexed change since 2015 | Line, two series (fuel cost, customer price), 2015 = 100 | Change over time |
| 5 | 14 | Where they move together | Ranked bars of the 5 strongest and 5 weakest states; all 46 in an expandable table | 46 bars is too many to read in five seconds |
| 5 | 15 | Fall-together rate | Table by state | Exact rates; headline gives 44.8% |
| 6 Do the numbers tie out | 16 | Dashboard total | Tiles plus the Finance note | One number to compare |
| 6 | 17 | What makes up a difference | Table of bridge lines with amounts | Exact values, line by line |
| 6 | 18 | What can't be known | Table: gap, amount, screens affected | Exact values |

**Headline tiles**

| Screen | Tiles |
|---|---|
| 1 | Spend $53.889B · energy 20.891B MMBtu · $2.699 per MMBtu · energy with no cost reported 4.4% (each against last year) |
| 2 | Gas share 67.9% (41.1% in 2015) · coal share 31.8% (57.9%) · blended $2.699 ($2.669) · gas overtook coal in 2018 |
| 3 | Top-5 share 16.05% · Unattributed 9.3% · plants relying on one supplier 1,046 of 1,192 · concentration up since 2015 in 4 of 4 fuels |
| 4 | Contract costlier in 31 of 62 comparisons · estimated saving $153.6M (2024) · $2,310.5M over 10 years · coal spot swing 22.9% vs. 6.4% on contract |
| 5 | Customer price +20.4% · fuel cost +1.1% · fell together in 44.8% of years · 33 of 46 states move together |
| 6 | Total $53.889B · about $56.658B all-in (estimate) · unpriced deliveries about $2,769M (estimate) · Unattributed spend $4.963B |

---

## Make it yours

<What your team made its own, and why, in a few sentences, in your own words. Written at the end of /dashkit:make-it-yours.>

---

## Style rules

These are the house style. Until Make it yours, change a rule only for a
reason the stakeholder gives; in Make it yours the look is the team's to
change, with this file updated in the same commit.

### Page

- Each screen opens with one sentence stating the main takeaway, then a row
  of three or four headline numbers (`charts.kpi_row`), each shown against a
  comparison: last year, a target, or the average.
- Then one section per framed question, in the order the stakeholder's
  decision needs them.
- Filters sit in the sidebar and apply to the whole screen. Their defaults
  show the most recent complete period.
- The cover page, where the app opens, is the exception to the rules above:
  it shows the database's name and the stakeholder brief, word for word, and
  needs no takeaway, headline numbers, or filters. How it looks is the
  team's, from Make it yours.

### Choosing a chart

| The question compares | Chart | Helper |
|---|---|---|
| Items ranked by size | Horizontal bars, largest at the top | `charts.ranked_bar` |
| Change over time | A line | `charts.trend_line` |
| Shares of a whole (up to five parts) | Horizontal bars of percentages, not a pie | `charts.ranked_bar(kind="percent")` |
| Exact values someone will look up | A table | `st.dataframe` |

Anything else (a distribution, two measures against each other): agree on
the chart with the team before building it, and add a row here.

### Words

- Every section's headline states its takeaway with the number, computed
  from the data: "The South earns 35% of sales", not "Sales by region"
  (`charts.headline`).
- Under the headline, one caption: the metric, its period, and its filters,
  as `spec.md` defines them.
- Labels in plain words, never column names: "Revenue", not
  `total_revenue`. Sentence case.

### Numbers

- Money in whole dollars ($1,234), with cents under $10 ($5.65); counts
  with separators (1,234); percentages to one decimal (12.3%).
- Bars start at zero.

### Color

- One accent color for what the headline is about; neutral gray for
  everything else; red only for a loss or a miss.
- A category keeps the same color on every chart.
- Color never carries a meaning alone: the headline or a label says it too.
- Nothing decorative: no 3-D, no background images, gridlines only where
  reading a value needs them.

### When there is nothing to show

- A filter that leaves no rows shows a short note (`charts.nothing_to_show`)
  in place of an error or an empty chart.
