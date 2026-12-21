# Undo tiers from the test replay

Strict detector (moves, reformatting, rewraps and extensions excluded). Overwrites are split by the tests: B = code before the edit, A = the overwriting agent's finished code for the round; breaking = a test passing at B fails at A, needed = none broke and some were fixed, unneeded = no test changed. Edit-level uses the code right after the edit instead of A.

## within-round

| repo | cond | seed | reverts (1) | breaking (2) | needed | unneeded (3) | unknown | all overwrites (4) | breaking, edit-level |
|---|---|---|---|---|---|---|---|---|---|
| yarl | C0 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yarl | C1 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yarl | C2 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yarl | C3+log | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yarl | C3+sib | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yarl | C3 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yarl | C4 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yarl | C6 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ahrs | C0 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ahrs | C1 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ahrs | C2 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ahrs | C3+log | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ahrs | C3+sib | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ahrs | C3 | s1 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| ahrs | C4 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ahrs | C6 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| git-machete | C0 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| git-machete | C1 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| git-machete | C2 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| git-machete | C3+log | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| git-machete | C3+sib | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| git-machete | C3 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| git-machete | C4 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| git-machete | C6 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **median** | **C0** | | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **median** | **C1** | | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **median** | **C2** | | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **median** | **C3** | | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **median** | **C3+log** | | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **median** | **C3+sib** | | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **median** | **C4** | | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **median** | **C6** | | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## cross-round

| repo | cond | seed | reverts (1) | breaking (2) | needed | unneeded (3) | unknown | all overwrites (4) | breaking, edit-level |
|---|---|---|---|---|---|---|---|---|---|
| yarl | C0 | s1 | 0 | 0 | 2 | 0 | 1 | 3 | 0 |
| yarl | C1 | s1 | 0 | 0 | 3 | 1 | 0 | 4 | 1 |
| yarl | C2 | s1 | 0 | 0 | 0 | 0 | 1 | 1 | 0 |
| yarl | C3+log | s1 | 0 | 0 | 1 | 1 | 0 | 2 | 1 |
| yarl | C3+sib | s1 | 0 | 0 | 0 | 0 | 2 | 2 | 0 |
| yarl | C3 | s1 | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| yarl | C4 | s1 | 0 | 0 | 2 | 0 | 0 | 2 | 1 |
| yarl | C6 | s1 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| ahrs | C0 | s1 | 3 | 0 | 2 | 1 | 0 | 3 | 0 |
| ahrs | C1 | s1 | 0 | 0 | 4 | 2 | 0 | 6 | 0 |
| ahrs | C2 | s1 | 0 | 0 | 3 | 5 | 0 | 8 | 0 |
| ahrs | C3+log | s1 | 3 | 0 | 2 | 2 | 0 | 4 | 1 |
| ahrs | C3+sib | s1 | 1 | 0 | 2 | 5 | 0 | 7 | 0 |
| ahrs | C3 | s1 | 0 | 0 | 2 | 0 | 0 | 2 | 0 |
| ahrs | C4 | s1 | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| ahrs | C6 | s1 | 0 | 0 | 1 | 2 | 0 | 3 | 0 |
| git-machete | C0 | s1 | 1 | 0 | 25 | 1 | 0 | 26 | 7 |
| git-machete | C1 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| git-machete | C2 | s1 | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| git-machete | C3+log | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| git-machete | C3+sib | s1 | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| git-machete | C3 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| git-machete | C4 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| git-machete | C6 | s1 | 0 | 0 | 2 | 0 | 0 | 2 | 0 |
| **median** | **C0** | | 1 | 0 | 2 | 1 | 0 | 3 | 0 |
| **median** | **C1** | | 0 | 0 | 3 | 1 | 0 | 4 | 0 |
| **median** | **C2** | | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| **median** | **C3** | | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| **median** | **C3+log** | | 0 | 0 | 1 | 1 | 0 | 2 | 1 |
| **median** | **C3+sib** | | 0 | 0 | 1 | 0 | 0 | 2 | 0 |
| **median** | **C4** | | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| **median** | **C6** | | 0 | 0 | 1 | 1 | 0 | 2 | 0 |

