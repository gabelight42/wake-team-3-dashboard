# Roadmap

Phases in critical-path order: each one needs the one before it. Every task
is a GitHub Issue small enough to finish in one fresh session, with its
acceptance criteria and the tests that prove it.

| Phase | Goal | Issues |
|---|---|---|
| 1. Data connection | The app reads the team's database, locally and on Community Cloud | #8 Deploy hello-world app; #9 Friendly message when the database is unreachable |
| 2. Data layer | Every metric in the spec has a tested function in `dashboard/metrics.py` | |
| 3. Views | Each stakeholder question has a screen section that answers it, built as `design.md` draws it | |
| 4. Filters | The interactions the spec lists work, and the numbers still reconcile | |
| 5. Polish and deploy | The app follows every rule in `design.md`; `mockup.py` is gone; the live app link is in the README | |
| 6. Make it yours | The team makes the dashboard its own, starting from a cover page; every test still passes. | |

## Critical path

<Which Issues block which; filled in from the spec.>

---

## Dashboard review

When the dashboard is finished, a Pitch Lead (or the Pitch Lead side-quest holder) runs the final review. Each fix
becomes a GitHub Issue labeled `phase-1` through `phase-6`, for the phase it
belongs to, and each review adds one line below.

<Filled in by /dashkit:review-dashboard: one line per review, "- YYYY-MM-DD: fixes in #n, #n".>

## Task draft

Working table for `/dashkit:roadmap`; deleted once the Issues exist.

| # | Phase | Task | Covers | Tests (written first) | Depends on | Issue | Assignee |
|---|---|---|---|---|---|---|---|
| T1 | 1 | Deploy hello-world | task criteria | none new | none | #8 (closed) | gabelight42 |
| T2 | 1 | Friendly "can't reach data" message | task criteria | AppTest, unreachable host | T1 | #9 | gabelight42 |
| T3 | 2 | Spend, energy, $/MMBtu tiles and spend by fuel (M1–M3) | AC-1, 2, 3, 8, 9 | reconcile + test_ac1…ac9 | T2 | #15 | gabelight42 |
| T4 | 2 | State × fuel ranking, cumulative share, above-going-rate (M11, M12) | AC-4, 5, 6, 7 | reconcile + test_ac4…ac7 | T3 | #16 | scott-c-robinson |
| T5 | 2 | Fuel share of energy by year and state (M13) | AC-10, 11, 12, 16 | reconcile + test_ac10…ac12, ac16 | T3 | #17 | gabelight42 |
| T6 | 2 | Price by fuel and state, blended price, price vs. mix (M14) | AC-13, 14, 15 | reconcile + test_ac13…ac15 | T3 | #18 | scott-c-robinson |
| T7 | 2 | Supplier share, top 5, Unattributed (M7) | AC-17, 18, 19, 24 | reconcile + test_ac17…ac19, ac24 | T3 | #19 | gabelight42 |
| T8 | 2 | Concentration score, HHI (M8) | AC-20, 21 | reconcile + test_ac20, ac21 | T7 | #20 | scott-c-robinson |
| T9 | 2 | Supply at risk (M9) | AC-22, 23 | reconcile + test_ac22, ac23 | T7 | #21 | gabelight42 |
| T10 | 2 | Contract vs. spot by fuel, with tolling | AC-25, 26, 27 | reconcile + test_ac25…ac27 | T3 | #22 | scott-c-robinson |
| T11 | 2 | Same-plant gap and estimated saving (M4, M5) | AC-28, 29, 30 | reconcile + test_ac28…ac30 | T10 | #23 | Owen-Baxter-Edwards |
| T12 | 2 | Price swing, spot vs. contract (M6) | AC-31 | reconcile + test_ac31 | T10 | #24 | scott-c-robinson |
| T13 | 2 | Customer price and indexed change (M10, M15) | AC-32, 33 | reconcile + test_ac32, ac33 | T6 | #25 | judyke26 |
| T14 | 2 | Co-movement and fall-together rate (M16, M17) | AC-34, 35 | reconcile + test_ac34, ac35 | T13 | #26 | scott-c-robinson |
| T15 | 2 | Total to check and bridge lines (M18, M19) | AC-37, 38, 39, 40 | reconcile + test_ac37…ac40 | T3 | #27 | Owen-Baxter-Edwards |
| T16 | 2 | Limitations amounts | AC-41 | reconcile + test_ac41 | T15 | #28 | Owen-Baxter-Edwards |
| T17 | 2 | Same months, same plants (M20) | AC-43, 44 | reconcile + test_ac43, ac44 | T3 | #29 | raganprice |
| T18 | 3 | Screen 1: Where the money goes | AC-42 + display of AC-1–9 | screen test per AC | T3, T4 | #30 | judyke26 |
| T19 | 3 | Screen 2: Gas vs. coal, and prices | AC-42 + display of AC-10–16 | screen test per AC | T5, T6 | #31 | Owen-Baxter-Edwards |
| T20 | 3 | Screen 3: Suppliers | AC-42 + display of AC-17–24 | screen test per AC | T7, T8, T9 | #32 | judyke26 |
| T21 | 3 | Screen 4: Contract vs. spot | AC-42 + display of AC-25–31 | screen test per AC | T10, T11, T12 | #33 | Owen-Baxter-Edwards |
| T22 | 3 | Screen 5: Fuel cost vs. customer prices | AC-36, AC-42 | screen test per AC | T13, T14 | #34 | judyke26 |
| T23 | 3 | Screen 6: Do the numbers tie out | AC-42 + display of AC-37–41 | screen test per AC | T15, T16 | #35 | Owen-Baxter-Edwards |
| T24 | 4 | Year, state, fuel filters (screens 1, 3, 4, 6) | AC-9, 24, 38 | test_ac9, ac24, ac38 through the filter | T18, T20, T21, T23 | #36 | raganprice |
| T25 | 4 | Year-range and customer-class filters (screens 2, 5) | AC-16, 36 | test_ac16, ac36 | T19, T22 | #37 | raganprice |
| T26 | 4 | "Same months, same plants" switch | AC-43, 44 | test_ac43, ac44 on screen | T17, T24 | #38 | raganprice |
| T27 | 5 | Style-rule pass over all screens | task criteria | none new; suite green | T24, T25, T26 | #39 | raganprice |
| T28 | 5 | Delete mockup.py, final deploy, live link | task criteria | none new; suite green | T27 | #40 | judyke26 |
| T29 | 6 | Make it yours | task criteria | new numbers get tests | T28 | #41 | judyke26 |
