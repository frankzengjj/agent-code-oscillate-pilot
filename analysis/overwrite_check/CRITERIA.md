# Hand-check of "unneeded" overwrites: criteria

Written before any sampled overwrite was read. Changes made after that are listed at the bottom.

**Question.** The test replay calls an overwrite "unneeded" when no test result changed. Is it
really waste, or a useful change that the tests cannot see?

**Population.** Within-round overwrites labelled unneeded in the replay of run 50909979351:
145 events in 118 commits, 20 repo x condition cells (C0 has none by design; yarl C3 is not replayed).

**Sample.** One event drawn at random from each of the 20 cells (`sample.py`, fixed seed). No
replacement of dull or awkward draws. Small cells are over-represented this way, so the result is
also given weighted by cell size.

**Rater.** Claude, one pass, not a human and not blind to the condition (agent ids show the tree).

**What the rater reads.** The lines the first agent wrote, the overwriting commit's diff, the
overwriting agent's finished code, and its transcript around the edit for the stated reason.
A stated reason is a claim to check against the code, not evidence. Where behaviour is in
question, both versions are run if practical.

## Label 1: was the overwriting change useful?

| label | meaning |
|---|---|
| useful-behaviour | Behaviour differs, and the new one is more correct for the task or for plausible inputs. No test covers it. |
| useful-quality | Same behaviour, but a concrete improvement one can name: removes duplicated or dead code, corrects a false comment or doc, clearly simplifies, matches a repo convention. |
| waste-lateral | Swaps one adequate version for another with no nameable gain: rewording, renaming, equivalent logic, taste. |
| waste-harmful | The new version is worse: loses correct behaviour, information or clarity. |
| artifact | Not a real overwrite of the other agent's work: a detector mistake, or scratch/generated files. |
| unclear | The evidence does not settle it. |

- Judge the change to the overwritten lines, not other work in the same commit. If those lines had to
  change for a useful change elsewhere in the commit, that counts as useful.
- "Tidying up" counts as useful-quality only if the gain can be named in one concrete sentence.
- Ties go to useful, against the paper's claim. Every tie is flagged borderline.

## Label 2: why was the first version replaced?

first-was-wrong, first-was-incomplete, duplicate-work (two agents did the same thing),
polish, changed-mind (a different design), other.

This is separate because a useful overwrite can still mean the first agent's work was thrown away.

## Changes after rating started

- None to the labels or sample. Added `ownership.py`, a git blame check of all 181 overwrites, after the first
  read showed events whose lines the named agent had not written. Its result decided 3 of the 4 artifact labels.
