"""Figures 1-9 (pass-through curves, robustness, 5- and 12-month box plots, lag effects, corn affordability, corn shock, 2009 break, rolling fit, European gas)."""
import sys, os, json
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import logging; logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
from matplotlib.ticker import FuncFormatter, FixedLocator, NullLocator
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from core import M as M0, D, lp2, ols, Z90
from eu import EU
from annual import A, fit

from paths import FIG as OUT, RES

# ---------- style: matplotlib defaults, matched to the reference chart ----------
BLUE = '#3976af'; ORANGE = '#ef8636'; GREEN = '#519e3e'; RED = '#c03d3e'; PURPLE = '#8d69b8'; DARK = '#333333'; GRAY = '#7f7f7f'
plt.style.use('default')
plt.rcParams.update({
    'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Liberation Sans', 'DejaVu Sans'], 'font.size': 10, 'axes.titlesize': 12, 'axes.titleweight': 'normal', 'axes.labelsize': 12,
    'xtick.labelsize': 10, 'ytick.labelsize': 10, 'figure.titlesize': 14, 'legend.fontsize': 10,
    'lines.linewidth': 2.5, 'lines.markersize': 8,
    'axes.prop_cycle': matplotlib.cycler(color=[BLUE, ORANGE, GREEN, RED, PURPLE]),
    'axes.grid': False, 'figure.facecolor': 'white', 'axes.facecolor': 'white', 'savefig.facecolor': 'white',
})
DOLLAR = FuncFormatter(lambda v, p: ('\u2212' if v < 0 else '') + '\\$' + f'{abs(v):,.0f}')
def logticks(ax, axis, ticks, fmt):
    a = ax.xaxis if axis == 'x' else ax.yaxis
    a.set_major_locator(FixedLocator(ticks)); a.set_minor_locator(NullLocator()); a.set_major_formatter(FuncFormatter(fmt))
def save(fig, name, title):
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(f'{OUT}/{name}.png', dpi=200, bbox_inches='tight'); plt.close(fig)

M = M0.copy(); M['E'] = EU.reindex(M.index)
NAMES = {'A': 'Ammonia', 'U': 'Urea'}; COL = {'A': BLUE, 'U': ORANGE}
H = 36; hs = np.arange(H + 1)
R = {}   # full-precision results, written to results.json and used by the data workbook
yr = lambda ys: (lambda m: m.year in ys)

def curve(nm, kind='pct', **kw):
    r = [lp2(M, nm, h, kind, **kw) for h in hs]
    b = np.array([x[0] for x in r]); s = np.array([x[1] for x in r]); n = np.array([x[2] for x in r])
    return b, s, n

# ---------- Fig 1 ----------
fig, axes = plt.subplots(2, 2, figsize=(11, 8.4), sharex=True, sharey='row')
for i, kind in enumerate(['pct', 'usd']):
    for j, nm in enumerate('AU'):
        ax = axes[i, j]
        b, s, n = curve(nm, kind); bs, ss, _ = curve(nm, kind, season=True)
        R[f'fig1_{nm}_{kind}'] = dict(h=hs.tolist(), n=n.tolist(), b=b.tolist(), se=s.tolist(), lo=(b - Z90 * s).tolist(), hi=(b + Z90 * s).tolist(),
                                      b_season=bs.tolist(), lo_season=(bs - Z90 * ss).tolist(), hi_season=(bs + Z90 * ss).tolist())
        if kind == 'usd':
            ax.axhspan(26, 36, color='#bbbbbb', alpha=0.6, lw=0, label='Full cost pass-through (26–36 MMBtu/ton)' if nm == 'A' else None)
        ax.axhline(0, color=GRAY, lw=1)
        ax.axvline(18, color=GRAY, lw=1.2, ls=':', label='Original 18-month horizon')
        ax.fill_between(hs, b - Z90 * s, b + Z90 * s, color=COL[nm], alpha=0.18, lw=0, label='90% band')
        ax.plot(hs, b, color=COL[nm], marker='o', ms=4.5, lw=2.2, label='Original specification')
        ax.plot(hs, bs, color=DARK, lw=1.6, ls='--', label='With month-of-year controls')
        ax.set_title(f"{NAMES[nm]} ({'%' if kind == 'pct' else '$/ton'})".replace('$', '\\$'))
        ax.set_xticks(range(0, 37, 6))
        if kind == 'usd': ax.yaxis.set_major_formatter(DOLLAR)
        if i == 1: ax.set_xlabel('Months after gas price change')
    axes[i, 0].set_ylabel('% change per 1% gas change' if kind == 'pct' else '\\$/ton per \\$1/MMBtu change')
