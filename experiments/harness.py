"""Helpers around the C++ programs built by build.sh: run them, parse their output, check results."""
import json
import subprocess
from fractions import Fraction
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
BIN = HERE / "bin"
WORK = HERE / "work"          # scratch input files (not committed)
WORK.mkdir(exist_ok=True)


def bad_input(n, rng):
    """Adversarial input: half the points on a convex arc, then points arriving from the right
    along a nearly horizontal line, each one closer to the arc than the previous one."""
    m = n // 2
    y = rng.uniform(0.1, 0.9, m)
    left = [(0.1 + 0.25 * (0.16 - (v - 0.5) ** 2), v) for v in y]
    right = [(x, 0.5 + rng.uniform(-0.003, 0.003)) for x in np.linspace(0.95, 0.7, n - m)]
    return left + right


def write_points(path, pts, bbox=None):
    """One "x y" per line; an optional first line "B ax ay bx by cx cy" sets the enclosing triangle."""
    with open(path, "w") as f:
        if bbox:
            f.write("B " + " ".join(f"{c:.9g}" for p in bbox for c in p) + "\n")
        for x, y in pts:
            f.write(f"{x:.9g} {y:.9g}\n")


def run_stats(pts, binary="trace_driver", timeout=None, bbox=None):
    """Per-insertion counters: columns index, dup, onedge, loc, tests, flips, spokes.
    Returns (array, milliseconds) or (None, None) if the run did not finish in time."""
    path = WORK / "stats_in.txt"
    write_points(path, pts, bbox)
    try:
        r = subprocess.run([str(BIN / binary), "stats", str(path)], capture_output=True,
                           text=True, check=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, None
    rows = r.stdout.strip().splitlines()[1:]
    arr = np.array([[int(v) for v in row.split(",")] for row in rows])
    return arr, float(r.stderr.split()[1])


def run_trace(pts, binary="trace_driver", bbox=None):
    """Full event trace (JSON lines) of every insertion."""
    path = WORK / "trace_in.txt"
    write_points(path, pts, bbox)
    out = subprocess.run([str(BIN / binary), "trace", str(path)], capture_output=True,
                         text=True, check=True).stdout
    return [json.loads(l) for l in out.splitlines() if l.strip()]


def run_final(pts, binary="trace_driver", bbox=None, timeout=120):
    """Vertices and final quad-edge structure after all insertions."""
    path = WORK / "final_in.txt"
    write_points(path, pts, bbox)
    out = subprocess.run([str(BIN / binary), "final", str(path)], capture_output=True,
                         text=True, check=True, timeout=timeout).stdout
    ev = [json.loads(l) for l in out.splitlines() if l.strip()]
    verts = {e["v"]: (e["x"], e["y"]) for e in ev if e["t"] == "vertex"}
    return verts, Snap([e for e in ev if e["t"] == "snap"][-1])


def run_original(pts, bbox=None):
    """Edges (as coordinate pairs) produced by the UNMODIFIED original code."""
    path = WORK / "orig_in.txt"
    write_points(path, pts, bbox)
    out = subprocess.run([str(BIN / "orig_driver"), str(path)], capture_output=True,
                         text=True, check=True).stdout
    segs = set()
    for line in out.splitlines():
        a = tuple(map(float, line.split()))
        segs.add(tuple(sorted([(a[0], a[1]), (a[2], a[3])])))
    return segs


class Snap:
    """A snapshot of the quad-edge structure, with the same edge algebra as quadedge.h."""

    def __init__(self, snap):
        self.next, self.data, self.quads = {}, {}, []
        for q, n0, n1, n2, n3, v0, v2 in snap["q"]:
            self.quads.append(q)
            for k, n in enumerate((n0, n1, n2, n3)):
                self.next[4 * q + k] = n
            self.data[4 * q], self.data[4 * q + 2] = v0, v2

    @staticmethod
    def rot(e): return (e // 4) * 4 + (e % 4 + 1) % 4
    @staticmethod
    def sym(e): return (e // 4) * 4 + (e % 4 + 2) % 4
    @staticmethod
    def inv_rot(e): return (e // 4) * 4 + (e % 4 + 3) % 4
    def onext(self, e): return self.next[e]
    def lnext(self, e): return self.rot(self.onext(self.inv_rot(e)))
    def org(self, e): return self.data[e]
    def dest(self, e): return self.data[self.sym(e)]

    def edges(self):
        return [(self.org(4 * q), self.dest(4 * q)) for q in self.quads]

    def faces(self):
        seen, faces = set(), []
        for q in self.quads:
            for e0 in (4 * q, 4 * q + 2):
                if e0 in seen:
                    continue
                cyc, e = [], e0
                while e not in seen:
                    seen.add(e)
                    cyc.append(self.org(e))
                    e = self.lnext(e)
                faces.append(cyc)
        return faces


def orient(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def orient_exact(a, b, c):
    F = Fraction
    return (F(b[0]) - F(a[0])) * (F(c[1]) - F(a[1])) - (F(b[1]) - F(a[1])) * (F(c[0]) - F(a[0]))


def incircle_exact(a, b, c, d):
    """Exact sign test: > 0 iff d is strictly inside the circle through a, b, c (counterclockwise)."""
    F = Fraction
    rows = [(F(p[0]) - F(d[0]), F(p[1]) - F(d[1])) for p in (a, b, c)]
    m = [(x, y, x * x + y * y) for x, y in rows]
    return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
            - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
            + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))


def triangles(verts, snap):
    """Bounded faces of the subdivision, as counterclockwise vertex triples."""
    return [f for f in snap.faces() if len(f) == 3 and orient(*[verts[i] for i in f]) > 0]


def illegal_edges(verts, tris):
    """Exact local Delaunay check: interior edges whose opposite vertex lies strictly inside
    the circumcircle of the triangle on the other side (no such edge <=> Delaunay)."""
    left = {}
    for t in tris:
        for k in range(3):
            left[(t[k], t[(k + 1) % 3])] = t[(k + 2) % 3]
    bad = 0
    for (a, b), c in left.items():
        if a < b and (b, a) in left and incircle_exact(verts[a], verts[b], verts[c], verts[left[(b, a)]]) > 0:
            bad += 1
    return bad


def empty_circle_violations(verts, tris):
    """Exact check of the empty-circle property (exact rational arithmetic)."""
    bad = 0
    for t in tris:
        a, b, c = (verts[i] for i in t)
        for j, p in verts.items():
            if j not in t and incircle_exact(a, b, c, p) > 0:
                bad += 1
    return bad


def compare_with_qhull(verts, edges, n_corners=3):
    """Compare the code's edges with Qhull (scipy) on (a) all vertices including the
    enclosing triangle's corners and (b) the input points alone."""
    from scipy.spatial import Delaunay
    def edge_set(ids):
        tri = Delaunay(np.array([verts[i] for i in ids], dtype=np.float64))
        s = set()
        for t in tri.simplices:
            for k in range(3):
                a, b = ids[t[k]], ids[t[(k + 1) % 3]]
                s.add((min(a, b), max(a, b)))
        return s
    ids = sorted(verts)
    full = edge_set(ids)
    inner = edge_set([i for i in ids if i >= n_corners])
    code = {(min(a, b), max(a, b)) for a, b in edges}
    code_inner = {e for e in code if e[0] >= n_corners and e[1] >= n_corners}
    return {"equal_with_corners": code == full,
            "missing": sorted(inner - code_inner),     # Delaunay edges of P the output lacks
            "extra": sorted(code_inner - inner)}       # output edges between points of P that are not Delaunay
