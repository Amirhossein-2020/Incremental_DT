// [TRACE] Implementation of the read-only observer.
#include "tracer.h"

// Predicates defined (with external linkage) in quadedge.C.
int RightOf(const Point2d& x, Edge* e);
int InCircle(const Point2d& a, const Point2d& b, const Point2d& c, const Point2d& d);
int OnEdge(const Point2d& x, Edge* e);

int Tracer::mode = 0;
FILE* Tracer::out = stdout;
Subdivision* Tracer::sub = nullptr;
std::unordered_map<const QuadEdge*, int> Tracer::qid;
std::vector<QuadEdge*> Tracer::live;
std::unordered_map<const Point2d*, int> Tracer::vid;
int Tracer::insertIndex = -1;
InsertStats Tracer::cur;
std::vector<InsertStats> Tracer::stats;

static std::vector<Point2d> vcoord;

int Tracer::id(Edge* e) {
    auto it = qid.find(e->Qedge());
    return it == qid.end() ? -1 : it->second * 4 + e->num;
}

int Tracer::v(const Point2d* p) {
    if (!p) return -1;
    auto it = vid.find(p);
    return it == vid.end() ? -1 : it->second;
}

// Same formula as InCircle(), but returning the value instead of its sign.
static double inCircleValue(const Point2d& a, const Point2d& b, const Point2d& c, const Point2d& d) {
    auto tri = [](const Point2d& p, const Point2d& q, const Point2d& r) -> Real {
        return (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x);
    };
    Real val = (a.x*a.x + a.y*a.y) * tri(b, c, d) -
               (b.x*b.x + b.y*b.y) * tri(a, c, d) +
               (c.x*c.x + c.y*c.y) * tri(a, b, d) -
               (d.x*d.x + d.y*d.y) * tri(a, b, c);
    return val;
}

void Tracer::snapshot() {
    if (mode != 2) return;
    fprintf(out, "{\"t\":\"snap\",\"s\":%d,\"q\":[", sub ? id(sub->startingEdge) : -1);
    bool first = true;
    for (size_t i = 0; i < live.size(); i++) {
        QuadEdge* q = live[i];
        if (!q) continue;
        fprintf(out, "%s[%zu,%d,%d,%d,%d,%d,%d]", first ? "" : ",", i,
                id(q->e[0].next), id(q->e[1].next), id(q->e[2].next), id(q->e[3].next),
                v(q->e[0].data), v(q->e[2].data));
        first = false;
    }
    fprintf(out, "]}\n");
}

void Tracer::newQuad(QuadEdge* q) {
    int i = (int)live.size();
    live.push_back(q);
    qid[q] = i;
}

void Tracer::del(Edge* e) {
    if (mode == 2)
        fprintf(out, "{\"t\":\"delete\",\"e\":%d,\"a\":%d,\"b\":%d}\n", id(e), v(e->Org()), v(e->Dest()));
    int i = qid[e->Qedge()];
    live[i] = nullptr;
    qid.erase(e->Qedge());
}

void Tracer::vertex(Point2d* p) {
    int i = (int)vcoord.size();
    vid[p] = i;
    vcoord.push_back(*p);
    if (mode == 2)
        fprintf(out, "{\"t\":\"vertex\",\"v\":%d,\"x\":%.17g,\"y\":%.17g}\n", i, p->x, p->y);
}

void Tracer::init(Subdivision* s) {
    sub = s;
    if (mode == 2) { fprintf(out, "{\"t\":\"init\"}\n"); snapshot(); }
}

void Tracer::connect(Edge* e) {
    cur.spokes++;
    if (mode == 2) {
        fprintf(out, "{\"t\":\"spoke\",\"e\":%d,\"a\":%d,\"b\":%d}\n", id(e), v(e->Org()), v(e->Dest()));
        snapshot();
    }
}

void Tracer::firstSpoke(Edge* e) { connect(e); }

