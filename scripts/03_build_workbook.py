"""Builds the Excel workbook with the data behind every figure. Run after scripts 01 and 02.
Usage: python scripts/03_build_workbook.py   (paths default to output/results and data/)"""
import sys, os, json
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from paths import RES as _RES, OUT as _OUT, BBG_XLSX as _BBG
if len(sys.argv) == 1: sys.argv += [f"{_RES}/results.json", f"{_OUT}/fertilizer_passthrough_data.xlsx", f"{_RES}/results_forecast_corn.json", _BBG]
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.comments import Comment
from core import W, M as M0
from eu import EU, EU_apr, CORN_apr
from retail import R as RET

RES = json.load(open(sys.argv[1]))
OUTFILE = sys.argv[2]

F = 'Arial'
BLUE = Font(name=F, color='0000FF'); BLACK = Font(name=F, color='000000'); GREEN = Font(name=F, color='008000')
PURP = Font(name=F, color='7030A0'); BOLD = Font(name=F, bold=True); HDR = Font(name=F, bold=True, color='000000')
TITLE = Font(name=F, bold=True, size=13); NOTE = Font(name=F, italic=True, color='595959', size=9)
HFILL = PatternFill('solid', start_color='E7E6E6'); SUBFILL = PatternFill('solid', start_color='F2F2F2')
WRAP = Alignment(wrap_text=True, vertical='top'); CENTER = Alignment(horizontal='center', vertical='center', wrap_text=True)
thin = Side(style='thin', color='BFBFBF'); BOX = Border(bottom=thin)

wb = Workbook()

def header(ws, row, labels, col=1, widths=None):
    for j, lab in enumerate(labels):
        c = ws.cell(row=row, column=col + j, value=lab); c.font = HDR; c.fill = HFILL; c.alignment = CENTER; c.border = BOX
    if widths:
        for j, w in enumerate(widths): ws.column_dimensions[L(col + j)].width = w
def put(ws, r, c, v, font=BLACK, fmt=None):
    cell = ws.cell(row=r, column=c, value=v); cell.font = font
    if fmt: cell.number_format = fmt
    return cell
def title(ws, text, note=None):
    put(ws, 1, 1, text, TITLE)
    if note: put(ws, 2, 1, note, NOTE)

# =============== Read Me ===============
ws = wb.active; ws.title = 'Read Me'
ws.column_dimensions['A'].width = 26; ws.column_dimensions['B'].width = 110
put(ws, 1, 1, 'Fertilizer–gas pass-through: data behind every figure', TITLE)
put(ws, 2, 1, 'Built Nov 16, 2026 from UFC1_1.xlsx plus the external series noted below.', NOTE)
rows = [
    ('Colour key', ''),
    ('Blue text', 'Source data typed in: your workbook, FRED/IMF, or values recovered from your page-3 chart.'),
    ('Black text', 'Excel formula. Recalculates if the inputs change.'),
    ('Green text', 'Formula that pulls from another tab.'),
    ('Purple text', 'Estimated in Python (figures.py, function lp2 in core.py). Local projections with Newey–West errors cannot be written as Excel formulas, so these are static outputs.'),
    ('', ''),
    ('Tab', 'What it holds'),
    ('Weekly', 'The 510 weeks where all five workbook series have a price (Aug 5, 2016 – Jul 24, 2026). Corn ratios for Figure 5 are formulas here.'),
    ('Monthly', 'Monthly averages of the Weekly tab (AVERAGEIFS) – the 120-month panel every wholesale regression uses – plus IMF European gas and log changes.'),
    ('Fig1 Pass-through', 'Response curves to 36 months: percent and dollar, ammonia and urea, original specification and with month-of-year controls, with 90% bands and sample sizes.'),
    ('Fig2 Robustness', 'Percent pass-through to 36 months with selected periods dropped, and the months used at each horizon.'),
    ('Fig3 Box plots', 'Month-by-month gas and fertilizer % changes, tercile assignment (formulas), and the summary behind each box (Figure 3 = 5-month window, Figure 3b = 12-month window).'),
    ('Fig4 Lags', 'Single-lag regression coefficients for k = 0–18 with 90% intervals.'),
    ('Fig5 Corn ratios', 'Summary of the weekly corn ratios (average, latest, percentile, high), as formulas on the Weekly tab.'),
    ('Fig6 Corn response', 'Fertilizer response to a 1% corn move, controlling for Henry Hub, with and without 2021–2023.'),
    ('Fig7-8 Annual', 'April 1998–2026 retail anhydrous, Henry Hub, European gas and corn; elasticities, rolling 11-year fits and the break-year (Chow) scan, all as formulas.'),
    ('Fig9 Six-month', 'Six-month pass-through under each gas measure, all months and without 2021–2023.'),
    *([('Fig10 Forecast', 'Monthly ammonia and urea forecasts for Aug 2026 – Jul 2027 with 90% bands, plus the backtest against a "no change" forecast.'),
       ('Fig11 vs Corn', 'Daily deferred corn futures (BloombergData.xlsx, Oct 30 2025 – Nov 20 2026), the monthly bushels-per-ton comparison including forecasts, and the Aug 2016 = 100 price index.')]
      if len(sys.argv) > 4 else []),
    ('', ''),
    ('Method (wholesale)', 'For each horizon h: ln P(t+h) − ln P(t−1) = a + b·Δln G(t) + Σ(j=1..3)[c·Δln G(t−j) + d·Δln P(t−j)]. The dollar version uses level changes. Bands are ±1.645 Newey–West standard errors with h+1 lags. "Projecting out" = running this same regression for h = 19–36 on the same data; no data after July 2026 is used. (Figure 10 is the separate forward forecast; see its tab.)'),
    ('Drop rules', 'A month t is dropped if any month from t−3 to t+h lies in the excluded period (matches the original Table 1 row counts).'),
    ('Sources', 'Weekly prices: UFC1_1.xlsx (sheets "nat gas", "ammonia", "Spot" = urea, "Corn 1", "Crude"). European gas: IMF Global price of Natural gas, EU (FRED PNGASEUUSDM), $/MMBtu. Corn (annual): IMF Global price of Corn (FRED PMAIZMTUSDM), US Gulf, $/metric ton. Retail anhydrous and April Henry Hub 1998–2026: recovered from the page-3 chart in IRMII_Research_Graphs_-_Thomas.pdf (reproduces its 0.764 / 0.305 elasticities); replace with the source series if available. Deferred corn futures (Figure 11): "corn price futures" sheet of BloombergData.xlsx; it trades about 42 cents/bu above front-month corn, likely the Dec 2026 contract.'),
    ('Units', 'Henry Hub and European gas $/MMBtu; ammonia and urea $/ton as reported in the workbook; corn ¢/bushel (workbook) or $/metric ton (IMF); 1 metric ton of corn = 39.368 bushels.'),
]
for i, (a, b) in enumerate(rows, start=4):
    ca = put(ws, i, 1, a, BOLD if a in ('Colour key', 'Tab') or (a and b and i > 10) else BLACK); cb = put(ws, i, 2, b); cb.alignment = WRAP
    if a == 'Blue text': ca.font = Font(name=F, bold=True, color='0000FF')
    if a == 'Green text': ca.font = Font(name=F, bold=True, color='008000')
    if a == 'Purple text': ca.font = Font(name=F, bold=True, color='7030A0')
    if a in ('Colour key', 'Tab'): ca.fill = HFILL; cb.fill = HFILL; cb.font = BOLD

