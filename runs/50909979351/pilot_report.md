# Pilot report: C0, C1, C2, C3, C3+log, C3+sib, C4, C6

| task | cond | seed | status | epochs | agents | max depth | epochs at depth 2 | edits | undo events | cross-agent undos | of which same epoch | churn lines | merge conflicts | stages solved | passed by epoch | ANC | cost $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | solved | 11 | 11 | 0 | 0 | 40 | 4 | 2 | 0 | 24 | 0 | 30/30 | 823,879,880,889,912,923,932,908,909,923,942 | 1.00 | 0.17 |
| aio-libs__yarl__576b5e__857930 | C1 | 1 | solved | 13 | 87 | 1 | 0 | 83 | 21 | 15 | 5 | 66 | 0 | 30/30 | 823,832,879,880,889,912,923,928,932,908,909,923,942 | 1.00 | 0.79 |
| aio-libs__yarl__576b5e__857930 | C2 | 1 | solved | 12 | 84 | 1 | 0 | 109 | 29 | 19 | 11 | 452 | 2 | 29/30 | 823,0,880,889,912,923,928,932,908,909,923,942 | 0.83 | 1.05 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | solved | 11 | 77 | 2 | 11 | 90 | 27 | 20 | 16 | 133 | 3 | 30/30 | 823,879,880,889,912,923,932,908,909,923,942 | 1.00 | 0.78 |
| aio-libs__yarl__576b5e__857930 | C3+log | 1 | solved | 12 | 84 | 2 | 12 | 107 | 24 | 20 | 9 | 104 | 2 | 29/30 | 0,832,879,880,889,912,923,932,908,909,923,942 | 0.83 | 0.99 |
| aio-libs__yarl__576b5e__857930 | C3+sib | 1 | solved | 12 | 84 | 2 | 12 | 106 | 27 | 18 | 12 | 146 | 4 | 30/30 | 823,879,880,889,912,923,928,932,908,909,923,942 | 1.00 | 0.94 |
| aio-libs__yarl__576b5e__857930 | C4 | 1 | solved | 13 | 91 | 3 | 13 | 86 | 20 | 12 | 5 | 562 | 3 | 30/30 | 823,832,879,880,889,912,923,928,932,908,909,923,942 | 1.00 | 0.84 |
| aio-libs__yarl__576b5e__857930 | C6 | 1 | solved | 13 | 91 | 2 | 13 | 83 | 20 | 14 | 6 | 70 | 0 | 29/30 | 0,832,879,880,889,912,923,928,932,908,909,923,942 | 0.85 | 1.02 |
| mayitzin__ahrs__503d4e__c83bd1 | C0 | 1 | solved | 21 | 21 | 0 | 0 | 85 | 15 | 5 | 0 | 92 | 0 | 30/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,233,239,242,243,242,244,250,254 | 0.95 | 0.84 |
| mayitzin__ahrs__503d4e__c83bd1 | C1 | 1 | solved | 19 | 133 | 1 | 0 | 140 | 40 | 13 | 8 | 295 | 0 | 30/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,239,242,243,244,250,254 | 1.00 | 1.78 |
| mayitzin__ahrs__503d4e__c83bd1 | C2 | 1 | solved | 22 | 154 | 1 | 0 | 195 | 35 | 19 | 16 | 271 | 3 | 27/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,232,237,238,241,242,243,244,250,254 | 0.86 | 2.30 |
| mayitzin__ahrs__503d4e__c83bd1 | C3 | 1 | solved | 23 | 158 | 2 | 23 | 199 | 74 | 36 | 29 | 1945 | 7 | 28/30 | 165,165,168,172,179,185,196,203,208,212,226,228,228,232,238,239,242,243,242,242,244,250,254 | 0.83 | 2.82 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+log | 1 | solved | 22 | 150 | 2 | 22 | 167 | 36 | 20 | 11 | 244 | 5 | 29/30 | 165,165,167,172,179,193,196,203,208,212,226,228,228,232,238,239,242,243,242,244,250,254 | 0.91 | 2.44 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+sib | 1 | solved | 23 | 161 | 2 | 23 | 193 | 38 | 24 | 13 | 629 | 12 | 27/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,232,237,238,242,243,242,244,250,253,254 | 0.84 | 2.45 |
| mayitzin__ahrs__503d4e__c83bd1 | C4 | 1 | solved | 20 | 140 | 3 | 20 | 158 | 49 | 29 | 21 | 959 | 1 | 30/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,239,242,243,242,244,250,254 | 0.95 | 2.03 |
| mayitzin__ahrs__503d4e__c83bd1 | C6 | 1 | solved | 20 | 139 | 2 | 20 | 143 | 23 | 11 | 8 | 215 | 0 | 30/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,239,242,243,242,244,250,254 | 0.95 | 1.88 |
| virtuslab__git-machete__fe48b5__a76edb | C0 | 1 | solved | 26 | 26 | 0 | 0 | 199 | 84 | 48 | 0 | 150 | 0 | 29/30 | 269,275,279,280,288,288,289,289,290,292,292,292,292,292,293,296,299,300,300,300,300,300,302,306,306,306 | 1.00 | 1.36 |
| virtuslab__git-machete__fe48b5__a76edb | C1 | 1 | deadline | 12 | 84 | 1 | 0 | 88 | 28 | 14 | 8 | 91 | 0 | 11/14 | 269,275,279,280,206,288,289,289,290,290,292,292 | 0.88 | 1.26 |
| virtuslab__git-machete__fe48b5__a76edb | C2 | 1 | max_epochs | 30 | 209 | 1 | 0 | 179 | 38 | 24 | 5 | 177 | 8 | 12/30 | 269,275,277,277,280,283,284,289,289,290,292,292,292,292,282,289,296,292,291,243,267,266,266,266,268,294,294,294,294,294 | 0.54 | 2.84 |
| virtuslab__git-machete__fe48b5__a76edb | C3 | 1 | deadline | 22 | 154 | 2 | 22 | 231 | 67 | 47 | 8 | 475 | 6 | 14/24 | 269,275,279,280,278,280,287,289,290,292,292,292,11,278,293,296,294,298,276,300,298,300 | 0.71 | 2.12 |
| virtuslab__git-machete__fe48b5__a76edb | C3+log | 1 | deadline | 24 | 168 | 2 | 24 | 239 | 30 | 15 | 1 | 147 | 2 | 17/26 | 269,275,279,280,283,288,289,289,290,291,292,292,292,292,293,296,268,268,298,300,300,300,273,304 | 0.84 | 2.76 |
| virtuslab__git-machete__fe48b5__a76edb | C3+sib | 1 | deadline | 22 | 154 | 2 | 22 | 213 | 63 | 26 | 9 | 282 | 11 | 12/24 | 269,275,279,280,202,288,289,289,290,292,292,292,284,282,285,286,289,293,272,292,293,299 | 0.62 | 2.39 |
| virtuslab__git-machete__fe48b5__a76edb | C4 | 1 | deadline | 16 | 112 | 3 | 16 | 141 | 55 | 32 | 18 | 882 | 3 | 14/18 | 269,275,279,280,288,288,289,289,290,292,290,292,284,290,293,296 | 0.86 | 1.52 |
| virtuslab__git-machete__fe48b5__a76edb | C6 | 1 | deadline | 15 | 105 | 2 | 15 | 108 | 17 | 8 | 5 | 41 | 0 | 12/17 | 269,275,279,280,288,288,289,289,290,290,288,292,284,292,293 | 0.85 | 1.55 |

