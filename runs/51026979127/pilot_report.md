# Pilot report: C0, C3, C3+pick, C3+stop

| task | cond | seed | status | epochs | agents | max depth | epochs at depth 2 | edits | undo events | cross-agent undos | of which same epoch | churn lines | merge conflicts | stages solved | passed by epoch | ANC | cost $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | solved | 5 | 5 | 0 | 0 | 33 | 2 | 0 | 0 | 17 | 0 | 6/6 | 841,889,928,923,942 | 1.00 | 0.17 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | solved | 5 | 35 | 2 | 5 | 68 | 13 | 10 | 9 | 42 | 0 | 6/6 | 841,889,928,923,942 | 1.00 | 0.42 |
| aio-libs__yarl__576b5e__857930 | C3+pick | 1 | solved | 5 | 17 | 1 | 0 | 52 | 10 | 5 | 4 | 41 | 0 | 6/6 | 841,889,928,923,942 | 1.00 | 0.33 |
| aio-libs__yarl__576b5e__857930 | C3+stop | 1 | solved | 5 | 34 | 2 | 5 | 50 | 5 | 2 | 2 | 114 | 1 | 6/6 | 841,889,928,923,942 | 1.00 | 0.36 |

## Check 1: do agents really nest to the condition's depth?

- Multi-agent runs that reached their condition's depth: **2 / 3**
  - C3: target depth 2, reached in 1/1 runs; mean agents per epoch 7.0
  - C3+pick: target depth 2, reached in 0/1 runs; mean agents per epoch 3.4
  - C3+stop: target depth 2, reached in 1/1 runs; mean agents per epoch 6.8
- Verdict: **FAIL**

## Spend after the code first passed

Solved rounds only. "After" is what the round spent once some agent's copy passed every required test and broke none that passed before.

| task | cond | seed | rounds solved | with a known first pass | passed, then lost | $ after, per round | share after | agents per round | $ per solved stage |
|---|---|---|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | 5 | 5 | 0 | 0.0182 | 0.55 | 1.0 | 0.0277 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | 5 | 5 | 0 | 0.0340 | 0.40 | 7.0 | 0.0708 |
| aio-libs__yarl__576b5e__857930 | C3+pick | 1 | 5 | 3 | 0 | 0.0336 | 0.59 | 3.4 | 0.0557 |
| aio-libs__yarl__576b5e__857930 | C3+stop | 1 | 5 | 5 | 0 | 0.0011 | 0.02 | 6.8 | 0.0608 |

## Check 2: are cross-agent undos frequent enough to measure (>= 20 per run)?

- C0: median 0 (range 0-0) per run; within one epoch median 0
- C3: median 10 (range 10-10) per run; within one epoch median 9
- C3+pick: median 5 (range 5-5) per run; within one epoch median 4
- C3+stop: median 2 (range 2-2) per run; within one epoch median 2
- Verdict: **UNDERPOWERED** - consider more epochs per run, larger test gaps, or pooling events across repos.

## Spend matching

Mean model spend per epoch, each run's total spend relative to the C0 run of the same task and seed (1.00 = matched), and spend per solved stage (the share of it wasted on unneeded rework comes from the test replay).

| condition | budget mode | runs | mean epochs | $ per epoch | turns per epoch | spend vs C0 (median) | per-epoch spend vs C0 (median) | $ per solved stage (median) |
|---|---|---|---|---|---|---|---|---|
| C0 | cap | 1 | 5.0 | 0.033 | 51 | 1.00 | 1.00 | 0.028 |
| C3 | cap | 1 | 5.0 | 0.085 | 121 | 2.56 | 2.56 | 0.071 |
| C3+pick | cap | 1 | 5.0 | 0.067 | 85 | 2.01 | 2.01 | 0.056 |
| C3+stop | cap | 1 | 5.0 | 0.073 | 91 | 2.20 | 2.20 | 0.061 |

## Chain health

Do each stage's tests still apply to the code the agents wrote? `collected` = share of a stage's tests that pytest could even collect when the stage began; `unrunnable at end` = share still not collected or erroring when it ended; broken stages = stages where that share was 20% or more; carried-over broken = tests that passed at the end of one stage and failed once the next stage's version of the tests arrived.

| task | cond | seed | collected at start | unrunnable at end | broken stages | carried-over broken |
|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | 1.00 | 0.00 | 0 | 26 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | 1.00 | 0.00 | 0 | 26 |
| aio-libs__yarl__576b5e__857930 | C3+pick | 1 | 1.00 | 0.00 | 0 | 26 |
| aio-libs__yarl__576b5e__857930 | C3+stop | 1 | 1.00 | 0.00 | 0 | 26 |

## Cost

- Total model spend: **$1.29** over 4 runs (mean $0.32 per run)
- C0: mean $0.17 per run, mean 5.0 epochs
- C3: mean $0.42 per run, mean 5.0 epochs
- C3+pick: mean $0.33 per run, mean 5.0 epochs
- C3+stop: mean $0.36 per run, mean 5.0 epochs

Undo relations by condition:
- C3: {"self": 3, "sibling": 0, "lineage": 9, "cousin": 0, "cross_epoch": 1}
- C3+pick: {"self": 5, "sibling": 0, "lineage": 4, "cousin": 0, "cross_epoch": 1}
- C3+stop: {"self": 3, "sibling": 0, "lineage": 2, "cousin": 0, "cross_epoch": 0}