# =============== Weekly ===============
ws = wb.create_sheet('Weekly')
title(ws, 'Weekly prices (weeks where all five series have a price)', 'Source: UFC1_1.xlsx. Columns G–K are formulas.')
hdr = ['Week (Friday)', 'Henry Hub\n($/MMBtu)', 'Ammonia\n($/ton)', 'Urea\n($/ton)', 'Corn\n(¢/bu)', 'Crude\n($/bbl)', 'Month', 'Corn\n($/bu)',
       'Ammonia\n(bu corn/ton)', 'Urea\n(bu corn/ton)', 'Henry Hub\n(bu corn/MMBtu)']
header(ws, 3, hdr, widths=[13, 11, 11, 11, 11, 11, 11, 10, 13, 13, 15]); ws.row_dimensions[3].height = 32
r0 = 4
for i, (d, row) in enumerate(W.iterrows()):
    r = r0 + i
    put(ws, r, 1, d.to_pydatetime(), BLUE, 'yyyy-mm-dd')
    for j, k in enumerate(['G', 'A', 'U', 'C', 'O']): put(ws, r, 2 + j, float(row[k]), BLUE, '0.000' if k == 'G' else '0.00')
    put(ws, r, 7, f'=DATE(YEAR(A{r}),MONTH(A{r}),1)', BLACK, 'mmm yyyy')
    put(ws, r, 8, f'=E{r}/100', BLACK, '0.0000')
    put(ws, r, 9, f'=C{r}/H{r}', BLACK, '0.0'); put(ws, r, 10, f'=D{r}/H{r}', BLACK, '0.0'); put(ws, r, 11, f'=B{r}/H{r}', BLACK, '0.000')
WLAST = r0 + len(W) - 1
ws.freeze_panes = 'B4'

# =============== Monthly ===============
ws = wb.create_sheet('Monthly')
title(ws, 'Monthly panel used by every wholesale regression (Aug 2016 – Jul 2026)',
      'Columns B–F average the Weekly tab by calendar month. European gas is the IMF monthly series (FRED PNGASEUUSDM). Columns H–L are log changes, the regression inputs.')
hdr = ['Month', 'Henry Hub\n($/MMBtu)', 'Ammonia\n($/ton)', 'Urea\n($/ton)', 'Corn\n(¢/bu)', 'Crude\n($/bbl)', 'European gas\n($/MMBtu)',
       'Δln Henry Hub', 'Δln Ammonia', 'Δln Urea', 'Δln Corn', 'Δln European gas', 'Weeks in month']
header(ws, 3, hdr, widths=[11, 11, 11, 11, 11, 11, 13, 12, 12, 12, 12, 14, 9]); ws.row_dimensions[3].height = 32
M = M0.copy(); M['E'] = EU.reindex(M.index)
m0 = 4
for i, d in enumerate(M.index):
    r = m0 + i
    put(ws, r, 1, d.to_pydatetime(), BLUE, 'mmm yyyy')
    for j, col in enumerate('BCDEF'):
        put(ws, r, 2 + j, f'=AVERAGEIFS(Weekly!${col}${r0}:${col}${WLAST},Weekly!$G${r0}:$G${WLAST},$A{r})', GREEN, '0.000' if col == 'B' else '0.00')
    put(ws, r, 7, float(M.E.iloc[i]), BLUE, '0.000')
    if i > 0:
        for j, col in enumerate(['B', 'C', 'D', 'E', 'G']):
            put(ws, r, 8 + j, f'=LN({col}{r}/{col}{r - 1})', BLACK, '0.0000')
    put(ws, r, 13, f'=COUNTIFS(Weekly!$G${r0}:$G${WLAST},$A{r})', GREEN, '0')