axes[0, 0].legend(loc='upper right')
h_, l_ = axes[1, 0].get_legend_handles_labels(); axes[1, 0].legend([h_[0]], [l_[0]], loc='upper right')
save(fig, 'fig1_passthrough_36m', 'Pass-Through of a Henry Hub Price Change, 0–36 Months: Ammonia vs Urea')

# ---------- Fig 2 ----------
spike = lambda m: pd.Timestamp('2021-10-01') <= m <= pd.Timestamp('2022-09-01')
variants = [('Baseline (nothing dropped)', None), ('Drop 2021', yr([2021])), ('Drop 2022', yr([2022])),
            ('Drop 2021–2022', yr([2021, 2022])), ('Drop Oct 2021–Sep 2022 spike', spike), ('Drop 2023', yr([2023]))]
SHOW = {'Baseline (nothing dropped)': (DARK, 3.0, 'Baseline (all months)'), 'Drop 2021–2022': (BLUE, 2.2, 'Without 2021–2022'),
        'Drop 2023': (ORANGE, 2.2, 'Without 2023')}
H2 = 24
fig, axes = plt.subplots(1, 2, figsize=(11, 4.9), sharey=True)
for ax, nm in zip(axes, 'AU'):
    R[f'fig2_{nm}'] = {'h': hs.tolist()}
    curves = {}
    for lab, f in variants:   # all variants still estimated to 36 months and saved for the workbook
        r = [lp2(M, nm, h, drop=f) for h in hs]
        curves[lab] = np.array([x[0] for x in r]); R[f'fig2_{nm}'][lab] = curves[lab].tolist(); R[f'fig2_{nm}'][lab + ' | n'] = [int(x[2]) for x in r]
    hh = hs[:H2 + 1]
    V = np.array([curves[l][:H2 + 1] for l, _ in variants[1:]])
    ax.fill_between(hh, V.min(0), V.max(0), color='#bbbbbb', alpha=0.45, lw=0, label='Range of all five drop-year versions')
    for lab in ['Drop 2021–2022', 'Drop 2023', 'Baseline (nothing dropped)']:
        c, lw, nice = SHOW[lab]
        ax.plot(hh, curves[lab][:H2 + 1], color=c, lw=lw, marker='o', ms=4, label=nice)
    ax.axhline(0, color=GRAY, lw=1)
    ax.set_title(NAMES[nm]); ax.set_xlabel('Months after gas price change'); ax.set_xticks(range(0, H2 + 1, 6)); ax.set_xlim(-0.5, H2 + 0.5)
axes[0].set_ylabel('% change per 1% gas change')
h_, l_ = axes[0].get_legend_handles_labels()
order = [3, 1, 2, 0]
fig.legend([h_[i] for i in order], [l_[i] for i in order], loc='lower center', ncol=4, bbox_to_anchor=(0.5, -0.07))
save(fig, 'fig2_robustness', 'Pass-Through With and Without Selected Years, 0–24 Months: Ammonia vs Urea')

# ---------- Fig 3 (box-and-whisker) ----------
def tercile_frame(nm, fwd, back=5):
    fut = (M[nm].shift(-fwd) / M[nm] - 1) * 100; past = (M.G / M.G.shift(back) - 1) * 100
    Z = pd.concat([fut.rename('f'), past.rename('p')], axis=1).dropna()
    Z['q'] = pd.qcut(Z.p, 3, labels=['Gas fell', 'Gas flat', 'Gas rose'])
    return Z
