# Incremental Delaunay Triangulation

Students' lesson for **Network Algorithms** (Prof. Tiziana Calamoneri, Sapienza University of Rome, A.Y. 2026/27), by Amirhossein Khishvand.

The paper: **Dani Lischinski, "Incremental Delaunay Triangulation", in *Graphics Gems IV*, Academic Press, 1994**. It builds the Delaunay triangulation of a set of points by inserting them one at a time (locate, connect, flip), on top of Guibas and Stolfi's quad-edge data structure, and it comes with complete C++ code. That code is built on the pseudocode of L. Guibas and J. Stolfi, "Primitives for the manipulation of general subdivisions and the computation of Voronoi diagrams", *ACM Transactions on Graphics* 4(2), 1985.

This repository contains:

- **the presentation**, with animations that run the paper's algorithm live: [open the slides](https://amirhossein-2020.github.io/Incremental_DT/) (or open `docs/index.html` in a browser; a still PDF version is in `docs/slides.pdf`);
- **the paper's original C++ code**, unchanged, and a small program to run it;
- **experiments** on that code, with the scripts that produce every number and chart shown in the presentation.

## Contents

```
docs/                     the presentation (self-contained HTML, works offline) and a PDF copy
original/                 Lischinski's code exactly as in the Graphics Gems repository
  gemsiv/delaunay/          geom2d.h, quadedge.h, quadedge.C (the algorithm), test.C (SGI demo)
  fakeirisgl.h, .c          stubs for the old SGI graphics library, from the same repository
  LICENSE.md                the Graphics Gems license
run/main.cpp              runs the original code on your points and prints the edges
experiments/
  instrumented/             copy of the code with read-only counters (lines marked [TRACE])
  drivers/                  command-line drivers for the original and the instrumented code
  build.sh                  builds everything into experiments/bin
  run_experiments.py        re-runs all experiments and writes results/
  make_figures.py           draws results/figures/ from the CSV files
  inputs/                   fixed input files used by the experiments
results/                  CSV/JSON results and the charts (SVG)
```

## Run the paper's code

You need a C++ compiler (`g++` or `clang++`). From the repository root:

```sh
g++ -std=c++17 -I original/gemsiv/delaunay -x c++ original/gemsiv/delaunay/quadedge.C run/main.cpp -o delaunay
./delaunay                          # the toy example used in the presentation
./delaunay run/points_example.txt   # your own points: one "x y" per line, inside the unit square
```

It prints every edge of the triangulation, including the edges to the three corners of the enclosing triangle (−1,−1), (2,−1), (0.5,3), the same triangle as the paper's `test.C`. The `-x c++` flag tells the compiler that the `.C` files are C++ (some compilers on Windows would treat them as C).

`run/main.cpp` replaces the paper's `test.C`, which is an interactive program for SGI workstations and does nothing useful on other systems. It does not change the algorithm: it inserts the points with `Subdivision::InsertSite` and collects the edges that the original `Subdivision::Draw` emits.

No compiler at hand? Open this repository in a GitHub Codespace (green **Code** button → **Codespaces**): `g++` is already installed there.

## Reproduce the experiments

```sh
sh experiments/build.sh                    # builds 3 programs into experiments/bin
python3 experiments/run_experiments.py     # about one minute; writes results/*.csv and *.json
python3 experiments/make_figures.py        # redraws results/figures/*.svg
```

Python 3 with `numpy`, `scipy` (for the comparison with Qhull) and `matplotlib`. Times in the CSV files depend on the machine; the counts do not.

The counters come from `experiments/instrumented/`, a copy of `quadedge.C` and `quadedge.h` where the only additions are read-only hooks marked `[TRACE]` (`diff` it against `original/` to check). The build script also compiles the same copy with `typedef double Real;` to compare the two precisions.

## Results

| What | Result | File |
|---|---|---|
| Toy example (11 points) | 23 triangles, identical to Qhull; exact check of every circle: 0 violations; the unmodified code gives the same edges | `correctness.json` |
| 30,000 random insertions | every insertion tests exactly 3 + 2 × (flips) edges: 0 exceptions | `correctness.json` |
| 20 sets × 2,000 random points, `double` | 20 / 20 exactly Delaunay (exact rational check of every edge), identical to Qhull | `correctness.json` |
| same sets, `float` (as in the repository) | 10 / 20 sets contain non-Delaunay edges (13 edges in total) | `correctness.json` |
| Cost per insertion, uniform random points | walk ≈ 0.84 √n triangles; ≈ 9.0 tests and ≈ 3.0 flips per point at every n up to 30,000 | `cost_per_insertion*.csv` |
| Insertion order (n = 10,000) | random: walk 84.5, flips 3.0 · sorted by x: walk 30.1, flips 5.8 · Hilbert curve: walk 3.3, flips 4.2 | `insertion_order.csv` |
| Size of the enclosing triangle (300 points) | paper's triangle: 7 Delaunay edges near the hull missing · 2×: 4 · 5×: 1 · 10×: 0 | `enclosing_triangle.csv` |
| Adversarial input (half the points on a convex arc, the rest arriving from the right) | up to 1,573 flips for a single point at n = 3,200; the `float` build does not finish for n ≥ 400 | `bad_input.csv` |
| A wrong sign in `float` | on 250 points on two vertical lines, insertion 121 gets the circle test wrong (float value +2.3·10⁻¹⁰, exact value −4.6·10⁻¹⁰) | `float_failure.json` |

![Cost of one insertion](results/figures/cost_per_insertion.svg)

![Insertion order](results/figures/insertion_order.svg)

![Enclosing triangle](results/figures/enclosing_triangle.svg)

![What the adversarial input looks like](results/figures/adversarial_input.svg)

![Adversarial input: total flips](results/figures/bad_input.svg)

## Notes on the original code

- The files in `original/` are byte-for-byte those of the Graphics Gems repository ([erich666/GraphicsGems](https://github.com/erich666/GraphicsGems), commit `bc3bc54`, folder `gemsiv/delaunay`).
- The code printed in 1994 used `typedef double Real;`. The repository changed it to `float` in 2016 (commit `240e906`, "Fix all warnings in VS 2015"). The experiments above show why that matters: the circle test needs more precision than `float` offers.
- The three corners of the enclosing triangle are real points, so they must be far from the input; points outside the triangle are not supported.

## The presentation

`docs/index.html` is one self-contained file (fonts and charts included). Keys: **→**, **Space** or **PageDown** for the next step, **←** to go back, **F** for full screen, **R** to jump to the experimental results, a slide number then **Enter** to jump. On slide 5 you can click inside the triangle to insert your own points.

The animations use a line-by-line JavaScript port of `quadedge.C`, so they show exactly the steps of the paper's code.

## License

The code in `original/` is © its authors under the Graphics Gems license (see `original/LICENSE.md`): free to use, with credit appreciated. Everything else in this repository was written for this lesson.
