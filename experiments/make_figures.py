"""Draws the charts in results/figures/ from the CSV files in results/.

    python3 experiments/make_figures.py

Needs matplotlib. Uses the Inter font if it is installed, else the default font.
"""
import csv
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = Path(__file__).resolve().parent
from harness import bad_input
RESULTS = HERE.parent / "results"
FIG = RESULTS / "figures"
FIG.mkdir(exist_ok=True)

INK, INK2, GRID, SURFACE = "#1b1f2a", "#5b6170", "#e7e5df", "#ffffff"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"          # validated categorical slots 1-3
if any("Inter" in f.name for f in font_manager.fontManager.ttflist):
    plt.rcParams["font.family"] = "Inter"
plt.rcParams.update({
    "svg.fonttype": "path", "font.size": 15, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.titlesize": 17, "axes.titleweight": "semibold",
    "axes.titlecolor": INK, "axes.titlelocation": "left", "axes.titlepad": 14,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 1, "xtick.major.size": 0, "ytick.major.size": 0,
    "lines.linewidth": 2.4, "lines.markersize": 8, "legend.frameon": False,
})


def read(name):
    with open(RESULTS / name) as f:
        return list(csv.DictReader(f))


def save(fig, name):
    fig.savefig(FIG / name, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)
    print("wrote", name)


def point_label(ax, x, y, text, color=INK, dx=8, dy=0, ha="left", va="center", weight="semibold"):
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, va=va,
                color=color, fontsize=15, fontweight=weight)


# 1. Cost of one insertion as n grows ------------------------------------------------------
rows = read("cost_per_insertion_mean.csv")
n = [int(r["n"]) for r in rows]
loc = [float(r["locate_steps"]) for r in rows]
tests = [float(r["incircle_tests"]) for r in rows]
flips = [float(r["flips"]) for r in rows]
fig, (a, b) = plt.subplots(1, 2, figsize=(14, 5.6), gridspec_kw={"wspace": 0.28})
a.plot(n, [0.84 * k ** 0.5 for k in n], color=INK2, lw=1.4, ls=(0, (4, 4)), zorder=1)
a.plot(n, loc, color=BLUE, marker="o", markeredgecolor=SURFACE, markeredgewidth=2, zorder=3)
a.set_xscale("log"); a.set_title("Walk to locate the new point")
a.set_xlabel("number of points n"); a.set_ylabel("triangles crossed per insertion")
a.set_xticks(n); a.set_xticklabels([f"{k:,}" for k in n]); a.minorticks_off(); a.set_ylim(0, 160)
point_label(a, n[-1], loc[-1], f"{loc[-1]:.0f}", BLUE, dx=-10, dy=12, ha="right")
a.text(1300, 14, "dashed line: 0.84 √n", color=INK2, fontsize=14)
b.plot(n, tests, color=AQUA, marker="o", markeredgecolor=SURFACE, markeredgewidth=2)
b.plot(n, flips, color=ORANGE, marker="o", markeredgecolor=SURFACE, markeredgewidth=2)
b.axhline(9, color=INK2, lw=1.2, ls=(0, (4, 4)), zorder=1); b.axhline(3, color=INK2, lw=1.2, ls=(0, (4, 4)), zorder=1)
b.set_xscale("log"); b.set_title("Repair work per insertion")
b.set_xlabel("number of points n"); b.set_ylabel("count per insertion")
b.set_xticks(n); b.set_xticklabels([f"{k:,}" for k in n]); b.minorticks_off(); b.set_ylim(0, 11)
point_label(b, n[0], tests[0], "InCircle tests", AQUA, dx=0, dy=-16, ha="left")
point_label(b, n[0], flips[0], "flips", ORANGE, dx=0, dy=-16, ha="left")
point_label(b, n[-1], tests[-1], f"{tests[-1]:.2f}", AQUA, dx=-6, dy=14, ha="right")
point_label(b, n[-1], flips[-1], f"{flips[-1]:.2f}", ORANGE, dx=-6, dy=14, ha="right")
b.text(n[2], 9.35, "expected ≤ 9", color=INK2, fontsize=14); b.text(n[2], 3.35, "expected ≤ 3", color=INK2, fontsize=14)
save(fig, "cost_per_insertion.svg")

# 2. Insertion order ------------------------------------------------------------------------
rows = read("insertion_order.csv")
names = [r["order"] for r in rows]
fig, (a, b) = plt.subplots(1, 2, figsize=(14, 4.4), gridspec_kw={"wspace": 0.45})
for ax, key, color, title in [(a, "locate_steps", BLUE, "Triangles crossed by the walk"),
                              (b, "flips", ORANGE, "Flips")]:  # per insertion, n = 10,000
    vals = [float(r[key]) for r in rows]
    y = list(range(len(names)))[::-1]
    ax.barh(y, vals, color=color, height=0.56, zorder=2)
    ax.set_yticks(y); ax.set_yticklabels(names, color=INK, fontsize=15)
    ax.grid(axis="y", visible=False); ax.set_title(title + " per insertion")
    for yy, v in zip(y, vals):
        ax.text(v + max(vals) * 0.02, yy, f"{v:.1f}", va="center", color=INK, fontsize=15, fontweight="semibold")
    ax.set_xlim(0, max(vals) * 1.18); ax.spines["left"].set_visible(False)
