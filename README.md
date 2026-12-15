<p align="center">
  <a href="https://www.tanishkyadav.me/research/voledge"><img src=".github/readme/banner.svg" width="100%" alt="VolEdge. What options price against what the underlying realizes: model-free risk-neutral moments (BKM 2003) against horizon-matched realized moments, in a full-stack research platform."></a>
</p>

<p align="center">
  <a href="https://github.com/tanishhky/voledge/actions/workflows/tests.yml"><img src="https://github.com/tanishhky/voledge/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/static/v1?label=backend&message=FastAPI&color=2A2140&labelColor=0B0A11&style=flat-square" alt="FastAPI">
  <img src="https://img.shields.io/static/v1?label=frontend&message=React%20%2B%20Vite&color=2A2140&labelColor=0B0A11&style=flat-square" alt="React and Vite">
  <img src="https://img.shields.io/static/v1?label=API%20key&message=none%20needed&color=2A2140&labelColor=0B0A11&style=flat-square" alt="No API key needed">
  <a href="https://www.tanishkyadav.me/research/voledge"><img src="https://img.shields.io/static/v1?label=paper%20page&message=tanishkyadav.me&color=BF8A24&labelColor=0B0A11&style=flat-square" alt="Paper page"></a>
</p>

<p align="center">
  <b><a href="https://www.tanishkyadav.me/research/voledge">Paper page</a></b> ·
  <a href="./paper/paper_voledge.pdf">Working paper (PDF)</a> ·
  <a href="#run-it">Run it</a> ·
  <a href="./STRATEGY_INTEGRATION_GUIDE.md">Strategy guide</a>
</p>

**The thesis in one line:** the gap between what options *price* (the risk-neutral distribution, extracted model-free via BKM) and what the underlying *realizes* (the physical distribution, horizon-matched) **is the risk premium**, and that spread, Q minus P, is a forward-looking quantity you can measure, size and test.

VolEdge is a full-stack platform built around that idea:

1. **The research engine** measures model-free risk-neutral moments (Bakshi, Kapadia and Madan 2003) against statistically correct, horizon-matched realized moments, and reports the variance, skew and kurtosis risk premium on the **PREMIUM** tab, plus mean-reversion diagnostics on the **REVERSION** tab.
2. **The execution engine** lets you define a universe, write strategy code in a sandboxed, AST-validated DSL, and backtest it walk-forward with Monte Carlo tearsheets and PDF reports.

It **runs with zero API keys.** Candles and live option chains come from Yahoo Finance by default (free, about 15 minutes delayed), with Polygon.io as an optional drop-in. Greeks, implied volatility, risk-neutral and realized moments are all computed locally.

## The result

<p align="center"><img src=".github/readme/stats.svg" width="100%" alt="Key results: GARCH vol targeting max drawdown -27.8% vs -46.1% for the same average exposure; excess Sharpe 0.68 vs 0.58 with a bootstrap interval that includes zero; naive variance-premium harvest Sharpe 0.16; engine matches buy-and-hold to 0.000 pp."></p>

The PREMIUM tab *measures* the risk premium; two built-in strategies *trade* it through the walk-forward engine. Numbers are out of sample, on free Yahoo Finance data, net of modeled transaction costs, with **Sharpe ratios on returns in excess of T-bills**. Every number comes from `python scripts/score_strategies.py` (sample pinned at November 2026).

The fair benchmark for a de-risking rule is not a fully invested index but the **same average exposure held constant**: a fixed SPY/BIL mix at the strategy's mean SPY weight, rebalanced on the same days at the same cost.

| June 2008 to November 2026 | Excess Sharpe | Ann. return | Vol | Max DD |
|---|---|---|---|---|
| **GARCH vol-managed SPY** | **0.68** | 10.3% | 14.0% | **-27.8%** |
| constant 88% SPY + BIL (same average exposure) | 0.58 | 10.3% | 17.3% | -46.1% |
| SPY buy-and-hold | 0.58 | 11.4% | 19.7% | -50.7% |
| **VIX variance-premium harvest** (January 2012 on) | 0.16 | 2.5% | 23.9% | -71.6% |
| SPY buy-and-hold (same) | 0.79 | 14.4% | 16.6% | -33.7% |

