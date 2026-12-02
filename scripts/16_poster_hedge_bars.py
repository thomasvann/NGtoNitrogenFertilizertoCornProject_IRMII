"""Bar chart of 3-month hedge effectiveness. Values come from script 10 (Henry Hub and European gas: monthly averages; urea futures: weekly)."""
import os, sys
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from paths import POSTER
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import logging; logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Liberation Sans', 'DejaVu Sans']})
NAVY = '#203864'; BLUE = '#4472C4'; GRAY = '#A6AEB8'; INK = '#222222'; MUTED = '#666666'
rows = [  # (group, instrument, value or None, color)
    ('Urea', 'Urea futures', 95.1, BLUE), ('Urea', 'European gas', 11.7, GRAY), ('Urea', 'Henry Hub gas', 6.3, GRAY),
    ('Ammonia', 'Ammonia futures', None, GRAY), ('Ammonia', 'European gas', 19.7, GRAY), ('Ammonia', 'Henry Hub gas', 13.9, GRAY)]
fig, ax = plt.subplots(figsize=(8.4, 4.2))
ys = [6.0, 5.0, 4.0, 2.2, 1.2, 0.2]
for y, (g, inst, v, c) in zip(ys, rows):
    if v is None:
        ax.text(1.2, y, 'Not available in this dataset', va='center', ha='left', fontsize=12, color=MUTED, style='italic')
    else:
        ax.barh(y, v, height=0.62, color=c, edgecolor='white', linewidth=2)
        ax.text(v + 1.2, y, f'{v:.0f}%', va='center', ha='left', fontsize=13, color=INK, fontweight='bold' if c == BLUE else 'normal')
ax.set_yticks(ys); ax.set_yticklabels([r[1] for r in rows], fontsize=12, color=INK)
for yy, lab in [(6.75, 'Hedging UREA'), (2.95, 'Hedging AMMONIA')]:
    ax.text(-0.01, yy, lab, transform=ax.get_yaxis_transform(), ha='right', va='center', fontsize=12.5, fontweight='bold', color=NAVY)
ax.set_xlim(0, 105); ax.set_ylim(-0.5, 7.1)
ax.set_xticks([0, 25, 50, 75, 100]); ax.set_xticklabels(['0%', '25%', '50%', '75%', '100%'], fontsize=11, color=MUTED)
ax.set_xlabel('Share of 3-month price risk removed', fontsize=12, color=INK)
for s in ['top', 'right', 'left']: ax.spines[s].set_visible(False)
ax.spines['bottom'].set_color('#BBBBBB'); ax.tick_params(axis='y', length=0); ax.tick_params(axis='x', colors='#BBBBBB')
ax.xaxis.grid(True, color='#EEEEEE', lw=1); ax.set_axisbelow(True)
fig.suptitle('Which Hedge Protects Fertilizer Buyers?', fontsize=15, fontweight='bold', color=NAVY, x=0.02, ha='left')
fig.text(0.02, 0.89, 'Share of price risk each hedge removes over 3 months, 2016–2026', fontsize=11.5, color=MUTED, ha='left')
fig.tight_layout(rect=(0, 0, 1, 0.90))
fig.savefig(f'{POSTER}/hedge_effectiveness.png', dpi=300, facecolor='white'); print('ok')
