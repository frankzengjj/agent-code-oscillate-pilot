# Undo tiers from the test replay

Strict detector (moves, reformatting, rewraps and extensions excluded). Overwrites are split by the tests: B = code before the edit, A = the overwriting agent's finished code for the round; breaking = a test passing at B fails at A, needed = none broke and some were fixed, unneeded = no test changed. Edit-level uses the code right after the edit instead of A.

## within-round

| repo | cond | seed | reverts (1) | breaking (2) | needed | unneeded (3) | unknown | all overwrites (4) | breaking, edit-level |
|---|---|---|---|---|---|---|---|---|---|
| yarl | C0 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yarl | C0 | s2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yarl | C3 | s1 | 0 | 0 | 0 | 3 | 0 | 3 | 0 |
| yarl | C3 | s2 | 1 | 0 | 0 | 3 | 0 | 3 | 0 |
| ahrs | C0 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ahrs | C0 | s2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ahrs | C3 | s1 | 1 | 0 | 0 | 2 | 0 | 2 | 0 |
| ahrs | C3 | s2 | 1 | 0 | 1 | 11 | 0 | 12 | 0 |
| git-machete | C0 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| git-machete | C0 | s2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| git-machete | C3 | s1 | 2 | 0 | 3 | 7 | 0 | 10 | 2 |
| git-machete | C3 | s2 | 2 | 0 | 3 | 7 | 0 | 10 | 1 |
| **median** | **C0** | | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **median** | **C3** | | 1 | 0 | 0.5 | 5 | 0 | 6.5 | 0 |

## cross-round

| repo | cond | seed | reverts (1) | breaking (2) | needed | unneeded (3) | unknown | all overwrites (4) | breaking, edit-level |
|---|---|---|---|---|---|---|---|---|---|
| yarl | C0 | s1 | 1 | 0 | 7 | 0 | 0 | 7 | 1 |
| yarl | C0 | s2 | 2 | 0 | 7 | 2 | 0 | 9 | 1 |
| yarl | C3 | s1 | 1 | 0 | 6 | 0 | 1 | 7 | 0 |
| yarl | C3 | s2 | 0 | 0 | 2 | 0 | 2 | 4 | 0 |
| ahrs | C0 | s1 | 1 | 0 | 3 | 1 | 0 | 4 | 1 |
| ahrs | C0 | s2 | 0 | 0 | 1 | 2 | 0 | 3 | 0 |
| ahrs | C3 | s1 | 0 | 0 | 7 | 5 | 0 | 12 | 3 |
| ahrs | C3 | s2 | 1 | 0 | 5 | 2 | 0 | 7 | 0 |
| git-machete | C0 | s1 | 3 | 0 | 26 | 4 | 0 | 30 | 5 |
| git-machete | C0 | s2 | 1 | 0 | 25 | 5 | 0 | 30 | 6 |
| git-machete | C3 | s1 | 3 | 3 | 17 | 2 | 0 | 22 | 2 |
| git-machete | C3 | s2 | 7 | 2 | 17 | 14 | 0 | 33 | 2 |
| **median** | **C0** | | 1 | 0 | 7 | 2 | 0 | 8 | 1 |
| **median** | **C3** | | 1 | 0 | 6.5 | 2 | 0 | 9.5 | 1 |
