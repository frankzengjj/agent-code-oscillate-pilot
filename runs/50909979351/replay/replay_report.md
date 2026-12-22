# Undo tiers from the test replay

Strict detector (moves, reformatting, rewraps and extensions excluded). Overwrites are split by the tests: B = code before the edit, A = the overwriting agent's finished code for the round; breaking = a test passing at B fails at A, needed = none broke and some were fixed, unneeded = no test changed. Edit-level uses the code right after the edit instead of A.

## within-round

| repo | cond | seed | reverts (1) | breaking (2) | needed | unneeded (3) | unknown | all overwrites (4) | breaking, edit-level |
|---|---|---|---|---|---|---|---|---|---|
| yarl | C0 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yarl | C1 | s1 | 0 | 0 | 0 | 5 | 0 | 5 | 0 |
| yarl | C2 | s1 | 1 | 0 | 0 | 10 | 0 | 10 | 0 |
| yarl | C3+log | s1 | 1 | 0 | 0 | 8 | 0 | 8 | 0 |
| yarl | C3+sib | s1 | 5 | 0 | 0 | 5 | 2 | 7 | 0 |
| yarl | C3 | s1 | 5 | 0 | 0 | 5 | 6 | 11 | 0 |
| yarl | C4 | s1 | 0 | 0 | 0 | 5 | 0 | 5 | 0 |
| yarl | C6 | s1 | 0 | 0 | 0 | 6 | 0 | 6 | 0 |
| ahrs | C0 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ahrs | C1 | s1 | 1 | 0 | 0 | 7 | 0 | 7 | 0 |
| ahrs | C2 | s1 | 3 | 6 | 0 | 7 | 0 | 13 | 6 |
| ahrs | C3+log | s1 | 3 | 0 | 0 | 8 | 0 | 8 | 0 |
| ahrs | C3+sib | s1 | 2 | 0 | 0 | 11 | 0 | 11 | 3 |
| ahrs | C3 | s1 | 0 | 2 | 2 | 25 | 0 | 29 | 3 |
| ahrs | C4 | s1 | 2 | 0 | 4 | 15 | 0 | 19 | 3 |
| ahrs | C6 | s1 | 0 | 0 | 1 | 7 | 0 | 8 | 1 |
| git-machete | C0 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| git-machete | C1 | s1 | 0 | 0 | 0 | 8 | 0 | 8 | 0 |
| git-machete | C2 | s1 | 0 | 0 | 1 | 4 | 0 | 5 | 0 |
| git-machete | C3+log | s1 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| git-machete | C3+sib | s1 | 3 | 3 | 0 | 3 | 0 | 6 | 3 |
| git-machete | C3 | s1 | 1 | 0 | 5 | 2 | 0 | 7 | 1 |
| git-machete | C4 | s1 | 3 | 6 | 3 | 6 | 0 | 15 | 7 |
| git-machete | C6 | s1 | 2 | 0 | 1 | 2 | 0 | 3 | 0 |
| **median** | **C0** | | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **median** | **C1** | | 0 | 0 | 0 | 7 | 0 | 7 | 0 |
| **median** | **C2** | | 1 | 0 | 0 | 7 | 0 | 10 | 0 |
| **median** | **C3** | | 1 | 0 | 2 | 5 | 0 | 11 | 1 |
| **median** | **C3+log** | | 1 | 0 | 0 | 8 | 0 | 8 | 0 |
| **median** | **C3+sib** | | 3 | 0 | 0 | 5 | 0 | 7 | 3 |
| **median** | **C4** | | 2 | 0 | 3 | 6 | 0 | 15 | 3 |
| **median** | **C6** | | 0 | 0 | 1 | 6 | 0 | 6 | 0 |

## cross-round