static int swapFrom[2];
void Tracer::swapBegin(Edge* e) {
    swapFrom[0] = v(e->Org());
    swapFrom[1] = v(e->Dest());
}

void Tracer::swapEnd(Edge* e) {
    cur.flips++;
    if (mode == 2) {
        fprintf(out, "{\"t\":\"swap\",\"e\":%d,\"from\":[%d,%d],\"to\":[%d,%d]}\n",
                id(e), swapFrom[0], swapFrom[1], v(e->Org()), v(e->Dest()));
        snapshot();
    }
}

void Tracer::locateStep(const Point2d& x, Edge* e) {
    cur.locSteps++;
    if (mode != 2) return;
    const char* rule;
    if (x == e->Org2d() || x == e->Dest2d()) rule = "hit";
    else if (RightOf(x, e))                  rule = "sym";
    else if (!RightOf(x, e->Onext()))        rule = "onext";
    else if (!RightOf(x, e->Dprev()))        rule = "dprev";
    else                                     rule = "stop";
    fprintf(out, "{\"t\":\"loc\",\"e\":%d,\"a\":%d,\"b\":%d,\"rule\":\"%s\"}\n",
            id(e), v(e->Org()), v(e->Dest()), rule);
}

void Tracer::insertBegin(Subdivision* s, const Point2d& x) {
    sub = s;
    insertIndex++;
    cur = InsertStats{insertIndex, 0, 0, 0, 0, 0, 0};
    if (mode == 2)
        fprintf(out, "{\"t\":\"insert\",\"k\":%d,\"x\":%.17g,\"y\":%.17g,\"s\":%d}\n",
                insertIndex, x.x, x.y, id(s->startingEdge));
}

void Tracer::located(const Point2d& x, Edge* e) {
    const char* kind;
    if ((x == e->Org2d()) || (x == e->Dest2d())) { kind = "dup"; cur.dup = 1; }
    else if (OnEdge(x, e))                        { kind = "onedge"; cur.onEdge = 1; }
    else                                          kind = "face";
    if (mode == 2)
        fprintf(out, "{\"t\":\"located\",\"e\":%d,\"a\":%d,\"b\":%d,\"c\":%d,\"kind\":\"%s\"}\n",
                id(e), v(e->Org()), v(e->Dest()), v(e->Lnext()->Dest()), kind);
}

void Tracer::test(Edge* e, Edge* t, const Point2d& x) {
    cur.tests++;
    if (mode != 2) return;
    int right = RightOf(t->Dest2d(), e);
    int inc = right ? InCircle(e->Org2d(), t->Dest2d(), e->Dest2d(), x) : 0;
    double val = right ? inCircleValue(e->Org2d(), t->Dest2d(), e->Dest2d(), x) : 0.0;
    fprintf(out, "{\"t\":\"test\",\"e\":%d,\"a\":%d,\"b\":%d,\"d\":%d,\"right\":%d,\"inc\":%d,\"val\":%.17g}\n",
            id(e), v(e->Org()), v(e->Dest()), v(t->Dest()), right, inc, val);
}

void Tracer::insertEnd(Subdivision* s) {
    stats.push_back(cur);
    if (mode == 2) {
        fprintf(out, "{\"t\":\"end\",\"k\":%d,\"dup\":%d,\"onedge\":%d,\"loc\":%d,\"tests\":%d,\"flips\":%d}\n",
                cur.index, cur.dup, cur.onEdge, cur.locSteps, cur.tests, cur.flips);
        snapshot();
    }
}

void Tracer::dumpFinal() {
    int saved = mode;
    mode = 2;
    for (size_t i = 0; i < vcoord.size(); i++)
        fprintf(out, "{\"t\":\"vertex\",\"v\":%zu,\"x\":%.17g,\"y\":%.17g}\n", i, vcoord[i].x, vcoord[i].y);
    snapshot();
    mode = saved;
}