MLAST = m0 + len(M) - 1
ws.freeze_panes = 'B4'
mrow = {d: m0 + i for i, d in enumerate(M.index)}

# =============== Fig1 ===============
ws = wb.create_sheet('Fig1 Pass-through')
title(ws, 'Figure 1 – pass-through of a Henry Hub price change, 0–36 months',
      'Purple = Python estimates (local projections). Lower/upper = 90% band (±1.645 Newey–West SE, h+1 lags). "Seasonal" adds month-of-year dummies. n = months used at that horizon.')
blocks = [('A', 'pct', 'Ammonia, % per 1% gas change'), ('U', 'pct', 'Urea, % per 1% gas change'),
          ('A', 'usd', 'Ammonia, $/ton per $1/MMBtu'), ('U', 'usd', 'Urea, $/ton per $1/MMBtu')]
put(ws, 3, 1, None); header(ws, 4, ['h (months)', 'n'], widths=[10, 6])
col = 3
for nm, kind, lab in blocks:
    ws.merge_cells(start_row=3, start_column=col, end_row=3, end_column=col + 5)
    c = ws.cell(row=3, column=col, value=lab); c.font = HDR; c.fill = SUBFILL; c.alignment = CENTER
    header(ws, 4, ['Estimate', 'Lower 90%', 'Upper 90%', 'Seasonal estimate', 'Seasonal lower', 'Seasonal upper'], col=col, widths=[10] * 6)
    d = RES[f'fig1_{nm}_{kind}']; fmt = '0.000' if kind == 'pct' else '0.0'
    for i, h in enumerate(d['h']):
        r = 5 + i
        if col == 3: put(ws, r, 1, h, BLACK, '0'); put(ws, r, 2, d['n'][i], PURP, '0')
        for j, key in enumerate(['b', 'lo', 'hi', 'b_season', 'lo_season', 'hi_season']): put(ws, r, col + j, d[key][i], PURP, fmt)
    col += 6
ws.row_dimensions[4].height = 30; ws.freeze_panes = 'C5'

# =============== Fig2 ===============
ws = wb.create_sheet('Fig2 Robustness')
title(ws, 'Figure 2 – percent pass-through with selected periods dropped, 0–36 months',
      'Purple = Python estimates. A month t is dropped if any month from t−3 to t+h falls in the excluded period. Right-hand blocks give the months used.')
labs = [k for k in RES['fig2_A'] if k != 'h' and not k.endswith('| n')]
header(ws, 4, ['h (months)'], widths=[10])
col = 2
for blockname, suffix, fmt in [('Ammonia – estimate', '', '0.000'), ('Urea – estimate', '', '0.000'), ('Ammonia – months used', ' | n', '0'), ('Urea – months used', ' | n', '0')]:
    nm = 'A' if blockname.startswith('Ammonia') else 'U'
    ws.merge_cells(start_row=3, start_column=col, end_row=3, end_column=col + len(labs) - 1)
    c = ws.cell(row=3, column=col, value=blockname); c.font = HDR; c.fill = SUBFILL; c.alignment = CENTER
    header(ws, 4, labs, col=col, widths=[13] * len(labs))
    for j, lab in enumerate(labs):
        for i, v in enumerate(RES[f'fig2_{nm}'][lab + suffix]):
            if col == 2 and j == 0: put(ws, 5 + i, 1, i, BLACK, '0')
            put(ws, 5 + i, col + j, v, PURP, fmt)
    col += len(labs)
ws.row_dimensions[4].height = 44; ws.freeze_panes = 'B5'

# =============== Fig3 ===============
ws = wb.create_sheet('Fig3 Box plots')
title(ws, 'Figure 3 – fertilizer price change by gas tercile',
      'All columns are formulas on the Monthly tab. Changes are simple % changes stored as fractions. Terciles split months by past-5-month gas change, separately for the 5- and 12-month samples.')
hdr = ['Month', 'Gas change,\npast 5 months', 'Ammonia change,\nnext 5 months', 'Urea change,\nnext 5 months', 'Ammonia change,\nnext 12 months', 'Urea change,\nnext 12 months',
       'Gas change\n(5-month sample)', 'Tercile\n(5-month)', 'Gas change\n(12-month sample)', 'Tercile\n(12-month)']
header(ws, 4, hdr, widths=[11, 13, 14, 13, 14, 13, 13, 11, 13, 11]); ws.row_dimensions[4].height = 32
b0 = 5; n = len(M)
for i, d in enumerate(M.index):
    r = b0 + i; mr = mrow[d]
    put(ws, r, 1, f'=Monthly!A{mr}', GREEN, 'mmm yyyy')
    if i >= 5: put(ws, r, 2, f'=Monthly!B{mr}/Monthly!B{mr - 5}-1', GREEN, '0.0%')
    if i + 5 < n:
        put(ws, r, 3, f'=Monthly!C{mr + 5}/Monthly!C{mr}-1', GREEN, '0.0%'); put(ws, r, 4, f'=Monthly!D{mr + 5}/Monthly!D{mr}-1', GREEN, '0.0%')
    if i + 12 < n:
        put(ws, r, 5, f'=Monthly!C{mr + 12}/Monthly!C{mr}-1', GREEN, '0.0%'); put(ws, r, 6, f'=Monthly!D{mr + 12}/Monthly!D{mr}-1', GREEN, '0.0%')
    put(ws, r, 7, f'=IF(AND(ISNUMBER(B{r}),ISNUMBER(C{r})),B{r},"")', BLACK, '0.0%')
    put(ws, r, 8, f'=IF(ISNUMBER(G{r}),IF(G{r}<=$N$6,"Gas fell",IF(G{r}<=$N$7,"Gas flat","Gas rose")),"")', BLACK)
    put(ws, r, 9, f'=IF(AND(ISNUMBER(B{r}),ISNUMBER(E{r})),B{r},"")', BLACK, '0.0%')
    put(ws, r, 10, f'=IF(ISNUMBER(I{r}),IF(I{r}<=$O$6,"Gas fell",IF(I{r}<=$O$7,"Gas flat","Gas rose")),"")', BLACK)