def box_figure(fwd, name, title):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.9), sharey=True)
    for ax, nm in zip(axes, 'AU'):
        Z = tercile_frame(nm, fwd); cats = list(Z.q.cat.categories); groups = [Z.f[Z.q == q].values for q in cats]
        ax.boxplot(groups, positions=[0, 1, 2], widths=0.55, patch_artist=True, whis=1.5, showfliers=True,
                   medianprops=dict(color='black', lw=2), boxprops=dict(facecolor=COL[nm], alpha=0.45, edgecolor='black', lw=1.2),
                   whiskerprops=dict(color='black', lw=1.2), capprops=dict(color='black', lw=1.2),
                   flierprops=dict(marker='o', markersize=6, markerfacecolor='white', markeredgecolor=COL[nm], markeredgewidth=1.5))
        labels = []
        pc = lambda v: f'{v:+.1f}%'.replace('-', '\u2212')
        gr = [(Z.p[Z.q == q].min(), Z.p[Z.q == q].max()) for q in cats]
        rng_txt = [f'({pc(gr[0][1])} or less)', f'({pc(gr[1][0])} to {pc(gr[1][1])})', f'({pc(gr[2][0])} or more)']
        for k, g in enumerate(groups):
            ax.plot([k], [g.mean()], marker='D', ms=8, color='white', markeredgecolor='black', markeredgewidth=1.5, zorder=4)
            q1, q3 = np.percentile(g, [25, 75]); iqr = q3 - q1
            lo = g[g >= q1 - 1.5 * iqr].min(); hi = g[g <= q3 + 1.5 * iqr].max(); nout = int(((g < q1 - 1.5 * iqr) | (g > q3 + 1.5 * iqr)).sum())
            labels.append(f'{cats[k]}\n{rng_txt[k]}\nn={len(g)}, up {np.mean(g > 0) * 100:.0f}%')
            R[f'fig3_{nm}_{fwd}_{cats[k]}'] = dict(n=int(len(g)), mean=float(g.mean()), median=float(np.median(g)), q1=float(q1), q3=float(q3),
                                                   whisker_lo=float(lo), whisker_hi=float(hi), n_outliers=nout, share_up=float(np.mean(g > 0)),
                                                   gas_change_lo=float(gr[k][0]), gas_change_hi=float(gr[k][1]))
        ax.axhline(0, color=GRAY, lw=1)
        ax.set_xticks([0, 1, 2]); ax.set_xticklabels(labels)
        ax.set_title(f'{NAMES[nm]}: price change over the next {fwd} months')
        ax.set_xlabel('Past 5-month Henry Hub change (thirds)')
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f'{v:+.0f}%' if v else '0%'))
    axes[0].set_ylabel(f'Next {fwd}-month price change')
    fig.legend(handles=[Patch(facecolor=BLUE, alpha=0.45, edgecolor='black', label='Middle 50% (25th–75th pct)'),
                            Line2D([], [], color='black', lw=2, label='Median'),
                            Line2D([], [], marker='D', color='white', markeredgecolor='black', markeredgewidth=1.5, ms=8, lw=0, label='Mean'),
                            Line2D([], [], color='black', lw=1.2, label='Whiskers (within 1.5× box height)'),
                            Line2D([], [], marker='o', color='white', markeredgecolor=BLUE, markeredgewidth=1.5, ms=6, lw=0, label='Outlier months')],
                   loc='lower center', bbox_to_anchor=(0.5, -0.07), ncol=5, frameon=True)
    save(fig, name, title)
box_figure(5, 'fig3_boxplots', 'Fertilizer Price Change Over the Next 5 Months, by Past 5-Month Gas Change')
box_figure(12, 'fig3b_boxplots_12m', 'Fertilizer Price Change Over the Next 12 Months, by Past 5-Month Gas Change')

