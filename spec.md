# Spec: Meridian Power Fuel Procurement Dashboard

**For:** Billy Bob, Director of Fuel Procurement, Meridian Power
**Decision:** Set next year's fuel buying plan before the annual budget review: which fuels to lean on, how much to lock into long-term contracts vs. buy on the spot market, and whether to bring in new suppliers.

**Database:** `meridian_power` on the course server
**Status:** Approved by Scott Robinson (Spec Lead), 2026-11-30

---

## Global rules

These apply to every page and every figure.

- **G1 — Fair comparison.** Every comparison across fuels uses cost per unit of energy ($/MMBtu). Quantities are converted to MMBtu using heat content. No figure compares $/ton to $/Mcf.
- **G2 — Weighted averages.** Every average cost is weighted by volume (total $ ÷ total MMBtu), never a simple mean of rows.
- **G3 — Ties out.** Total fuel spend on the dashboard matches the Finance figure for the same scope, or the page shows the gap and what explains it.
- **G4 — Says what can't be known.** Where data is missing, withheld, or unattributable (e.g., cost not reported, supplier unknown), the affected figure says so on the page and shows how much spend or volume is affected.
- **G5 — Says what to change.** Every page ends with a "What we'd change & why" statement tied to the numbers shown.
- **G6 — Filters.** Viewers can filter by year, state, and fuel type. Filters apply to every figure on the page.

---

## Requirements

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

---

## Out of scope
- Forecasting next year's fuel prices
- Plant-level operations (outages, efficiency)
- Any view that doesn't support a decision above

## Open questions (resolve before tests are written)
1. Which years are in scope?
2. What is the Finance figure, and what does it include?
3. How do the tables in `meridian_power` label contract vs. spot purchases? Are there other categories (e.g., new contracts under 1 year)?
4. Is customer price data in `meridian_power`, or does R5 need another source?
5. Which states does Meridian serve?
