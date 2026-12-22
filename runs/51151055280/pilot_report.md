# Pilot report: C0, C3

| task | cond | seed | status | epochs | agents | max depth | epochs at depth 2 | edits | undo events | cross-agent undos | of which same epoch | churn lines | merge conflicts | stages solved | passed by epoch | ANC | cost $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | solved | 3 | 3 | 0 | 0 | 14 | 3 | 2 | 0 | 39 | 0 | 3/3 | 841,928,942 | 1.00 | 0.81 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | solved | 3 | 21 | 2 | 3 | 42 | 19 | 11 | 7 | 205 | 1 | 3/3 | 841,928,942 | 1.00 | 2.98 |

## Check 1: do agents really nest to the condition's depth?

- Multi-agent runs that reached their condition's depth: **1 / 1**
  - C3: target depth 2, reached in 1/1 runs; mean agents per epoch 7.0
- Verdict: **PASS**

## Spend after the code first passed

Solved rounds only. "After" is what the round spent once some agent's copy passed every required test and broke none that passed before.

| task | cond | seed | rounds solved | with a known first pass | passed, then lost | $ after, per round | share after | agents per round | $ per solved stage |
|---|---|---|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | 3 | 3 | 0 | 0.0493 | 0.18 | 1.0 | 0.2689 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | 3 | 3 | 0 | 0.2090 | 0.21 | 7.0 | 0.9946 |

## Check 2: are cross-agent undos frequent enough to measure (>= 20 per run)?

- C0: median 2 (range 2-2) per run; within one epoch median 0
- C3: median 11 (range 11-11) per run; within one epoch median 7
- Verdict: **UNDERPOWERED** - consider more epochs per run, larger test gaps, or pooling events across repos.

## Spend matching

Mean model spend per epoch, each run's total spend relative to the C0 run of the same task and seed (1.00 = matched), and spend per solved stage (the share of it wasted on unneeded rework comes from the test replay).

| condition | budget mode | runs | mean epochs | $ per epoch | turns per epoch | spend vs C0 (median) | per-epoch spend vs C0 (median) | $ per solved stage (median) |
|---|---|---|---|---|---|---|---|---|
| C0 | cap | 1 | 3.0 | 0.269 | 8 | 1.00 | 1.00 | 0.269 |
| C3 | cap | 1 | 3.0 | 0.995 | 46 | 3.70 | 3.70 | 0.995 |

## Chain health

Do each stage's tests still apply to the code the agents wrote? `collected` = share of a stage's tests that pytest could even collect when the stage began; `unrunnable at end` = share still not collected or erroring when it ended; broken stages = stages where that share was 20% or more; carried-over broken = tests that passed at the end of one stage and failed once the next stage's version of the tests arrived.

| task | cond | seed | collected at start | unrunnable at end | broken stages | carried-over broken |
|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | 0.99 | 0.00 | 0 | 26 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | 0.99 | 0.00 | 0 | 26 |

## Cost

- Total model spend: **$3.79** over 2 runs (mean $1.90 per run)
- C0: mean $0.81 per run, mean 3.0 epochs
- C3: mean $2.98 per run, mean 3.0 epochs

Undo relations by condition:
- C3: {"self": 8, "sibling": 0, "lineage": 7, "cousin": 0, "cross_epoch": 4}