# ---------- Fig 4 ----------
K = 18
fig, axes = plt.subplots(1, 2, figsize=(11, 4.9), sharey=True)
for ax, nm in zip(axes, 'AU'):
    g = np.log(M.G).diff(); p = np.log(M[nm]).diff(); start = M.index[K + 1]; bs = []; es = []
    for k in range(K + 1):
        cols = {'x': g.shift(k), 'p1': p.shift(1), 'p2': p.shift(2)}
        Z = pd.concat([p.rename('y'), pd.DataFrame(cols)], axis=1).dropna(); Z = Z[Z.index >= start]
        X = np.column_stack([np.ones(len(Z))] + [Z[c].values for c in cols]); b, se, n = ols(Z.y.values, X, 3)
        bs.append(b[1]); es.append(Z90 * se[1])
    bs = np.array(bs); es = np.array(es); sig = np.abs(bs) > es
    R[f'fig4_{nm}'] = dict(k=list(range(K + 1)), b=bs.tolist(), half_width=es.tolist(), n=int(n), sample_start=str(Z.index.min().date()), sample_end=str(Z.index.max().date()))
    ax.bar(range(K + 1), bs, width=0.7, color=[COL[nm] if s_ else COL[nm] for s_ in sig], alpha=1)
    for k_ in range(K + 1):
        if not sig[k_]: ax.patches[k_].set_alpha(0.35)
    ax.errorbar(range(K + 1), bs, yerr=es, fmt='none', ecolor='black', elinewidth=1.2, capsize=3)
    ax.axhline(0, color=GRAY, lw=1); ax.axvline(8.5, color=GRAY, lw=1.2, ls=':')
    ax.set_title(NAMES[nm]); ax.set_xlabel('Months since gas price change (k)'); ax.set_xticks(range(0, K + 1, 2))
axes[0].set_ylabel('% change per 1% gas change\nk months earlier')
fig.legend(ncol=3, bbox_to_anchor=(0.5, -0.07), loc='lower center', handles=[Patch(color=BLUE, label='90% interval excludes zero'), Patch(color=BLUE, alpha=0.35, label='90% interval includes zero'),
                        Line2D([], [], color=GRAY, ls=':', lw=1.2, label='Original chart stopped at k = 8')])
save(fig, 'fig4_lags_18m', 'Effect of a Gas Price Change k Months Earlier: Ammonia vs Urea')

# ---------- Fig 5 ----------
W = pd.concat({'G': D['nat gas'], 'A': D['ammonia'], 'U': D['Spot'], 'C': D['Corn 1']}, axis=1).dropna()
cb = W.C / 100
ratios = {'A': W.A / cb, 'U': W.U / cb, 'G': W.G / cb}
fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.9))
specs = [('A', 'Ammonia', BLUE, 'Bushels of corn per ton', '{:.0f}'), ('U', 'Urea', ORANGE, 'Bushels of corn per ton', '{:.0f}'),
         ('G', 'Henry Hub gas', GREEN, 'Bushels of corn per MMBtu', '{:.2f}')]
for ax, (k, t, c, u, f) in zip(axes, specs):
    s = ratios[k]; avg = s.mean(); last = s.iloc[-1]; pct = (s < last).mean() * 100
    R[f'fig5_{k}'] = dict(avg=float(avg), last=float(last), last_date=str(s.index[-1].date()), pctile=float(pct), min=float(s.min()), max=float(s.max()), max_date=str(s.idxmax().date()))
    ax.plot(s.index, s, color=c, lw=1.8, label=t)
    ax.axhline(avg, color=DARK, lw=1.5, ls='--', label='10-yr average = ' + f.format(avg))
    ax.plot([s.index[-1]], [last], 'o', color=c, ms=8, label='Latest (Jul 24, 2026) = ' + f.format(last) + f', {pct:.0f}th pct')
    ax.set_title(t); ax.set_ylabel(u); ax.set_xlabel('Week'); ax.legend(loc='upper left', fontsize=10)
    import matplotlib.dates as mdates; ax.xaxis.set_major_locator(mdates.YearLocator(2)); ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    ax.set_ylim(top=s.max() * 1.3)
save(fig, 'fig5_priced_in_corn', 'Fertilizer and Gas Priced in Bushels of Corn, Aug 2016–Jul 2026')

