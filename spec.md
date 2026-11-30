# Spec: Meridian Power Fuel Procurement Dashboard

**Database:** `meridian_power` on the course server
**Status:** Approved by Scott Robinson (Spec Lead), 2026-11-30. Reorganized onto the dashkit headings on the `spec` branch; wording of the approved requirements is unchanged.

## Stakeholder and decision

**Reader:** Billy Bob, Director of Fuel Procurement, Meridian Power. He opens the dashboard before the annual budget review. He is the only user, but he will use it to explain the plan to others, so every screen must stand on its own and make the "what to change and why" easy to repeat out loud.

**Decision:** Set next year's fuel buying plan before the annual budget review: which fuels to lean on, how much to lock into long-term contracts vs. buy on the spot market, and whether to bring in new suppliers.

**What he asked for (from his email):** specific changes to make, not just a picture of the past. Fair comparison across fuels. Numbers that tie out to Finance. Anything that can't be known is said on the page. Simple: for each thing shown, what to change and why.

## Framed questions

### Numbered questions (accepted in step 2)

**Concern: where the money goes (R1)**
1. Which fuels account for the largest share of total fuel spend and of energy bought, for the selected years and states?
2. Which 10 state-and-fuel combinations carry the most spend, and what share of total spend do they make up together?
3. Where is Meridian paying the most above the going rate for a fuel? For each state and fuel, the gap between its cost per unit of energy and the volume-weighted average for that fuel, times the energy bought. This shows where to look first, not a guaranteed saving (transport costs and location can explain part of a gap).

**Concern: test the leadership claims (R2)**
4. Has natural gas overtaken coal as Meridian's largest source of energy (share of MMBtu bought)? In which years did it happen, and does it hold in each state?
5. For each fuel, is the cost per unit of energy ($/MMBtu) higher or lower than in 2015, overall and in each state?
6. Is Meridian's blended cost per unit of energy across all fuels falling? How much of the change comes from each fuel's price and how much from the shift in which fuels it buys?

Trends run 2015–2024; 2025 is a partial year and is shown separately, labelled year-to-date.

**Concern: supplier concentration (R3)**
7. Which suppliers deliver the most fuel energy, and what share do the top 5 hold, overall and for each fuel?
8. How concentrated is each fuel's supplier base (HHI, the sum of each supplier's squared percentage share), by fuel and by state, and is it rising or falling since 2015?
9. If the largest supplier of each fuel had a bad year, how much energy and spend would be affected, and which plants get more than half their fuel from that one supplier? The data shows who delivered, not who else could have, so this shows exposure only and the page says so.

**Concern: contract vs. spot (R4)**
10. Is the cost per unit of energy lower on contract than on spot, for each fuel and each year 2015–2024 (volume-weighted)?
11. Which plant-and-fuel combinations paid more on contract than on spot in the same year, and by how much per unit of energy? Only plants that bought both ways for that fuel in that year are compared.
12. What would Meridian have saved in 2024 by buying those contract volumes at the same plant's spot price, and how much did spot prices swing from year to year compared with contract prices (the price risk of moving to spot)?

Contract means codes `C` and `NC`; spot means `S`. Tolling agreements (`T`) are shown on their own and left out of the comparison. Deliveries with no contract label are reported as unknown. These code meanings are assumed and still need confirming.

**Concern: fuel cost vs. customer prices (R5)**
13. In each state, how have fuel cost per unit of energy and the average customer electricity price (revenue ÷ MWh sold) changed since 2015 (2015 = 100), year by year through 2024?
14. In which states do the two move together most closely, and in which least?
15. In the years when a state's fuel cost fell, how often did its customer price also fall?

The page states that this shows association only (customer prices also depend on regulation, taxes and other costs), that a plant's fuel cost belongs to the state where the plant sits while its power may be sold elsewhere, and that customer data ends in 2024. "States we serve" is not defined in the database; for now it means every state with fuel data.

