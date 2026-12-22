# Pilot report: C0

| task | cond | seed | status | epochs | agents | max depth | epochs at depth 2 | edits | undo events | cross-agent undos | of which same epoch | churn lines | merge conflicts | stages solved | passed by epoch | ANC | cost $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mayitzin__ahrs__503d4e__c83bd1 | C0 | 1 | max_epochs | 30 | 30 | 0 | 0 | 74 | 9 | 7 | 0 | 68 | 0 | 19/30 | 165,165,168,172,179,193,196,203,208,212,226,227,228,232,237,238,241,241,242,242,242,242,241,241,241,241,246,246,250,250 | 0.60 | 6.01 |

## Check 1: do agents really nest to the condition's depth?

- No multi-agent runs.

## Spend after the code first passed

Solved rounds only. "After" is what the round spent once some agent's copy passed every required test and broke none that passed before.

| task | cond | seed | rounds solved | with a known first pass | passed, then lost | $ after, per round | share after | agents per round | $ per solved stage |
|---|---|---|---|---|---|---|---|---|---|
| mayitzin__ahrs__503d4e__c83bd1 | C0 | 1 | 12 | 12 | 1 | 0.0230 | 0.15 | 1.0 | 0.3166 |

## Check 2: are cross-agent undos frequent enough to measure (>= 20 per run)?

- C0: median 7 (range 7-7) per run; within one epoch median 0

## Spend matching

Mean model spend per epoch, each run's total spend relative to the C0 run of the same task and seed (1.00 = matched), and spend per solved stage (the share of it wasted on unneeded rework comes from the test replay).

| condition | budget mode | runs | mean epochs | $ per epoch | turns per epoch | spend vs C0 (median) | per-epoch spend vs C0 (median) | $ per solved stage (median) |
|---|---|---|---|---|---|---|---|---|
| C0 | cap | 1 | 30.0 | 0.201 | 8 | 1.00 | 1.00 | 0.317 |

## Chain health

Do each stage's tests still apply to the code the agents wrote? `collected` = share of a stage's tests that pytest could even collect when the stage began; `unrunnable at end` = share still not collected or erroring when it ended; broken stages = stages where that share was 20% or more; carried-over broken = tests that passed at the end of one stage and failed once the next stage's version of the tests arrived.

| task | cond | seed | collected at start | unrunnable at end | broken stages | carried-over broken |
|---|---|---|---|---|---|---|
| mayitzin__ahrs__503d4e__c83bd1 | C0 | 1 | 1.00 | 0.00 | 0 | 4 |

## Cost

- Total model spend: **$6.01** over 1 runs (mean $6.01 per run)
- C0: mean $6.01 per run, mean 30.0 epochs

Undo relations by condition:
