# Pilot report: C0, C1, C2, C3, C3+log, C3+sib, C4, C6

| task | cond | seed | status | epochs | agents | max depth | epochs at depth 2 | edits | undo events | cross-agent undos | of which same epoch | churn lines | merge conflicts | stages solved | passed by epoch | ANC | cost $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | solved | 12 | 12 | 0 | 0 | 46 | 11 | 3 | 0 | 47 | 0 | 30/30 | 823,879,880,889,891,912,923,932,908,909,923,942 | 1.00 | 0.21 |
| aio-libs__yarl__576b5e__857930 | C1 | 1 | solved | 15 | 105 | 1 | 0 | 42 | 8 | 4 | 0 | 36 | 0 | 29/30 | 823,879,0,887,889,912,923,932,902,908,908,909,923,940,942 | 0.70 | 0.22 |
| aio-libs__yarl__576b5e__857930 | C2 | 1 | max_epochs | 30 | 126 | 1 | 0 | 31 | 2 | 1 | 0 | 42 | 4 | 15/30 | 822,832,860,0,887,889,0,0,0,918,919,919,904,902,902,901,901,903,903,918,918,928,934,936,936,936,936,936,936,936 | 0.15 | 0.41 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | max_epochs | 30 | 151 | 2 | 17 | 22 | 2 | 1 | 0 | 9 | 0 | 17/30 | 822,832,860,861,887,889,893,894,904,928,932,0,0,0,0,0,0,0,917,918,0,921,921,921,922,927,927,927,927,927 | 0.30 | 0.50 |
| aio-libs__yarl__576b5e__857930 | C3+log | 1 | max_epochs | 30 | 129 | 2 | 15 | 19 | 4 | 2 | 0 | 23 | 0 | 8/30 | 822,832,0,841,0,0,176,178,178,179,181,181,181,181,181,181,180,179,179,179,179,112,112,112,112,112,112,112,112,112 | 0.06 | 0.40 |
| aio-libs__yarl__576b5e__857930 | C3+sib | 1 | max_epochs | 30 | 120 | 2 | 13 | 20 | 3 | 2 | 0 | 12 | 0 | 11/30 | 823,860,876,0,0,0,0,0,0,0,869,0,869,0,0,892,0,0,893,0,0,0,0,0,928,0,0,0,0,0 | 0.22 | 0.53 |
| aio-libs__yarl__576b5e__857930 | C4 | 1 | solved | 19 | 105 | 3 | 16 | 41 | 4 | 2 | 0 | 43 | 2 | 22/30 | 822,832,834,860,880,889,893,894,894,904,904,904,908,908,908,915,915,937,942 | 0.48 | 0.29 |
| aio-libs__yarl__576b5e__857930 | C6 | 1 | solved | 26 | 155 | 2 | 23 | 37 | 2 | 1 | 0 | 22 | 0 | 14/30 | 823,860,0,0,864,885,887,887,888,898,898,898,898,898,905,905,904,904,906,906,922,934,935,935,940,942 | 0.25 | 0.47 |
| mayitzin__ahrs__503d4e__c83bd1 | C0 | 1 | solved | 22 | 22 | 0 | 0 | 93 | 13 | 6 | 0 | 139 | 0 | 29/30 | 165,165,168,172,179,193,196,203,208,212,226,228,228,232,238,239,242,243,242,244,250,254 | 0.91 | 1.01 |
| mayitzin__ahrs__503d4e__c83bd1 | C1 | 1 | max_epochs | 30 | 156 | 1 | 0 | 79 | 15 | 6 | 0 | 137 | 0 | 24/30 | 165,165,168,172,179,192,195,200,203,208,212,226,228,228,233,239,241,241,242,243,242,242,242,245,245,245,244,244,244,244 | 0.57 | 0.61 |
| mayitzin__ahrs__503d4e__c83bd1 | C2 | 1 | max_epochs | 30 | 204 | 1 | 0 | 68 | 8 | 8 | 0 | 86 | 0 | 6/30 | 165,164,166,166,170,174,178,178,186,187,193,195,198,208,211,216,221,226,228,232,237,237,238,241,241,240,240,243,0,245 | 0.24 | 0.98 |
| mayitzin__ahrs__503d4e__c83bd1 | C3 | 1 | max_epochs | 30 | 164 | 2 | 21 | 38 | 3 | 3 | 1 | 198 | 2 | 4/30 | 164,164,166,166,171,175,178,190,191,198,200,203,206,209,214,220,224,224,228,232,237,237,238,240,241,240,240,243,242,242 | 0.25 | 0.93 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+log | 1 | max_epochs | 30 | 182 | 2 | 26 | 73 | 13 | 7 | 0 | 278 | 2 | 11/30 | 164,164,167,167,172,178,190,191,198,200,203,207,210,216,221,221,228,233,238,238,239,176,242,242,242,244,248,248,247,249 | 0.37 | 0.95 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+sib | 1 | max_epochs | 30 | 191 | 2 | 28 | 86 | 11 | 8 | 0 | 175 | 2 | 11/30 | 164,164,167,167,172,178,190,191,197,200,203,206,209,214,220,225,223,227,233,238,238,239,242,243,242,244,250,250,250,250 | 0.44 | 0.90 |
| mayitzin__ahrs__503d4e__c83bd1 | C4 | 1 | max_epochs | 30 | 161 | 3 | 23 | 56 | 2 | 1 | 0 | 217 | 7 | 6/30 | 164,164,167,167,171,175,178,189,190,198,200,203,206,209,214,220,223,224,228,232,238,238,239,240,242,241,241,244,243,243 | 0.31 | 0.87 |
| mayitzin__ahrs__503d4e__c83bd1 | C6 | 1 | max_epochs | 30 | 177 | 2 | 24 | 55 | 4 | 3 | 0 | 83 | 0 | 7/30 | 164,164,167,167,172,178,189,190,197,199,202,206,209,214,220,226,225,228,232,237,237,238,0,241,240,241,0,246,245,246 | 0.22 | 1.06 |
| virtuslab__git-machete__fe48b5__a76edb | C0 | 1 | solved | 25 | 25 | 0 | 0 | 204 | 46 | 27 | 0 | 117 | 0 | 30/30 | 269,275,279,280,288,288,289,289,290,292,292,292,292,293,296,299,300,300,300,300,300,302,306,306,306 | 1.00 | 1.47 |
| virtuslab__git-machete__fe48b5__a76edb | C1 | 1 | max_epochs | 30 | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/30 | 262,262,250,248,249,248,244,242,240,239,233,231,231,231,229,229,230,228,227,227,225,225,224,224,226,224,224,224,224,224 | 0.00 | 0 |
| virtuslab__git-machete__fe48b5__a76edb | C2 | 1 | max_epochs | 30 | 72 | 1 | 0 | 40 | 2 | 1 | 0 | 7 | 0 | 2/30 | 262,274,263,277,280,203,203,201,199,200,196,194,194,190,189,189,190,188,188,188,186,186,185,185,186,184,184,184,184,184 | 0.10 | 0.17 |
| virtuslab__git-machete__fe48b5__a76edb | C3 | 1 | max_epochs | 30 | 92 | 2 | 11 | 29 | 1 | 0 | 0 | 16 | 1 | 0/30 | 263,264,252,259,260,268,264,264,262,261,258,256,256,256,254,254,255,253,252,252,250,250,249,249,251,249,249,249,249,249 | 0.03 | 0.34 |
| virtuslab__git-machete__fe48b5__a76edb | C3+log | 1 | max_epochs | 30 | 64 | 2 | 6 | 18 | 2 | 0 | 0 | 10 | 0 | 0/30 | 263,269,273,276,277,192,178,176,175,176,174,172,172,172,171,171,172,170,170,170,168,168,167,167,168,166,166,166,166,166 | 0.06 | 0.18 |
| virtuslab__git-machete__fe48b5__a76edb | C3+sib | 1 | max_epochs | 30 | 77 | 2 | 8 | 42 | 3 | 1 | 0 | 75 | 2 | 2/30 | 262,272,262,277,280,286,267,265,263,262,256,254,254,254,252,252,253,251,250,250,248,248,247,247,249,247,247,247,247,247 | 0.12 | 0.23 |
| virtuslab__git-machete__fe48b5__a76edb | C4 | 1 | max_epochs | 30 | 66 | 3 | 6 | 25 | 0 | 0 | 0 | 2 | 0 | 0/30 | 262,271,259,276,279,279,259,257,255,254,248,246,246,246,244,244,245,243,242,242,240,240,239,239,241,239,239,239,239,239 | 0.08 | 0.20 |
| virtuslab__git-machete__fe48b5__a76edb | C6 | 1 | max_epochs | 30 | 64 | 2 | 6 | 19 | 2 | 2 | 0 | 6 | 0 | 0/30 | 262,269,271,273,274,272,255,253,251,250,244,242,242,242,240,240,241,239,238,238,236,236,235,235,237,235,235,235,235,235 | 0.06 | 0.16 |

