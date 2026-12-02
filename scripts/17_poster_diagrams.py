"""Poster diagrams: decision flow and next-steps table (text graphics, no data)."""
import os, sys
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from paths import POSTER
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import logging; logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Liberation Sans', 'DejaVu Sans']})
NAVY = '#203864'; BLUE = '#4472C4'; LIGHT = '#E9EEF7'; DARK = '#222222'; WHITE = 'white'

def box(ax, x, y, w, h, txt, fc, tc=WHITE, fs=13, bold_first=True, ty=None, by=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=0.02', fc=fc, ec='none'))
    lines = txt.split('\n')
    if bold_first:
        ax.text(x + w / 2, ty if ty is not None else y + h - 0.045, lines[0], ha='center', va='top', color=tc, fontsize=fs + 1, fontweight='bold')
        ax.text(x + w / 2, by if by is not None else y + h - 0.115, '\n'.join(lines[1:]), ha='center', va='top', color=tc, fontsize=fs, linespacing=1.35)
    else:
        ax.text(x + w / 2, y + h / 2, txt, ha='center', va='center', color=tc, fontsize=fs, linespacing=1.35)

def arrow(ax, x0, y0, x1, y1):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle='-|>', mutation_scale=22, lw=2.2, color=DARK))

# ---------- Figure 1: decision flow ----------
fig = plt.figure(figsize=(8.4, 4.0)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 2.1); ax.set_ylim(0, 1.03); ax.axis('off')
box(ax, 0.03, 0.30, 0.56, 0.62, '1. Gas rises\nHenry Hub up 14%+\nover 5 months', NAVY, ty=0.75, by=0.67)
box(ax, 0.73, 0.30, 0.56, 0.62, '2. Costs follow\nFertilizer rises\n5–7 months later\n≈ +$10–14/acre per\n$1/MMBtu gas rise', NAVY, ty=0.84, by=0.76)
box(ax, 1.43, 0.63, 0.64, 0.29, 'Urea\nHedge with urea futures\n(removes 88–99% of risk)', BLUE, fs=11.5)
box(ax, 1.43, 0.30, 0.64, 0.29, 'Ammonia\nForward contract, prepay or cap\n(gas futures remove ≤14%)', BLUE, fs=11.5)
ax.text(1.75, 0.975, '3. Act', ha='center', va='center', fontsize=14, fontweight='bold', color=NAVY)
arrow(ax, 0.60, 0.61, 0.72, 0.61); arrow(ax, 1.30, 0.66, 1.42, 0.775); arrow(ax, 1.30, 0.56, 1.42, 0.445)
ax.add_patch(FancyBboxPatch((0.03, 0.04), 2.04, 0.19, boxstyle='round,pad=0,rounding_size=0.02', fc=LIGHT, ec='none'))
ax.text(1.05, 0.135, 'Always keep baseline protection: the largest spikes (2021–22) hit without a gas warning',
        ha='center', va='center', fontsize=12.5, color=NAVY, fontweight='bold')
fig.savefig(f'{POSTER}/decision_flow.png', dpi=300, facecolor=WHITE); plt.close(fig)

# ---------- Figure 2: next steps table ----------
rows = [('Daily data and December corn futures', 'Does fertilizer move the new-crop corn price?'),
        ('Add European gas and supply shocks', 'Is it U.S. gas, or global shocks like 2021–22 and 2026?'),
        ('Test hedges out of sample', 'Which hedge (futures, options, forwards) cuts cost risk most?'),
        ('Simulate farm margins with insurance', 'How much do hedges add beyond crop insurance?'),
        ('Extend to Brazil and grain buyers', 'Does the same risk apply elsewhere in the supply chain?')]
fig = plt.figure(figsize=(8.4, 3.2)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')
H = 1 / (len(rows) + 1); c1, c2 = 0.02, 0.43
ax.add_patch(plt.Rectangle((0, 1 - H), 1, H, fc=NAVY, ec='none'))
ax.text(c1, 1 - H / 2, 'Next step', va='center', fontsize=13, fontweight='bold', color=WHITE)
ax.text(c2, 1 - H / 2, 'Question it answers', va='center', fontsize=13, fontweight='bold', color=WHITE)
for i, (a, b) in enumerate(rows):
    y = 1 - H * (i + 2)
    ax.add_patch(plt.Rectangle((0, y), 1, H, fc=LIGHT if i % 2 == 0 else WHITE, ec='none'))
    ax.text(c1, y + H / 2, f'{i + 1}. {a}', va='center', fontsize=11.5, color=NAVY, fontweight='bold')
    ax.text(c2, y + H / 2, b, va='center', fontsize=11.5, color=DARK)
fig.savefig(f'{POSTER}/next_steps_table.png', dpi=300, facecolor=WHITE); plt.close(fig)
print('ok')
