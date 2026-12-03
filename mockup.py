"""Clickable mockup of the six screens drawn in design.md. Run: streamlit run mockup.py

Numbers are fixed values, most taken from the acceptance criteria in spec.md
(2024, no filter) and the rest made up but plausible. The mockup never
connects to the database, and the filters do not change the numbers.
"""

import pandas as pd
import streamlit as st

from dashboard import charts

st.set_page_config(page_title="Meridian Power fuel procurement (mockup)", layout="wide")

SCREENS = [
    "1 Where the money goes",
    "2 Gas vs. coal, and prices",
    "3 Suppliers",
    "4 Contract vs. spot",
    "5 Fuel cost vs. customer prices",
    "6 Do the numbers tie out",
]
YEARS = [str(y) for y in range(2015, 2025)] + ["2025 (Partial: Jan–Nov, preliminary)"]
STATES = ["All", "TX", "FL", "CA", "PA", "NC"]
FUELS = ["All", "Natural gas", "Coal", "Petroleum", "Petroleum coke"]
TREND_YEARS = list(range(2015, 2025))


def year_state_fuel(key: str) -> None:
    """Sidebar for screens 1, 3, 4 and 6: one year, state, fuel, and the 2025 switch."""
    def follow_year() -> None:
        # The switch turns on whenever 2025 is chosen (spec: "Same months, same plants").
        st.session_state[f"{key}_same"] = st.session_state[f"{key}_year"].startswith("2025")

    st.sidebar.selectbox("Year", YEARS, index=YEARS.index("2024"), key=f"{key}_year",
                         on_change=follow_year)
    st.sidebar.selectbox("State", STATES, key=f"{key}_state")
    st.sidebar.selectbox("Fuel", FUELS, key=f"{key}_fuel")
    same = st.sidebar.toggle("Same months, same plants", value=False, key=f"{key}_same")
    if same:
        st.caption("Same months, same plants: January–November only, 704 plants in both years.")
        with st.expander("Plants included and left out"):
            st.write(charts.safe("249 plants reported in Jan–Nov 2024 but not yet in 2025 "
                     "(6.4% of that 2024 energy, $3.17B of spend); 3 plants are new in 2025."))


def year_range(key: str) -> None:
    """Sidebar for screens 2 and 5: a start and end year, 2015–2024 only."""
    start, end = st.sidebar.select_slider(
        "Years", options=TREND_YEARS, value=(2015, 2024), key=f"{key}_years"
    )
    st.sidebar.caption("Trends run 2015–2024; 2025 is partial and not drawn.")
    st.sidebar.selectbox("State", STATES, key=f"{key}_state")


def change_box(text: str) -> None:
    st.info(charts.safe(f"**What we'd change & why:** {text}"))


def missing(text: str) -> None:
    st.caption(charts.safe(f"Missing data: {text}"))


def table(rows: dict) -> None:
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