# ---------- Fig 6 ----------
fig, axes = plt.subplots(1, 2, figsize=(11, 4.9), sharey=True)
hc = np.arange(25)
for ax, nm in zip(axes, 'AU'):
    r = [lp2(M, nm, h, shock='C', controls=['G']) for h in hc]
    b = np.array([x[0] for x in r]); s = np.array([x[1] for x in r])
    r2 = [lp2(M, nm, h, shock='C', controls=['G'], drop=yr([2021, 2022, 2023])) for h in hc]
    R[f'fig6_{nm}'] = dict(h=hc.tolist(), n=[int(x[2]) for x in r], b=b.tolist(), lo=(b - Z90 * s).tolist(), hi=(b + Z90 * s).tolist(),
                           b_no2123=[x[0] for x in r2], n_no2123=[int(x[2]) for x in r2])
    ax.fill_between(hc, b - Z90 * s, b + Z90 * s, color=COL[nm], alpha=0.18, lw=0, label='90% band')
    ax.plot(hc, b, color=COL[nm], marker='o', ms=5, label='All months')
    ax.plot(hc, [x[0] for x in r2], color=DARK, lw=1.8, ls='--', marker='o', ms=4, label='Without 2021–2023')
    ax.axhline(0, color=GRAY, lw=1); ax.set_xticks(range(0, 25, 6))
    ax.set_title(NAMES[nm]); ax.set_xlabel('Months after corn price change')
    ax.legend(loc='upper left')
axes[0].set_ylabel('% change per 1% corn change')
save(fig, 'fig6_corn_response', 'Fertilizer Response to a Corn Price Change, Controlling for Henry Hub')

# ---------- Fig 7 ----------
pre = A.loc[1998:2008]; post = A.loc[2009:2026]
fig, axes = plt.subplots(1, 2, figsize=(11, 5.3), sharey=True)
for ax, x, lab, tit in [(axes[0], 'hh', 'Henry Hub, April (\\$/MMBtu, log scale)', 'Against Henry Hub'),
                        (axes[1], 'eu', 'European gas, April (\\$/MMBtu, log scale)', 'Against European gas')]:
    for d, c, nm in [(pre, BLUE, '1998–2008'), (post, ORANGE, '2009–2026')]:
        b, se, r2, ssr, n = fit(d, [x]); R[f'fig7_{x}_{nm}'] = dict(intercept=float(b[0]), elasticity=float(b[1]), se=float(se[1]), r2=float(r2), n=int(n))
        xx = np.linspace(d[x].min(), d[x].max(), 50)
        ax.plot(xx, np.exp(b[0]) * xx ** b[1], color=c, lw=2.5)
        ax.plot(d[x], d.anh, 'o', color=c, ms=8, label=f'{nm} (elasticity {b[1]:.3f}, R² {r2:.2f})')
    ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xlabel(lab); ax.set_title(tit)
    logticks(ax, 'x', [1.5, 2, 3, 4, 6, 10] if x == 'hh' else [1.5, 2, 3, 5, 10, 20, 30], lambda v, p: f'\\${v:g}')
    ax.legend(loc='upper left')
logticks(axes[0], 'y', [200, 400, 800, 1600], lambda v, p: f'\\${v:,.0f}')
axes[0].set_ylabel('Retail anhydrous, April (\\$/ton, log scale)')
for x in ['eu', 'hh']:
    bA = fit(A, [x]); R[f'fig7_{x}_all'] = dict(intercept=float(bA[0][0]), elasticity=float(bA[0][1]), r2=float(bA[2]), n=int(bA[4]))
save(fig, 'fig7_retail_vs_hh_and_eu', 'Retail Anhydrous Ammonia vs Gas Prices, April 1998–2026')

# ---------- Fig 8 ----------
fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.9))
ax = axes[0]
ax.axvspan(2008.5, 2026.5, color='#eeeeee', lw=0, zorder=0)
ax.plot(A.index, A.hh, 'o-', color=BLUE, ms=5, label='Henry Hub'); ax.plot(A.index, A.eu, 'o-', color=ORANGE, ms=5, label='European gas (IMF)')
ax.set_yscale('log'); logticks(ax, 'y', [2, 4, 8, 16, 32], lambda v, p: f'\\${v:g}')
ax.set_ylabel('April price (\\$/MMBtu, log scale)'); ax.set_xlabel('Year'); ax.set_title('Gas prices'); ax.legend(loc='upper left')
rows = []
for end in range(2008, 2027):
    d = A.loc[end - 10:end]
    rows.append((end, fit(d, ['hh'])[2], fit(d, ['eu'])[2], np.corrcoef(np.log(d.hh), np.log(d.eu))[0, 1], fit(d, ['hh'])[0][1], fit(d, ['eu'])[0][1]))