BL = b0 + n - 1
# cut-offs
put(ws, 4, 12, 'Tercile cut-offs', HDR); ws.cell(row=4, column=12).fill = HFILL
header(ws, 5, ['', '', '5-month sample', '12-month sample'], col=11, widths=[3, 22, 15, 15])
put(ws, 6, 12, 'Upper edge of "Gas fell"'); put(ws, 6, 14, f'=PERCENTILE(G{b0}:G{BL},1/3)', BLACK, '0.0%'); put(ws, 6, 15, f'=PERCENTILE(I{b0}:I{BL},1/3)', BLACK, '0.0%')
put(ws, 7, 12, 'Upper edge of "Gas flat"'); put(ws, 7, 14, f'=PERCENTILE(G{b0}:G{BL},2/3)', BLACK, '0.0%'); put(ws, 7, 15, f'=PERCENTILE(I{b0}:I{BL},2/3)', BLACK, '0.0%')
# summary table
put(ws, 9, 12, 'Summary behind each box', HDR); ws.cell(row=9, column=12).fill = HFILL
sh = ['Window', 'Product', 'Tercile', 'n', 'Mean', 'Share up', 'Median', 'Lower quartile', 'Upper quartile', 'Lower whisker', 'Upper whisker', 'Outlier months']
header(ws, 10, sh, col=12, widths=[10, 10, 11, 6, 9, 9, 9, 11, 11, 11, 11, 10]); ws.row_dimensions[10].height = 30
r = 11
for fwd, tcol, pcols in [(5, 'H', {'A': 'C', 'U': 'D'}), (12, 'J', {'A': 'E', 'U': 'F'})]:
    for nm, prod in [('A', 'Ammonia'), ('U', 'Urea')]:
        pc = pcols[nm]
        for tlab in ['Gas fell', 'Gas flat', 'Gas rose']:
            put(ws, r, 12, f'{fwd} months'); put(ws, r, 13, prod); put(ws, r, 14, tlab)
            put(ws, r, 15, f'=COUNTIFS(${tcol}${b0}:${tcol}${BL},N{r})', BLACK, '0')
            put(ws, r, 16, f'=AVERAGEIFS(${pc}${b0}:${pc}${BL},${tcol}${b0}:${tcol}${BL},N{r})', BLACK, '0.0%')
            put(ws, r, 17, f'=COUNTIFS(${tcol}${b0}:${tcol}${BL},N{r},${pc}${b0}:${pc}${BL},">0")/O{r}', BLACK, '0%')
            s = RES[f'fig3_{nm}_{fwd}_{tlab}']
            for j, k in enumerate(['median', 'q1', 'q3', 'whisker_lo', 'whisker_hi']): put(ws, r, 18 + j, s[k] / 100, PURP, '0.0%')
            put(ws, r, 23, s['n_outliers'], PURP, '0')
            r += 1
put(ws, r + 1, 12, 'Median, quartiles, whisker ends (furthest month within 1.5 × the box height of the box) and outlier counts are from Python (numpy percentile, linear interpolation); n, mean and share up are live formulas.', NOTE)
ws.freeze_panes = 'B5'

# =============== Fig4 ===============
ws = wb.create_sheet('Fig4 Lags')
d4 = RES['fig4_A']
title(ws, 'Figure 4 – effect of a gas price change k months earlier',
      f"Purple = Python estimates: one regression per lag k, Δln P(t) on Δln G(t−k) + 2 lags of Δln P, common sample {d4['sample_start']} to {d4['sample_end']} (n = {d4['n']}), Newey–West (3 lags).")
header(ws, 4, ['k (months)', 'Ammonia estimate', 'Ammonia ±90%', 'Ammonia lower', 'Ammonia upper', 'Urea estimate', 'Urea ±90%', 'Urea lower', 'Urea upper'], widths=[10] + [12] * 8)
ws.row_dimensions[4].height = 30
for i, k in enumerate(d4['k']):
    r = 5 + i; put(ws, r, 1, k, BLACK, '0')
    for c0, nm in [(2, 'A'), (6, 'U')]:
        d = RES[f'fig4_{nm}']
        put(ws, r, c0, d['b'][i], PURP, '0.000'); put(ws, r, c0 + 1, d['half_width'][i], PURP, '0.000')
        put(ws, r, c0 + 2, f'={L(c0)}{r}-{L(c0 + 1)}{r}', BLACK, '0.000'); put(ws, r, c0 + 3, f'={L(c0)}{r}+{L(c0 + 1)}{r}', BLACK, '0.000')
ws.freeze_panes = 'B5'

