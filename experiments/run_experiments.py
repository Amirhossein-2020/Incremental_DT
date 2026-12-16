"""Re-runs every experiment and writes the results to ../results/.

    sh experiments/build.sh
    python3 experiments/run_experiments.py      # about 2-3 minutes

Needs Python 3 with numpy and scipy. Timings depend on the machine.
"""
import csv
import json
import random
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull

from harness import (HERE, compare_with_qhull, empty_circle_violations, illegal_edges, incircle_exact,
                     run_final, run_original, run_stats, run_trace, triangles)

RESULTS = HERE.parent / "results"
RESULTS.mkdir(exist_ok=True)
CORNERS = [(-1.0, -1.0), (2.0, -1.0), (0.5, 3.0)]     # enclosing triangle of the paper's test.C
TOY = [(0.25, 0.6), (0.55, 0.7), (0.85, 0.25), (0.75, 0.85), (0.2, 0.75), (0.5, 0.15), (0.15, 0.1),
       (0.85, 0.65), (0.1, 0.5), (0.45, 0.4), (0.325, 0.125), (0.75, 0.85)]


def write_csv(name, rows):
    with open(RESULTS / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("wrote", name)


def f32(p):
    return tuple(float(np.float32(c)) for c in p)


summary = {}

# ---------------------------------------------------------------- 1. correctness
corr = {}
verts, snap = run_final(TOY)
tris = triangles(verts, snap)
orig = run_original(TOY)
mine = {tuple(sorted([f32(verts[a]), f32(verts[b])])) for a, b in snap.edges()}
orig32 = {tuple(sorted([f32(p), f32(q)])) for p, q in orig}
corr["toy"] = {
    "points": len(TOY), "distinct_points": len(set(TOY)),
    "vertices_incl_corners": len(verts), "edges": len(snap.edges()), "triangles": len(tris),
    "empty_circle_violations_exact": empty_circle_violations(verts, tris),
    "equal_to_qhull": compare_with_qhull(verts, snap.edges())["equal_with_corners"],
    "original_code_gives_same_edges": mine == orig32,
}
print("toy", corr["toy"])

# 20 random sets of 2000 points, with the float build (as in the repository) and the double build.
corr["random_sets"] = {}
for binary, real in [("trace_driver", "float"), ("trace_driver_double", "double")]:
    agree = with_illegal = illegal = 0
    for seed in range(20):
        rng = np.random.default_rng(1000 + seed)
        v, s = run_final([tuple(p) for p in rng.random((2000, 2))], binary)
        agree += compare_with_qhull(v, s.edges())["equal_with_corners"]
        bad = illegal_edges(v, triangles(v, s))
        with_illegal += bad > 0
        illegal += bad
    corr["random_sets"][real] = {"sets": 20, "points_per_set": 2000, "equal_to_qhull": int(agree),
                                 "sets_with_illegal_edges_exact": int(with_illegal),
                                 "illegal_edges_total_exact": int(illegal)}
    print("random sets", real, corr["random_sets"][real])

# Every insertion tests 3 link edges (4 if the point fell on an edge) plus 2 per flip.
tot = bad = 0
for seed in range(6):
    rng = np.random.default_rng(100 + seed)
    arr, _ = run_stats([tuple(p) for p in rng.random((5000, 2))])
    nd = arr[arr[:, 1] == 0]
    tot += len(nd)
    bad += int(np.sum(nd[:, 4] != 3 + nd[:, 2] + 2 * nd[:, 5]))
corr["tests_equal_3_plus_2_flips"] = {"insertions": tot, "exceptions": bad}
print("identity", corr["tests_equal_3_plus_2_flips"])
json.dump(corr, open(RESULTS / "correctness.json", "w"), indent=1)
summary["correctness"] = corr

# ---------------------------------------------------------------- 2. cost per insertion vs n
rng = np.random.default_rng(2026)
rows = []
for n in [100, 300, 1000, 3000, 10000, 30000]:
    for seed in range(4 if n <= 3000 else 2):
        P = rng.random((n, 2))
        arr, ms = run_stats([tuple(p) for p in P])
        rows.append(dict(n=n, run=seed, locate_steps=round(arr[:, 3].mean(), 4),
                         incircle_tests=round(arr[:, 4].mean(), 4), flips=round(arr[:, 5].mean(), 4),
                         max_flips=int(arr[:, 5].max()), time_ms=round(ms, 3),
                         us_per_insertion=round(1000 * ms / n, 3)))
        print(rows[-1])
write_csv("cost_per_insertion.csv", rows)
agg = []
for n in sorted({r["n"] for r in rows}):
    rs = [r for r in rows if r["n"] == n]
    m = lambda k: round(float(np.mean([r[k] for r in rs])), 4)
    agg.append(dict(n=n, runs=len(rs), locate_steps=m("locate_steps"), locate_over_sqrt_n=round(m("locate_steps") / n ** 0.5, 4),
                    incircle_tests=m("incircle_tests"), flips=m("flips"), us_per_insertion=m("us_per_insertion")))
write_csv("cost_per_insertion_mean.csv", agg)
summary["cost"] = agg


# ---------------------------------------------------------------- 3. insertion order (n = 10000)
def hilbert_index(x, y, order=16):
    n = 1 << order
    xi = np.clip((x * (n - 1)).astype(np.int64), 0, n - 1)
    yi = np.clip((y * (n - 1)).astype(np.int64), 0, n - 1)
    d = np.zeros_like(xi)
    s = n >> 1
    while s > 0:
        rx = ((xi & s) > 0).astype(np.int64)
        ry = ((yi & s) > 0).astype(np.int64)
        d += s * s * ((3 * rx) ^ ry)
        m = ry == 0
        flip = m & (rx == 1)
        xi = np.where(flip, s - 1 - xi, xi)
        yi = np.where(flip, s - 1 - yi, yi)
        xi, yi = np.where(m, yi, xi), np.where(m, xi, yi)
        s >>= 1
    return d


n = 10000
P = rng.random((n, 2))
rows = []
for name, perm in {"random": np.arange(n), "sorted by x": np.argsort(P[:, 0]),
                   "Hilbert curve": np.argsort(hilbert_index(P[:, 0], P[:, 1]))}.items():
    arr, ms = run_stats([tuple(p) for p in P[perm]])
    rows.append(dict(order=name, n=n, locate_steps=round(arr[:, 3].mean(), 4),
                     incircle_tests=round(arr[:, 4].mean(), 4), flips=round(arr[:, 5].mean(), 4),
                     max_flips=int(arr[:, 5].max()), time_ms=round(ms, 3)))
    print(rows[-1])
write_csv("insertion_order.csv", rows)
summary["order"] = rows

# ---------------------------------------------------------------- 4. size of the enclosing triangle
random.seed(1)
P300 = [(random.random(), random.random()) for _ in range(300)]
rows = []
for s in [1, 2, 5, 10, 100]:
    bb = [(0.5 + s * (x - 0.5), 0.5 + s * (y - 0.5)) for x, y in CORNERS]
    for binary, real in [("trace_driver", "float"), ("trace_driver_double", "double")]:
        v, sn = run_final(P300, binary, bbox=bb)
        c = compare_with_qhull(v, sn.edges())
        ids = [i for i in sorted(v) if i >= 3]
        hull = {tuple(sorted((ids[a], ids[b]))) for a, b in ConvexHull(np.array([v[i] for i in ids])).simplices}
        rows.append(dict(scale=s, real=real, missing_delaunay_edges=len(c["missing"]),
                         missing_that_are_hull_edges=sum(e in hull for e in c["missing"]),
                         extra_edges=len(c["extra"]), valid_triangulation_of_all_vertices=c["equal_with_corners"]))
        print(rows[-1])
write_csv("enclosing_triangle.csv", rows)
summary["enclosing"] = rows


# ---------------------------------------------------------------- 5. a bad input: Θ(n) flips per insertion
def bad_input(n, rng):
    """Half the points on a convex arc, then points coming in from the right towards it."""
    m = n // 2
    y = rng.uniform(0.1, 0.9, m)
    left = [(0.1 + 0.25 * (0.16 - (v - 0.5) ** 2), v) for v in y]
    right = [(x, 0.5 + rng.uniform(-0.003, 0.003)) for x in np.linspace(0.95, 0.7, n - m)]
    return left + right


rows = []
for n in [100, 200, 400, 800, 1600, 3200]:
    r = np.random.default_rng(5 + n)
    pts = bad_input(n, r)
    a, _ = run_stats(pts, "trace_driver_double")
    u, _ = run_stats([tuple(p) for p in np.random.default_rng(n).random((n, 2))], "trace_driver_double")
    row = dict(n=n, total_flips_bad_input=int(a[:, 5].sum()), max_flips_one_insertion=int(a[:, 5].max()),
               total_flips_random_input=int(u[:, 5].sum()))
    if n <= 1600:
        b, _ = run_stats(pts, "trace_driver", timeout=20)
        row["float_build_finished"] = b is not None
    else:
        row["float_build_finished"] = ""
    rows.append(row)
    print(row)
write_csv("bad_input.csv", rows)
summary["bad_input"] = rows

# ---------------------------------------------------------------- 6. a wrong InCircle sign in float
pts = [tuple(map(float, l.split())) for l in open(HERE / "inputs" / "two_vertical_lines_250.txt")]
ev = run_trace(pts)
V = {e["v"]: (e["x"], e["y"]) for e in ev if e["t"] == "vertex"}
case, cur = None, None
for e in ev:
    if e["t"] == "insert":
        cur = e
    if e["t"] == "test" and e["right"]:
        X = (cur["x"], cur["y"])
        exact = incircle_exact(V[e["a"]], V[e["d"]], V[e["b"]], X)
        if (exact > 0) != bool(e["inc"]):
            case = {"insertion": cur["k"] + 1, "new_point": X, "a": V[e["a"]], "b": V[e["b"]], "d": V[e["d"]],
                    "float_incircle_value": e["val"], "exact_incircle_value": float(exact),
                    "float_says_inside": bool(e["inc"]), "exactly_inside": exact > 0}
            break
json.dump(case, open(RESULTS / "float_failure.json", "w"), indent=1)
print("float failure", case)
summary["float_failure"] = case

json.dump(summary, open(RESULTS / "summary.json", "w"), indent=1)
print("done")
