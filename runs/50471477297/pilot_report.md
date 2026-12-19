# Pilot report: C0 (single agent) vs C3 (depth-2 hierarchy)

| task | cond | seed | status | epochs | agents | max depth | epochs at depth 2 | edits | undo events | cross-agent undos | of which same epoch | churn lines | merge conflicts | passed by epoch | ANC | cost $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| agronholm__anyio__439951__41647f | C0 | 1 | solved | 2 | 2 | 0 | 0 | 26 | 11 | 1 | 0 | 58 | 0 | 1030,1032 | 0.99 | 0.12 |
| agronholm__anyio__439951__41647f | C0 | 2 | solved | 1 | 1 | 0 | 0 | 30 | 10 | 0 | 0 | 49 | 0 | 1032 | 1.00 | 0.07 |
| agronholm__anyio__439951__41647f | C3 | 1 | solved | 1 | 7 | 2 | 1 | 37 | 13 | 0 | 0 | 561 | 0 | 1032 | 1.00 | 0.09 |
| agronholm__anyio__439951__41647f | C3 | 2 | solved | 3 | 21 | 2 | 3 | 29 | 8 | 0 | 0 | 41 | 0 | 971,984,1032 | 0.50 | 0.30 |
| mkdocstrings__griffe__22a44a__9b98da | C0 | 1 | solved | 1 | 1 | 0 | 0 | 9 | 3 | 0 | 0 | 23 | 0 | 88 | 1.00 | 0.03 |
| mkdocstrings__griffe__22a44a__9b98da | C0 | 2 | solved | 1 | 1 | 0 | 0 | 10 | 2 | 0 | 0 | 16 | 0 | 88 | 1.00 | 0.03 |
| mkdocstrings__griffe__22a44a__9b98da | C3 | 1 | solved | 1 | 7 | 2 | 1 | 14 | 8 | 3 | 3 | 48 | 0 | 88 | 1.00 | 0.16 |
| mkdocstrings__griffe__22a44a__9b98da | C3 | 2 | solved | 1 | 7 | 2 | 1 | 11 | 4 | 0 | 0 | 26 | 0 | 88 | 1.00 | 0.09 |
| pydantic__pydantic-settings__e16290__0497ef | C0 | 1 | solved | 4 | 4 | 0 | 0 | 49 | 19 | 2 | 0 | 119 | 0 | 346,359,359,415 | 0.40 | 0.45 |
| pydantic__pydantic-settings__e16290__0497ef | C0 | 2 | solved | 5 | 5 | 0 | 0 | 54 | 21 | 4 | 0 | 67 | 0 | 346,359,359,359,415 | 0.37 | 0.60 |
| pydantic__pydantic-settings__e16290__0497ef | C3 | 1 | max_epochs | 8 | 56 | 2 | 8 | 61 | 38 | 21 | 2 | 185 | 0 | 339,342,341,351,358,357,359,359 | 0.15 | 0.97 |
| pydantic__pydantic-settings__e16290__0497ef | C3 | 2 | max_epochs | 8 | 56 | 2 | 8 | 35 | 9 | 5 | 0 | 111 | 1 | 338,341,340,345,344,349,359,359 | 0.10 | 0.94 |

## Check 1: do agents really nest to depth 2?

- C3 runs that reached depth 2 at least once: **6 / 6**
- Share of C3 epochs that reached depth 2: **100%**
- Verdict: **PASS**

## Check 2: are cross-agent undos frequent enough to measure (>= 20 per run)?

- C3: median 1.5, range 0-21 cross-agent undo events per run
- C0: median 0.5, range 0-4 cross-agent undo events per run
- Verdict: **UNDERPOWERED** - consider more epochs per run, larger test gaps, or pooling events across repos.

## Cost

- Total model spend: **$3.85** over 12 runs (mean $0.32 per run)
- C0: mean $0.22 per run, mean 2.3 epochs
- C3: mean $0.42 per run, mean 3.7 epochs

Undo relations (C3 only): {"self": 51, "sibling": 0, "lineage": 5, "cousin": 0, "cross_epoch": 24}