# =============== Fig5 ===============
ws = wb.create_sheet('Fig5 Corn ratios')
title(ws, 'Figure 5 – fertilizer and gas priced in bushels of corn (weekly)', 'All values are formulas on the Weekly tab (columns I–K).')
header(ws, 4, ['Ratio', 'Weeks', '10-yr average', 'Latest week', 'Latest value', 'Percentile of latest', 'Low', 'High', 'Week of high'], widths=[30, 8, 13, 13, 13, 15, 10, 10, 14])
ws.row_dimensions[4].height = 30
for i, (lab, col, fmt) in enumerate([('Ammonia, bushels per ton', 'I', '0.0'), ('Urea, bushels per ton', 'J', '0.0'), ('Henry Hub, bushels per MMBtu', 'K', '0.000')]):
    r = 5 + i; rng = f'Weekly!${col}${r0}:${col}${WLAST}'
    put(ws, r, 1, lab)
    put(ws, r, 2, f'=COUNT({rng})', GREEN, '0')
    put(ws, r, 3, f'=AVERAGE({rng})', GREEN, fmt)
    put(ws, r, 4, f'=INDEX(Weekly!$A${r0}:$A${WLAST},B{r})', GREEN, 'yyyy-mm-dd')
    put(ws, r, 5, f'=INDEX({rng},B{r})', GREEN, fmt)
    put(ws, r, 6, f'=COUNTIF({rng},"<"&E{r})/B{r}', GREEN, '0%')
    put(ws, r, 7, f'=MIN({rng})', GREEN, fmt); put(ws, r, 8, f'=MAX({rng})', GREEN, fmt)
    put(ws, r, 9, f'=INDEX(Weekly!$A${r0}:$A${WLAST},MATCH(H{r},{rng},0))', GREEN, 'yyyy-mm-dd')

# =============== Fig6 ===============
ws = wb.create_sheet('Fig6 Corn response')
title(ws, 'Figure 6 – fertilizer response to a 1% corn price change, controlling for Henry Hub',
      'Purple = Python estimates. Same local projection as Figure 1 with front-month corn as the shock and Henry Hub changes (current + 3 lags) as controls.')
cols = ['h (months)', 'Ammonia n', 'Ammonia estimate', 'Ammonia lower 90%', 'Ammonia upper 90%', 'Ammonia, without 2021–23', 'Ammonia n without 2021–23',
        'Urea n', 'Urea estimate', 'Urea lower 90%', 'Urea upper 90%', 'Urea, without 2021–23', 'Urea n without 2021–23']
header(ws, 4, cols, widths=[10] + [13] * 12); ws.row_dimensions[4].height = 44
for i, h in enumerate(RES['fig6_A']['h']):
    r = 5 + i; put(ws, r, 1, h, BLACK, '0'); c = 2
    for nm in 'AU':
        d = RES[f'fig6_{nm}']
        for key, fmt in [('n', '0'), ('b', '0.000'), ('lo', '0.000'), ('hi', '0.000'), ('b_no2123', '0.000'), ('n_no2123', '0')]:
            put(ws, r, c, d[key][i], PURP, fmt); c += 1
ws.freeze_panes = 'B5'

# =============== Fig7-8 Annual ===============
ws = wb.create_sheet('Fig7-8 Annual')
title(ws, 'Figures 7–8 – April retail anhydrous, gas and corn, 1998–2026',
      'Retail anhydrous and Henry Hub recovered from your page-3 chart; European gas and corn are IMF April values (FRED). Everything right of column E is a formula.')
hdr = ['Year', 'Retail anhydrous\n($/ton)', 'Henry Hub\n($/MMBtu)', 'European gas\n($/MMBtu)', 'Corn, US Gulf\n($/metric ton)', 'Corn\n($/bu)',
       'Retail in\nbu corn/ton', 'Retail ÷\nHenry Hub', 'Retail ÷\nEuropean gas', 'ln retail', 'ln Henry Hub', 'ln European gas', 'ln corn', 'Period']
header(ws, 4, hdr, widths=[8, 13, 11, 12, 13, 9, 11, 10, 11, 9, 11, 12, 9, 11]); ws.row_dimensions[4].height = 32
put(ws, 3, 16, 'Bushels per metric ton of corn'); put(ws, 3, 19, 39.368, BLUE, '0.000')
ws.cell(row=3, column=19).comment = Comment('USDA conversion: 1 bushel of corn = 56 lb = 25.4012 kg, so 1 metric ton = 39.368 bushels.', 'Claude')
a0 = 5; years = list(range(1998, 2027))
for i, y in enumerate(years):
    r = a0 + i
    put(ws, r, 1, y, BLUE, '0'); put(ws, r, 2, float(RET.loc[y, 'anh']), BLUE, '#,##0.0'); put(ws, r, 3, float(RET.loc[y, 'hh']), BLUE, '0.000')
    put(ws, r, 4, float(EU_apr[y]), BLUE, '0.000'); put(ws, r, 5, float(CORN_apr[y]), BLUE, '0.00')
    put(ws, r, 6, f'=E{r}/$S$3', BLACK, '0.00'); put(ws, r, 7, f'=B{r}/F{r}', BLACK, '0.0')
    put(ws, r, 8, f'=B{r}/C{r}', BLACK, '0.0'); put(ws, r, 9, f'=B{r}/D{r}', BLACK, '0.0')
    for j, col in enumerate('BCDF'): put(ws, r, 10 + j, f'=LN({col}{r})', BLACK, '0.0000')
    put(ws, r, 14, f'=IF(A{r}<=2008,"1998–2008","2009–2026")', BLACK)
