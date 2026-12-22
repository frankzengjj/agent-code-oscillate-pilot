# Undo tiers from the test replay

Strict detector (moves, reformatting, rewraps and extensions excluded). Overwrites are split by the tests: B = code before the edit, A = the overwriting agent's finished code for the round; breaking = a test passing at B fails at A, needed = none broke and some were fixed, unneeded = no test changed. Edit-level uses the code right after the edit instead of A.

## within-round

| repo | cond | seed | reverts (1) | breaking (2) | needed | unneeded (3) | unknown | all overwrites (4) | breaking, edit-level |
|---|---|---|---|---|---|---|---|---|---|
| yarl | C0 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yarl | C3 | s1 | 1 | 0 | 0 | 6 | 0 | 6 | 0 |
| **median** | **C0** | | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **median** | **C3** | | 1 | 0 | 0 | 6 | 0 | 6 | 0 |

## cross-round

| repo | cond | seed | reverts (1) | breaking (2) | needed | unneeded (3) | unknown | all overwrites (4) | breaking, edit-level |
|---|---|---|---|---|---|---|---|---|---|
| yarl | C0 | s1 | 0 | 0 | 2 | 0 | 0 | 2 | 0 |
| yarl | C3 | s1 | 1 | 0 | 2 | 1 | 0 | 3 | 0 |
| **median** | **C0** | | 0 | 0 | 2 | 0 | 0 | 2 | 0 |
| **median** | **C3** | | 1 | 0 | 2 | 1 | 0 | 3 | 0 |

## Wasted spend

Each agent's spend times the share of its added lines that another agent later overwrote in an unneeded overwrite (capped at 1), summed over agents.

| repo | cond | seed | solved stages | $ per solved stage | wasted $ (within-round) | wasted share (within-round) | wasted $ per solved stage (within-round) | wasted $ (all) | wasted share (all) | wasted $ per solved stage (all) |
|---|---|---|---|---|---|---|---|---|---|---|
| yarl | C0 | s1 | 3 | 0.269 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| yarl | C3 | s1 | 3 | 0.995 | 0.035 | 0.012 | 0.0117 | 0.037 | 0.013 | 0.0125 |
| **median** | **C0** | | | 0.269 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| **median** | **C3** | | | 0.995 | 0.035 | 0.012 | 0.0117 | 0.037 | 0.013 | 0.0125 |