# ---------------------------------------------------------------- Screen 1
def screen_money() -> None:
    year_state_fuel("s1")
    charts.takeaway("Natural gas is 69.7% of fuel spend; 10 state-and-fuel pairs carry 44.8% "
             "of it, and $5.6B was paid above the going rate.")
    charts.kpi_row([
        {"label": "Fuel spend", "value": 53.889e9, "kind": "money",
         "delta": -4.1e9, "versus": "vs 2023"},
        {"label": "Energy bought (MMBtu)", "value": 20.891e9, "kind": "count",
         "delta": 0.35e9, "versus": "vs 2023"},
        {"label": "Cost per MMBtu", "value": 2.699, "kind": "money",
         "delta": -0.31, "versus": "vs 2023"},
        {"label": "Energy with no cost reported", "value": 0.044, "kind": "percent",
         "delta": -0.003, "versus": "vs 2023"},
    ])

    charts.headline("Gas is 69.7% of spend and 67.9% of energy bought",
                    "Share of spend (priced deliveries) and of energy bought (MMBtu), by fuel, 2024.")
    left, right = st.columns(2)
    fuels = ["Natural gas", "Coal", "Petroleum", "Petroleum coke"]
    with left:
        st.markdown("**Share of spend**")
        charts.show(charts.ranked_bar(pd.DataFrame(
            {"fuel": fuels, "share": [0.697, 0.291, 0.011, 0.001]}), "fuel", "share", kind="percent"))
    with right:
        st.markdown("**Share of energy**")
        charts.show(charts.ranked_bar(pd.DataFrame(
            {"fuel": fuels, "share": [0.679, 0.318, 0.002, 0.001]}), "fuel", "share", kind="percent"))

    charts.headline("10 state-and-fuel pairs make up 44.8% of spend",
                    "Spend by state and fuel, top 10 of 127, 2024. 13 pairs make half of spend; 35 make 80%.")
    charts.show(charts.ranked_bar(pd.DataFrame({
        "pair": ["TX gas", "FL gas", "CA gas", "PA gas", "NC gas",
                 "LA gas", "TX coal", "OH gas", "VA gas", "NY gas"],
        "spend": [5479.3e6, 5111.6e6, 2213.8e6, 2099.3e6, 1990.5e6,
                  1617.9e6, 1456.8e6, 1419.8e6, 1411.8e6, 1332.0e6],
    }), "pair", "spend"))

    charts.headline("$5,599.8M was paid above the going rate, led by FL gas ($1,223.2M)",
                    "(Price per MMBtu − that fuel's volume-weighted national price) × MMBtu bought, "
                    "55 state-and-fuel pairs, 2024. Where to look first, not a guaranteed saving.")
    above = pd.DataFrame({
        "pair": ["FL gas", "NC gas", "CA gas", "NC coal", "GA coal",
                 "NY gas", "AL coal", "VA gas", "SC coal", "MI gas"],
        "above": [1223.2e6, 823.8e6, 678.2e6, 327.3e6, 278.2e6,
                  240.0e6, 205.0e6, 180.0e6, 150.0e6, 120.0e6],
    })
    charts.show(charts.ranked_bar(above, "pair", "above"))
    table({"State and fuel": ["FL gas", "NC gas", "CA gas", "NC coal", "GA coal"],
           "Price per MMBtu": ["$3.64", "$4.72", "$3.99", "$4.50", "$4.14"],
           "Going rate": ["$2.77", "$2.77", "$2.77", "$2.47", "$2.47"],
           "Above the going rate": ["$1,223.2M", "$823.8M", "$678.2M", "$327.3M", "$278.2M"]})

    missing("0.924B MMBtu (4.4%) of energy bought has no cost reported and is left out of prices.")
    change_box("start price reviews with FL, NC and CA gas: $2.7B of the $5.6B paid above "
               "the going rate.")


