# CAISO Day-Ahead LMP Analysis
### Hub Spreads, Congestion Patterns & Duck Curve Strategy — Summer 2025

![Python](https://img.shields.io/badge/Python-3.9+-blue)
![Data](https://img.shields.io/badge/Data-CAISO%20OASIS-orange)
![Market](https://img.shields.io/badge/Market-Day--Ahead-green)

---

## Overview

Analysis of CAISO Day-Ahead Market (DAM) Locational Marginal Prices (LMPs) across the three major trading hubs — **NP15**, **SP15**, and **ZP26** — over Summer 2025 (June–August, 92 days, 6,624 hourly observations).

The project examines:
- Inter-hub price spreads and transmission congestion patterns on the Path 26 corridor
- The intraday price shape driven by California's solar duck curve
- A backtested DA intraday spread strategy derived from the duck curve signal

Data is sourced directly from the **CAISO OASIS public API** via an automated Python downloader.

---

## Key Findings

### 1. Reverse Congestion Regime
NP15 (Northern CA) was the **most expensive hub** in Summer 2025, averaging **$36.80/MWh** vs SP15's $34.18/MWh — contrary to the typical assumption that Southern California prices at a premium. The SP15−NP15 spread was **negative in 63% of hours** (mean: −$2.63/MWh), indicating that Path 26 congestion ran predominantly in reverse. Dense utility-scale solar in the SP15/ZP26 zones suppressed southern prices, while NP15 relied more on gas and constrained Pacific Northwest hydro imports.

| Hub | Mean LMP | Max LMP | Min LMP |
|-----|----------|---------|---------|
| NP15 | $36.80/MWh | $106.41/MWh | −$8.44/MWh |
| SP15 | $34.18/MWh | $112.59/MWh | −$18.53/MWh |
| ZP26 | $32.58/MWh | $103.29/MWh | −$18.20/MWh |

### 2. Duck Curve Price Signature
The solar duck curve leaves a measurable and consistent intraday price shape:
- **Solar suppression window (HE10–14):** SP15 averaged **$19.26/MWh**
- **Evening ramp window (HE17–21):** SP15 averaged **$43.37/MWh**
- **Ramp premium: $24.10/MWh** — present every day across all three months

### 3. Negative Price Events
All three hubs experienced negative DA prices during the solar peak, with SP15 and ZP26 reaching lows of **−$18.53/MWh** and **−$18.20/MWh** respectively — reflecting solar overgeneration exceeding must-run obligations on the most solar-heavy midday hours.

### 4. Path 26 Congestion Was Minimal
Traditional north-to-south congestion was almost entirely absent this summer. Only **1 hour** exceeded a $20 SP15−NP15 spread; **zero hours** exceeded $50. A position expecting repeated large positive spreads would have lost money on average every day.

---

## Duck Curve Backtest

**Strategy:** Submit a fixed DA virtual bid — buy 1 MWh at HE11, sell 1 MWh at HE19 at SP15 — every day for the full summer.

| Metric | Result |
|--------|--------|
| Total PnL (92 days, 1 MWh/day) | **$2,556** |
| Mean daily PnL | **$27.78/MWh** |
| Hit rate | **100%** (92/92 days) |
| Max drawdown | **$0.00** |
| Return/Risk ratio | **3.50** |

The 100% hit rate is structurally motivated: California summer solar suppresses midday DA prices and elevates evening ramp prices **every day**, making the spread consistently positive. A sensitivity analysis across all buy/sell hour combinations (HE9–14 × HE17–21) confirmed a 100% hit rate for every combination tested.

**Optimal combination:** Buy HE10 / Sell HE20 → **$37.61/day mean PnL**.

> **Note:** This backtest uses DA prices only. In practice, CAISO virtual bids settle against real-time prices, introducing DA/RT basis risk not captured here. Results reflect a structurally favourable summer period and should not be extrapolated to winter months, where the duck curve is shallower.

---

## Project Structure

```
caiso-analysis/
├── analysis.ipynb        # Main analysis notebook
├── download_data.py      # CAISO OASIS API downloader
└── README.md
```

### Notebook Sections
1. **Data Loading & Preparation** — pivot to wide format, compute spreads
2. **Price Overview** — daily trends and mean intraday shape across all hubs
3. **Hub Spread Analysis** — hourly mean spreads: SP15−NP15, ZP26−NP15, SP15−ZP26
4. **Duck Curve Signature** — intraday price shape by month + hour×month heatmap
5. **Extreme Price Events** — daily max time series, top 10 congestion hours
6. **Spread Volatility & Distribution** — boxplot by hour, spread histogram with percentiles
7. **Duck Curve Backtest** — PnL curve, daily PnL bars, drawdown, hour sensitivity heatmaps

---

## Data

**Source:** [CAISO OASIS Public API](https://oasis.caiso.com)
**Report:** `PRC_LMP` — Day-Ahead Market LMP
**Nodes:** `TH_NP15_GEN-APND`, `TH_SP15_GEN-APND`, `TH_ZP26_GEN-APND`
**Period:** June 1 – August 31, 2025
**Granularity:** Hourly (one LMP per hub per hour)

Data is not committed to this repository. To regenerate:

```bash
python download_data.py
```

The downloader queries CAISO OASIS day-by-day (CAISO limits to 1 operating day per API call), filters to the three trading hub nodes, and saves a clean CSV to `data/DAM_LMP_Summer2025.csv`.

---

## Setup

```bash
git clone https://github.com/<your-username>/caiso-analysis.git
cd caiso-analysis
pip install pandas numpy matplotlib seaborn requests
python download_data.py        # fetch data (~5 min)
jupyter notebook analysis.ipynb
```

---

## Tools
- **Python 3.9+** — pandas, numpy, matplotlib, seaborn, requests
- **Data:** CAISO OASIS REST API (public, no authentication required)
- **Market:** CAISO Day-Ahead Market (DAM)

---

## Author
Melvin Varghese