AL = a0 + len(years) - 1; PRE = (a0, a0 + 10); POST = (a0 + 11, AL)
# summary
put(ws, 5, 16, 'Fits of ln retail on ln gas (Figure 7)', HDR); ws.cell(row=5, column=16).fill = HFILL
header(ws, 6, ['Gas measure', 'Period', 'Elasticity', 'R²', 'Average multiple\n(retail ÷ gas)'], col=16, widths=[16, 12, 11, 8, 15]); ws.row_dimensions[6].height = 30
r = 7
for gname, lncol, mcol in [('Henry Hub', 'K', 'H'), ('European gas', 'L', 'I')]:
    for pname, (s, e) in [('1998–2008', PRE), ('2009–2026', POST), ('All years', (a0, AL))]:
        put(ws, r, 16, gname); put(ws, r, 17, pname)
        put(ws, r, 18, f'=SLOPE($J${s}:$J${e},${lncol}${s}:${lncol}${e})', BLACK, '0.000')
        put(ws, r, 19, f'=RSQ($J${s}:$J${e},${lncol}${s}:${lncol}${e})', BLACK, '0.00')
        put(ws, r, 20, f'=AVERAGE(${mcol}${s}:${mcol}${e})', BLACK, '0.0'); r += 1
put(ws, r, 16, 'Corn alone, 2009–2026'); put(ws, r, 18, f'=SLOPE($J${POST[0]}:$J${POST[1]},$M${POST[0]}:$M${POST[1]})', BLACK, '0.000')
put(ws, r, 19, f'=RSQ($J${POST[0]}:$J${POST[1]},$M${POST[0]}:$M${POST[1]})', BLACK, '0.00'); r += 1
put(ws, r, 16, 'Retail in bu corn/ton'); put(ws, r, 17, '1998–2008'); put(ws, r, 20, f'=AVERAGE(G{PRE[0]}:G{PRE[1]})', BLACK, '0.0'); r += 1
put(ws, r, 17, '2009–2026'); put(ws, r, 20, f'=AVERAGE(G{POST[0]}:G{POST[1]})', BLACK, '0.0'); r += 2
# rolling
rr0 = r
put(ws, r, 16, 'Rolling 11-year windows (Figure 8, middle)', HDR); ws.cell(row=r, column=16).fill = HFILL; r += 1
header(ws, r, ['Last year', 'First year', 'R², Henry Hub', 'R², European gas', 'Correlation\nHH vs EU', 'Elasticity, HH', 'Elasticity, EU'], col=16, widths=[16, 12, 11, 8, 15, 12, 12])
ws.row_dimensions[r].height = 30; r += 1
def rng(col, first, last):  # rows by year via MATCH
    return (f'INDEX(${col}${a0}:${col}${AL},MATCH({first},$A${a0}:$A${AL},0)):INDEX(${col}${a0}:${col}${AL},MATCH({last},$A${a0}:$A${AL},0))')
for end in range(2008, 2027):
    put(ws, r, 16, end, BLACK, '0'); put(ws, r, 17, f'=P{r}-10', BLACK, '0')
    put(ws, r, 18, f'=RSQ({rng("J", f"Q{r}", f"P{r}")},{rng("K", f"Q{r}", f"P{r}")})', BLACK, '0.00')
    put(ws, r, 19, f'=RSQ({rng("J", f"Q{r}", f"P{r}")},{rng("L", f"Q{r}", f"P{r}")})', BLACK, '0.00')
    put(ws, r, 20, f'=CORREL({rng("K", f"Q{r}", f"P{r}")},{rng("L", f"Q{r}", f"P{r}")})', BLACK, '0.00')
    put(ws, r, 21, f'=SLOPE({rng("J", f"Q{r}", f"P{r}")},{rng("K", f"Q{r}", f"P{r}")})', BLACK, '0.000')
    put(ws, r, 22, f'=SLOPE({rng("J", f"Q{r}", f"P{r}")},{rng("L", f"Q{r}", f"P{r}")})', BLACK, '0.000'); r += 1
r += 1
put(ws, r, 16, 'Break-year scan (Figure 8, right): Chow F for a break in intercept and slope', HDR); ws.cell(row=r, column=16).fill = HFILL; r += 1
header(ws, r, ['Break year', 'Years before', 'SSR before, HH', 'SSR after, HH', 'Chow F, HH', 'SSR before, EU', 'SSR after, EU', 'Chow F, EU'], col=16, widths=[16, 12, 11, 8, 15, 12, 12, 12])
ws.row_dimensions[r].height = 30; r += 1
put(ws, r - 3, 24, 'Full-sample SSR, HH'); put(ws, r - 3, 26, f'=DEVSQ($J${a0}:$J${AL})*(1-RSQ($J${a0}:$J${AL},$K${a0}:$K${AL}))', BLACK, '0.0000')
put(ws, r - 2, 24, 'Full-sample SSR, EU'); put(ws, r - 2, 26, f'=DEVSQ($J${a0}:$J${AL})*(1-RSQ($J${a0}:$J${AL},$L${a0}:$L${AL}))', BLACK, '0.0000')
fh = f'$Z${r - 3}'; fe = f'$Z${r - 2}'; ntot = len(years)
def ssr(x, first, last):
    y_ = rng('J', first, last); x_ = rng(x, first, last)
    return f'DEVSQ({y_})*(1-RSQ({y_},{x_}))'