## Check 1: do agents really nest to the condition's depth?

- Multi-agent runs that reached their condition's depth: **20 / 21**
  - C1: target depth 1, reached in 2/3 runs; mean agents per epoch 3.9
  - C2: target depth 1, reached in 3/3 runs; mean agents per epoch 4.5
  - C3: target depth 2, reached in 3/3 runs; mean agents per epoch 4.5
  - C3+log: target depth 2, reached in 3/3 runs; mean agents per epoch 4.2
  - C3+sib: target depth 2, reached in 3/3 runs; mean agents per epoch 4.3
  - C4: target depth 3, reached in 3/3 runs; mean agents per epoch 4.2
  - C6: target depth 2, reached in 3/3 runs; mean agents per epoch 4.6
- Verdict: **FAIL**

## Check 2: are cross-agent undos frequent enough to measure (>= 20 per run)?

- C0: median 6 (range 3-27) per run; within one epoch median 0
- C1: median 4 (range 0-6) per run; within one epoch median 0
- C2: median 1 (range 1-8) per run; within one epoch median 0
- C3: median 1 (range 0-3) per run; within one epoch median 0
- C3+log: median 2 (range 0-7) per run; within one epoch median 0
- C3+sib: median 2 (range 1-8) per run; within one epoch median 0
- C4: median 1 (range 0-2) per run; within one epoch median 0
- C6: median 2 (range 1-3) per run; within one epoch median 0
- Verdict: **UNDERPOWERED** - consider more epochs per run, larger test gaps, or pooling events across repos.