save(fig, "insertion_order.svg")

# 3. Size of the enclosing triangle -----------------------------------------------------------
rows = [r for r in read("enclosing_triangle.csv") if r["real"] == "double"]
scales = [r["scale"] for r in rows]
missing = [int(r["missing_delaunay_edges"]) for r in rows]
fig, ax = plt.subplots(figsize=(10, 4.6))
x = range(len(scales))
ax.bar(x, missing, color=BLUE, width=0.56, zorder=2)
ax.set_xticks(list(x)); ax.set_xticklabels([f"{s}×" for s in scales])
ax.set_xlabel("size of the enclosing triangle (× the paper's triangle)")
ax.set_ylabel("Delaunay edges missing"); ax.set_ylim(0, 8.5); ax.grid(axis="x", visible=False)
ax.set_title("300 random points: Delaunay edges of P missing from the output")
for xx, v in zip(x, missing):
    ax.text(xx, v + 0.2, str(v), ha="center", va="bottom", color=INK, fontsize=15, fontweight="semibold")
save(fig, "enclosing_triangle.svg")

# 4. A bad input -------------------------------------------------------------------------------
rows = read("bad_input.csv")
n = [int(r["n"]) for r in rows]
bad = [int(r["total_flips_bad_input"]) for r in rows]
rnd = [int(r["total_flips_random_input"]) for r in rows]
fig, ax = plt.subplots(figsize=(10, 5.4))
ax.plot(n, bad, color=ORANGE, marker="o", markeredgecolor=SURFACE, markeredgewidth=2)
ax.plot(n, rnd, color=BLUE, marker="o", markeredgecolor=SURFACE, markeredgewidth=2)
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xticks(n); ax.set_xticklabels([f"{k:,}" for k in n]); ax.minorticks_off()
ax.set_xlabel("number of points n"); ax.set_ylabel("total flips (log scale)")
ax.set_title("Total flips: adversarial input vs random input")
point_label(ax, n[3], bad[3], f"adversarial input: {bad[-1]:,} at n = {n[-1]:,}", ORANGE, dx=-14, dy=26, ha="right")
point_label(ax, n[2], rnd[2], f"random input: {rnd[-1]:,} at n = {n[-1]:,} (≈ 3n)", BLUE, dx=6, dy=-30, ha="left")
ax.set_ylim(100, 3e6)
save(fig, "bad_input.svg")

# 5. What the adversarial input looks like (small instance, same generator) ---------------------
from scipy.spatial import Delaunay
n = 24
P = np.array(bad_input(n, np.random.default_rng(142)))   # a small instance, chosen so the arc points are well spread
m, last = n // 2, n - 1
fig, ax = plt.subplots(figsize=(7.2, 5.4))
ax.grid(False)
for sp in ax.spines.values():
    sp.set_visible(False)
ax.set_xticks([]); ax.set_yticks([])
tri = Delaunay(P)
seen = set()
for t in tri.simplices:
    for k in range(3):
        a, b = sorted((t[k], t[(k + 1) % 3]))
        if (a, b) in seen:
            continue
        seen.add((a, b))
        fan = last in (a, b)
        ax.plot(*P[[a, b]].T, color=ORANGE if fan else GRID, lw=2.2 if fan else 1.2, zorder=2 if fan else 1)
ax.scatter(*P[:m].T, s=40, color=INK, zorder=3, edgecolors=SURFACE, linewidths=1.2)
ax.scatter(*P[m:last].T, s=40, color=BLUE, zorder=3, edgecolors=SURFACE, linewidths=1.2)
ax.scatter(*P[last], s=110, color=ORANGE, zorder=4, edgecolors=SURFACE, linewidths=2)
ax.annotate("", xy=(0.72, 0.56), xytext=(0.95, 0.56), arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=2, mutation_scale=18))
ax.text(0.835, 0.585, "arrive one by one", color=BLUE, ha="center", fontsize=14, fontweight="semibold")
ax.text(0.04, 0.99, "half the points on a slightly convex arc", color=INK, fontsize=14, fontweight="semibold", va="top")
ax.text(0.71, 0.44, "the newest point is joined\nto every point of the arc", color=ORANGE, fontsize=14, fontweight="semibold", ha="left", va="top")
ax.set_xlim(0, 1.1); ax.set_ylim(0.05, 1.0); ax.set_aspect("equal")
ax.set_title(f"The adversarial input ({n} points)")
save(fig, "adversarial_input.svg")