# ---------------------------------------------------------------- Screen 2
def screen_gas_coal() -> None:
    year_range("s2")
    st.sidebar.selectbox("Fuel", FUELS, key="s2_fuel")
    charts.takeaway("Gas overtook coal in 2018 and is now 67.9% of energy; the blended price "
             "rose 3 cents since 2015, all from the shift in fuel mix.")
    charts.kpi_row([
        {"label": "Gas share of energy", "value": 0.679, "kind": "percent",
         "delta": 0.268, "versus": "vs 2015"},
        {"label": "Coal share of energy", "value": 0.318, "kind": "percent",
         "delta": -0.261, "versus": "vs 2015"},
        {"label": "Blended cost per MMBtu", "value": 2.699, "kind": "money",
         "delta": 0.030, "versus": "vs 2015"},
        {"label": "States where gas leads coal", "value": 33, "kind": "count",
         "delta": 14, "versus": "vs 2015"},
    ])

    charts.headline("Gas has led coal every year since 2018 (50.7% vs 48.5%)",
                    "Share of energy bought (MMBtu) by fuel, 2015–2024.")
    gas = [0.411, 0.440, 0.462, 0.507, 0.560, 0.598, 0.590, 0.622, 0.660, 0.679]
    coal = [0.579, 0.550, 0.528, 0.485, 0.432, 0.393, 0.401, 0.370, 0.332, 0.318]
    shares = pd.DataFrame({"year": TREND_YEARS * 2, "fuel": ["Gas"] * 10 + ["Coal"] * 10,
                           "share": gas + coal})
    charts.show(charts.trend_line(shares, "year", "share", kind="percent",
                                  series="fuel", highlight="Gas"))
    with st.expander("By state: gas leads in 33 of 49 states in 2024 (19 in 2015)"):
        table({"State": ["TX", "FL", "PA", "WV", "WY"],
               "Gas share 2015": ["48.0%", "70.2%", "45.5%", "2.1%", "3.0%"],
               "Gas share 2024": ["66.4%", "88.9%", "71.0%", "4.8%", "6.2%"],
               "Leader 2024": ["Gas", "Gas", "Gas", "Coal", "Coal"]})

    charts.headline("Gas got 15.2% cheaper since 2015; coal, petroleum and coke rose",
                    "Change in cost per MMBtu (volume-weighted), 2015 to 2024, by fuel.")
    charts.show(charts.ranked_bar(pd.DataFrame({
        "fuel": ["Petroleum coke", "Petroleum", "Coal", "Natural gas"],
        "change": [0.613, 0.572, 0.110, -0.152],
    }), "fuel", "change", kind="percent", highlight="Natural gas"))
    with st.expander("By state: gas cheaper in 38 of 47 states; coal dearer in 25 of 35"):
        table({"State": ["TX", "FL", "PA", "NC", "GA"],
               "Gas 2015": ["$2.81", "$4.12", "$2.40", "$3.95", "$3.30"],
               "Gas 2024": ["$2.21", "$3.64", "$2.05", "$4.72", "$2.90"]})

    charts.headline("Fuel mix added $0.053, lower prices took away $0.023: net +$0.030",
                    "Change in blended cost per MMBtu, 2015 to 2024, split into price and fuel-mix effects.")
    charts.show(charts.ranked_bar(pd.DataFrame({
        "part": ["Fuel-mix effect", "Total change", "Price effect"],
        "dollars": [0.053, 0.030, -0.023],
    }), "part", "dollars"))

    missing("energy with no cost reported is left out of every price above (4.4% in 2024).")
    change_box("keep leaning on gas, which is cheaper than in 2015 in 38 of 47 states; "
               "review coal contracts in the 25 states where coal rose.")


# ---------------------------------------------------------------- Screen 3
def screen_suppliers() -> None:
    year_state_fuel("s3")
    charts.takeaway("Concentration rose for all four fuels since 2015, and 1,046 of 1,192 "
             "plant-and-fuel pairs get more than half from one supplier.")
    charts.kpi_row([
        {"label": "Top-5 supplier share", "value": 0.1605, "kind": "percent",
         "delta": 0.021, "versus": "vs 2015"},
        {"label": "Unattributed spot gas", "value": 0.093, "kind": "percent"},
        {"label": "Plant-fuel pairs on one supplier", "value": 1046, "kind": "count"},
        {"label": "Fuels more concentrated than 2015", "value": 4, "kind": "count"},
    ])

    charts.headline("The top 5 named suppliers hold 16.05%, led by Peabody Coal Sales (5.22%)",
                    "Share of named-supplier energy (MMBtu, 18.951B), 2024. Unattributed spot gas "
                    "is shown on its own line and left out of the ranking.")
    charts.show(charts.ranked_bar(pd.DataFrame({
        "supplier": ["Peabody Coal Sales", "Calpine Energy", "Alliance Coal", "Florida Gas",
                     "Kinder Morgan", "Arch Coal Sales", "Tesoro", "BP Energy",
                     "Shell Energy", "Koch Carbon"],
        "share": [0.0522, 0.0304, 0.0273, 0.0266, 0.0239, 0.020, 0.018, 0.016, 0.014, 0.012],
    }), "supplier", "share", kind="percent"))
    st.caption("Unattributed spot gas: 9.3% of all energy (1.94B MMBtu), supplier not named.")

    charts.headline("Petroleum coke is down to 4 suppliers (score 6,688)",
                    "Concentration score (HHI, 0–10,000; higher means fewer suppliers), named "
                    "suppliers only, 2015–2024. Petroleum coke is in the table, off the chart's scale.")
    hhi = pd.DataFrame({
        "year": TREND_YEARS * 3,
        "fuel": ["Petroleum"] * 10 + ["Coal"] * 10 + ["Natural gas"] * 10,
        "score": [419, 455, 510, 560, 620, 700, 760, 840, 920, 998,
                  391, 395, 400, 405, 412, 418, 425, 430, 438, 443,
                  129, 130, 131, 133, 134, 135, 137, 138, 140, 141],
    })
    charts.show(charts.trend_line(hhi, "year", "score", kind="count",
                                  series="fuel", highlight="Petroleum"))
    table({"Fuel": ["Natural gas", "Coal", "Petroleum", "Petroleum coke"],
           "Score 2015": ["129", "391", "419", "1,149"],
           "Score 2024": ["141", "443", "998", "6,688"],
           "Named suppliers 2015 → 2024": ["—", "362 → 178", "212 → 152", "12 → 4"]})

    charts.headline("If Peabody had a bad year, 988M MMBtu and $1,982M of coal is exposed",
                    "Largest named supplier per fuel and the plants getting more than half their "
                    "named energy from one supplier, 2024. Exposure only: the data shows who "
                    "delivered, not who else could have.")
    table({"Fuel": ["Coal", "Natural gas", "Petroleum", "Petroleum coke"],
           "Largest supplier": ["Peabody Coal Sales", "Calpine Energy", "Tesoro", "Koch Carbon"],
           "Energy (MMBtu)": ["988M", "577M", "13M", "21M"],
           "Spend": ["$1,982M", "$1,213M", "$6M", "$63M"],
           "Plants on one supplier": ["152 of 200", "640 of 731", "250 of 257", "4 of 4"]})

    missing("9.3% of energy has no named supplier; similar supplier names are not merged, "
            "so concentration may read slightly low.")
    change_box("bring in a second supplier at plants that rely on one, starting with coal "
               "(152 of 200 plants).")


