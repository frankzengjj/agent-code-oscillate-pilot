# Undo tiers from the test replay

Strict detector (moves, reformatting, rewraps and extensions excluded). Overwrites are split by the tests: B = code before the edit, A = the overwriting agent's finished code for the round; breaking = a test passing at B fails at A, needed = none broke and some were fixed, unneeded = no test changed. Edit-level uses the code right after the edit instead of A.

## within-round

| repo | cond | seed | reverts (1) | breaking (2) | needed | unneeded (3) | unknown | all overwrites (4) | breaking, edit-level |
|---|---|---|---|---|---|---|---|---|---|
| yarl | C0 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yarl | C3+pick | s1 | 0 | 0 | 0 | 4 | 0 | 4 | 0 |
| yarl | C3+stop | s1 | 0 | 0 | 0 | 2 | 0 | 2 | 0 |
| yarl | C3 | s1 | 0 | 0 | 1 | 8 | 0 | 9 | 0 |
| **median** | **C0** | | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **median** | **C3** | | 0 | 0 | 1 | 8 | 0 | 9 | 0 |
| **median** | **C3+pick** | | 0 | 0 | 0 | 4 | 0 | 4 | 0 |
| **median** | **C3+stop** | | 0 | 0 | 0 | 2 | 0 | 2 | 0 |

## cross-round

| repo | cond | seed | reverts (1) | breaking (2) | needed | unneeded (3) | unknown | all overwrites (4) | breaking, edit-level |
|---|---|---|---|---|---|---|---|---|---|
| yarl | C0 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yarl | C3+pick | s1 | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| yarl | C3+stop | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yarl | C3 | s1 | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| **median** | **C0** | | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **median** | **C3** | | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| **median** | **C3+pick** | | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| **median** | **C3+stop** | | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Wasted spend

Each agent's spend times the share of its added lines that another agent later overwrote in an unneeded overwrite (capped at 1), summed over agents.

| repo | cond | seed | solved stages | $ per solved stage | wasted $ (within-round) | wasted share (within-round) | wasted $ per solved stage (within-round) | wasted $ (all) | wasted share (all) | wasted $ per solved stage (all) |
|---|---|---|---|---|---|---|---|---|---|---|
| yarl | C0 | s1 | 6 | 0.028 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| yarl | C3+pick | s1 | 6 | 0.056 | 0.004 | 0.012 | 0.0007 | 0.004 | 0.012 | 0.0007 |
| yarl | C3+stop | s1 | 6 | 0.061 | 0.001 | 0.003 | 0.0002 | 0.001 | 0.003 | 0.0002 |
| yarl | C3 | s1 | 6 | 0.071 | 0.007 | 0.016 | 0.0011 | 0.007 | 0.016 | 0.0011 |
| **median** | **C0** | | | 0.028 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| **median** | **C3** | | | 0.071 | 0.007 | 0.016 | 0.0011 | 0.007 | 0.016 | 0.0011 |
| **median** | **C3+pick** | | | 0.056 | 0.004 | 0.012 | 0.0007 | 0.004 | 0.012 | 0.0007 |
| **median** | **C3+stop** | | | 0.061 | 0.001 | 0.003 | 0.0002 | 0.001 | 0.003 | 0.0002 |