**Concern: the numbers tie out (R6)**
16. How does the dashboard's total fuel spend compare with Finance's total for the same years, and what is the difference? *Waiting on Finance's figure and the scope it covers; it is not in the database.*
17. What makes up any difference, line by line with dollar amounts (for example deliveries with no cost reported, deliveries missing a contract label or supplier, the part-year 2025 data)?
18. What can't be known from the data, and how much spend and energy does each gap affect?

### Requirements carried over from the approved draft (unchanged)

### R1 — Where the money goes
Shows which fuels and which states drive fuel spend.
- **R1.1** Total fuel spend ($), total energy (MMBtu), and average $/MMBtu for the selected filters.
- **R1.2** Spend by fuel type, with each fuel's share of total spend.
- **R1.3** Spend by state × fuel, ranked, with cumulative share so the reader can see how few combinations make up most of the spend.
- **R1.4** Recommendation names the state/fuel combinations where a change would save the most.

### R2 — Test the leadership claims
Checks "gas has replaced coal" and "fuel is getting cheaper," overall and state by state.
- **R2.1** Each fuel's share of total MMBtu by year.
- **R2.2** $/MMBtu by fuel by year.
- **R2.3** Both of the above available by state, so the reader can see where each claim holds and where it doesn't.
- **R2.4** Recommendation says whether each claim holds and what that means for next year's fuel mix.

### R3 — Supplier concentration
Shows how dependent Meridian is on a few suppliers.
- **R3.1** Each supplier's share of MMBtu delivered, ranked, with the top-5 share as a headline number.
- **R3.2** Concentration (HHI = sum of squared percentage shares) by fuel, and by state where data allows.
- **R3.3** "If our largest supplier has a bad year": the volume (MMBtu) and spend at risk if the top supplier for each fuel stops delivering.
- **R3.4** Recommendation says whether, and for which fuels or states, to bring in new suppliers.

### R4 — Contract vs. spot
Tests whether long-term contracts are actually cheaper than spot purchases.
- **R4.1** Volume-weighted $/MMBtu for contract vs. spot, by fuel and by year.
- **R4.2** List of plants (and fuels) where contract cost exceeds spot cost, with the difference in $/MMBtu.
- **R4.3** Estimated savings for each: (contract $/MMBtu − spot $/MMBtu) × contract MMBtu, with the total.
- **R4.4** Recommendation names which plants/fuels to shift toward spot (or renegotiate) and roughly what it would save, noting that spot carries price risk.

### R5 — Fuel cost vs. customer prices
Checks whether fuel costs show up in what customers pay in the states Meridian serves.
- **R5.1** Average fuel $/MMBtu and average customer electricity price, by state and year.
- **R5.2** The page states that this shows association only, since customer prices also depend on regulation and other costs.
- **R5.3** Recommendation says whether fuel savings are likely to reach customers.

### R6 — Reconciliation
Prevents a repeat of last year's argument over the total.
- **R6.1** Dashboard total fuel spend vs. the Finance figure, and the difference.
- **R6.2** A bridge listing what makes up any difference (e.g., rows with withheld cost, excluded plants, scope or timing differences), with amounts.
- **R6.3** A data-limitations note listing what can't be known and which requirements it affects.

## Metric definitions

All figures are confirmed against `meridian_power` by read-only queries (2026-11-30). "Priced" means a delivery whose `total_fuel_cost` is reported. Zero and negative costs (792 deliveries, net –$43.9M, likely credits and adjustments) stay in, as reported, and are counted in the limitations note.

