# Pilot report: C0 (single agent) vs C3 (depth-2 hierarchy)

| task | cond | seed | status | epochs | agents | max depth | epochs at depth 2 | edits | undo events | cross-agent undos | of which same epoch | churn lines | merge conflicts | stages solved | passed by epoch | ANC | cost $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | solved | 5 | 5 | 0 | 0 | 34 | 10 | 3 | 0 | 60 | 0 | 6/6 | 841,889,928,923,942 | 1.00 | 0.17 |
| aio-libs__yarl__576b5e__857930 | C0 | 2 | solved | 5 | 5 | 0 | 0 | 47 | 9 | 2 | 0 | 49 | 0 | 6/6 | 841,889,928,923,942 | 1.00 | 0.19 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | solved | 6 | 42 | 2 | 6 | 55 | 15 | 6 | 3 | 109 | 1 | 6/6 | 841,0,889,928,923,942 | 0.67 | 0.60 |
| aio-libs__yarl__576b5e__857930 | C3 | 2 | solved | 5 | 35 | 2 | 5 | 66 | 10 | 4 | 2 | 94 | 4 | 6/6 | 841,889,928,923,942 | 1.00 | 0.46 |
| mayitzin__ahrs__503d4e__c83bd1 | C0 | 1 | solved | 8 | 8 | 0 | 0 | 57 | 22 | 0 | 0 | 440 | 0 | 6/6 | 172,196,212,228,238,243,251,254 | 0.84 | 0.83 |
| mayitzin__ahrs__503d4e__c83bd1 | C0 | 2 | solved | 7 | 7 | 0 | 0 | 51 | 17 | 1 | 0 | 435 | 0 | 6/6 | 172,196,212,228,242,243,254 | 0.97 | 0.85 |
| mayitzin__ahrs__503d4e__c83bd1 | C3 | 1 | solved | 7 | 49 | 2 | 7 | 71 | 29 | 6 | 4 | 496 | 3 | 6/6 | 172,196,212,228,243,251,254 | 0.96 | 1.01 |
| mayitzin__ahrs__503d4e__c83bd1 | C3 | 2 | solved | 8 | 56 | 2 | 8 | 93 | 38 | 11 | 6 | 473 | 1 | 6/6 | 172,196,212,228,242,243,251,254 | 0.94 | 1.00 |
| virtuslab__git-machete__fe48b5__a76edb | C0 | 1 | solved | 7 | 7 | 0 | 0 | 128 | 64 | 25 | 0 | 167 | 0 | 6/6 | 280,258,290,293,300,306,306 | 0.87 | 0.91 |
| virtuslab__git-machete__fe48b5__a76edb | C0 | 2 | solved | 10 | 10 | 0 | 0 | 143 | 82 | 37 | 0 | 138 | 0 | 6/6 | 280,288,290,288,293,288,300,304,306,306 | 0.87 | 1.02 |
| virtuslab__git-machete__fe48b5__a76edb | C3 | 1 | solved | 23 | 161 | 2 | 23 | 177 | 62 | 33 | 3 | 902 | 4 | 5/6 | 277,280,256,258,286,290,282,293,291,291,291,244,244,244,244,248,300,300,302,302,302,306,306 | 0.55 | 2.89 |
| virtuslab__git-machete__fe48b5__a76edb | C3 | 2 | solved | 22 | 154 | 2 | 22 | 208 | 68 | 28 | 3 | 178 | 5 | 4/6 | 273,280,289,290,276,276,284,284,287,291,243,244,244,296,298,298,303,303,304,306,298,306 | 0.62 | 2.41 |

## Check 1: do agents really nest to depth 2?

- C3 runs that reached depth 2 at least once: **6 / 6**
- Share of C3 epochs that reached depth 2: **100%**
- Verdict: **PASS**

## Check 2: are cross-agent undos frequent enough to measure (>= 20 per run)?

- C3: median 8.5, range 4-33 cross-agent undo events per run
- C0: median 2.5, range 0-37 cross-agent undo events per run
- Verdict: **UNDERPOWERED** - consider more epochs per run, larger test gaps, or pooling events across repos.

## Cost

- Total model spend: **$12.35** over 12 runs (mean $1.03 per run)
- C0: mean $0.66 per run, mean 7.0 epochs
- C3: mean $1.40 per run, mean 11.8 epochs

Undo relations (C3 only): {"self": 134, "sibling": 3, "lineage": 16, "cousin": 2, "cross_epoch": 67}
