// [TRACE] Read-only observer for Lischinski's quad-edge Delaunay code.
// The hooks never change control flow or data; they only read the structure
// (through `friend struct Tracer`) and write a JSON-lines log or counters.
#pragma once
#include <cstdio>
#include <vector>
#include <unordered_map>
#include "quadedge.h"

struct InsertStats {
    int index;      // position in the input sequence
    int dup;        // 1 if the point was already present
    int onEdge;     // 1 if it fell on an existing edge
    int locSteps;   // iterations of the Locate() loop
    int tests;      // iterations of the flip loop (edges tested)
    int flips;      // calls to Swap()
    int spokes;     // edges created to connect the new site (3 or 4)
};

struct Tracer {
    static int mode;            // 0 = off, 1 = counters only, 2 = full JSON trace
    static FILE* out;
    static Subdivision* sub;
    static std::unordered_map<const QuadEdge*, int> qid;
    static std::vector<QuadEdge*> live;          // index = quad id, nullptr once deleted
    static std::unordered_map<const Point2d*, int> vid;
    static int insertIndex;
    static InsertStats cur;
    static std::vector<InsertStats> stats;

    static int  id(Edge* e);
    static int  v(const Point2d* p);
    static void snapshot();

    static void newQuad(QuadEdge* q);
    static void del(Edge* e);
    static void vertex(Point2d* p);
    static void init(Subdivision* s);
    static void connect(Edge* e);
    static void swapBegin(Edge* e);
    static void swapEnd(Edge* e);
    static void locateStep(const Point2d& x, Edge* e);
    static void insertBegin(Subdivision* s, const Point2d& x);
    static void located(const Point2d& x, Edge* e);
    static void firstSpoke(Edge* e);
    static void test(Edge* e, Edge* t, const Point2d& x);
    static void insertEnd(Subdivision* s);
    static void dumpFinal();   // vertices + final snapshot as JSON lines
};

#define TR_NEWQUAD(q)          Tracer::newQuad(q)
#define TR_DELETE(e)           Tracer::del(e)
#define TR_VERTEX(p)           Tracer::vertex(p)
#define TR_INIT(s)             Tracer::init(s)
#define TR_CONNECT(e)          Tracer::connect(e)
#define TR_SWAP_BEGIN(e)       Tracer::swapBegin(e)
#define TR_SWAP_END(e)         Tracer::swapEnd(e)
#define TR_LOCATE_STEP(x, e)   Tracer::locateStep(x, e)
#define TR_INSERT_BEGIN(s, x)  Tracer::insertBegin(s, x)
#define TR_LOCATED(x, e)       Tracer::located(x, e)
#define TR_FIRST_SPOKE(e)      Tracer::firstSpoke(e)
#define TR_TEST(e, t, x)       Tracer::test(e, t, x)
#define TR_INSERT_END(s)       Tracer::insertEnd(s)