## Check 1: do agents really nest to the condition's depth?

- Multi-agent runs that reached their condition's depth: **21 / 21**
  - C1: target depth 1, reached in 3/3 runs; mean agents per epoch 6.9
  - C2: target depth 1, reached in 3/3 runs; mean agents per epoch 7.0
  - C3: target depth 2, reached in 3/3 runs; mean agents per epoch 6.9
  - C3+log: target depth 2, reached in 3/3 runs; mean agents per epoch 6.9
  - C3+sib: target depth 2, reached in 3/3 runs; mean agents per epoch 7.0
  - C4: target depth 3, reached in 3/3 runs; mean agents per epoch 7.0
  - C6: target depth 2, reached in 3/3 runs; mean agents per epoch 7.0
- Verdict: **PASS**

## Check 2: are cross-agent undos frequent enough to measure (>= 20 per run)?

- C0: median 5 (range 2-48) per run; within one epoch median 0
- C1: median 14 (range 13-15) per run; within one epoch median 8
- C2: median 19 (range 19-24) per run; within one epoch median 11
- C3: median 36 (range 20-47) per run; within one epoch median 16
- C3+log: median 20 (range 15-20) per run; within one epoch median 9
- C3+sib: median 24 (range 18-26) per run; within one epoch median 12
- C4: median 29 (range 12-32) per run; within one epoch median 18
- C6: median 11 (range 8-14) per run; within one epoch median 6
- Verdict: **UNDERPOWERED** - consider more epochs per run, larger test gaps, or pooling events across repos.

## Spend matching

Mean model spend per epoch, each run's total spend relative to the C0 run of the same task and seed (1.00 = matched), and spend per solved stage (the share of it wasted on unneeded rework comes from the test replay).