| repo | cond | seed | reverts (1) | breaking (2) | needed | unneeded (3) | unknown | all overwrites (4) | breaking, edit-level |
|---|---|---|---|---|---|---|---|---|---|
| yarl | C0 | s1 | 0 | 0 | 1 | 1 | 0 | 2 | 0 |
| yarl | C1 | s1 | 0 | 0 | 3 | 7 | 0 | 10 | 2 |
| yarl | C2 | s1 | 0 | 0 | 2 | 5 | 1 | 8 | 0 |
| yarl | C3+log | s1 | 0 | 0 | 8 | 3 | 0 | 11 | 2 |
| yarl | C3+sib | s1 | 0 | 0 | 3 | 3 | 0 | 6 | 0 |
| yarl | C3 | s1 | 0 | 2 | 2 | 0 | 0 | 4 | 1 |
| yarl | C4 | s1 | 0 | 0 | 5 | 2 | 0 | 7 | 1 |
| yarl | C6 | s1 | 0 | 0 | 7 | 1 | 0 | 8 | 1 |
| ahrs | C0 | s1 | 2 | 0 | 3 | 0 | 0 | 3 | 0 |
| ahrs | C1 | s1 | 1 | 0 | 2 | 2 | 0 | 4 | 0 |
| ahrs | C2 | s1 | 0 | 0 | 1 | 2 | 0 | 3 | 0 |
| ahrs | C3+log | s1 | 3 | 0 | 4 | 2 | 0 | 6 | 0 |
| ahrs | C3+sib | s1 | 2 | 0 | 4 | 5 | 0 | 9 | 0 |
| ahrs | C3 | s1 | 4 | 0 | 2 | 1 | 0 | 3 | 0 |
| ahrs | C4 | s1 | 3 | 0 | 5 | 0 | 0 | 5 | 0 |
| ahrs | C6 | s1 | 0 | 0 | 2 | 1 | 0 | 3 | 1 |
| git-machete | C0 | s1 | 6 | 0 | 41 | 1 | 0 | 42 | 13 |
| git-machete | C1 | s1 | 3 | 0 | 3 | 0 | 0 | 3 | 0 |
| git-machete | C2 | s1 | 4 | 3 | 8 | 4 | 0 | 15 | 2 |
| git-machete | C3+log | s1 | 3 | 1 | 8 | 2 | 0 | 11 | 2 |
| git-machete | C3+sib | s1 | 4 | 1 | 7 | 5 | 0 | 13 | 0 |
| git-machete | C3 | s1 | 3 | 3 | 22 | 11 | 0 | 36 | 6 |
| git-machete | C4 | s1 | 4 | 0 | 8 | 2 | 0 | 10 | 1 |
| git-machete | C6 | s1 | 0 | 0 | 3 | 0 | 0 | 3 | 0 |
| **median** | **C0** | | 2 | 0 | 3 | 1 | 0 | 3 | 0 |
| **median** | **C1** | | 1 | 0 | 3 | 2 | 0 | 4 | 0 |
| **median** | **C2** | | 0 | 0 | 2 | 4 | 0 | 8 | 0 |
| **median** | **C3** | | 3 | 2 | 2 | 1 | 0 | 4 | 1 |
| **median** | **C3+log** | | 3 | 0 | 8 | 2 | 0 | 11 | 2 |
| **median** | **C3+sib** | | 2 | 0 | 4 | 5 | 0 | 9 | 0 |
| **median** | **C4** | | 3 | 0 | 5 | 2 | 0 | 7 | 1 |
| **median** | **C6** | | 0 | 0 | 3 | 1 | 0 | 3 | 1 |

## Wasted spend

Each agent's spend times the share of its added lines that another agent later overwrote in an unneeded overwrite (capped at 1), summed over agents.

