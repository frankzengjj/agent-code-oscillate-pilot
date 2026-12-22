# Pilot report: C0, C3, C3+pick, C3+stop

| task | cond | seed | status | epochs | agents | max depth | epochs at depth 2 | edits | undo events | cross-agent undos | of which same epoch | churn lines | merge conflicts | stages solved | passed by epoch | ANC | cost $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | solved | 10 | 10 | 0 | 0 | 26 | 9 | 8 | 0 | 62 | 0 | 30/30 | 823,879,880,889,912,923,908,909,923,942 | 1.00 | 1.20 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | solved | 10 | 70 | 2 | 10 | 47 | 12 | 9 | 4 | 66 | 0 | 30/30 | 823,879,880,889,912,923,908,909,923,942 | 1.00 | 4.71 |
| aio-libs__yarl__576b5e__857930 | C3+pick | 1 | solved | 10 | 20 | 1 | 0 | 35 | 11 | 9 | 1 | 54 | 0 | 30/30 | 823,879,880,889,912,923,908,909,923,942 | 1.00 | 2.42 |
| aio-libs__yarl__576b5e__857930 | C3+stop | 1 | solved | 11 | 76 | 2 | 11 | 39 | 14 | 12 | 2 | 66 | 0 | 30/30 | 823,879,880,889,912,923,932,908,909,923,942 | 1.00 | 3.67 |

## Check 1: do agents really nest to the condition's depth?

- Multi-agent runs that reached their condition's depth: **2 / 2**
  - C3: target depth 2, reached in 1/1 runs; mean agents per epoch 7.0
  - C3+stop: target depth 2, reached in 1/1 runs; mean agents per epoch 6.9
- Verdict: **PASS**

## Spend after the code first passed

Solved rounds only. "After" is what the round spent once some agent's copy passed every required test and broke none that passed before.

| task | cond | seed | rounds solved | with a known first pass | passed, then lost | $ after, per round | share after | agents per round | $ per solved stage |
|---|---|---|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | 10 | 10 | 0 | 0.0230 | 0.19 | 1.0 | 0.0401 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | 10 | 10 | 0 | 0.1708 | 0.36 | 7.0 | 0.1571 |
| aio-libs__yarl__576b5e__857930 | C3+pick | 1 | 10 | 10 | 0 | 0.0842 | 0.35 | 2.0 | 0.0808 |
| aio-libs__yarl__576b5e__857930 | C3+stop | 1 | 11 | 11 | 0 | 0.0077 | 0.02 | 6.9 | 0.1222 |

## Check 2: are cross-agent undos frequent enough to measure (>= 20 per run)?

- C0: median 8 (range 8-8) per run; within one epoch median 0
- C3: median 9 (range 9-9) per run; within one epoch median 4
- C3+pick: median 9 (range 9-9) per run; within one epoch median 1
- C3+stop: median 12 (range 12-12) per run; within one epoch median 2
- Verdict: **UNDERPOWERED** - consider more epochs per run, larger test gaps, or pooling events across repos.

## Spend matching

Mean model spend per epoch, each run's total spend relative to the C0 run of the same task and seed (1.00 = matched), and spend per solved stage (the share of it wasted on unneeded rework comes from the test replay).

| condition | budget mode | runs | mean epochs | $ per epoch | turns per epoch | spend vs C0 (median) | per-epoch spend vs C0 (median) | $ per solved stage (median) |
|---|---|---|---|---|---|---|---|---|
| C0 | cap | 1 | 10.0 | 0.120 | 6 | 1.00 | 1.00 | 0.040 |
| C3 | cap | 1 | 10.0 | 0.471 | 38 | 3.92 | 3.92 | 0.157 |
| C3+pick | cap | 1 | 10.0 | 0.242 | 13 | 2.02 | 2.02 | 0.081 |
| C3+stop | cap | 1 | 11.0 | 0.333 | 27 | 3.05 | 2.77 | 0.122 |

## Chain health

Do each stage's tests still apply to the code the agents wrote? `collected` = share of a stage's tests that pytest could even collect when the stage began; `unrunnable at end` = share still not collected or erroring when it ended; broken stages = stages where that share was 20% or more; carried-over broken = tests that passed at the end of one stage and failed once the next stage's version of the tests arrived.

| task | cond | seed | collected at start | unrunnable at end | broken stages | carried-over broken |
|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | 1.00 | 0.00 | 0 | 45 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | 1.00 | 0.00 | 0 | 45 |
| aio-libs__yarl__576b5e__857930 | C3+pick | 1 | 1.00 | 0.00 | 0 | 45 |
| aio-libs__yarl__576b5e__857930 | C3+stop | 1 | 1.00 | 0.00 | 0 | 45 |

## Cost

- Total model spend: **$12.00** over 4 runs (mean $3.00 per run)
- C0: mean $1.20 per run, mean 10.0 epochs
- C3: mean $4.71 per run, mean 10.0 epochs
- C3+pick: mean $2.42 per run, mean 10.0 epochs
- C3+stop: mean $3.67 per run, mean 11.0 epochs

Undo relations by condition:
- C3: {"self": 3, "sibling": 0, "lineage": 4, "cousin": 0, "cross_epoch": 5}
- C3+stop: {"self": 2, "sibling": 0, "lineage": 2, "cousin": 0, "cross_epoch": 10}
