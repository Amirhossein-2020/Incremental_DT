// Driver for the instrumented copy of the code.
//   trace_driver trace  points.txt   -> full JSON-lines trace on stdout
//   trace_driver stats  points.txt   -> one CSV row per insertion on stdout
// Input format as in orig_driver.C ("B ..." bounding triangle line optional).
#include <chrono>
#include <cstdio>
#include <cstring>
#include <vector>
#include "quadedge.h"
#include "tracer.h"

extern "C" void bgnline() {}
extern "C" void endline() {}
extern "C" void v2d(double*) {}

int main(int argc, char** argv) {
    if (argc < 3) { fprintf(stderr, "usage: %s trace|stats points.txt\n", argv[0]); return 1; }
    bool finalOnly = strcmp(argv[1], "final") == 0;
    Tracer::mode = strcmp(argv[1], "trace") == 0 ? 2 : 1;
    FILE* in = fopen(argv[2], "r");
    if (!in) { perror("fopen"); return 1; }
    float b[6] = {-1, -1, 2, -1, 0.5f, 3};
    std::vector<Point2d> pts;
    char line[256];
    while (fgets(line, sizeof line, in)) {
        if (line[0] == 'B') { sscanf(line + 1, "%f %f %f %f %f %f", b, b+1, b+2, b+3, b+4, b+5); continue; }
        float x, y;
        if (sscanf(line, "%f %f", &x, &y) == 2) pts.push_back(Point2d(x, y));
    }
    fclose(in);

    Subdivision mesh(Point2d(b[0], b[1]), Point2d(b[2], b[3]), Point2d(b[4], b[5]));
    auto t0 = std::chrono::steady_clock::now();
    for (auto& p : pts) mesh.InsertSite(p);
    auto t1 = std::chrono::steady_clock::now();

    if (finalOnly) { Tracer::dumpFinal(); return 0; }
    if (Tracer::mode == 1) {
        printf("index,dup,onedge,loc,tests,flips,spokes\n");
        for (auto& s : Tracer::stats)
            printf("%d,%d,%d,%d,%d,%d,%d\n", s.index, s.dup, s.onEdge, s.locSteps, s.tests, s.flips, s.spokes);
        fprintf(stderr, "time_ms %.3f\n", std::chrono::duration<double, std::milli>(t1 - t0).count());
    }
    return 0;
}
