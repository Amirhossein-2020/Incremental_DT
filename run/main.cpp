// Runs Lischinski's unmodified Delaunay code (quadedge.C) and prints the result.
// Usage:  ./delaunay            -> the toy example from the guide
//         ./delaunay points.txt -> your own points, one "x y" per line
#include <cstdio>
#include <vector>
#include "quadedge.h"

// Subdivision::Draw() hands every edge to these three IRIS GL calls.
// Instead of drawing, we collect the endpoints.
static std::vector<Real> pts;
extern "C" void bgnline() {}
extern "C" void endline() {}
extern "C" void v2d(double* d) {               // really points at a Point2d
    const Real* p = reinterpret_cast<const Real*>(d);
    pts.push_back(p[0]);
    pts.push_back(p[1]);
}

int main(int argc, char** argv) {
    std::vector<Point2d> input;
    if (argc > 1) {
        FILE* f = std::fopen(argv[1], "r");
        if (!f) { std::perror(argv[1]); return 1; }
        double x, y;
        while (std::fscanf(f, "%lf %lf", &x, &y) == 2) input.push_back(Point2d(x, y));
        std::fclose(f);
    } else {
        const double toy[][2] = {{0.25,0.6},{0.55,0.7},{0.85,0.25},{0.75,0.85},{0.2,0.75},{0.5,0.15},
                                 {0.15,0.1},{0.85,0.65},{0.1,0.5},{0.45,0.4},{0.325,0.125},{0.75,0.85}};
        for (auto& p : toy) input.push_back(Point2d(p[0], p[1]));
    }
    // Same enclosing triangle as the paper's test.C (it contains the unit square).
    Subdivision mesh(Point2d(-1, -1), Point2d(2, -1), Point2d(0.5, 3));
    for (auto& p : input) mesh.InsertSite(p);

    mesh.Draw();
    std::printf("%zu points inserted, %zu edges (including the enclosing triangle):\n",
                input.size(), pts.size() / 4);
    for (size_t i = 0; i + 3 < pts.size(); i += 4)
        std::printf("(%g, %g) -- (%g, %g)\n", pts[i], pts[i+1], pts[i+2], pts[i+3]);
    return 0;
}