# ---------------------------------------------------------------- Screen 4
def screen_contract() -> None:
    year_state_fuel("s4")
    charts.takeaway("Contract cost more than spot for all four fuels in 2024; buying 31 plants' "
             "contract volumes at spot would have saved about $153.6M.")
    charts.kpi_row([
        {"label": "Plants where contract cost more (of 62)", "value": 31, "kind": "count",
         "delta": 3, "versus": "vs 2023"},
        {"label": "Estimated saving, 2024", "value": 153.6e6, "kind": "money"},
        {"label": "Estimated saving, 2015–2024", "value": 2310.5e6, "kind": "money"},
        {"label": "Coal spot price swing", "value": 0.229, "kind": "percent",
         "delta": 0.165, "versus": "vs contract"},
    ])

    charts.headline("Contract cost more than spot for every fuel; gas by under a cent",
                    "Contract minus spot, cost per MMBtu (volume-weighted), 2024. Contract = C and NC; "
                    "spot = S (code meanings still to be confirmed).")
    charts.show(charts.ranked_bar(pd.DataFrame({
        "fuel": ["Petroleum", "Petroleum coke", "Coal", "Natural gas"],
        "gap": [1.171, 0.604, 0.210, 0.006],
    }), "fuel", "gap"))
    table({"Fuel": ["Coal", "Natural gas", "Petroleum", "Petroleum coke"],
           "Contract": ["$2.49", "$2.78", "$19.68", "$2.96"],
           "Spot": ["$2.28", "$2.77", "$18.51", "$2.36"],
           "Tolling": ["$3.62 (11 deliveries)", "$2.70", "$21.98 (53 deliveries)", "—"]})
    st.caption("Tolling: Meridian did not choose that price, and 25.5% of tolling deliveries "
               "have no cost reported. 2 deliveries with no contract label are shown as unknown.")

    charts.headline("31 plants paid more on contract, led by H L Spurlock ($3.11 vs $2.55)",
                    "Same plant, fuel and year, both bought; counted only when spot is at least 10% "
                    "of that plant's contract energy (the 10% rule). 2024, top 10 by dollars.")
    table({"Plant": ["H L Spurlock (KY)", "Cumberland (TN)", "E C Gaston (AL)", "Williams (SC)",
                     "CPV Towantic (CT)"],
           "Fuel": ["Coal", "Coal", "Coal", "Coal", "Gas"],
           "Contract": ["$3.11", "$3.34", "$6.66", "$4.81", "$3.92"],
           "Spot": ["$2.55", "$2.20", "$5.61", "$4.06", "$2.87"],
           "Estimated saving": ["$35.4M", "$22.9M", "$19.8M", "$11.2M", "$10.2M"]})

    charts.headline("$153.6M estimated saving; spot coal swings 3.6 times as much as contract",
                    "Saving: contract volumes at the same plant's spot price, 2024. Swing: standard "
                    "deviation of year-over-year % change in price, 2015–2024.")
    charts.show(charts.ranked_bar(pd.DataFrame({
        "plant": ["H L Spurlock", "Cumberland", "E C Gaston", "Williams", "CPV Towantic",
                  "Plant F", "Plant G", "Plant H", "Plant I", "Plant J"],
        "saving": [35.4e6, 22.9e6, 19.8e6, 11.2e6, 10.2e6, 8.1e6, 6.5e6, 5.2e6, 4.4e6, 3.9e6],
    }), "plant", "saving"))
    table({"Fuel": ["Coal", "Natural gas", "Petroleum", "Petroleum coke"],
           "Contract swing": ["6.4%", "48.2%", "30.7%", "39.5%"],
           "Spot swing": ["22.9%", "51.0%", "26.4%", "43.5%"]})

    missing("2 deliveries have no contract label; 25.5% of tolling deliveries have no cost.")
    change_box("renegotiate at the 5 plants listed ($99.5M of the $153.6M); keep coal on "
               "contract, where spot prices swing 22.9% a year against 6.4%.")