rw = pd.DataFrame(rows, columns=['end', 'r2_hh', 'r2_eu', 'corr_hh_eu', 'b_hh', 'b_eu']).set_index('end')
R['fig8_rolling'] = rw.reset_index().to_dict('list')
ax = axes[1]
ax.plot(rw.index, rw.r2_hh, 'o-', color=BLUE, ms=6, label='Henry Hub'); ax.plot(rw.index, rw.r2_eu, 'o-', color=ORANGE, ms=6, label='European gas')
ax.set_ylim(0, 1.2); ax.set_xticks(range(2008, 2027, 3)); ax.set_ylabel('R² of retail anhydrous on gas'); ax.set_xlabel('Last year of 11-year window'); ax.set_title('Rolling fit'); ax.legend(loc='upper center', ncol=2, fontsize=10)
def chow(x, minseg=6):
    full = fit(A, [x])[3]; out = []
    for by in range(1998 + minseg, 2027 - minseg + 1):
        su = fit(A.loc[:by - 1], [x])[3] + fit(A.loc[by:], [x])[3]
        out.append((by, ((full - su) / 2) / (su / (len(A) - 4))))
    return pd.DataFrame(out, columns=['year', 'F']).set_index('year').F
ch, ce = chow('hh'), chow('eu'); R['fig8_chow'] = dict(year=ch.index.tolist(), hh=ch.tolist(), eu=ce.tolist())
ax = axes[2]
ax.plot(ch.index, ch, 'o-', color=BLUE, ms=6, label='Henry Hub'); ax.plot(ce.index, ce, 'o-', color=ORANGE, ms=6, label='European gas')
ax.set_xticks(range(2004, 2022, 3)); ax.set_ylabel('Chow F statistic'); ax.set_xlabel('Candidate break year'); ax.set_title('Break-year scan'); ax.legend(loc='upper right')
save(fig, 'fig8_break_timing', 'Henry Hub vs European Gas and the 2009 Break')

# ---------- Fig 9 ----------
no2123 = yr([2021, 2022, 2023])
specs = [('Henry Hub (original)', dict(), BLUE), ('Henry Hub, controlling for corn', dict(controls=['C']), BLUE),
         ('Henry Hub, controlling for European gas', dict(controls=['E']), BLUE),
         ('European gas', dict(shock='E'), ORANGE), ('European gas, controlling for Henry Hub', dict(shock='E', controls=['G']), ORANGE)]
fig, axes = plt.subplots(1, 2, figsize=(11, 5.3), sharey=True)
R['fig9'] = []
for ax, nm in zip(axes, 'AU'):
    for i, (lab, kw, c) in enumerate(specs):
        for off, drop, filled, sname in [(-0.15, None, True, 'All months'), (0.15, no2123, False, 'Without 2021–2023')]:
            b, s, n = lp2(M, nm, 6, drop=drop, **kw)
            R['fig9'].append(dict(product=NAMES[nm], specification=lab, sample=sname, b=float(b), se=float(s), lo=float(b - Z90 * s), hi=float(b + Z90 * s), n=int(n)))
            y = i + off
            ax.plot([b - Z90 * s, b + Z90 * s], [y, y], color=c, lw=2.5 if filled else 1.6)
            ax.plot([b], [y], 'o', ms=8, color=c, markerfacecolor=c if filled else 'white', markeredgewidth=2)
    ax.axvline(0, color=GRAY, lw=1); ax.set_title(NAMES[nm]); ax.set_xlabel('% change per 1% gas change')
axes[0].set_yticks(range(len(specs))); axes[0].set_yticklabels([s[0] for s in specs]); axes[0].invert_yaxis()
fig.legend(ncol=4, bbox_to_anchor=(0.5, -0.07), loc='lower center', handles=[Line2D([], [], marker='o', color=GRAY, ms=8, lw=2.5, label='All months'),
                        Line2D([], [], marker='o', color=GRAY, markerfacecolor='white', markeredgewidth=2, ms=8, lw=1.6, label='Without 2021–2023'),
                        Patch(color=BLUE, label='Henry Hub as the shock'), Patch(color=ORANGE, label='European gas as the shock')])
save(fig, 'fig9_wholesale_by_gas_measure', 'Six-Month Wholesale Pass-Through by Gas Measure (90% Intervals)')

json.dump(R, open(f'{RES}/results.json', 'w'), indent=1, default=float)
print('done')