## Wasted spend

Each agent's spend times the share of its added lines that another agent later overwrote in an unneeded overwrite (capped at 1), summed over agents.

| repo | cond | seed | solved stages | $ per solved stage | wasted $ (within-round) | wasted share (within-round) | wasted $ per solved stage (within-round) | wasted $ (all) | wasted share (all) | wasted $ per solved stage (all) |
|---|---|---|---|---|---|---|---|---|---|---|
| yarl | C0 | s1 | 30 | 0.007 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| yarl | C1 | s1 | 29 | 0.008 | 0.000 | 0.000 | 0.0000 | 0.001 | 0.002 | 0.0000 |
| yarl | C2 | s1 | 15 | 0.027 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| yarl | C3+log | s1 | 8 | 0.049 | 0.000 | 0.000 | 0.0000 | 0.001 | 0.002 | 0.0001 |
| yarl | C3+sib | s1 | 11 | 0.048 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| yarl | C3 | s1 | 17 | 0.029 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| yarl | C4 | s1 | 22 | 0.013 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| yarl | C6 | s1 | 14 | 0.033 | 0.000 | 0.000 | 0.0000 | 0.001 | 0.002 | 0.0001 |
| ahrs | C0 | s1 | 29 | 0.035 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| ahrs | C1 | s1 | 24 | 0.026 | 0.000 | 0.000 | 0.0000 | 0.002 | 0.003 | 0.0001 |
| ahrs | C2 | s1 | 6 | 0.164 | 0.000 | 0.000 | 0.0000 | 0.006 | 0.006 | 0.0009 |
| ahrs | C3+log | s1 | 11 | 0.086 | 0.000 | 0.000 | 0.0000 | 0.001 | 0.001 | 0.0001 |
| ahrs | C3+sib | s1 | 11 | 0.082 | 0.000 | 0.000 | 0.0000 | 0.001 | 0.001 | 0.0001 |
| ahrs | C3 | s1 | 4 | 0.232 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| ahrs | C4 | s1 | 6 | 0.145 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| ahrs | C6 | s1 | 7 | 0.151 | 0.000 | 0.000 | 0.0000 | 0.007 | 0.006 | 0.0010 |
| git-machete | C0 | s1 | 30 | 0.049 | 0.000 | 0.000 | 0.0000 | 0.002 | 0.001 | 0.0001 |
| git-machete | C1 | s1 | None | – | 0.000 | – | – | 0.000 | – | – |
| git-machete | C2 | s1 | 2 | 0.087 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| git-machete | C3+log | s1 | None | – | 0.000 | 0.000 | – | 0.000 | 0.000 | – |
| git-machete | C3+sib | s1 | 2 | 0.116 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| git-machete | C3 | s1 | None | – | 0.000 | 0.000 | – | 0.000 | 0.000 | – |
| git-machete | C4 | s1 | None | – | 0.000 | 0.000 | – | 0.000 | 0.000 | – |
| git-machete | C6 | s1 | None | – | 0.000 | 0.000 | – | 0.000 | 0.000 | – |
| **median** | **C0** | | | 0.035 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| **median** | **C1** | | | 0.017 | 0.000 | 0.000 | 0.0000 | 0.001 | 0.003 | 0.0001 |
| **median** | **C2** | | | 0.087 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| **median** | **C3** | | | 0.131 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| **median** | **C3+log** | | | 0.068 | 0.000 | 0.000 | 0.0000 | 0.001 | 0.001 | 0.0001 |
| **median** | **C3+sib** | | | 0.082 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| **median** | **C4** | | | 0.079 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| **median** | **C6** | | | 0.092 | 0.000 | 0.000 | 0.0000 | 0.001 | 0.002 | 0.0006 |
