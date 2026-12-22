# Pilot report: C3, C3+pick, C3+stop

| task | cond | seed | status | epochs | agents | max depth | epochs at depth 2 | edits | undo events | cross-agent undos | of which same epoch | churn lines | merge conflicts | stages solved | passed by epoch | ANC | cost $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mayitzin__ahrs__503d4e__c83bd1 | C3 | 1 | max_epochs | 30 | 210 | 2 | 30 | 133 | 44 | 36 | 20 | 215 | 0 | 24/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,233,238,239,242,242,242,242,242,241,241,241,241,246,249,253,253,253 | 0.69 | 25.26 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+pick | 1 | max_epochs | 30 | 65 | 1 | 0 | 73 | 14 | 11 | 3 | 133 | 0 | 24/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,233,238,239,242,242,242,242,242,241,241,241,241,246,246,253,253,253 | 0.68 | 9.34 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+stop | 1 | max_epochs | 30 | 207 | 2 | 30 | 102 | 24 | 18 | 4 | 193 | 1 | 24/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,233,238,239,242,242,242,242,242,241,241,241,241,246,246,250,250,250 | 0.64 | 21.76 |

## Check 1: do agents really nest to the condition's depth?

- Multi-agent runs that reached their condition's depth: **2 / 2**
  - C3: target depth 2, reached in 1/1 runs; mean agents per epoch 7.0
  - C3+stop: target depth 2, reached in 1/1 runs; mean agents per epoch 6.9
- Verdict: **PASS**

## Spend after the code first passed

Solved rounds only. "After" is what the round spent once some agent's copy passed every required test and broke none that passed before.

| task | cond | seed | rounds solved | with a known first pass | passed, then lost | $ after, per round | share after | agents per round | $ per solved stage |
|---|---|---|---|---|---|---|---|---|---|
| mayitzin__ahrs__503d4e__c83bd1 | C3 | 1 | 17 | 17 | 0 | 0.1887 | 0.32 | 7.0 | 1.0525 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+pick | 1 | 17 | 17 | 0 | 0.0603 | 0.24 | 2.2 | 0.3891 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+stop | 1 | 17 | 17 | 0 | 0.0226 | 0.05 | 6.9 | 0.9067 |

## Check 2: are cross-agent undos frequent enough to measure (>= 20 per run)?

- C3: median 36 (range 36-36) per run; within one epoch median 20
- C3+pick: median 11 (range 11-11) per run; within one epoch median 3
- C3+stop: median 18 (range 18-18) per run; within one epoch median 4
- Verdict: **PASS**

## Spend matching

Mean model spend per epoch, each run's total spend relative to the C0 run of the same task and seed (1.00 = matched), and spend per solved stage (the share of it wasted on unneeded rework comes from the test replay).

| condition | budget mode | runs | mean epochs | $ per epoch | turns per epoch | spend vs C0 (median) | per-epoch spend vs C0 (median) | $ per solved stage (median) |
|---|---|---|---|---|---|---|---|---|
| C3 | cap | 1 | 30.0 | 0.842 | 43 | – | – | 1.052 |
| C3+pick | cap | 1 | 30.0 | 0.311 | 15 | – | – | 0.389 |
| C3+stop | cap | 1 | 30.0 | 0.725 | 37 | – | – | 0.907 |

## Chain health

Do each stage's tests still apply to the code the agents wrote? `collected` = share of a stage's tests that pytest could even collect when the stage began; `unrunnable at end` = share still not collected or erroring when it ended; broken stages = stages where that share was 20% or more; carried-over broken = tests that passed at the end of one stage and failed once the next stage's version of the tests arrived.

| task | cond | seed | collected at start | unrunnable at end | broken stages | carried-over broken |
|---|---|---|---|---|---|---|
| mayitzin__ahrs__503d4e__c83bd1 | C3 | 1 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+pick | 1 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+stop | 1 | 1.00 | 0.00 | 0 | 4 |

## Cost

- Total model spend: **$56.36** over 3 runs (mean $18.79 per run)
- C3: mean $25.26 per run, mean 30.0 epochs
- C3+pick: mean $9.34 per run, mean 30.0 epochs
- C3+stop: mean $21.76 per run, mean 30.0 epochs

Undo relations by condition:
- C3: {"self": 8, "sibling": 0, "lineage": 20, "cousin": 0, "cross_epoch": 16}
- C3+stop: {"self": 6, "sibling": 0, "lineage": 4, "cousin": 0, "cross_epoch": 14}
