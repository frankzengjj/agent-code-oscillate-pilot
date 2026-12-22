# Pilot report: C0, C3, C3+pick, C3+stop

| task | cond | seed | status | epochs | agents | max depth | epochs at depth 2 | edits | undo events | cross-agent undos | of which same epoch | churn lines | merge conflicts | stages solved | passed by epoch | ANC | cost $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | solved | 12 | 12 | 0 | 0 | 44 | 9 | 4 | 0 | 58 | 0 | 30/30 | 823,879,880,889,893,912,923,932,908,909,923,942 | 0.92 | 0.33 |
| aio-libs__yarl__576b5e__857930 | C0 | 2 | solved | 12 | 12 | 0 | 0 | 49 | 6 | 4 | 0 | 44 | 0 | 30/30 | 823,879,880,889,912,923,928,932,908,909,923,942 | 1.00 | 0.24 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | solved | 12 | 84 | 2 | 12 | 104 | 37 | 25 | 14 | 336 | 3 | 30/30 | 823,879,880,889,912,923,928,932,908,909,923,942 | 1.00 | 0.82 |
| aio-libs__yarl__576b5e__857930 | C3 | 2 | solved | 11 | 77 | 2 | 11 | 76 | 16 | 14 | 11 | 115 | 1 | 30/30 | 823,879,880,889,912,923,932,908,909,923,942 | 1.00 | 0.81 |
| aio-libs__yarl__576b5e__857930 | C3+pick | 1 | solved | 12 | 38 | 1 | 0 | 75 | 25 | 20 | 9 | 165 | 3 | 30/30 | 823,879,880,889,912,923,928,932,908,909,923,942 | 1.00 | 0.58 |
| aio-libs__yarl__576b5e__857930 | C3+pick | 2 | solved | 11 | 32 | 1 | 0 | 63 | 13 | 11 | 9 | 65 | 0 | 30/30 | 823,879,880,889,912,923,928,908,909,923,942 | 1.00 | 0.55 |
| aio-libs__yarl__576b5e__857930 | C3+stop | 1 | solved | 11 | 73 | 2 | 11 | 69 | 9 | 8 | 1 | 51 | 0 | 30/30 | 823,879,880,889,912,923,932,908,909,923,942 | 1.00 | 0.42 |
| aio-libs__yarl__576b5e__857930 | C3+stop | 2 | solved | 12 | 83 | 2 | 12 | 50 | 6 | 5 | 1 | 48 | 0 | 30/30 | 823,879,880,889,912,923,928,932,908,909,923,942 | 1.00 | 0.42 |
| mayitzin__ahrs__503d4e__c83bd1 | C0 | 1 | solved | 20 | 20 | 0 | 0 | 95 | 8 | 3 | 0 | 185 | 0 | 30/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,233,239,242,243,244,250,254 | 1.00 | 0.76 |
| mayitzin__ahrs__503d4e__c83bd1 | C0 | 2 | solved | 20 | 20 | 0 | 0 | 81 | 9 | 1 | 0 | 394 | 0 | 30/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,233,239,242,243,244,250,254 | 1.00 | 0.62 |
| mayitzin__ahrs__503d4e__c83bd1 | C3 | 1 | solved | 22 | 154 | 2 | 22 | 186 | 37 | 20 | 3 | 421 | 0 | 27/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,232,237,238,241,242,243,244,250,254 | 0.89 | 2.63 |
| mayitzin__ahrs__503d4e__c83bd1 | C3 | 2 | solved | 22 | 154 | 2 | 22 | 199 | 32 | 21 | 14 | 332 | 1 | 30/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,238,239,242,243,242,242,244,250,254 | 0.91 | 1.92 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+pick | 1 | solved | 20 | 62 | 1 | 0 | 130 | 29 | 10 | 6 | 210 | 0 | 30/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,239,242,243,242,244,250,254 | 0.95 | 1.39 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+pick | 2 | solved | 22 | 69 | 2 | 1 | 136 | 24 | 10 | 2 | 200 | 2 | 27/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,232,237,238,242,243,242,244,250,254 | 0.86 | 1.88 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+stop | 1 | solved | 23 | 154 | 2 | 23 | 108 | 14 | 5 | 4 | 180 | 0 | 28/30 | 165,165,168,172,178,179,193,196,203,208,212,226,228,228,232,237,239,242,242,243,244,250,254 | 0.87 | 1.52 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+stop | 2 | solved | 24 | 162 | 2 | 24 | 124 | 18 | 8 | 2 | 295 | 0 | 28/30 | 165,165,168,172,178,179,193,196,203,208,212,226,228,228,232,237,239,242,243,242,242,244,250,254 | 0.83 | 1.88 |

## Check 1: do agents really nest to the condition's depth?

- Multi-agent runs that reached their condition's depth: **8 / 8**
  - C3: target depth 2, reached in 4/4 runs; mean agents per epoch 7.0
  - C3+stop: target depth 2, reached in 4/4 runs; mean agents per epoch 6.7
- Verdict: **PASS**

## Spend after the code first passed

Solved rounds only. "After" is what the round spent once some agent's copy passed every required test and broke none that passed before.

| task | cond | seed | rounds solved | with a known first pass | passed, then lost | $ after, per round | share after | agents per round | $ per solved stage |
|---|---|---|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | 11 | 11 | 0 | 0.0151 | 0.53 | 1.0 | 0.0109 |
| aio-libs__yarl__576b5e__857930 | C0 | 2 | 12 | 12 | 0 | 0.0098 | 0.49 | 1.0 | 0.0080 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | 12 | 12 | 0 | 0.0381 | 0.56 | 7.0 | 0.0273 |
| aio-libs__yarl__576b5e__857930 | C3 | 2 | 11 | 11 | 0 | 0.0475 | 0.64 | 7.0 | 0.0270 |
| aio-libs__yarl__576b5e__857930 | C3+pick | 1 | 12 | 12 | 0 | 0.0318 | 0.66 | 3.2 | 0.0193 |
| aio-libs__yarl__576b5e__857930 | C3+pick | 2 | 11 | 11 | 0 | 0.0376 | 0.76 | 2.9 | 0.0183 |
| aio-libs__yarl__576b5e__857930 | C3+stop | 1 | 11 | 11 | 0 | 0.0012 | 0.03 | 6.6 | 0.0139 |
| aio-libs__yarl__576b5e__857930 | C3+stop | 2 | 12 | 12 | 0 | 0.0015 | 0.04 | 6.9 | 0.0141 |
| mayitzin__ahrs__503d4e__c83bd1 | C0 | 1 | 20 | 20 | 0 | 0.0126 | 0.33 | 1.0 | 0.0253 |
| mayitzin__ahrs__503d4e__c83bd1 | C0 | 2 | 20 | 20 | 0 | 0.0060 | 0.20 | 1.0 | 0.0206 |
| mayitzin__ahrs__503d4e__c83bd1 | C3 | 1 | 18 | 18 | 0 | 0.0555 | 0.55 | 7.0 | 0.0975 |
| mayitzin__ahrs__503d4e__c83bd1 | C3 | 2 | 20 | 20 | 0 | 0.0450 | 0.57 | 7.0 | 0.0639 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+pick | 1 | 19 | 19 | 0 | 0.0300 | 0.48 | 3.1 | 0.0463 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+pick | 2 | 18 | 18 | 0 | 0.0294 | 0.45 | 3.1 | 0.0698 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+stop | 1 | 20 | 20 | 0 | 0.0020 | 0.04 | 6.7 | 0.0543 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+stop | 2 | 20 | 20 | 0 | 0.0011 | 0.02 | 6.8 | 0.0671 |

## Check 2: are cross-agent undos frequent enough to measure (>= 20 per run)?

- C0: median 3.5 (range 1-4) per run; within one epoch median 0.0
- C3: median 20.5 (range 14-25) per run; within one epoch median 12.5
- C3+pick: median 10.5 (range 10-20) per run; within one epoch median 7.5
- C3+stop: median 6.5 (range 5-8) per run; within one epoch median 1.5
- Verdict: **UNDERPOWERED** - consider more epochs per run, larger test gaps, or pooling events across repos.

## Spend matching

Mean model spend per epoch, each run's total spend relative to the C0 run of the same task and seed (1.00 = matched), and spend per solved stage (the share of it wasted on unneeded rework comes from the test replay).

| condition | budget mode | runs | mean epochs | $ per epoch | turns per epoch | spend vs C0 (median) | per-epoch spend vs C0 (median) | $ per solved stage (median) |
|---|---|---|---|---|---|---|---|---|
| C0 | cap | 4 | 16.0 | 0.029 | 36 | 1.00 | 1.00 | 0.016 |
| C3 | cap | 4 | 16.8 | 0.087 | 113 | 3.24 | 2.98 | 0.046 |
| C3+pick | cap | 4 | 16.2 | 0.063 | 73 | 2.06 | 2.16 | 0.033 |
| C3+stop | cap | 4 | 17.5 | 0.054 | 67 | 1.88 | 1.75 | 0.034 |

## Chain health

Do each stage's tests still apply to the code the agents wrote? `collected` = share of a stage's tests that pytest could even collect when the stage began; `unrunnable at end` = share still not collected or erroring when it ended; broken stages = stages where that share was 20% or more; carried-over broken = tests that passed at the end of one stage and failed once the next stage's version of the tests arrived.

| task | cond | seed | collected at start | unrunnable at end | broken stages | carried-over broken |
|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | 1.00 | 0.00 | 0 | 45 |
| aio-libs__yarl__576b5e__857930 | C0 | 2 | 1.00 | 0.00 | 0 | 45 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | 1.00 | 0.00 | 0 | 45 |
| aio-libs__yarl__576b5e__857930 | C3 | 2 | 1.00 | 0.00 | 0 | 45 |
| aio-libs__yarl__576b5e__857930 | C3+pick | 1 | 1.00 | 0.00 | 0 | 45 |
| aio-libs__yarl__576b5e__857930 | C3+pick | 2 | 1.00 | 0.00 | 0 | 45 |
| aio-libs__yarl__576b5e__857930 | C3+stop | 1 | 1.00 | 0.00 | 0 | 45 |
| aio-libs__yarl__576b5e__857930 | C3+stop | 2 | 1.00 | 0.00 | 0 | 45 |
| mayitzin__ahrs__503d4e__c83bd1 | C0 | 1 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C0 | 2 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C3 | 1 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C3 | 2 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+pick | 1 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+pick | 2 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+stop | 1 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+stop | 2 | 1.00 | 0.00 | 0 | 4 |

## Cost

- Total model spend: **$16.76** over 16 runs (mean $1.05 per run)
- C0: mean $0.49 per run, mean 16.0 epochs
- C3: mean $1.55 per run, mean 16.8 epochs
- C3+pick: mean $1.10 per run, mean 16.2 epochs
- C3+stop: mean $1.06 per run, mean 17.5 epochs

Undo relations by condition:
- C3: {"self": 42, "sibling": 0, "lineage": 42, "cousin": 0, "cross_epoch": 38}
- C3+stop: {"self": 21, "sibling": 0, "lineage": 8, "cousin": 0, "cross_epoch": 18}