- **GARCH vol-managed** (`garch_volmanaged`) is a drawdown result, not a Sharpe result. A GARCH(1,1) conditional-variance forecast scales SPY exposure to a 15% vol target (Moreira-Muir style), the rest in T-bills. Against the same average exposure held constant it cut the maximum drawdown by **40%** (-27.8% vs -46.1%). Its Sharpe gain (0.68 vs 0.58) is not significant: a 21-day block bootstrap gives +0.10 with a 90% interval of -0.04 to +0.25. In the first published window (2020-2024) the figures are 0.72 vs 0.64 for the constant mix, drawdown -19.7% vs -28.6%, difference +0.08 (-0.23 to +0.38).
- **VIX variance-premium harvest** (`vix_vrp`) is the reality check. It holds short vol (SVXY) when VIX² minus realized variance is positive, scales down as VIX rises and steps out in stress (VIX above 30). It collected the premium for six years, gave it back in the 2018 volatility spike, and earned a Sharpe of 0.16 with a 72% drawdown from 2012 (SPY 0.79); over 2019-2024 it lost money (-2.8% a year, Sharpe -0.20). The premium is compensation for crash risk, not harvestable alpha with simple long-only instruments.

<table>
  <tr>
    <td width="50%"><img src="paper/fig/garch_volmanaged.png" alt="Growth of one dollar: GARCH volatility-targeted strategy, SPY and a constant mix at the same average exposure"></td>
    <td width="50%"><img src="paper/fig/vix_vrp.png" alt="Growth of one dollar: naive variance-premium harvest against SPY"></td>
  </tr>
  <tr>
    <td><sub>Growth of $1, June 2008 to November 2026, net of costs: GARCH volatility targeting against SPY and a constant mix at the same average exposure.</sub></td>
    <td><sub>A naive variance-premium harvest against SPY, walk-forward, net of costs: six good years, then the February 2018 spike.</sub></td>
  </tr>
</table>

**What changed from the July 2026 version.** The engine reported CAGR divided by volatility as "Sharpe". That ratio ignores the risk-free rate, so a strategy holding T-bills was credited with their yield, and a de-risking rule was compared only with a fully invested index. All engines (`strategy_engine`, `tearsheet_engine`, `wfo_engine`) now share one excess-return Sharpe (`backend/perf.py`), and the results add the constant-exposure benchmark and the longest window the data allows. The July figures are withdrawn.

**Engine validation.**
- *Walk-forward accounting:* a 100% SPY strategy reproduces SPY buy-and-hold to 0.000 pp at every rebalance frequency, daily to quarterly, so the mark-to-market is correct and frequency-independent.
- *BKM extractor:* unit-tested against a Black-Scholes chain of known volatility. It recovers 0.1998 against a true 20% once strikes cover spot ± 20 dollars, with near-zero skew and kurtosis, and a put-skew chain correctly yields negative risk-neutral skew. A December 2026 fix integrates the at-the-money strike gap the engine used to skip (it read 0.1963 here).

<p align="center"><img src="paper/fig/bkm_validation.png" width="62%" alt="BKM recovered volatility against strike coverage on a Black-Scholes chain of known 20% volatility: 0.1974 at spot plus or minus 10 dollars, 0.1998 from plus or minus 20 dollars on."></p>

## How it works

<p align="center"><img src=".github/readme/pipeline.svg" width="100%" alt="Pipeline: data, risk-neutral moments, realized moments, premium, walk-forward strategies. No lookahead: each day's logic sees data only up to the previous close."></p>

The **PREMIUM** tab pairs the BKM risk-neutral moments with **horizon-matched physical return moments**, computed on overlapping `target_dte`-day log returns so both distributions describe the same forecast horizon, and reports the spread for each moment:

| Premium | Definition | Read |
|---|---|---|
| Variance | RN variance minus realized variance | persistently positive: options price more variance than realizes (the short-vol carry) |
| Skew | RN skew minus physical skew | more negative RN skew: the market pays for crash protection beyond what has realized |
| Kurtosis | RN kurtosis minus physical kurtosis | tail pricing |

