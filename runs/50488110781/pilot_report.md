# Pilot report: C0 (single agent) vs C3 (depth-2 hierarchy)

| task | cond | seed | status | epochs | agents | max depth | epochs at depth 2 | edits | undo events | cross-agent undos | of which same epoch | churn lines | merge conflicts | stages solved | passed by epoch | ANC | cost $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | solved | 12 | 12 | 0 | 0 | 58 | 17 | 9 | 0 | 84 | 0 | 30/30 | 823,879,880,887,889,912,923,932,908,909,923,942 | 1.00 | 0.26 |
| aio-libs__yarl__576b5e__857930 | C0 | 2 | solved | 12 | 12 | 0 | 0 | 75 | 25 | 14 | 0 | 117 | 0 | 30/30 | 823,879,880,889,912,923,928,932,908,909,923,942 | 1.00 | 0.22 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | solved | 10 | 70 | 2 | 10 | 75 | 21 | 13 | 3 | 124 | 2 | 30/30 | 823,879,880,889,912,923,908,909,923,942 | 1.00 | 0.86 |
| aio-libs__yarl__576b5e__857930 | C3 | 2 | solved | 11 | 77 | 2 | 11 | 71 | 22 | 11 | 4 | 118 | 3 | 30/30 | 823,879,880,889,912,923,932,908,909,923,942 | 1.00 | 1.04 |
| mayitzin__ahrs__503d4e__c83bd1 | C0 | 1 | solved | 20 | 20 | 0 | 0 | 84 | 31 | 7 | 0 | 500 | 0 | 30/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,233,239,242,243,244,250,254 | 1.00 | 0.78 |
| mayitzin__ahrs__503d4e__c83bd1 | C0 | 2 | solved | 21 | 21 | 0 | 0 | 93 | 26 | 3 | 0 | 641 | 0 | 27/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,232,237,238,242,243,244,250,254 | 0.88 | 1.11 |
| mayitzin__ahrs__503d4e__c83bd1 | C3 | 1 | solved | 28 | 196 | 2 | 28 | 127 | 52 | 21 | 8 | 765 | 2 | 23/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,232,237,238,241,241,242,242,242,242,241,241,241,244,250,254 | 0.69 | 3.73 |
| mayitzin__ahrs__503d4e__c83bd1 | C3 | 2 | solved | 23 | 161 | 2 | 23 | 159 | 73 | 35 | 23 | 910 | 3 | 27/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,232,237,238,241,242,243,242,244,250,254 | 0.83 | 2.79 |
| virtuslab__git-machete__fe48b5__a76edb | C0 | 1 | solved | 25 | 25 | 0 | 0 | 173 | 85 | 42 | 0 | 145 | 0 | 30/30 | 269,275,279,280,288,288,289,289,290,292,292,292,292,293,296,299,300,300,300,300,300,302,306,306,306 | 1.00 | 1.22 |
| virtuslab__git-machete__fe48b5__a76edb | C0 | 2 | solved | 25 | 25 | 0 | 0 | 185 | 76 | 40 | 0 | 136 | 0 | 30/30 | 269,275,279,280,288,288,289,289,290,292,292,292,292,293,296,299,300,300,300,300,300,302,306,306,306 | 1.00 | 1.45 |
| virtuslab__git-machete__fe48b5__a76edb | C3 | 1 | solved | 28 | 196 | 2 | 28 | 252 | 99 | 51 | 17 | 468 | 8 | 19/30 | 269,275,279,280,205,268,289,289,290,290,292,292,284,284,291,296,268,293,295,300,300,302,304,306,304,306,299,306 | 0.73 | 3.14 |
| virtuslab__git-machete__fe48b5__a76edb | C3 | 2 | solved | 29 | 205 | 2 | 29 | 248 | 119 | 69 | 14 | 250 | 5 | 15/30 | 269,275,279,280,287,288,289,289,290,290,289,292,292,289,293,296,292,293,244,269,296,298,299,303,304,302,306,299,306 | 0.70 | 3.18 |

## Check 1: do agents really nest to depth 2?

- C3 runs that reached depth 2 at least once: **6 / 6**
- Share of C3 epochs that reached depth 2: **100%**
- Verdict: **PASS**

## Check 2: are cross-agent undos frequent enough to measure (>= 20 per run)?

- C3: median 28.0, range 11-69 cross-agent undo events per run
- C0: median 11.5, range 3-42 cross-agent undo events per run
- Verdict: **PASS**

## Cost

- Total model spend: **$19.78** over 12 runs (mean $1.65 per run)
- C0: mean $0.84 per run, mean 19.2 epochs
- C3: mean $2.46 per run, mean 21.5 epochs

Undo relations (C3 only): {"self": 186, "sibling": 7, "lineage": 58, "cousin": 4, "cross_epoch": 131}
