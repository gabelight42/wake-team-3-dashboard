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

*Step 3 will turn the rules and figures into a table (metric, formula, granularity, filters, source).*

### Rules for every figure
- **G1 — Fair comparison.** Every comparison across fuels uses cost per unit of energy ($/MMBtu). Quantities are converted to MMBtu using heat content. No figure compares $/ton to $/Mcf.
- **G2 — Weighted averages.** Every average cost is weighted by volume (total $ ÷ total MMBtu), never a simple mean of rows.
- **G3 — Ties out.** Total fuel spend on the dashboard matches the Finance figure for the same scope, or the page shows the gap and what explains it.
- **G4 — Says what can't be known.** Where data is missing, withheld, or unattributable (e.g., cost not reported, supplier unknown), the affected figure says so on the page and shows how much spend or volume is affected.

## Data sources

*Step 3 will list each table and the columns used. Findings so far from a read-only check of `meridian_power` (2026-11-30), to be confirmed in step 3:*

- **Main table:** `fuel_receipt`, one fuel delivery to one plant in one month, with its cost. Customer prices come from `retail_sales` (revenue and MWh sold by state, year, customer class).
- **Years:** fuel purchases cover 2015–2025. 2025 is a partial year (`data_maturity` = `incremental_ytd`). Customer sales cover 2015–2024.
- **Contract labels** in `contract_type_code`: `C`, `S`, `NC`, `T`, and 23 rows with none. Meanings (contract, spot, new contract, tolling) are assumed from general knowledge and still need confirming.
- **Missing cost:** about 1,000–3,600 deliveries a year have no `total_fuel_cost`.
- **Petroleum coke** (`fuel_group_code` = `petroleum_coke`, about $1.8B) sits under `fuel_type_code_pudl` = `coal`.
- **Still open:** the Finance figure is not in the database and must come from outside. Which states Meridian serves is not stated in the database (fuel data covers 49 states, customer data 51).

## Screens and interactions

*Step 4 will place each framed question on a screen and list its filters.*

- **G5 — Says what to change.** Every page ends with a "What we'd change & why" statement tied to the numbers shown.
- **G6 — Filters.** Viewers can filter by year, state, and fuel type. Filters apply to every figure on the page.

## Acceptance criteria

*Step 5 will add numbered AC-1, AC-2, … statements.*

## Out of scope
- Forecasting next year's fuel prices
- Plant-level operations (outages, efficiency)
- Any view that doesn't support a decision above