Each tenor (30 and 60 days) ships with a plain-English read generated from the spreads, for example *"Options price 9.1 vol-pts more variance than realized: variance risk premium is rich; carry favors selling premium"*. Backend: `physical_moments.py`.

## Demos

**Full walkthrough on live data:** price and GMM fit, the IV surface, BKM risk-neutral against physical moments, generated trade signals, then the Strategy Lab, end to end on a live SPY chain.

![VolEdge full walkthrough](assets/voledge-demo-walkthrough.gif)

<table>
  <tr>
    <td width="50%"><img src="assets/demos/bkm_vol_demo.webp" alt="BKM moments and volatility panel"><br><sub><b>BKM moments and volatility.</b> Fetch a chain, compute risk-neutral moments, generate signals.</sub></td>
    <td width="50%"><img src="assets/demos/strategy_demo.webp" alt="Strategy execution"><br><sub><b>Walk-forward execution.</b> Multi-regime strategies with no look-ahead.</sub></td>
  </tr>
  <tr>
    <td><img src="assets/demos/sensitivity_demo.webp" alt="Parameter sensitivity sweep"><br><sub><b>Sensitivity sweep.</b> How configuration changes move CAGR and Sharpe, as 3D surfaces.</sub></td>
    <td><img src="assets/demos/tearsheet_wfo_demo.webp" alt="Walk-forward optimization and tearsheet"><br><sub><b>Walk-forward optimization.</b> In-sample fits, stitched out-of-sample results.</sub></td>
  </tr>
</table>

## Run it

**Docker Compose (recommended)**

```bash
docker-compose up --build
```

Frontend at http://localhost:80, API docs at http://localhost:8000/docs.

**Local development**

```bash
cd backend
pip3 install -r requirements.txt
python3 -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
```

<details>
<summary><b>Usage guide</b></summary>

1. **Setup:** leave the CONNECTION key box blank to use free Yahoo Finance data (candles and option chains), or paste Polygon.io keys for higher rate limits.
2. **Fetch:** enter a ticker (SPY, BTCUSD), pick a timeframe, click **Fetch & Analyze**.
3. **Tweak:** move the Bin and N sliders, then **Re-Analyze (GMM)** to update the CHARTS and MOMENTS tabs.
4. **Vol scan:** **Run Vol Analysis** pulls the chain and computes the volatility surface, BKM moments and signals.
5. **BKM:** the **BKM** tab compares risk-neutral (options) and physical (GMM) moments and flags mispricing.
6. **Simulate:** the gear icon sets near and far expiries; dividend and risk-free rates sit in the sidebar; **Reprocess (cached)** reruns without fetching.
7. **Data portability:** **Save** dumps raw data; the **MERGE** tab combines saves.
8. **Strategy Lab:** the **STRATEGY** tab validates and runs walk-forward backtests on your own regime logic.
9. **Tearsheet:** full analytics after a run, with a PDF report.
10. **Sensitivity and WFO:** parameter sweeps and walk-forward optimization.
11. **Animator:** replays the P&L timeline over historical prices.

</details>

<details>
<summary><b>Feature reference</b></summary>

**Data and processing**
- Key-free by default: candles and full option chains from Yahoo (`backend/yahoo_client.py`), no signup.
- Multiple Polygon keys split date ranges across keys for concurrent fetching; option bars use round-robin key assignment with configurable batch sizes and delays.
- `DataFetcher` supports yfinance (default), Alpha Vantage and Tiingo for strategy backtests.
- Pre-execution data-quality checks: missing dates, stale prices, extreme returns, survivorship bias, duplicate timestamps, weekend data.

**Gaussian mixture analysis**
- Fit N components to time-at-price (D1) and volume-weighted (D2) distributions, independently or synced on the shared N that minimizes combined BIC.
- Label-stable moment evolution: Mahalanobis matching between windows keeps component identities when sklearn reorders them.

