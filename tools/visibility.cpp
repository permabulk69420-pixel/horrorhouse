// Conservative static visibility. Every line from an expanded head cell to
// a batch must cross opaque masonry before we can drop that batch. If the
// bounds straddle an opening, retry with smaller clusters of actual triangles.
// This runs at bake time only. There are no physics rays on the headset.
#include <algorithm>
#include <vector>

namespace {
struct Box {
    float lo[3], hi[3];

    float span(int axis) const { return hi[axis] - lo[axis]; }
    float mid(int axis) const { return (hi[axis] + lo[axis]) * .5f; }
    void include(const Box &other) {
        for (int a = 0; a < 3; ++a) {
            lo[a] = std::min(lo[a], other.lo[a]);
            hi[a] = std::max(hi[a], other.hi[a]);
        }
    }
};

struct Node {
    Box bounds;
    int left = -1, right = -1;
};

using Tree = std::vector<Node>;


int build(Tree &tree, Box *begin, Box *end) {
    Box bounds = *begin;
    for (auto b = begin + 1; b < end; ++b) bounds.include(*b);
    int node = int(tree.size());
    tree.push_back({bounds});
    int a = bounds.span(0) > bounds.span(1) ? 0 : 1;
    if (bounds.span(2) > bounds.span(a)) a = 2;
    if (end - begin > 4 && bounds.span(a) > .38f) {
        Box *half = begin + (end - begin)/2;
        std::nth_element(begin, half, end, [a](const Box &x, const Box &y) {
            return x.mid(a) < y.mid(a);
        });
        int left = build(tree, begin, half);
        int right = build(tree, half, end);
        tree[node].left = left;
        tree[node].right = right;
    }
    return node;
}

// For a separating axis the extreme interpolation fractions occur at
// opposite ends of the two intervals. On the remaining axes it suffices
// to bound the projected rectangle at both fractions.
struct Panel {
    int axis;
    Box wall;
    // 0 misses, 1 overlaps, 2 completely blocks the ray bundle.
    int cover(const Box &eye, const Box &target) const {
        int a = axis;
        const Box *p = &eye, *q = &target;
        if (p->lo[a] > q->lo[a]) std::swap(p, q);
        float plane = wall.lo[a];
        if (plane <= p->hi[a] || plane >= q->lo[a]) return 0;
        float near = (plane - p->hi[a]) / (q->hi[a] - p->hi[a]);
        float far  = (plane - p->lo[a]) / (q->lo[a] - p->lo[a]);
        int result = 2;
        for (int k : {(a+1)%3, (a+2)%3}) {
            float l = q->lo[k] - p->lo[k], h = q->hi[k] - p->hi[k];
            float low = p->lo[k] + std::min(near*l, far*l);
            float high = p->hi[k] + std::max(near*h, far*h);
            if (high < wall.lo[k] || low > wall.hi[k]) return 0;
            if (low < wall.lo[k] || high > wall.hi[k]) result = 1;
        }
        return result;
    }
};

// Near a junction different portions of the view may be hidden by different
// walls. Split only ambiguous bundles. Exhausting the budget means visible.
struct Candidates {
    const Panel *list[48];
    int count = 0;
    bool blocked(Box eye, Box target, int &budget) const {
        if (--budget < 0) return false;
        Candidates next;
        for (int j=0; j<count; ++j) {
            int c = list[j]->cover(eye, target);
            if (c == 2) return true;
            if (c == 1) next.list[next.count++] = list[j];
        }
        if (next.count < 2) return false;
        Box *box = &eye;
        int a = 0;
        for (Box *b : {&eye, &target})
            for (int k=0; k<3; ++k)
                if (b->span(k) > box->span(a)) { box = b; a = k; }
        if (box->span(a) < .11f) return false;
        float mid = box->mid(a), high = box->hi[a];
        box->hi[a] = mid;
        if (!next.blocked(eye, target, budget)) return false;
        box->hi[a] = high; box->lo[a] = mid;
        return next.blocked(eye, target, budget);
    }
};

bool hidden(const Box &eye, const Tree &tree, int i, const std::vector<Panel> &panels) {
    const Node &node = tree[i];
    Candidates candidates;
    for (const auto &p : panels) {
        int c = p.cover(eye, node.bounds);
        if (c == 2) return true;
        if (c == 1 && node.left < 0 && candidates.count < 48)
            candidates.list[candidates.count++] = &p;
    }
    if (node.left < 0) {
        int budget = 96;
        return candidates.count >= 2 && candidates.blocked(eye, node.bounds, budget);
    }
    return hidden(eye, tree, node.left, panels) && hidden(eye, tree, node.right, panels);
}
} // namespace

extern "C" void visibility(Box *panels, int panel_count, Box *cells, int cell_count,
                           Box *bounds, int *offsets, int batches, unsigned char *out) {
    std::vector<Panel> walls;
    for (int i = 0; i < panel_count; ++i) {
        for (int a = 0; a < 3; ++a)
            if (panels[i].span(a) == 0) walls.push_back({a, panels[i]});
    }
    #pragma omp parallel for schedule(dynamic)
    for (int b = 0; b < batches; ++b) {
        Tree tree;
        build(tree, bounds + offsets[b], bounds + offsets[b+1]);
        for (int i = 0; i < cell_count; ++i)
            out[b * cell_count + i] = !hidden(cells[i], tree, 0, walls);
    }
}