# ---------------------------------------------------------------- Screen 5
def screen_customer() -> None:
    year_range("s5")
    st.sidebar.selectbox("Customer class", ["All", "Residential", "Commercial", "Industrial"],
                         key="s5_class")
    charts.takeaway("Customer prices rose 20.4% since 2015 while fuel cost rose 1.1%; "
             "the two have moved apart.")
    st.caption("Association only: customer prices also depend on regulation, taxes and other "
               "costs, and a plant's power may be sold in another state.")
    charts.kpi_row([
        {"label": "Customer price per MWh", "value": 124.58, "kind": "money",
         "delta": 21.11, "versus": "vs 2015"},
        {"label": "Fuel cost per MMBtu", "value": 2.699, "kind": "money",
         "delta": 0.030, "versus": "vs 2015"},
        {"label": "Fell together when fuel fell", "value": 0.448, "kind": "percent"},
        {"label": "States moving together (of 46)", "value": 33, "kind": "count"},
    ])

    charts.headline("Customer price index reached 121.4 against 104.2 for fuel cost",
                    "Middle state's index, 2015 = 100, fuel cost per MMBtu and customer price per "
                    "MWh (bundled service), 2015–2024.")
    index = pd.DataFrame({
        "year": TREND_YEARS * 2,
        "measure": ["Customer price"] * 10 + ["Fuel cost"] * 10,
        "index": [100, 100.5, 102.0, 101.5, 102.0, 102.5, 106.0, 114.0, 119.0, 121.4,
                  100, 92.0, 97.0, 98.0, 90.0, 84.0, 112.0, 135.0, 108.0, 104.2],
    })
    charts.show(charts.trend_line(index, "year", "index", kind="count",
                                  series="measure", highlight="Customer price"))

    charts.headline("KY, HI and TN move together most; WY, NE and OH least",
                    "Correlation of yearly % changes in fuel cost and customer price, 2015–2024. "
                    "Indicative: nine yearly changes per state.")
    left, right = st.columns(2)
    with left:
        st.markdown("**Move together most**")
        charts.show(charts.ranked_bar(pd.DataFrame({
            "state": ["KY", "HI", "TN", "IN", "WV"], "score": [0.97, 0.96, 0.92, 0.88, 0.85],
        }), "state", "score", kind="score"))
    with right:
        st.markdown("**Move together least**")
        charts.show(charts.ranked_bar(pd.DataFrame({
            "state": ["WY", "NE", "OH", "MT", "ND"], "score": [-0.59, -0.58, -0.55, -0.41, -0.30],
        }), "state", "score", kind="score", highlight="WY"))
    with st.expander("All 46 states that can be scored"):
        table({"State": ["KY", "HI", "TN", "…", "OH", "NE", "WY"],
               "Score": ["0.97", "0.96", "0.92", "…", "-0.55", "-0.58", "-0.59"]})

    charts.headline("When fuel cost fell, customer price also fell 44.8% of the time",
                    "State-years where fuel cost fell (223) and customer price also fell (100), "
                    "2015–2024.")
    table({"State": ["KY", "TX", "FL", "OH", "WY"],
           "Years fuel cost fell": ["5", "6", "5", "4", "5"],
           "Customer price also fell": ["4", "2", "1", "1", "0"],
           "Fall-together rate": ["80.0%", "33.3%", "20.0%", "25.0%", "0.0%"]})

    missing("DC and VT have customer data but no fuel data; customer prices leave out about "
            "18% of revenue (separately reported energy and delivery); no 2025.")
    change_box("don't point to fuel when explaining price rises: customer prices are up 21.4% "
               "since 2015 against 4.2% for fuel cost, and when fuel cost fell, customer prices "
               "fell only 44.8% of the time.")