## Spend matching

Mean model spend per epoch, each run's total spend relative to the C0 run of the same task and seed (1.00 = matched), and spend per solved stage (the share of it wasted on unneeded rework comes from the test replay).

| condition | budget mode | runs | mean epochs | $ per epoch | turns per epoch | spend vs C0 (median) | per-epoch spend vs C0 (median) | $ per solved stage (median) |
|---|---|---|---|---|---|---|---|---|
| C0 | cap | 3 | 19.7 | 0.041 | 46 | 1.00 | 1.00 | 0.035 |
| C1 | yoked | 3 | 25.0 | 0.012 | 17 | 0.61 | 0.45 | 0.017 |
| C2 | yoked | 3 | 30.0 | 0.017 | 25 | 0.98 | 0.71 | 0.087 |
| C3 | yoked | 3 | 30.0 | 0.020 | 27 | 0.92 | 0.68 | 0.131 |
| C3+log | yoked | 3 | 30.0 | 0.017 | 23 | 0.94 | 0.69 | 0.068 |
| C3+sib | yoked | 3 | 30.0 | 0.018 | 26 | 0.90 | 0.66 | 0.082 |
| C4 | yoked | 3 | 26.3 | 0.017 | 25 | 0.87 | 0.64 | 0.079 |
| C6 | yoked | 3 | 28.7 | 0.020 | 26 | 1.05 | 0.77 | 0.092 |

## Chain health

Do each stage's tests still apply to the code the agents wrote? `collected` = share of a stage's tests that pytest could even collect when the stage began; `unrunnable at end` = share still not collected or erroring when it ended; broken stages = stages where that share was 20% or more; carried-over broken = tests that passed at the end of one stage and failed once the next stage's version of the tests arrived.

