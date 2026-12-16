// Driver for the UNMODIFIED Graphics Gems IV code (gemsiv/delaunay/quadedge.C).
// It inserts the points read from a file and captures the segments that the
// original Subdivision::Draw() emits through the IRIS GL calls bgnline/v2d/endline,
// so we can read the final triangulation without touching the original source.
//
// Input file: optional first line "B ax ay bx by cx cy" (bounding triangle),
// then one point "x y" per line. Output: one segment "x1 y1 x2 y2" per line.

#include <cstdio>
#include <cstring>
#include <vector>
#include "quadedge.h"

static std::vector<float> coords;

// The original code calls v2d((double*)&a) with a Point2d made of two floats,
// so the pointer really points at two floats.
extern "C" void bgnline() {}
extern "C" void endline() {}
extern "C" void v2d(double* d) {
    float* f = reinterpret_cast<float*>(d);
    coords.push_back(f[0]);
    coords.push_back(f[1]);
}

int main(int argc, char** argv) {
    if (argc < 2) { fprintf(stderr, "usage: %s points.txt\n", argv[0]); return 1; }
    FILE* in = fopen(argv[1], "r");
    if (!in) { perror("fopen"); return 1; }
    float b[6] = {-1, -1, 2, -1, 0.5f, 3};   // same triangle as test.C
    std::vector<Point2d> pts;
    char line[256];
    while (fgets(line, sizeof line, in)) {
        if (line[0] == 'B') { sscanf(line + 1, "%f %f %f %f %f %f", b, b+1, b+2, b+3, b+4, b+5); continue; }
        float x, y;
        if (sscanf(line, "%f %f", &x, &y) == 2) pts.push_back(Point2d(x, y));
    }
    fclose(in);
    Subdivision mesh(Point2d(b[0], b[1]), Point2d(b[2], b[3]), Point2d(b[4], b[5]));
    for (auto& p : pts) mesh.InsertSite(p);
    mesh.Draw();
    for (size_t i = 0; i + 3 < coords.size(); i += 4)
        printf("%.9g %.9g %.9g %.9g\n", coords[i], coords[i+1], coords[i+2], coords[i+3]);
    return 0;
}
