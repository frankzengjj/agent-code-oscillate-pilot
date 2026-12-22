# Undo tiers from the test replay

Strict detector (moves, reformatting, rewraps and extensions excluded). Overwrites are split by the tests: B = code before the edit, A = the overwriting agent's finished code for the round; breaking = a test passing at B fails at A, needed = none broke and some were fixed, unneeded = no test changed. Edit-level uses the code right after the edit instead of A.

## within-round

| repo | cond | seed | reverts (1) | breaking (2) | needed | unneeded (3) | unknown | all overwrites (4) | breaking, edit-level |
|---|---|---|---|---|---|---|---|---|---|
| ahrs | C0 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **median** | **C0** | | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## cross-round

| repo | cond | seed | reverts (1) | breaking (2) | needed | unneeded (3) | unknown | all overwrites (4) | breaking, edit-level |
|---|---|---|---|---|---|---|---|---|---|
| ahrs | C0 | s1 | 3 | 0 | 4 | 0 | 0 | 4 | 0 |
| **median** | **C0** | | 3 | 0 | 4 | 0 | 0 | 4 | 0 |

## Wasted spend

Each agent's spend times the share of its added lines that another agent later overwrote in an unneeded overwrite (capped at 1), summed over agents.

| repo | cond | seed | solved stages | $ per solved stage | wasted $ (within-round) | wasted share (within-round) | wasted $ per solved stage (within-round) | wasted $ (all) | wasted share (all) | wasted $ per solved stage (all) |
|---|---|---|---|---|---|---|---|---|---|---|
| ahrs | C0 | s1 | 19 | 0.317 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| **median** | **C0** | | | 0.317 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