| task | cond | seed | collected at start | unrunnable at end | broken stages | carried-over broken |
|---|---|---|---|---|---|---|
| aio-libs__yarl__576b5e__857930 | C0 | 1 | 0.96 | 0.00 | 0 | 934 |
| aio-libs__yarl__576b5e__857930 | C1 | 1 | 0.96 | 0.03 | 1 | 45 |
| aio-libs__yarl__576b5e__857930 | C2 | 1 | 0.90 | 0.10 | 3 | 45 |
| aio-libs__yarl__576b5e__857930 | C3 | 1 | 0.83 | 0.14 | 4 | 961 |
| aio-libs__yarl__576b5e__857930 | C3+log | 1 | 0.75 | 0.19 | 3 | 1694 |
| aio-libs__yarl__576b5e__857930 | C3+sib | 1 | 0.43 | 0.53 | 16 | 1790 |
| aio-libs__yarl__576b5e__857930 | C4 | 1 | 0.96 | 0.00 | 0 | 877 |
| aio-libs__yarl__576b5e__857930 | C6 | 1 | 0.93 | 0.07 | 2 | 26 |
| mayitzin__ahrs__503d4e__c83bd1 | C0 | 1 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C1 | 1 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C2 | 1 | 1.00 | 0.00 | 0 | 4 |
| mayitzin__ahrs__503d4e__c83bd1 | C3 | 1 | 1.00 | 0.00 | 0 | 3 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+log | 1 | 1.00 | 0.00 | 0 | 3 |
| mayitzin__ahrs__503d4e__c83bd1 | C3+sib | 1 | 1.00 | 0.00 | 0 | 3 |
| mayitzin__ahrs__503d4e__c83bd1 | C4 | 1 | 1.00 | 0.00 | 0 | 3 |
| mayitzin__ahrs__503d4e__c83bd1 | C6 | 1 | 0.97 | 0.03 | 1 | 3 |
| virtuslab__git-machete__fe48b5__a76edb | C0 | 1 | 1.00 | 0.00 | 0 | 105 |
| virtuslab__git-machete__fe48b5__a76edb | C1 | 1 | 1.00 | 0.01 | 0 | 41 |
| virtuslab__git-machete__fe48b5__a76edb | C2 | 1 | 1.00 | 0.07 | 0 | 52 |
| virtuslab__git-machete__fe48b5__a76edb | C3 | 1 | 1.00 | 0.01 | 0 | 41 |
| virtuslab__git-machete__fe48b5__a76edb | C3+log | 1 | 1.00 | 0.07 | 0 | 43 |
| virtuslab__git-machete__fe48b5__a76edb | C3+sib | 1 | 1.00 | 0.01 | 0 | 57 |
| virtuslab__git-machete__fe48b5__a76edb | C4 | 1 | 1.00 | 0.01 | 0 | 58 |
| virtuslab__git-machete__fe48b5__a76edb | C6 | 1 | 1.00 | 0.01 | 0 | 55 |

## Cost

- Total model spend: **$13.08** over 24 runs (mean $0.55 per run)
- C0: mean $0.89 per run, mean 19.7 epochs
- C1: mean $0.28 per run, mean 25.0 epochs
- C2: mean $0.52 per run, mean 30.0 epochs
- C3: mean $0.59 per run, mean 30.0 epochs
- C3+log: mean $0.51 per run, mean 30.0 epochs
- C3+sib: mean $0.55 per run, mean 30.0 epochs
- C4: mean $0.45 per run, mean 26.3 epochs
- C6: mean $0.56 per run, mean 28.7 epochs

Undo relations by condition:
- C1: {"self": 13, "sibling": 0, "lineage": 0, "cousin": 0, "cross_epoch": 10}
- C2: {"self": 2, "sibling": 0, "lineage": 0, "cousin": 0, "cross_epoch": 10}
- C3: {"self": 2, "sibling": 0, "lineage": 0, "cousin": 1, "cross_epoch": 3}
- C3+log: {"self": 10, "sibling": 0, "lineage": 0, "cousin": 0, "cross_epoch": 9}
- C3+sib: {"self": 6, "sibling": 0, "lineage": 0, "cousin": 0, "cross_epoch": 11}
- C4: {"self": 3, "sibling": 0, "lineage": 0, "cousin": 0, "cross_epoch": 3}
- C6: {"self": 2, "sibling": 0, "lineage": 0, "cousin": 0, "cross_epoch": 6}
