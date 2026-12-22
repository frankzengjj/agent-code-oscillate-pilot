# Undo tiers from the test replay

Strict detector (moves, reformatting, rewraps and extensions excluded). Overwrites are split by the tests: B = code before the edit, A = the overwriting agent's finished code for the round; breaking = a test passing at B fails at A, needed = none broke and some were fixed, unneeded = no test changed. Edit-level uses the code right after the edit instead of A.

## within-round

| repo | cond | seed | reverts (1) | breaking (2) | needed | unneeded (3) | unknown | all overwrites (4) | breaking, edit-level |
|---|---|---|---|---|---|---|---|---|---|
| yarl | C0 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yarl | C0 | s2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yarl | C3+pick | s1 | 1 | 0 | 0 | 5 | 3 | 8 | 0 |
| yarl | C3+pick | s2 | 1 | 0 | 0 | 7 | 1 | 8 | 0 |
| yarl | C3+stop | s1 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| yarl | C3+stop | s2 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| yarl | C3 | s1 | 1 | 0 | 0 | 13 | 0 | 13 | 0 |
| yarl | C3 | s2 | 1 | 0 | 0 | 10 | 0 | 10 | 0 |
| ahrs | C0 | s1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ahrs | C0 | s2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ahrs | C3+pick | s1 | 1 | 0 | 0 | 5 | 0 | 5 | 0 |
| ahrs | C3+pick | s2 | 0 | 0 | 0 | 2 | 0 | 2 | 0 |
| ahrs | C3+stop | s1 | 0 | 0 | 0 | 4 | 0 | 4 | 0 |
| ahrs | C3+stop | s2 | 0 | 0 | 0 | 2 | 0 | 2 | 0 |
| ahrs | C3 | s1 | 0 | 0 | 0 | 3 | 0 | 3 | 0 |
| ahrs | C3 | s2 | 2 | 0 | 0 | 12 | 0 | 12 | 0 |
| **median** | **C0** | | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **median** | **C3** | | 1 | 0 | 0 | 11 | 0 | 11 | 0 |
| **median** | **C3+pick** | | 1 | 0 | 0 | 5 | 0.5 | 6.5 | 0 |
| **median** | **C3+stop** | | 0 | 0 | 0 | 1.5 | 0 | 1.5 | 0 |

## cross-round

| repo | cond | seed | reverts (1) | breaking (2) | needed | unneeded (3) | unknown | all overwrites (4) | breaking, edit-level |
|---|---|---|---|---|---|---|---|---|---|
| yarl | C0 | s1 | 0 | 0 | 2 | 2 | 0 | 4 | 0 |
| yarl | C0 | s2 | 0 | 0 | 3 | 1 | 0 | 4 | 1 |
| yarl | C3+pick | s1 | 0 | 0 | 4 | 7 | 0 | 11 | 0 |
| yarl | C3+pick | s2 | 0 | 0 | 1 | 1 | 0 | 2 | 1 |
| yarl | C3+stop | s1 | 0 | 0 | 7 | 0 | 0 | 7 | 0 |
| yarl | C3+stop | s2 | 0 | 0 | 3 | 1 | 0 | 4 | 1 |
| yarl | C3 | s1 | 0 | 0 | 3 | 3 | 5 | 11 | 1 |
| yarl | C3 | s2 | 0 | 0 | 2 | 1 | 0 | 3 | 0 |
| ahrs | C0 | s1 | 0 | 0 | 1 | 2 | 0 | 3 | 0 |
| ahrs | C0 | s2 | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| ahrs | C3+pick | s1 | 2 | 0 | 2 | 0 | 0 | 2 | 0 |
| ahrs | C3+pick | s2 | 2 | 0 | 3 | 3 | 0 | 6 | 1 |
| ahrs | C3+stop | s1 | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| ahrs | C3+stop | s2 | 2 | 0 | 1 | 3 | 0 | 4 | 0 |
| ahrs | C3 | s1 | 3 | 0 | 2 | 12 | 0 | 14 | 0 |
| ahrs | C3 | s2 | 1 | 0 | 2 | 4 | 0 | 6 | 0 |
| **median** | **C0** | | 0 | 0 | 1.5 | 1.5 | 0 | 3.5 | 0 |
| **median** | **C3** | | 0.5 | 0 | 2 | 3.5 | 0 | 8.5 | 0 |
| **median** | **C3+pick** | | 1 | 0 | 2.5 | 2 | 0 | 4 | 0.5 |
| **median** | **C3+stop** | | 0 | 0 | 2 | 0.5 | 0 | 4 | 0 |