| Metric | Formula | Granularity | Filters | Source |
|---|---|---|---|---|
| M1 Spend ($) | sum of `total_fuel_cost` over priced deliveries | one row per delivery (`fuel_receipt_id`), summed to the grouping shown | year (from `report_date`), state, fuel type | `fuel_receipt.total_fuel_cost` |
| M2 Energy bought (MMBtu) | sum of `fuel_received_units` × `fuel_mmbtu_per_unit` over all deliveries | one row per delivery, summed to the grouping shown | year, state, fuel type | `fuel_receipt.fuel_received_units`, `fuel_receipt.fuel_mmbtu_per_unit` |
| M3 Cost per MMBtu ($/MMBtu) | M1 ÷ MMBtu of priced deliveries only (never a simple mean of rows) | the grouping shown (fuel, state, year, plant, …) | year, state, fuel type | `fuel_receipt.total_fuel_cost`, `.fuel_received_units`, `.fuel_mmbtu_per_unit` |
| M4 Contract–spot gap ($/MMBtu) | M3 of contract deliveries (codes `C` and `NC`) minus M3 of spot deliveries (`S`), for the same plant, fuel and year. Counted only when both sides are priced and spot energy is at least 10% of that plant's contract energy that year. | one row per plant × fuel × year (2015–2024) | year, state, fuel type | `fuel_receipt.contract_type_code`, `.plant_id`, `.fuel_group_code`, `.report_date`, plus M3 columns |
| M5 Estimated saving ($) | for each M4 row where the gap is above zero: gap × contract MMBtu; shown per row and as a total | one row per plant × fuel × year, then summed | year, state, fuel type | M4, `fuel_receipt.fuel_received_units`, `.fuel_mmbtu_per_unit` |
| M6 Price swing (spot vs. contract) | standard deviation of the year-over-year % change in M3, 2015–2024, computed separately for spot and for contract | one row per fuel × contract kind | fuel type, state | `fuel_receipt.contract_type_code`, M3 columns |
| M7 Supplier share (%) and top-5 share | a supplier's MMBtu (M2 basis) ÷ total MMBtu of attributed deliveries; top-5 share is the sum of the five largest shares. "Various (natural gas spot purchases only)" is Unattributed and excluded from the ranking and the denominator, and shown on its own line with its share of all energy. | one row per supplier × the grouping shown (all, fuel, state) | year, state, fuel type | `fuel_receipt.supplier_name`, `.fuel_received_units`, `.fuel_mmbtu_per_unit` |
| M8 Concentration score (HHI) | sum over attributed suppliers of (M7 share in percent)², from 0 to 10,000; higher means more dependence on a few suppliers | one row per fuel, per state, or per fuel × year | year, state, fuel type | same as M7 |
| M9 Supply at risk | for each fuel: MMBtu and priced spend (M1) of the largest attributed supplier; plus the plants where one attributed supplier delivers more than 50% of that plant's attributed energy for the fuel | one row per fuel; one row per plant × fuel | year, state, fuel type | same as M7, plus `fuel_receipt.plant_id`, `.total_fuel_cost` |
| M10 Customer price ($/MWh) | sum of `sales_revenue` ÷ sum of `sales_mwh`, for bundled service only, over rows where both are above zero | one row per state × year (2015–2024), optionally × customer class | year, state, customer class | `retail_sales.sales_revenue`, `.sales_mwh`, `.service_type` = `bundled`, `.state`, `.report_year`, `.customer_class` |
| M11 Spend share (%) and cumulative share | a group's M1 ÷ total M1; groups ranked by M1, with a running total of the shares | one row per fuel, and per state × fuel | year, state, fuel type | M1 columns, `fuel_receipt.fuel_group_code`, `.state` |
| M12 Price above the going rate ($) | for each state and fuel: (its M3 − the volume-weighted M3 for that fuel across all states, same years) × its priced MMBtu; only positive gaps count toward the total | one row per state × fuel | year, state, fuel type | M3 columns, `fuel_receipt.fuel_group_code`, `.state` |
| M13 Fuel share of energy (%) | a fuel's M2 ÷ total M2 | one row per fuel × year, and per fuel × state × year | year (2015–2024 for trends), state | M2 columns, `fuel_receipt.fuel_group_code`, `.state`, `.report_date` |
| M14 Price vs. fuel-mix effect | change in blended M3 between 2015 and 2024 = price effect (Σ each fuel's 2015 share of priced MMBtu × its change in M3) + mix effect (Σ change in share × 2024 M3); the two parts add up exactly to the total change | one row per fuel, plus the total, per state or overall | state | M3 columns, `fuel_receipt.fuel_group_code`, `.state`, `.report_date` |
| M15 Indexed change (2015 = 100) | a state's yearly M3 (all fuels) and yearly M10, each ÷ its own 2015 value × 100 | one row per state × year (2015–2024) | state, customer class (M10 only) | M3 columns, M10 columns |
| M16 Co-movement | per state, the correlation of the year-over-year % changes in M3 and in M10, 2015–2024 (nine changes per state, labelled "indicative") | one row per state | customer class | M15 |
| M17 Fall-together rate (%) | years in which the state's M3 fell and its M10 also fell ÷ years in which its M3 fell | one row per state | customer class | M15 |
| M18 Finance gap ($) | M1 for the same years and scope − Finance's total fuel spend | one row per year, and overall | year | M1; Finance's figure is not in the database and must be supplied (open item) |
| M19 Bridge lines | listed with amounts: unpriced deliveries (count, MMBtu, and an estimated value at that fuel's weighted price for the year, labelled as an estimate); zero and negative cost entries (net $); 2025 part-year; unlabelled contracts; Unattributed supplier energy; unclassified fuel | one row per bridge line | year, state, fuel type | `fuel_receipt.total_fuel_cost`, `.fuel_received_units`, `.fuel_mmbtu_per_unit`, `.contract_type_code`, `.supplier_name`, `.fuel_group_code`, `.data_maturity`, `.report_date` |

Customer price uses bundled service only (energy and delivery sold together), which every state reports. In the 20 states that also report "energy" and "delivery" separately, those rows are left out because the two halves of one sale have overlapping volumes and summing them would understate price. In 2023 this leaves out about 18% of revenue ($90B of $498B); the limitations note says so. All positive revenue has a matching energy figure, so no usable revenue is dropped; about 41% of rows are empty placeholders. The default is all classes combined, with a customer-class selector (residential, commercial, industrial) on the fuel-vs-customer-price screen only. Of the five classes in the table, transportation is tiny ($7.5B in total) and "other" is empty. DC and Vermont have customer data but no fuel data.

Supplier means `supplier_name` lowercased with spacing and punctuation tidied (24 safe merges of 1,559 names, e.g. "jp morgan" and "j p morgan"). Names that differ by more than punctuation, such as "arch" and "arch coal sales", are not merged, so concentration may be somewhat understated; the limitations note says so. The Unattributed entry is 23,667 deliveries and 7.4% of all energy. M9 shows exposure only: the data shows who delivered, not who else could have.

"Fuel" everywhere means `fuel_group_code`: natural gas, coal, petroleum, and petroleum coke as its own small group (about $1.8B). Coal therefore means coal only. The 5 deliveries with no group (no cost reported) are shown as "Unclassified" in the limitations note.

Contract–spot check (2015–2024): of 1,489 same-plant comparisons, 795 show contract costing more; the 10% rule keeps 1,083 comparisons, 574 of them with contract costlier, for about $2.3B of estimated saving summed over the ten years. Without a guard the total would be $5.0B, so the guard is stated on the page. Tolling (`T`) is shown on its own and left out of these comparisons; deliveries with no label are reported as unknown. The code meanings fit the data: `C` averages 2.6 years to expiry, `NC` 1.7 years, `S` almost never has an expiry date.

Check on the data: 348,600 priced deliveries; total priced spend 2015–2025 is $665.3B; cost equals units × heat content × price per unit on every priced delivery. The volume-weighted price is $3.09 per MMBtu; a simple mean of rows would give $14.13, which is why M3 is weighted. 29,335 deliveries (7.8%, 21.1 billion MMBtu or about 9% of energy) have no cost reported; for oil 31.8% of energy is unpriced. The unpriced energy is shown on the page as "MMBtu with no cost reported" (G4).

### Rules for every figure
- **G1 — Fair comparison.** Every comparison across fuels uses cost per unit of energy ($/MMBtu). Quantities are converted to MMBtu using heat content. No figure compares $/ton to $/Mcf.
- **G2 — Weighted averages.** Every average cost is weighted by volume (total $ ÷ total MMBtu), never a simple mean of rows.
- **G3 — Ties out.** Total fuel spend on the dashboard matches the Finance figure for the same scope, or the page shows the gap and what explains it.
- **G4 — Says what can't be known.** Where data is missing, withheld, or unattributable (e.g., cost not reported, supplier unknown), the affected figure says so on the page and shows how much spend or volume is affected.

## Data sources

*Step 3 will list each table and the columns used. Findings so far from a read-only check of `meridian_power` (2026-11-30), to be confirmed in step 3:*

- **Main table:** `fuel_receipt`, one fuel delivery to one plant in one month, with its cost. Customer prices come from `retail_sales` (revenue and MWh sold by state, year, customer class).
- **Years:** fuel purchases cover 2015–2025. 2025 is a partial year (`data_maturity` = `incremental_ytd`). Customer sales cover 2015–2024.
- **Contract labels** in `contract_type_code`: `C`, `S`, `NC`, `T`, and 23 rows with none. Their meanings (contract, spot, new contract, tolling) fit the expiry dates in the data but come from general knowledge of this kind of data; still to be confirmed with Billy Bob or the course team.
- **Missing cost:** about 1,000–3,600 deliveries a year have no `total_fuel_cost` (29,335 in all, 7.8%).
- **Still open:** the Finance figure is not in the database and must come from outside. Which states Meridian serves is not stated in the database (fuel data covers 49 states, customer data 51); for now it means every state with fuel data.

| Table | Columns used | Used for |
|---|---|---|
| `fuel_receipt` | `fuel_receipt_id`, `report_date`, `plant_id`, `state`, `contract_type_code`, `fuel_group_code`, `supplier_name`, `fuel_received_units`, `fuel_mmbtu_per_unit`, `total_fuel_cost`, `data_maturity` | M1–M9, M11–M14, M18, M19 |
| `retail_sales` | `state`, `report_year`, `customer_class`, `service_type`, `sales_revenue`, `sales_mwh` | M10, M15–M17 |

Not used: `fuel_type_code_pudl` (we use `fuel_group_code`), `fuel_cost_per_mmbtu` (rebuilt from cost and energy), `generation_fuel`, `generator_year`, `plant`, `plant_year`, `utility`, `utility_year`.

## Screens and interactions

| # | Screen | Questions | Filters | Notes |
|---|---|---|---|---|
| 1 | Where the money goes | 1, 2, 3 | year, state, fuel | Top tiles show spend, energy and price per MMBtu (M1–M3). |
| 2 | Gas vs. coal, and prices | 4, 5, 6 | year range (2015–2024), state, fuel | Trends need a range, so the single-year filter is a start and end year. |
| 3 | Suppliers | 7, 8, 9 | year, state, fuel | The Unattributed line is always shown separately. |
| 4 | Contract vs. spot | 10, 11, 12 | year, state, fuel | Opens on 2024. The 10% rule is stated on screen. |
| 5 | Fuel cost vs. customer prices | 13, 14, 15 | year range (2015–2024), state, customer class | All fuels blended, so no fuel filter. States "association only." |
| 6 | Do the numbers tie out | 16, 17, 18 | year, state, fuel | The comparison with Finance's figure shows only when no state or fuel filter is on, because Finance's number is a total; with a filter on, the screen shows the dashboard figure and the bridge lines only. |

Every screen ends with a "What we'd change & why" box tied to the numbers shown (G5), carries a line stating how much spend or energy is affected by missing data (G4), and labels 2025 as year-to-date wherever it appears. Screen order and layout are decided in the design step.

Exceptions to G6 (accepted by the Spec Lead in step 4): screens 2 and 5 use a year range instead of a single year; screen 5 adds a customer-class filter and has no fuel filter; screen 6 hides the Finance comparison when a state or fuel filter is on.

- **G5 — Says what to change.** Every page ends with a "What we'd change & why" statement tied to the numbers shown.
- **G6 — Filters.** Viewers can filter by year, state, and fuel type. Filters apply to every figure on the page.

## Acceptance criteria

*Step 5 will add numbered AC-1, AC-2, … statements.*

## Out of scope
- Forecasting next year's fuel prices
- Plant-level operations (outages, efficiency)
- Any view that doesn't support a decision above