| repo | cond | seed | solved stages | $ per solved stage | wasted $ (within-round) | wasted share (within-round) | wasted $ per solved stage (within-round) | wasted $ (all) | wasted share (all) | wasted $ per solved stage (all) |
|---|---|---|---|---|---|---|---|---|---|---|
| yarl | C0 | s1 | 30 | 0.006 | 0.000 | 0.000 | 0.0000 | 0.003 | 0.015 | 0.0001 |
| yarl | C1 | s1 | 30 | 0.026 | 0.003 | 0.004 | 0.0001 | 0.031 | 0.039 | 0.0010 |
| yarl | C2 | s1 | 29 | 0.036 | 0.047 | 0.045 | 0.0016 | 0.048 | 0.046 | 0.0017 |
| yarl | C3+log | s1 | 29 | 0.034 | 0.002 | 0.002 | 0.0001 | 0.020 | 0.021 | 0.0007 |
| yarl | C3+sib | s1 | 30 | 0.032 | 0.020 | 0.021 | 0.0007 | 0.023 | 0.024 | 0.0008 |
| yarl | C3 | s1 | 30 | 0.026 | 0.004 | 0.005 | 0.0001 | 0.004 | 0.005 | 0.0001 |
| yarl | C4 | s1 | 30 | 0.028 | 0.067 | 0.079 | 0.0022 | 0.068 | 0.081 | 0.0023 |
| yarl | C6 | s1 | 29 | 0.035 | 0.008 | 0.008 | 0.0003 | 0.008 | 0.008 | 0.0003 |
| ahrs | C0 | s1 | 30 | 0.028 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| ahrs | C1 | s1 | 30 | 0.059 | 0.022 | 0.013 | 0.0008 | 0.023 | 0.013 | 0.0008 |
| ahrs | C2 | s1 | 27 | 0.085 | 0.018 | 0.008 | 0.0006 | 0.048 | 0.021 | 0.0018 |
| ahrs | C3+log | s1 | 29 | 0.084 | 0.019 | 0.008 | 0.0006 | 0.024 | 0.010 | 0.0008 |
| ahrs | C3+sib | s1 | 27 | 0.091 | 0.023 | 0.009 | 0.0009 | 0.069 | 0.028 | 0.0026 |
| ahrs | C3 | s1 | 28 | 0.101 | 0.083 | 0.029 | 0.0030 | 0.084 | 0.030 | 0.0030 |
| ahrs | C4 | s1 | 30 | 0.068 | 0.029 | 0.014 | 0.0010 | 0.029 | 0.014 | 0.0010 |
| ahrs | C6 | s1 | 30 | 0.063 | 0.015 | 0.008 | 0.0005 | 0.038 | 0.020 | 0.0013 |
| git-machete | C0 | s1 | 29 | 0.047 | 0.000 | 0.000 | 0.0000 | 0.003 | 0.003 | 0.0001 |
| git-machete | C1 | s1 | 11 | 0.115 | 0.021 | 0.016 | 0.0019 | 0.021 | 0.016 | 0.0019 |
| git-machete | C2 | s1 | 12 | 0.237 | 0.007 | 0.003 | 0.0006 | 0.013 | 0.005 | 0.0011 |
| git-machete | C3+log | s1 | 17 | 0.163 | 0.003 | 0.001 | 0.0002 | 0.004 | 0.002 | 0.0002 |
| git-machete | C3+sib | s1 | 12 | 0.199 | 0.009 | 0.004 | 0.0008 | 0.018 | 0.008 | 0.0015 |
| git-machete | C3 | s1 | 14 | 0.152 | 0.007 | 0.003 | 0.0005 | 0.023 | 0.011 | 0.0017 |
| git-machete | C4 | s1 | 14 | 0.108 | 0.007 | 0.005 | 0.0005 | 0.018 | 0.012 | 0.0013 |
| git-machete | C6 | s1 | 12 | 0.129 | 0.003 | 0.002 | 0.0003 | 0.003 | 0.002 | 0.0003 |
| **median** | **C0** | | | 0.028 | 0.000 | 0.000 | 0.0000 | 0.003 | 0.003 | 0.0001 |
| **median** | **C1** | | | 0.059 | 0.021 | 0.013 | 0.0008 | 0.023 | 0.016 | 0.0010 |
| **median** | **C2** | | | 0.085 | 0.018 | 0.008 | 0.0006 | 0.048 | 0.021 | 0.0017 |
| **median** | **C3** | | | 0.101 | 0.007 | 0.005 | 0.0005 | 0.023 | 0.011 | 0.0017 |
| **median** | **C3+log** | | | 0.084 | 0.003 | 0.002 | 0.0002 | 0.020 | 0.010 | 0.0007 |
| **median** | **C3+sib** | | | 0.091 | 0.020 | 0.009 | 0.0008 | 0.023 | 0.024 | 0.0015 |
| **median** | **C4** | | | 0.068 | 0.029 | 0.014 | 0.0010 | 0.029 | 0.014 | 0.0013 |
| **median** | **C6** | | | 0.063 | 0.008 | 0.008 | 0.0003 | 0.008 | 0.008 | 0.0003 |