## Wasted spend

Each agent's spend times the share of its added lines that another agent later overwrote in an unneeded overwrite (capped at 1), summed over agents.

| repo | cond | seed | solved stages | $ per solved stage | wasted $ (within-round) | wasted share (within-round) | wasted $ per solved stage (within-round) | wasted $ (all) | wasted share (all) | wasted $ per solved stage (all) |
|---|---|---|---|---|---|---|---|---|---|---|
| yarl | C0 | s1 | 30 | 0.011 | 0.000 | 0.000 | 0.0000 | 0.005 | 0.017 | 0.0002 |
| yarl | C0 | s2 | 30 | 0.008 | 0.000 | 0.000 | 0.0000 | 0.008 | 0.032 | 0.0003 |
| yarl | C3+pick | s1 | 30 | 0.019 | 0.003 | 0.004 | 0.0001 | 0.032 | 0.055 | 0.0011 |
| yarl | C3+pick | s2 | 30 | 0.018 | 0.021 | 0.039 | 0.0007 | 0.024 | 0.043 | 0.0008 |
| yarl | C3+stop | s1 | 30 | 0.014 | 0.000 | 0.001 | 0.0000 | 0.000 | 0.001 | 0.0000 |
| yarl | C3+stop | s2 | 30 | 0.014 | 0.000 | 0.001 | 0.0000 | 0.004 | 0.010 | 0.0001 |
| yarl | C3 | s1 | 30 | 0.027 | 0.030 | 0.037 | 0.0010 | 0.033 | 0.040 | 0.0011 |
| yarl | C3 | s2 | 30 | 0.027 | 0.024 | 0.030 | 0.0008 | 0.027 | 0.033 | 0.0009 |
| ahrs | C0 | s1 | 30 | 0.025 | 0.000 | 0.000 | 0.0000 | 0.001 | 0.001 | 0.0000 |
| ahrs | C0 | s2 | 30 | 0.021 | 0.000 | 0.000 | 0.0000 | 0.000 | 0.000 | 0.0000 |
| ahrs | C3+pick | s1 | 30 | 0.046 | 0.002 | 0.002 | 0.0001 | 0.002 | 0.002 | 0.0001 |
| ahrs | C3+pick | s2 | 27 | 0.070 | 0.003 | 0.002 | 0.0001 | 0.013 | 0.007 | 0.0005 |
| ahrs | C3+stop | s1 | 28 | 0.054 | 0.001 | 0.001 | 0.0001 | 0.001 | 0.001 | 0.0001 |
| ahrs | C3+stop | s2 | 28 | 0.067 | 0.001 | 0.001 | 0.0000 | 0.004 | 0.002 | 0.0001 |
| ahrs | C3 | s1 | 27 | 0.098 | 0.002 | 0.001 | 0.0001 | 0.057 | 0.022 | 0.0021 |
| ahrs | C3 | s2 | 30 | 0.064 | 0.020 | 0.011 | 0.0007 | 0.034 | 0.018 | 0.0011 |
| **median** | **C0** | | | 0.016 | 0.000 | 0.000 | 0.0000 | 0.003 | 0.009 | 0.0001 |
| **median** | **C3** | | | 0.046 | 0.022 | 0.020 | 0.0008 | 0.033 | 0.027 | 0.0011 |
| **median** | **C3+pick** | | | 0.033 | 0.003 | 0.003 | 0.0001 | 0.019 | 0.025 | 0.0006 |
| **median** | **C3+stop** | | | 0.034 | 0.001 | 0.001 | 0.0000 | 0.003 | 0.001 | 0.0001 |