for by in range(2004, 2022):
    put(ws, r, 16, by, BLACK, '0'); put(ws, r, 17, f'=P{r}-1998', BLACK, '0')
    put(ws, r, 18, f'={ssr("K", 1998, f"P{r}-1")}', BLACK, '0.0000'); put(ws, r, 19, f'={ssr("K", f"P{r}", 2026)}', BLACK, '0.0000')
    put(ws, r, 20, f'=(({fh}-R{r}-S{r})/2)/((R{r}+S{r})/({ntot}-4))', BLACK, '0.0')
    put(ws, r, 21, f'={ssr("L", 1998, f"P{r}-1")}', BLACK, '0.0000'); put(ws, r, 22, f'={ssr("L", f"P{r}", 2026)}', BLACK, '0.0000')
    put(ws, r, 23, f'=(({fe}-U{r}-V{r})/2)/((U{r}+V{r})/({ntot}-4))', BLACK, '0.0'); r += 1
ws.freeze_panes = 'B5'

# =============== Fig9 ===============
ws = wb.create_sheet('Fig9 Six-month')
title(ws, 'Figure 9 – six-month wholesale pass-through by gas measure',
      'Purple = Python estimates. Same local projection at h = 6. "Controlling for X" adds X changes (current + 3 lags). European gas = IMF monthly (FRED PNGASEUUSDM).')
header(ws, 4, ['Product', 'Specification', 'Sample', 'Estimate', 'Lower 90%', 'Upper 90%', 'Std. error', 'n'], widths=[10, 40, 20, 10, 10, 10, 10, 6])
for i, d in enumerate(RES['fig9']):
    r = 5 + i
    put(ws, r, 1, d['product']); put(ws, r, 2, d['specification']); put(ws, r, 3, d['sample'])
    for j, k in enumerate(['b', 'lo', 'hi', 'se']): put(ws, r, 4 + j, d[k], PURP, '0.000')
    put(ws, r, 8, d['n'], PURP, '0')