| condition | budget mode | runs | mean epochs | $ per epoch | turns per epoch | spend vs C0 (median) | per-epoch spend vs C0 (median) | $ per solved stage (median) |
|---|---|---|---|---|---|---|---|---|
| C0 | cap | 3 | 19.3 | 0.036 | 44 | 1.00 | 1.00 | 0.028 |
| C1 | cap | 3 | 14.7 | 0.086 | 118 | 2.10 | 2.32 | 0.059 |
| C2 | cap | 3 | 21.3 | 0.096 | 136 | 2.72 | 2.60 | 0.085 |
| C3 | cap | 3 | 18.7 | 0.097 | 129 | 3.34 | 3.05 | 0.101 |
| C3+log | cap | 3 | 19.3 | 0.103 | 124 | 2.89 | 2.75 | 0.084 |
| C3+sib | cap | 3 | 19.0 | 0.098 | 126 | 2.90 | 2.64 | 0.091 |
| C4 | cap | 3 | 16.3 | 0.087 | 121 | 2.40 | 2.51 | 0.068 |
| C6 | cap | 3 | 16.0 | 0.092 | 128 | 2.23 | 2.34 | 0.063 |

## Chain health

Do each stage's tests still apply to the code the agents wrote? `collected` = share of a stage's tests that pytest could even collect when the stage began; `unrunnable at end` = share still not collected or erroring when it ended; broken stages = stages where that share was 20% or more; carried-over broken = tests that passed at the end of one stage and failed once the next stage's version of the tests arrived.

| task | cond | seed | collected at start | unrunnable at end | broken stages | carried-over broken |
|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | 1.00 | 0.00 | 0 | 45 |
| aio-libs__yarl__576b5e__857930 | C1 | 1 | 0.96 | 0.00 | 0 | 868 |
| aio-libs__yarl__576b5e__857930 | C2 | 1 | 0.96 | 0.03 | 1 | 42 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | 0.96 | 0.00 | 0 | 921 |
| aio-libs__yarl__576b5e__857930 | C3+log | 1 | 0.96 | 0.03 | 1 | 45 |
| aio-libs__yarl__576b5e__857930 | C3+sib | 1 | 1.00 | 0.00 | 0 | 45 |
| aio-libs__yarl__576b5e__857930 | C4 | 1 | 0.96 | 0.00 | 0 | 868 |
| aio-libs__yarl__576b5e__857930 | C6 | 1 | 0.96 | 0.03 | 1 | 45 |
| mayitzin__ahrs__503d4e__c83bd1 | C0 | 1 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C1 | 1 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C2 | 1 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C3 | 1 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+log | 1 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+sib | 1 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C4 | 1 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C6 | 1 | 1.00 | 0.00 | 0 | 4 |
| virtuslab__git-machete__fe48b5__a76edb | C0 | 1 | 1.00 | 0.00 | 0 | 106 |
| virtuslab__git-machete__fe48b5__a76edb | C1 | 1 | 1.00 | 0.00 | 0 | 55 |
| virtuslab__git-machete__fe48b5__a76edb | C2 | 1 | 1.00 | 0.03 | 0 | 88 |
| virtuslab__git-machete__fe48b5__a76edb | C3 | 1 | 0.96 | 0.04 | 1 | 80 |
| virtuslab__git-machete__fe48b5__a76edb | C3+log | 1 | 1.00 | 0.01 | 0 | 84 |
| virtuslab__git-machete__fe48b5__a76edb | C3+sib | 1 | 1.00 | 0.01 | 0 | 70 |
| virtuslab__git-machete__fe48b5__a76edb | C4 | 1 | 1.00 | 0.00 | 0 | 65 |
| virtuslab__git-machete__fe48b5__a76edb | C6 | 1 | 1.00 | 0.00 | 0 | 61 |

## Cost

- Total model spend: **$38.94** over 24 runs (mean $1.62 per run)
- C0: mean $0.79 per run, mean 19.3 epochs
- C1: mean $1.28 per run, mean 14.7 epochs
- C2: mean $2.06 per run, mean 21.3 epochs
- C3: mean $1.91 per run, mean 18.7 epochs
- C3+log: mean $2.06 per run, mean 19.3 epochs
- C3+sib: mean $1.93 per run, mean 19.0 epochs
- C4: mean $1.46 per run, mean 16.3 epochs
- C6: mean $1.48 per run, mean 16.0 epochs

Undo relations by condition:
- C1: {"self": 47, "sibling": 0, "lineage": 21, "cousin": 0, "cross_epoch": 21}
- C2: {"self": 40, "sibling": 10, "lineage": 22, "cousin": 0, "cross_epoch": 30}
- C3: {"self": 65, "sibling": 1, "lineage": 44, "cousin": 8, "cross_epoch": 50}
- C3+log: {"self": 35, "sibling": 1, "lineage": 19, "cousin": 1, "cross_epoch": 34}
- C3+sib: {"self": 60, "sibling": 1, "lineage": 25, "cousin": 8, "cross_epoch": 34}
- C4: {"self": 51, "sibling": 0, "lineage": 37, "cousin": 7, "cross_epoch": 29}
- C6: {"self": 27, "sibling": 0, "lineage": 16, "cousin": 3, "cross_epoch": 14}
