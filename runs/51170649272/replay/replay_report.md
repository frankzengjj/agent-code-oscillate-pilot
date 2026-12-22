# Undo tiers from the test replay

Strict detector (moves, reformatting, rewraps and extensions excluded). Overwrites are split by the tests: B = code before the edit, A = the overwriting agent's finished code for the round; breaking = a test passing at B fails at A, needed = none broke and some were fixed, unneeded = no test changed. Edit-level uses the code right after the edit instead of A.

## within-round

| repo | cond | seed | reverts (1) | breaking (2) | needed | unneeded (3) | unknown | all overwrites (4) | breaking, edit-level |
|---|---|---|---|---|---|---|---|---|---|
| ahrs | C3+pick | s1 | 0 | 0 | 2 | 1 | 0 | 3 | 0 |
| ahrs | C3+stop | s1 | 1 | 0 | 1 | 2 | 0 | 3 | 0 |
| ahrs | C3 | s1 | 6 | 0 | 0 | 14 | 0 | 14 | 0 |
| **median** | **C3** | | 6 | 0 | 0 | 14 | 0 | 14 | 0 |
| **median** | **C3+pick** | | 0 | 0 | 2 | 1 | 0 | 3 | 0 |
| **median** | **C3+stop** | | 1 | 0 | 1 | 2 | 0 | 3 | 0 |

## cross-round

| repo | cond | seed | reverts (1) | breaking (2) | needed | unneeded (3) | unknown | all overwrites (4) | breaking, edit-level |
|---|---|---|---|---|---|---|---|---|---|
| ahrs | C3+pick | s1 | 2 | 0 | 5 | 1 | 0 | 6 | 0 |
| ahrs | C3+stop | s1 | 2 | 0 | 3 | 9 | 0 | 12 | 0 |
| ahrs | C3 | s1 | 0 | 0 | 4 | 12 | 0 | 16 | 0 |
| **median** | **C3** | | 0 | 0 | 4 | 12 | 0 | 16 | 0 |
| **median** | **C3+pick** | | 2 | 0 | 5 | 1 | 0 | 6 | 0 |
| **median** | **C3+stop** | | 2 | 0 | 3 | 9 | 0 | 12 | 0 |

## Wasted spend

Each agent's spend times the share of its added lines that another agent later overwrote in an unneeded overwrite (capped at 1), summed over agents.

| repo | cond | seed | solved stages | $ per solved stage | wasted $ (within-round) | wasted share (within-round) | wasted $ per solved stage (within-round) | wasted $ (all) | wasted share (all) | wasted $ per solved stage (all) |
|---|---|---|---|---|---|---|---|---|---|---|
| ahrs | C3+pick | s1 | 24 | 0.389 | 0.017 | 0.002 | 0.0007 | 0.021 | 0.002 | 0.0009 |
| ahrs | C3+stop | s1 | 24 | 0.907 | 0.025 | 0.001 | 0.0011 | 0.209 | 0.010 | 0.0087 |
| ahrs | C3 | s1 | 24 | 1.052 | 0.677 | 0.027 | 0.0282 | 1.105 | 0.044 | 0.0461 |
| **median** | **C3** | | | 1.052 | 0.677 | 0.027 | 0.0282 | 1.105 | 0.044 | 0.0461 |
| **median** | **C3+pick** | | | 0.389 | 0.017 | 0.002 | 0.0007 | 0.021 | 0.002 | 0.0009 |
| **median** | **C3+stop** | | | 0.907 | 0.025 | 0.001 | 0.0011 | 0.209 | 0.010 | 0.0087 |