# =============== Optional: Fig10 forecast and Fig11 corn comparison ===============
if len(sys.argv) > 4:
    RF = json.load(open(sys.argv[3])); BB = __import__('load').load(sys.argv[4])
    # ---- Fig10 ----
    ws = wb.create_sheet('Fig10 Forecast')
    title(ws, 'Figure 10 – ammonia and urea forecast from Aug 2026 (monthly averages, $/ton)',
          'Purple = Python estimates. For each k = 1–12: ln P(t+k) − ln P(t) on this month\'s and 3 prior months\' gas changes and this month\'s and 2 prior months\' price changes, evaluated at Jul 2026. 90% band = residual + parameter uncertainty.')
    put(ws, 3, 1, 'Last actual (Jul 2026)', BOLD); put(ws, 3, 3, f'=Monthly!C{MLAST}', GREEN, '$#,##0.0'); put(ws, 3, 6, f'=Monthly!D{MLAST}', GREEN, '$#,##0.0')
    header(ws, 4, ['Month', 'k', 'Ammonia forecast', 'Ammonia lower 90%', 'Ammonia upper 90%', 'Urea forecast', 'Urea lower 90%', 'Urea upper 90%', 'Months used'],
           widths=[11, 5, 12, 12, 12, 12, 12, 12, 10]); ws.row_dimensions[4].height = 30
    FROW = {}
    for i, (ra, ru) in enumerate(zip(RF['forecast_A']['rows'], RF['forecast_U']['rows'])):
        r = 5 + i; FROW[ra['month']] = r
        put(ws, r, 1, pd.Timestamp(ra['month']).to_pydatetime(), BLUE, 'mmm yyyy'); put(ws, r, 2, i + 1, BLACK, '0')
        for j, (d, k) in enumerate([(ra, 'median'), (ra, 'lo'), (ra, 'hi'), (ru, 'median'), (ru, 'lo'), (ru, 'hi')]): put(ws, r, 3 + j, d[k], PURP, '$#,##0.0')
        put(ws, r, 9, ra['n'], PURP, '0')
    r = 19
    put(ws, r, 1, 'Backtest, Jan 2022 – Jul 2026 (re-estimated at each month using only data available then; errors in log points)', HDR); ws.cell(row=r, column=1).fill = HFILL; r += 1
    header(ws, r, ['Product', 'Horizon (months)', 'Forecasts', 'RMSE model', 'RMSE no change', 'Model ÷ no change'], widths=[11, 12, 12, 12, 14, 14]); r += 1
    for nm, prod in [('A', 'Ammonia'), ('U', 'Urea')]:
        b = RF[f'backtest_{nm}']
        for i, k in enumerate(b['k']):
            put(ws, r, 1, prod); put(ws, r, 2, k, BLACK, '0'); put(ws, r, 3, b['n'][i], PURP, '0')
            put(ws, r, 4, b['rmse_model'][i], PURP, '0.000'); put(ws, r, 5, b['rmse_nochange'][i], PURP, '0.000'); put(ws, r, 6, f'=D{r}/E{r}', BLACK, '0.00'); r += 1
    put(ws, r + 1, 1, 'Below 1.00 = the model beat a "no change" forecast; above 1.00 = it did worse.', NOTE)
    ws.freeze_panes = 'C5'
    # ---- Fig11 ----
    ws = wb.create_sheet('Fig11 vs Corn')
    title(ws, 'Figure 11 – ammonia and urea vs corn prices and futures',
          'Deferred corn futures: "corn price futures" sheet of BloombergData.xlsx (daily, ¢/bu; trades ~42¢ above front-month, likely the Dec 2026 contract). Everything else is formulas.')
    header(ws, 4, ['Date', 'Deferred corn\nfutures (¢/bu)', 'Deferred corn\n($/bu)', 'Month'], widths=[12, 13, 12, 11]); ws.row_dimensions[4].height = 32
    fut = BB['corn price futures'].dropna()
    for i, (d, v) in enumerate(fut.items()):
        r = 5 + i
        put(ws, r, 1, d.to_pydatetime(), BLUE, 'yyyy-mm-dd'); put(ws, r, 2, float(v), BLUE, '0.00')
        put(ws, r, 3, f'=B{r}/100', BLACK, '0.0000'); put(ws, r, 4, f'=DATE(YEAR(A{r}),MONTH(A{r}),1)', BLACK, 'mmm yyyy')
    DL = 5 + len(fut) - 1
    hdr = ['Month', 'Ammonia\nactual ($/ton)', 'Urea\nactual ($/ton)', 'Front-month\ncorn ($/bu)', 'Deferred corn\nfutures ($/bu)',
           'Ammonia ÷\nfront-month', 'Ammonia ÷\ndeferred', 'Urea ÷\nfront-month', 'Urea ÷\ndeferred',
           'Ammonia\nforecast', 'Urea\nforecast', 'Ammonia fcst\n÷ deferred', 'Lower 90%', 'Upper 90%', 'Urea fcst\n÷ deferred', 'Lower 90%', 'Upper 90%']
    header(ws, 4, hdr, col=6, widths=[11] + [12] * 16)
    put(ws, 3, 6, 'Monthly comparison, Nov 2025 – Nov 2026 (bushels of corn per ton)', HDR)
    months = pd.date_range('2025-11-01', '2026-11-01', freq='MS')
    for i, d in enumerate(months):
        r = 5 + i; put(ws, r, 6, d.to_pydatetime(), BLUE, 'mmm yyyy')
        if d in mrow:
            mr = mrow[d]
            put(ws, r, 7, f'=Monthly!C{mr}', GREEN, '#,##0.0'); put(ws, r, 8, f'=Monthly!D{mr}', GREEN, '#,##0.0'); put(ws, r, 9, f'=Monthly!E{mr}/100', GREEN, '0.000')
        put(ws, r, 10, f'=AVERAGEIFS($C$5:$C${DL},$D$5:$D${DL},F{r})', BLACK, '0.000')
        put(ws, r, 11, f'=IF(ISNUMBER(G{r}),G{r}/I{r},"")', BLACK, '0.0'); put(ws, r, 12, f'=IF(ISNUMBER(G{r}),G{r}/J{r},"")', BLACK, '0.0')
        put(ws, r, 13, f'=IF(ISNUMBER(H{r}),H{r}/I{r},"")', BLACK, '0.0'); put(ws, r, 14, f'=IF(ISNUMBER(H{r}),H{r}/J{r},"")', BLACK, '0.0')
        key = str(d.date())
        if key in FROW:
            fr = FROW[key]
            put(ws, r, 15, f"='Fig10 Forecast'!C{fr}", GREEN, '#,##0.0'); put(ws, r, 16, f"='Fig10 Forecast'!F{fr}", GREEN, '#,##0.0')
            put(ws, r, 17, f'=O{r}/J{r}', BLACK, '0.0'); put(ws, r, 18, f"='Fig10 Forecast'!D{fr}/J{r}", GREEN, '0.0'); put(ws, r, 19, f"='Fig10 Forecast'!E{fr}/J{r}", GREEN, '0.0')
            put(ws, r, 20, f'=P{r}/J{r}', BLACK, '0.0'); put(ws, r, 21, f"='Fig10 Forecast'!G{fr}/J{r}", GREEN, '0.0'); put(ws, r, 22, f"='Fig10 Forecast'!H{fr}/J{r}", GREEN, '0.0')
    # index block
    r0i = 21
    put(ws, r0i - 1, 6, 'Prices indexed to Aug 2016 = 100 (Figure 11, left panel), with 6-month log changes', HDR)
    header(ws, r0i, ['Month', 'Ammonia index', 'Urea index', 'Corn index', '6-mo Δln ammonia', '6-mo Δln urea', '6-mo Δln corn'], col=6)
    for i, d in enumerate(M.index):
        r = r0i + 1 + i; mr = mrow[d]
        put(ws, r, 6, f'=Monthly!A{mr}', GREEN, 'mmm yyyy')
        put(ws, r, 7, f'=Monthly!C{mr}/Monthly!$C${m0}*100', GREEN, '0.0'); put(ws, r, 8, f'=Monthly!D{mr}/Monthly!$D${m0}*100', GREEN, '0.0')
        put(ws, r, 9, f'=Monthly!E{mr}/Monthly!$E${m0}*100', GREEN, '0.0')
        if i >= 6:
            put(ws, r, 10, f'=LN(G{r}/G{r - 6})', BLACK, '0.000'); put(ws, r, 11, f'=LN(H{r}/H{r - 6})', BLACK, '0.000'); put(ws, r, 12, f'=LN(I{r}/I{r - 6})', BLACK, '0.000')
    IL = r0i + len(M)
    put(ws, 3, 24, 'Correlation of 6-month changes', HDR); ws.column_dimensions['X'].width = 30
    put(ws, 4, 24, 'Ammonia vs corn'); put(ws, 4, 25, f'=CORREL(J{r0i + 7}:J{IL},L{r0i + 7}:L{IL})', BLACK, '0.00')
    put(ws, 5, 24, 'Urea vs corn'); put(ws, 5, 25, f'=CORREL(K{r0i + 7}:K{IL},L{r0i + 7}:L{IL})', BLACK, '0.00')
    ws.freeze_panes = 'A5'

for s in wb.worksheets:
    s.sheet_view.showGridLines = True
wb.save(OUTFILE)
print('saved', OUTFILE)