**Volatility engine**
- Black-Scholes with continuous dividends; implied volatility by Brent root-finding, mapped to a 3D surface.
- Tenor-matched VRP at 10, 20 and 30 days from inverse-distance-weighted ATM IV against matching realized vol.
- 25-delta put-call skew, term structure and Parkinson high-low volatility.

**BKM model-free moments**
- Variance, skewness and kurtosis from OTM option prices by Simpson's-rule integration, at 30 and 60 days, with no distributional assumption.
- Needs at least 3 OTM calls and 3 OTM puts in the target DTE bucket.

**Mean-reversion diagnostics (REVERSION tab)**
- OU half-life from the AR(1) speed of reversion, the Hurst exponent, and a Dickey-Fuller t-statistic, for price, log-price and trailing realized vol; plus a rolling half-life, mean bands and a current z-score. Backend: `mean_reversion.py`.

**Trade signals** (each with an estimated execution cost from bid-ask spreads, or a 3% mid-price haircut)
1. Vol crush: VRP above 5%, sell short strangles.
2. Skew trade: 25-delta put skew above GMM tail risk, sell put credit spreads.
3. Calendar: inverted term structure, sell near and buy far.
4. Mean reversion: price displaced from primary high-volume nodes, buy directional options.
5. Gamma scalp: distinctly multi-modal GMM, buy a straddle and delta-hedge.

**Strategy Lab and walk-forward engine**
- Day-by-day execution: strategy logic receives only `t-1` data.
- Templates: VIX Variance-Premium Harvest and GARCH Vol-Managed (the pair above), Gaussian HMM regime switching, dual moving-average momentum, volatility thresholds.
- Sandboxing strips dangerous built-ins and limits imports to numpy, pandas, scipy, sklearn and hmmlearn by AST parsing.
- Animated P&L replay shaded by regime, with scrubbing.

**Tearsheet and reports**
- CAGR, Sharpe, Sortino, Calmar, Omega, tail ratio, VaR (historical, parametric, Cornish-Fisher), CVaR, Ulcer index, drawdown table, monthly heatmap, rolling metrics, alpha, beta, information ratio, capture ratios.
- Block-bootstrap Monte Carlo (21-day blocks, 10,000 paths) with intervals for terminal wealth, drawdown and probability of loss.
- One-click PDF report (ReportLab and matplotlib).

**Sensitivity, WFO, library**
- Grid sweeps over any parameter as 3D surfaces and heatmaps; N-fold rolling walk-forward optimization with stitched out-of-sample curves; multi-strategy comparison.
- SQLite library of strategies and run history (`voledge.db`) with save, load, fork, tag and search.

**Caching**
- Raw-only session cache as JSON; uploading a cache skips every API call; the MERGE tab dedupes candles by timestamp and contracts by ID.

**Interface**
- Tabs grouped by purpose: EQUITY (price, moments, reversion), OPTIONS (surface, BKM, premium, signals), BACKTEST (strategy, results, optimize, library), TOOLS (merge).
- Resizable, collapsible sidebar; settings for batch sizes, expiry ranges and window ratios; dark theme with JetBrains Mono for data and DM Sans for UI.

</details>

<details>
<summary><b>API endpoints</b></summary>

```text
GET   /health                          health check
GET   /supported-intervals             valid timeframes

POST  /fetch                           OHLCV, auto-detects asset class
POST  /analyze                         GMM distribution + sliding moment evolution
POST  /mean-reversion                  OU half-life, Hurst, DF t-stat, rolling half-life
POST  /volatility                      vol surface + BKM + physical moments + premium + signals
POST  /volatility/reprocess            recompute greeks, BKM, premium, signals (no API call)

POST  /strategy/validate               validate user strategy code
POST  /strategy/run                    walk-forward backtest
POST  /strategy/run-template           run a built-in template
GET   /strategy/templates              list templates
GET   /strategy/docs                   strategy API specification

POST  /strategy/manual/upload-data     upload CSV/Excel for manual mode
POST  /strategy/manual/validate        validate manual strategy code
POST  /strategy/manual/run             run a manual-mode backtest

POST  /strategy/tearsheet              full tearsheet
POST  /strategy/monte-carlo            block-bootstrap Monte Carlo
POST  /strategy/report                 PDF report
POST  /strategy/data-quality           data-quality checks

GET   /strategy/library                list saved strategies
POST  /strategy/library/save           save a strategy
GET   /strategy/library/{id}           load a strategy
PUT   /strategy/library/{id}           update a strategy
DELETE /strategy/library/{id}          delete a strategy

GET   /strategy/runs                   recent runs
GET   /strategy/runs/{id}              one run in full

POST  /strategy/compare                side-by-side comparison
POST  /strategy/sensitivity            parameter grid sweep
POST  /strategy/wfo                    walk-forward optimization
```

