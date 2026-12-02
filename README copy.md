# The Effect of Natural Gas Prices on Ammonia, Urea, and Corn

Code behind the figures in the IRMII poster *The Cost Price Squeeze: How Natural Gas Prices Affect Nitrogen Fertilizer Prices* (Thomas Vann, Yash Amonkar, Harrison B. Zeff, UNC Institute for Risk Management and Insurance Innovation).

The analysis asks how Henry Hub natural gas prices pass through to ammonia and urea prices, whether fertilizer prices lead corn prices, and which hedges actually reduce nitrogen cost risk for corn farmers.

## Data

`data/BloombergData.xlsx` holds the weekly Bloomberg Terminal prices used for every figure (Aug 2016–Jul 2026). It is included for reproducibility. Bloomberg data is subject to Bloomberg's terms of use, so don't redistribute it outside this project.

| Sheet | Series |
|---|---|
| `nat gas` | Henry Hub natural gas ($/MMBtu) |
| `ammonia` | Ammonia ($/ton) |
| `Spot` | Urea ($/ton) |
| `Sheet1` | Urea futures, UFC1 ($/ton) |
| `Corn 1` | Front-month corn futures (cents/bu) |
| `Crude` | Crude oil |
| `corn price futures`, `Brent crude futures`, `WTI crude futures` | Deferred futures used in Figure 11 |

Each sheet has dates in column A and prices in column B, starting on row 2. The original analysis also read `UFC1_1.xlsx`, but its sheets are identical to the first six above, so the code falls back to `BloombergData.xlsx` when that file isn't present.

Two small public series are typed directly into the code:
- `src/eu.py`: IMF monthly European natural gas prices and April U.S. Gulf corn prices.
- `src/retail.py`: April retail anhydrous ammonia and Henry Hub values, read off page 3 of the original PDF with `tools/digitize.py` and `tools/dots.py`.

## Setup and running

```bash
pip install -r requirements.txt
bash run_all.sh            # runs every script in order (under a minute)
```

Output goes to `output/`:
- `output/figures/`: write-up figures 1–13
- `output/poster/`: poster figures
- `output/results/`: JSON with the numbers behind each figure
- `output/fertilizer_passthrough_data.xlsx`: the data workbook

You can also run any single script, e.g. `python scripts/04_poster_passthrough_36m.py`. Scripts 07 and 09 need 06 and 08 to run first.

Figures use Arial and fall back to Liberation Sans when Arial isn't installed, which has the same letter widths.

## What each script does

| Script | Output | On the poster? |
|---|---|---|
| `01_writeup_figures.py` | Figs 1–9: pass-through curves (0–36 months), robustness without selected years, 5- and 12-month box plots by gas thirds, lag effects, corn affordability, corn shock, 2009 break, rolling fit, European gas | **12-month box plot** (`fig3b_boxplots_12m.png`) |
| `02_forecast_and_corn_futures.py` | Fig 10 (12-month price forecast + backtest), Fig 11 (bushels of corn per ton vs. corn futures) | |
| `03_build_workbook.py` | Excel workbook with the data behind every figure (formulas recalculate in Excel) | |
| `04_poster_passthrough_36m.py` | Percent and dollar pass-through, 0–36 months, ammonia and urea | **Results** |
| `05_fertilizer_to_corn.py` | Fig 12: corn price response to ammonia and urea, Henry Hub controlled | **Data & Methods** |
| `06_garch_hh_corn_model.py` | GARCH(1,1), DCC-GARCH, spillover test and hedge test, weekly Henry Hub vs. corn | |
| `07_garch_hh_corn_figure.py` | Fig 13: GARCH volatility and DCC correlation | **Data & Methods** |
| `08_garch_monthly.py` | Monthly volatility links, monthly GARCH and DCC | |
| `09_garch_monthly_seasonality.py` | Checks whether the monthly volatility lead is a calendar effect | |
| `10_hedge_effectiveness_check.py` | Hedge ratios and risk removed: Henry Hub, European gas, urea futures | |
| `11_fertilizer_to_corn_tests.py` | Granger tests, fertilizer → corn | |
| `12_hedge_and_lockin_backtest.py` | 3-month hedge effectiveness and the "lock in after gas rises" backtest | |
| `13_impact_extras.py` | Hedged vs. unhedged box plot; price index chart (Henry Hub vs. European gas vs. fertilizer) | |
| `14_poster_hedge_range.py` | 3-month nitrogen cost change per acre with and without a hedge | **Research Impact** |
| `15_poster_pricing_calculator_preview.py` | Urea cost per acre under no hedge, futures/forward, or call option (Black-76) | **Next steps** |
| `16_poster_hedge_bars.py` | Bar chart of 3-month hedge effectiveness | |
| `17_poster_diagrams.py` | Decision-flow diagram and next-steps table | |

`checks/check_fig5_6.py` recomputes Figures 5 and 6 straight from the workbook as an independent check. Usage: `python checks/check_fig5_6.py data/BloombergData.xlsx output/results/results.json`.

`docs/poster_figures/` holds the poster figures as they were submitted.

## Methods in brief

- **Prices.** Weekly Bloomberg prices, Aug 2016–Jul 2026, averaged by month. Only weeks where every series has a price are kept.
- **Pass-through** (`src/core.py`, `lp2`). For each horizon *h* = 0…36, one OLS regression (a local projection; Jordà 2005):

  ln P(t+h) − ln P(t−1) on Δln Henry Hub(t), plus 3 lags of the gas change and 3 lags of the fertilizer change.

  The dollar version uses price changes instead of log changes. Standard errors are Newey–West (h+1 lags) and the bands are 90%.
- **Box plots.** Each month's Henry Hub change over the previous 5 months, split into thirds, against the fertilizer price change over the next 5 or 12 months. Whiskers reach 1.5× the box height.
- **Fertilizer → corn.** The same local projection with corn as the outcome and ammonia or urea as the shock, controlling for Henry Hub (current change + 3 lags).
- **GARCH.** GARCH(1,1) and DCC(1,1), fitted by maximum likelihood with scipy (Bollerslev 1986; Engle 2002).
- **Hedge effectiveness.** Minimum-variance hedge ratio = Cov/Var. Risk removed = 1 − Var(hedged)/Var(unhedged) (Ederington 1979).
- **Per-acre figures.** Assume 150 lb of nitrogen per acre (USDA NASS 2021 Chemical Use Survey): 0.09 ton of ammonia (82% N) or 0.16 ton of urea (46% N).
- **Pricing calculator preview.** Black (1976) price for a 6-month at-the-money call on urea futures. Volatility comes from the UFC1 weekly series; the 4% interest rate is an assumption.

## References

- Black, F. (1976). The pricing of commodity contracts. *Journal of Financial Economics, 3*(1–2), 167–179.
- Bollerslev, T. (1986). Generalized autoregressive conditional heteroskedasticity. *Journal of Econometrics, 31*(3), 307–327.
- Ederington, L. H. (1979). The hedging performance of the new futures markets. *Journal of Finance, 34*(1), 157–170.
- Engle, R. (2002). Dynamic conditional correlation. *Journal of Business & Economic Statistics, 20*(3), 339–350.
- Jordà, Ò. (2005). Estimation and inference of impulse responses by local projections. *American Economic Review, 95*(1), 161–182.
- Newey, W. K., & West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica, 55*(3), 703–708.
- USDA National Agricultural Statistics Service. (2022). *2021 agricultural chemical use survey: Corn* (NASS Highlights No. 2022-1).
