# Are the "unneeded" overwrites waste? Hand-check of 20

Run 50909979351, within-round overwrites that changed no test result. Checked 2026-12-22.
**The rater was Claude, in one pass. No human has checked these labels.** Criteria and sample were
committed before any overwrite was read (`CRITERIA.md`, `sample.json`).

## Answer

Mostly not waste. "No test changed" cannot be reported as "unneeded" or "wasted".

| label | of 20 | |
|---|---|---|
| useful clean-up | 13 | 8 clear, 5 borderline |
| waste | 3 | |
| counting mistake, not an overwrite of the other agent's work | 4 | |

- Of the 16 real overwrites, 3 were waste. If every borderline case is called waste instead, it is 8 of 16.
- None of the 20 was a behaviour change the tests missed. All the useful ones are tidying: removing
  duplicates, dead code or false documentation.
- 5 of the 16 happened because two agents had written the same or nearly the same thing. There the
  overwrite was useful, but the duplicated work before it was a real cost of splitting the task.
- 20 cases is a small sample: the 95% interval for 3 of 20 is 5% to 36%. Small cells are over-represented;
  weighted by cell size, waste is 10%.

> The detector has since been fixed. Use the counts in `RECOUNT.md`, not the ones in the next section.

## Problems found in the counts (all 181 within-round overwrites, checked with git blame)

`ownership.py` checks who really wrote each removed line. The detector matches lines by text and ignores
which working copy they were in.

| test effect | reported | false: own or older lines | remaining |
|---|---|---|---|
| unneeded | 145 | 6 | 139 |
| needed | 17 | 4 | 13 |
| breaking | 17 | 9 | 8 |
| unknown | 2 | 2 | 0 |
| total | 181 | 21 | 160 |

- Six of the nine false "breaking" cases are ahrs C2: agents removed their own temporary stubs in separate copies.
- All 7 overwrites between siblings are false.
- 6 more events are real but name the wrong agent.
- The check does not catch reorders such as yarl-C6-0, so a few more of the 139 may be false.
- 19 of the 145 "unneeded" events are deletions of scratch files (notes, throwaway scripts). They hold 1,775 of
  the 2,114 overwritten lines (84%).
- Leaving out scratch files and false events, wasted spend within rounds falls from $0.41 to $0.27 of $35.78
  (1.2% to 0.7%). That still counts useful clean-ups as waste.

## Examples to check

**Clear waste: git-machete-C6-2.** Two agents were given the same fix. The second found it already done and wrote:
"To ensure the fix is clearly present and clean, I'll simplify it to a single inline message."

```diff
-            invalid_branches_formatted = ', '.join(bold(branch) for branch in invalid_branches)
-            print(f"Warning: sliding invalid {invalid_branches_noun} {invalid_branches_formatted} "
-                  f"out of the branch layout file", file=sys.stderr)
+            print(f"Warning: sliding invalid {invalid_branches_noun} "
+                  f"{', '.join(bold(branch) for branch in invalid_branches)} out of the branch layout file",
+                  file=sys.stderr)
```

**Clear useful: yarl-C1-8.** The docs claim was false. Running it, `URL("http://e.com/path") - URL("http://e.com/path/to/")`
gives `..`, which joins back to `http://e.com/path/`, not the original.

```diff
-   (the target URL) and ``other`` (the base URL).  Joining the result
-   onto ``other`` yields ``self``.
+   (the target URL) and ``other`` (the base URL).  The query and fragment
+   of ``self`` are preserved.
```

**Clear useful: git-machete-C3-0.** Two children each wrote an abort check, differing only in the qualifier name. The
root replaced both with one helper.

**Borderline: git-machete-C3+log-10.** `str(self.qualifiers)` was computed three times per method; the parent stored it
in a variable. Real, but tiny. Counted as useful.

**Borderline: ahrs-C3+sib-16.** A 14-line docstring on a private helper became one line. That matches the helpers
around it but drops the list of errors raised. Counted as useful.

**Borderline: yarl-C2-4.** The parent removed `-- by :user:`bdraco`` from a changelog entry because the child had made
up the credit, although every other entry has one. Counted as useful.

## All 20

| overwrite | label | why it was replaced | what happened |
|---|---|---|---|
| ahrs-C1-7 | useful clean-up (borderline) | polish | Calls the function by its new main name instead of its legacy alias, and drops the comment that excused the alias. |
| ahrs-C2-2 | counting mistake | - | The deleted duplicate checks came from the original repo. The child had added the same text a few lines up, so the detector took them for the child's. (The edit itself is a sound clean-up.) |
| ahrs-C3-9 | counting mistake | - | The agent changed its own line in its own copy. A different agent had written the same text in a separate copy. |
| ahrs-C3+log-7 | counting mistake | - | The deleted zero check came from the original repo. The child's identical check, earlier in the function, stays. (The edit itself is a sound clean-up.) |
| ahrs-C3+sib-16 | useful clean-up (borderline) | polish | Cuts a 14-line docstring on a private helper to one line, like the helpers around it. Some detail on which errors are raised is lost. |
| ahrs-C4-20 | useful clean-up | polish | Each vector had its type checked twice in a row; now once. |
| ahrs-C6-5 | waste | polish | Renames a parameter from srange to slant_range. The agent asked itself whether it was worth the churn. |
| git-machete-C1-2 | useful clean-up | changed-mind | Removes two methods nothing calls, which repeated existing true/false attributes. |
| git-machete-C2-3 | useful clean-up | duplicate-work | Replaces a copied abort check with one shared helper. |
| git-machete-C3-0 | useful clean-up | duplicate-work | Two children wrote nearly the same abort check; the root merges them into one helper. |
| git-machete-C3+log-10 | useful clean-up (borderline) | polish | Stores a value in a variable instead of recomputing it three times per method. The gain is tiny. |
| git-machete-C3+sib-1 | useful clean-up | duplicate-work | Replaces a copied abort check with a shared helper. (The lines were another child's than the one the detector named.) |
| git-machete-C4-8 | waste | polish | Guards against a crash that cannot happen: the parser always sets that value. Both versions behave the same when run. |
| git-machete-C6-2 | waste | duplicate-work | Two agents got the same fix. The second found it done and rewrote it so that it had a change to report. |
| yarl-C1-8 | useful clean-up | first-was-wrong | Removes a false claim from the docs. Running the code shows the claim fails for some URLs. |
| yarl-C2-4 | useful clean-up (borderline) | first-was-wrong | Removes an author credit the child had made up, though every other entry in the repo carries one. |
| yarl-C3+log-1 | useful clean-up (borderline) | polish | Adds a missing 'the' to a docs sentence. |
| yarl-C3+sib-3 | useful clean-up | duplicate-work | Two children each wrote a changelog entry for the same change; the root deletes one. |
| yarl-C4-8 | useful clean-up | polish | Replaces six lines with one that does the same; the removed steps were redundant. |
| yarl-C6-0 | counting mistake | - | Reorders lines in a docs example to match the real output. A closing bracket moved with them, so the detector missed that it was a reorder. |

## Limits

- The rater could see which condition each case came from.
- Ties went to "useful", against the paper's claim.
- yarl C3 is missing from the replay, so it is not in the sample.
- One seed, one model, three repos.
