# Recount with the fixed detector

Recounted 2026-12-22 from saved logs, git histories and test replays. No new model or test runs.
Each cell shows **old → new**.

**What was wrong.** The detector matched lines by text. Two agents writing the same line in separate
working copies, or a line that also existed in the original code, could look like an overwrite.

**The fix.** Git history now decides. `git blame` names who wrote each removed line. A revert counts only if
the agent's own copy held the earlier removal. Moves and reformatting still keep the original author.

**Check.** Before the fix, 35 events had an agent changing an edit that was not in its working copy. After it, none do.
Six events whose commits are missing from the saved history still use text matching.

**Unlabelled** means the fixed detector found a real overwrite in a commit the test replay never ran, so its
effect on the tests is not known.

## Main changes

- Equal-caps pilot, same round: overwrites that broke a test fall from 17 to 7. Those 7
  are in just two runs: git-machete C4 (5) and ahrs C3 (2). "Unneeded" ones
  fall from 145 to 137, and reverts from 27 to 17.
- Cross-round counts barely move: 221 to 230 overwrites, and reverts stay at 42.
- First pilot: same-round overwrites 37 to 35, reverts 7 to 3.
- Money lost to same-round "unneeded" overwrites is unchanged at about $0.41 of $35.78. It still counts scratch files
  and useful clean-ups as waste (see `RESULTS.md`).

These replace the counts from the earlier blame check in `RESULTS.md` (8 breaking, 139 unneeded). That check could only
discard events. The fixed detector also corrects who was overwritten and finds overwrites the old one missed.

## First pilot (50488110781)

**Same round**

| condition | overwrites | unneeded | needed | breaking | unknown | unlabelled | reverts |
|---|---|---|---|---|---|---|---|
| C0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| C3 | 37 → 35 | 30 → 29 | 7 → 6 | 0 → 0 | 0 → 0 | 0 → 0 | 7 → 3 |
| **all** | 37 → 35 | 30 → 29 | 7 → 6 | 0 → 0 | 0 → 0 | 0 → 0 | 7 → 3 |

**Cross-round**

| condition | overwrites | unneeded | needed | breaking | unknown | unlabelled | reverts |
|---|---|---|---|---|---|---|---|
| C0 | 83 → 83 | 14 → 14 | 69 → 65 | 0 → 0 | 0 → 0 | 0 → 4 | 6 → 6 |
| C3 | 85 → 98 | 23 → 24 | 54 → 52 | 5 → 5 | 3 → 3 | 0 → 14 | 11 → 11 |
| **all** | 168 → 181 | 37 → 38 | 123 → 117 | 5 → 5 | 3 → 3 | 0 → 18 | 17 → 17 |

## Confirmation pilot, yoked budget (50756057575)

**Same round**

| condition | overwrites | unneeded | needed | breaking | unknown | unlabelled | reverts |
|---|---|---|---|---|---|---|---|
| C0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| C1 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| C2 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| C3 | 1 → 0 | 1 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| C3+log | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| C3+sib | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| C4 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| C6 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| **all** | 1 → 0 | 1 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |

**Cross-round**

| condition | overwrites | unneeded | needed | breaking | unknown | unlabelled | reverts |
|---|---|---|---|---|---|---|---|
| C0 | 32 → 31 | 2 → 2 | 29 → 27 | 0 → 0 | 1 → 1 | 0 → 1 | 4 → 4 |
| C1 | 10 → 10 | 3 → 3 | 7 → 7 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| C2 | 10 → 8 | 5 → 5 | 4 → 2 | 0 → 0 | 1 → 1 | 0 → 0 | 0 → 0 |
| C3 | 3 → 2 | 0 → 0 | 3 → 2 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| C3+log | 6 → 5 | 3 → 3 | 3 → 2 | 0 → 0 | 0 → 0 | 0 → 0 | 3 → 2 |
| C3+sib | 10 → 11 | 5 → 5 | 3 → 2 | 0 → 0 | 2 → 2 | 0 → 2 | 1 → 1 |
| C4 | 3 → 3 | 0 → 0 | 3 → 3 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| C6 | 6 → 5 | 3 → 3 | 3 → 2 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| **all** | 80 → 75 | 21 → 21 | 55 → 47 | 0 → 0 | 4 → 4 | 0 → 3 | 8 → 7 |

## Confirmation pilot, equal caps (50909979351)

**Same round**

| condition | overwrites | unneeded | needed | breaking | unknown | unlabelled | reverts |
|---|---|---|---|---|---|---|---|
| C0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| C1 | 20 → 20 | 20 → 20 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 1 → 1 |
| C2 | 28 → 20 | 21 → 20 | 1 → 0 | 6 → 0 | 0 → 0 | 0 → 0 | 4 → 1 |
| C3 | 36 → 34 | 27 → 26 | 7 → 5 | 2 → 2 | 0 → 0 | 0 → 1 | 1 → 0 |
| C3+log | 17 → 15 | 17 → 15 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 4 → 2 |
| C3+sib | 24 → 17 | 19 → 17 | 0 → 0 | 3 → 0 | 2 → 0 | 0 → 0 | 10 → 6 |
| C4 | 39 → 36 | 26 → 25 | 7 → 5 | 6 → 5 | 0 → 0 | 0 → 1 | 5 → 5 |
| C6 | 17 → 17 | 15 → 14 | 2 → 2 | 0 → 0 | 0 → 0 | 0 → 1 | 2 → 2 |
| **all** | 181 → 159 | 145 → 137 | 17 → 12 | 17 → 7 | 2 → 0 | 0 → 3 | 27 → 17 |

**Cross-round**

| condition | overwrites | unneeded | needed | breaking | unknown | unlabelled | reverts |
|---|---|---|---|---|---|---|---|
| C0 | 47 → 42 | 2 → 2 | 45 → 38 | 0 → 0 | 0 → 0 | 0 → 2 | 8 → 8 |
| C1 | 17 → 17 | 9 → 9 | 8 → 8 | 0 → 0 | 0 → 0 | 0 → 0 | 4 → 4 |
| C2 | 26 → 25 | 11 → 11 | 11 → 9 | 3 → 3 | 1 → 1 | 0 → 1 | 4 → 4 |
| C3 | 39 → 45 | 12 → 10 | 24 → 26 | 3 → 4 | 0 → 0 | 0 → 5 | 7 → 7 |
| C3+log | 28 → 29 | 7 → 7 | 20 → 20 | 1 → 1 | 0 → 0 | 0 → 1 | 6 → 6 |
| C3+sib | 28 → 34 | 13 → 13 | 14 → 14 | 1 → 1 | 0 → 0 | 0 → 6 | 6 → 6 |
| C4 | 22 → 24 | 4 → 3 | 18 → 17 | 0 → 0 | 0 → 0 | 0 → 4 | 7 → 7 |
| C6 | 14 → 14 | 2 → 2 | 12 → 12 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| **all** | 221 → 230 | 60 → 57 | 152 → 144 | 8 → 9 | 1 → 1 | 0 → 19 | 42 → 42 |

yarl C3 is left out above because its test replay is still pending. Its overwrites go 11 → 9 (same round) and 4 → 4 (cross-round).

Totals are sums over runs, and conditions in the first pilot have more than one seed. Per-run numbers are in `recount.json`.
