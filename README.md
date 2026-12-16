# Perpetual Futures Funding Rate Arbitrage: Empirical Backtest & Execution Analysis

A quantitative research framework evaluating a **Delta-Neutral Cash-and-Carry** strategy (Long Spot + Short Perpetual Swap) on real 8-hour historical funding rate data from Binance and OKX. 

This study isolates and quantifies three critical microstructure drivers in crypto derivatives: **Maker vs. Taker fee drag**, **capital efficiency under leverage (1x vs. 3x)**, and **turnover erosion from regime-based filtering**.

---

## 1. Strategy Mechanics & Capital Allocation

To remain market-neutral ($\Delta = 0$) while harvesting periodic funding payments from long-biased perpetual markets, capital $C$ is split between a Spot leg and a leveraged Short Perpetual leg of equal notional size $X$:

$$X + \frac{X}{L} = C \implies X = C \times \frac{L}{L + 1}$$

Where:
* $C$: Total deployed capital (e.g., USD 10,000).
* $L$: Perpetual leg leverage (1x or 3x).
* $X$: Notional exposure per leg (USD 5,000 at 1x; USD 7,500 at 3x).

---

## 2. Empirical Backtest Results (`BTCUSDT` – 90-Day Window)

Backtested on USD 10,000 initial capital using Maker execution (0.02% per side) across 270 eight-hour funding intervals:

| Strategy Variant | Notional Exposure ($X$) | Total Execution Fees | Net Profit (90D) | Annualized APR |
| :--- | :---: | :---: | :---: | :---: |
| **1. Baseline (1x Static Carry)** | USD 5,000 | -4.00 USD | +56.01 USD | 2.28% |
| **2. 3x + Negative-Streak Filter** | USD 7,500 | -18.00 USD | +71.65 USD | 2.92% |
| **3. 3x Static Carry (Optimal)** | USD 7,500 | -6.00 USD | +84.01 USD | 3.42% |

![90-Day Backtest Results](assets/funding_arb_90d.png)

---

## 3. Key Quantitative Findings

1. **Execution Fee Sensitivity (Maker vs. Taker):**
   In low-funding regimes (a 33-day subsample generating +7.74 USD gross funding on USD 5,000 notional), crossing the spread with Taker orders (0.05% x 4 legs = -10.00 USD) resulted in a net loss (-2.26 USD, -0.25% APR). Switching to passive Maker execution (0.02% x 4 legs = -4.00 USD) flipped the strategy profitable (+3.74 USD, +0.41% APR).
2. **Turnover Drag & Whipsaw Risk:**
   Adding a regime filter (exiting after 3 consecutive negative funding intervals and re-entering after 2 positive intervals) triggered 4 additional round-trip transitions (-18.00 USD total fees vs. -6.00 USD static). Transaction costs exceeded the avoided negative funding, reducing 90-day net PnL by 12.36 USD.
3. **Capital Efficiency vs. Tail Risk:**
   Increasing Short Perpetual leverage from 1x to 3x expanded funding-generating notional by 1.5x (from USD 5,000 to USD 7,500), lifting APR from 2.28% to 3.42%. In production, isolated 3x margin introduces liquidation risk if spot rallies ~33.3% prior to collateral rebalancing, requiring automated margin transfers or Portfolio Margin accounts.

---

## 4. Quickstart

```bash
pip install -r requirements.txt
python funding_arb_backtest.py
```
