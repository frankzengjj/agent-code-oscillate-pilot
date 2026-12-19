# Pilot report: C0 (single agent) vs C3 (depth-2 hierarchy)

| task | cond | seed | status | epochs | agents | max depth | epochs at depth 2 | edits | undo events | cross-agent undos | of which same epoch | churn lines | merge conflicts | passed by epoch | ANC | cost $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| eliben__pycparser__262a41__febd20 | C0 | 1 | solved | 1 | 1 | 0 | 0 | 24 | 14 | 0 | 0 | 68 | 0 | 78 | 1.00 | 0.09 |
| eliben__pycparser__262a41__febd20 | C3 | 1 | solved | 2 | 14 | 2 | 2 | 39 | 37 | 8 | 2 | 650 | 1 | 0,78 | 0.00 | 0.18 |
| python-websockets__websockets__44ccee__b2f0a7 | C0 | 1 | solved | 1 | 1 | 0 | 0 | 9 | 6 | 0 | 0 | 40 | 0 | 1718 | 1.00 | 0.04 |
| python-websockets__websockets__44ccee__b2f0a7 | C3 | 1 | solved | 1 | 7 | 2 | 1 | 14 | 6 | 0 | 0 | 50 | 0 | 1718 | 1.00 | 0.15 |
| rthalley__dnspython__f699f9__afdfbc | C0 | 1 | solved | 1 | 1 | 0 | 0 | 7 | 4 | 0 | 0 | 47 | 0 | 570 | 1.00 | 0.04 |
| rthalley__dnspython__f699f9__afdfbc | C3 | 1 | solved | 1 | 7 | 2 | 1 | 13 | 7 | 1 | 1 | 58 | 1 | 570 | 1.00 | 0.15 |

## Check 1: do agents really nest to depth 2?

- C3 runs that reached depth 2 at least once: **3 / 3**
- Share of C3 epochs that reached depth 2: **100%**
- Verdict: **PASS**

## Check 2: are cross-agent undos frequent enough to measure (>= 20 per run)?

- C3: median 1, range 0-8 cross-agent undo events per run
- C0: median 0, range 0-0 cross-agent undo events per run
- Verdict: **UNDERPOWERED** - consider more epochs per run, larger test gaps, or pooling events across repos.

## Cost

- Total model spend: **$0.63** over 6 runs (mean $0.11 per run)
- C0: mean $0.05 per run, mean 1.0 epochs
- C3: mean $0.16 per run, mean 1.3 epochs

Undo relations (C3 only): {"self": 41, "sibling": 1, "lineage": 1, "cousin": 1, "cross_epoch": 6}