# ---------------------------------------------------------------- Screen 6
def screen_tie_out() -> None:
    year_state_fuel("s6")
    charts.takeaway("The dashboard's 2024 fuel spend is $53.889B; deliveries with no cost reported "
             "would add about $2.8B (estimate).")
    charts.kpi_row([
        {"label": "Dashboard total", "value": 53.889e9, "kind": "money"},
        {"label": "All-in, estimate", "value": 56.658e9, "kind": "money"},
        {"label": "Unpriced deliveries, estimate", "value": 2769e6, "kind": "money"},
        {"label": "Unattributed supplier spend", "value": 4.963e9, "kind": "money"},
    ])

    charts.headline("Compare $53.889B with Finance's figure for the same scope",
                    "Sum of reported cost over priced deliveries, 2024, all states and fuels.")
    st.warning("Compare this total with Finance's figure for the same years and scope before "
               "the review. Finance's number is not available to this dashboard.")

    charts.headline("Unpriced deliveries are the biggest bridge line (about $2,769M)",
                    "Known reasons the dashboard total could differ from Finance's, 2024.")
    table({"Bridge line": ["Deliveries with no cost reported", "Negative cost entries",
                           "Zero cost entries", "No contract label", "Unclassified fuel",
                           "2025 (Partial: Jan–Nov, preliminary)", "Tolling agreements"],
           "Deliveries": ["1,625", "66", "74", "2", "0", "19,691", "1,420"],
           "Amount": ["~$2,769M (estimate, 924M MMBtu)", "-$23.7M (inside total)",
                      "$0 (inside total)", "0.8M MMBtu", "$0",
                      "$56,384M (kept out of full-year totals)", "$2,463M (inside total)"]})

    charts.headline("Petroleum is 37.0% unpriced; every other fuel is under 5%",
                    "What can't be known from the data, and which screens it affects, 2024.")
    table({"Gap": ["Energy with no cost reported", "Unattributed supplier",
                   "Customer revenue left out", "Similar supplier names not merged"],
           "Amount": ["Gas 4.4%, coal 4.3%, petroleum 37.0%, coke 0%",
                      "$4,963M of spend, 9.3% of energy", "About 18% of revenue",
                      "Cannot be known"],
           "Screens affected": ["1, 2, 4, 6", "3", "5", "3"]})

    missing("covered in full above.")
    change_box("check $53.889B against Finance before the review; if it differs, start with "
               "the unpriced deliveries (about $2,769M).")


PAGES = dict(zip(SCREENS, [screen_money, screen_gas_coal, screen_suppliers,
                           screen_contract, screen_customer, screen_tie_out]))

choice = st.sidebar.radio("Screen", SCREENS, key="screen")
st.warning("Mockup: made-up numbers")
PAGES[choice]()
