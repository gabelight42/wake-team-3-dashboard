# Data review: proposed answers to the spec's open questions

**From:** Gabe Light (Data Lead)
**For:** Scott Robinson (Spec Lead), to accept or decline before the data layer is built
**Date:** 2026-11-30
**Relates to:** `spec.md` open questions, and the spec draft in PR #4

Each decision below is a proposal. Please approve the pull request to accept all
of them, or request changes and name the numbers you decline. Once accepted, the
decisions get folded into `spec.md` and the data layer is built to match.

Nothing here changes `spec.md` directly, so it does not conflict with PR #4.

---

## What the database holds (checked 2026-11-30)

- **Fuel purchases (`fuel_receipt`):** 377,935 deliveries, 2015 to Nov 2025, 49 states,
  about 1,560 suppliers. Total cost reported: **$665.3B** (re-adds exactly from the rows).
- **By fuel:** gas $449B, coal $206B, oil $8B, petroleum coke $2B.
- **Contract labels:** contract `C` $340B, spot `S` $289B, tolling `T` $33B, new contract
  `NC` $3B, 23 rows unlabelled.
- **Customer prices (`retail_sales`):** revenue and MWh sold by state, year and customer
  class, 2015 to 2024 (51 states incl. DC). No 2025.
- **Gaps:** 29,335 deliveries (8%) have no cost reported (about 10% of coal energy, 8% of gas,
  32% of oil). 23,759 deliveries name the supplier only as "various" (almost all gas spot).

---

## Decisions proposed

### D1. Scope: the whole database is Meridian's
Every plant in `meridian_power` counts as Meridian's fleet. No filtering to a utility or
region. *Matches PR #4.*

### D2. "States we serve" = every state in the database
49 states with fuel purchases; 51 (incl. DC) with customer prices. *Matches PR #4.*

### D3. Years: 2015–2024 full years; 2025 included and labelled partial
- Every page labels 2025 **"Partial: Jan–Nov, preliminary."**
- Customer-price views (R5) stop at 2024.

### D4. New filter: "Same months as 2025" (Jan–Nov), same plants only  ⚠ *adds to PR #4*
2025 is missing plants as well as December: about 675 plants report each month in 2025
against about 915 in 2024. So the filter:
- puts every year on a January–November basis, **and**
- keeps only plants that reported in both Jan–Nov 2024 and Jan–Nov 2025 (**704 plants**).
- The page shows the plant count and an expandable list of the plants included, and of
  those left out (**249** reported in 2024 but not yet in 2025: 6.4% of 2024 energy and
  $3.17B of spend; **3** are new in 2025).

Early read on that basis: energy bought is flat (+0.3%), spend is up 24% ($45.3B to
$56.4B), and average cost per MMBtu rose from $2.63 to $3.29 (+25%).

### D5. Contract types  ⚠ *differs from PR #4*
- **Contract = `C` + `NC`** (both one year or longer). *Matches PR #4.*
- **Spot = `S`.** *Matches PR #4.*
- **Tolling (`T`) is kept in the contract vs. spot comparison as its own third group**, next to
  contract and spot, not merged into either. PR #4 leaves tolling out of the comparison.
  Tolling means another company supplies the fuel and the plant converts it for a fee, so
  the page notes that Meridian did not choose that price, and that 24% of tolling
  deliveries have no cost reported. Tolling is 11.6B MMBtu of gas (about 9% of all gas).
- The 23 unlabelled deliveries are reported as unknown.

### D6. Finance figure: no number on the dashboard  ⚠ *differs from PR #4*
We do not have Finance's figure and will not invent one. Instead of "waiting on Finance's
figure," the reconciliation page (R6) shows:
- the dashboard total for the selected filters,
- a note: *"Compare this total with Finance's figure for the same years and scope before the
  review. Finance's number is not available to this dashboard."*
- the list of known reasons the two could differ, with amounts: deliveries with no cost
  reported, the partial 2025, tolling fuel Meridian may not have paid for, and unlabelled
  deliveries.

---

## What happens next
1. Scott approves (or declines items) on this pull request.
2. Accepted decisions are folded into `spec.md` (in PR #4 or right after it merges).
3. The Data Lead builds the queries in `dashboard/metrics.py`, with tests showing the
   totals tie out.