</details>

<details>
<summary><b>Environment variables</b></summary>

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///voledge.db` | SQLite or PostgreSQL connection string |
| `CORS_ORIGINS` | `http://localhost:5173,...` | allowed origins |
| `MAX_UPLOAD_SIZE_MB` | `100` | maximum upload size |
| `SANDBOX_TIMEOUT_SECONDS` | `300` | strategy execution timeout |
| `POLYGON_API_KEY` | none | default Polygon key (optional, can be pasted in the UI) |
| `ALPHA_VANTAGE_API_KEY` | none | Alpha Vantage key for strategy data |
| `TIINGO_API_KEY` | none | Tiingo key for strategy data |
| `LOG_LEVEL` | `INFO` | logging verbosity |

</details>

<details>
<summary><b>Repository layout</b></summary>

```
backend/
  main.py                 FastAPI, all endpoints
  bkm_engine.py           Bakshi-Kapadia-Madan (2003) model-free risk-neutral moments
  physical_moments.py     horizon-matched realized moments and the Q minus P premium
  volatility_engine.py    Black-Scholes, IV, tenor-matched VRP, signals with costs
  mean_reversion.py       OU half-life, Hurst, Dickey-Fuller
  analysis.py             D1/D2 distributions, GMM, label-stable moment evolution
  strategy_engine.py      walk-forward engine, AST validator, sandboxing
  wfo_engine.py           walk-forward optimization
  tearsheet_engine.py     tearsheet, Monte Carlo, PDF reports
  perf.py                 the one excess-return Sharpe every engine uses
  yahoo_client.py         key-free candles and option chains
  polygon_client.py       optional Polygon OHLCV with parallel fetch
  options_client.py       Polygon options contracts and bars
  data_fetcher.py         yfinance, Alpha Vantage, Tiingo
  data_quality.py         pre-execution data checks
  database.py             SQLite persistence
frontend/src/
  App.jsx, api.js         layout, state, API client
  components/             one panel per tab: BKM, Premium, Signals, Strategy, Tearsheet, WFO, ...
scripts/score_strategies.py   every number in the results table
paper/                        working paper and figures
```

</details>

## Limits

- **Data:** Yahoo Finance returns candles and full option chains about 15 minutes delayed with no SLA, and the library can break when Yahoo changes its schema. Polygon's free tier allows 5 calls a minute per key; the default batch settings stay within it.
- **BKM on real chains:** on live SPY chains it recovers a sensible skew and kurtosis term structure (30-day skew about -2.2 and kurtosis about 9; 60-day about -1.6 and 3.4). The Yahoo adapter takes the expiries nearest 30 and 60 days and a ±20% strike window; wider windows inflate skew and kurtosis from deep-OTM quote noise. Kurtosis is the least reliable moment on free data.
- **Quotes:** deep-OTM strikes can be stale; a liquidity filter drops quotes without a two-sided market or recent volume.
- **American options:** Black-Scholes prices European options, so there is a small early-exercise discrepancy.
- **Signals** are statistical indicators, not investment advice.

The working paper (`paper/paper_voledge.pdf`) is a short technical write-up of the Q minus P thesis and the results above; it is not peer reviewed.

<br>

<p align="center"><sub>Tanishk Yadav · MS Financial Engineering, New York University · <a href="https://www.tanishkyadav.me">tanishkyadav.me</a><br>Research software, not investment advice.</sub></p>
