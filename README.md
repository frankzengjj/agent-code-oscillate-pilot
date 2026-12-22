# Do agent hierarchies make code oscillate? Pilot

Harness for a study of whether nesting depth in multi-agent coding systems causes agents to undo each
other's work over long-horizon maintenance, run on [SWE-CI](https://github.com/SKYLENAGE-AI/SWE-CI) tasks
replayed as chains of about 30 test milestones.

| ID | Topology | Max depth | Agents per epoch (forced mode) | Workspace |
|---|---|---|---|---|
| C0 | Single agent | 0 | 1 | shared |
| C1 | Orchestrator-worker | 1 | 7 (1 + 6) | shared, workers run one after another |
| C2 | Orchestrator-worker | 1 | 7 (1 + 6) | worktree per agent, merged back |
| C3 | Nested | 2 | 7 (1 + 3 + 3) | worktree per agent, merged back |
| C4 | Nested | 3 | 7 (1 + 2 + 2 + 2) | worktree per agent, merged back |
| C6 | Nested | 2 | 7 (1 + 3 + 3) | one shared working copy; siblings run at the same time, as in C3 |

C3 and C6 differ only in the workspace. In C6 every file change (an edit, a write or a bash command) runs
one at a time and is committed under its agent before the next starts, so siblings see each other's edits at
once, with no merge, and every edit keeps its author. Model calls still run in parallel.

Flags can be added to any condition id, e.g. `C3+log` or `C2+sib`:

- `+sib`, sibling context shown: a sub-agent's brief also holds its parent's own task and every
  assignment handed out in the same round, plus the reports of siblings that already finished
  (shared workspace only). Without it a sub-agent sees only its own instructions.
- `+log`, shared design log: agents record structural decisions with `log_decision` (with a reason, and
  `reverses` when undoing an earlier one). Every brief starts with the latest 40 entries, `read_design_log`
  shows all, and the log lasts for the whole run. It is held by the harness, outside the repository.

- `+stop`, stop rule: the harness stops the whole tree as soon as one agent's copy passes every test the
  round requires and breaks none that passed at its start. That copy becomes the main code and the rest is dropped.
- `+pick`, the tree picks its size: the root must delegate but chooses how many sub-agents to start (1 to 6 in C3).
  They may delegate or not, up to 7 agents and the condition's depth. It ignores `spawn_mode`.

**Matched agent count.** Each tree may hold 7 agents. A spawning agent with L levels below it and q agents
of quota may start min(max children, q // L) children and splits the rest of its quota among them, so in
forced mode every multi-agent condition builds exactly 7 agents at its full depth.

**Spend: equal caps, actual spend as an outcome** (`budget_mode=cap`, the default and the study design).
Every condition gets the same per-epoch cap (`epoch_budget_usd` and 150 turns, shared by the whole tree).
A single agent usually stops early while a tree uses its whole budget, so actual spend differs between
conditions; it is reported as an outcome ($ per solved stage, and the share wasted on unneeded rework from
the replay), not held equal.

`budget_mode=yoked` remains as an option: the workflow runs C0 first, and every other condition gets the
mean spend and turns of the C0 run's epochs in the same stage (floors: $0.005, 10 turns). The confirmation
pilot (run 50756057575) showed why it is not the design: at C0's spend about 90% of tree agents stopped on
budget, the roots made 1 edit across 21 runs, and same-round rework fell to 1 overwrite in 24 runs, so the
primary outcome could not be measured.

## How a run works

Each run follows SWE-CI's CI loop for up to `max_epochs` epochs:

1. Run the target commit's tests on the current code inside the task's Docker image.
2. Give a root agent the tests that should pass but don't.
3. The root agent works with bash and file tools. In C3 it also has `spawn_agents`; sub-agents get only
   the instructions their parent writes, work in their own copy, and are merged back when they finish.
4. Run the tests again, log the epoch, repeat.

All agents use the same model, effort, prompts and tools. Each epoch has one USD budget shared by every
agent in the tree, the same in both conditions, so differences are not just extra compute.

Every file change, whether made through `write_file`, `edit_file` or bash, is committed under the acting
agent's name and logged to `edits.jsonl`. Changes to `tests/` are reverted.

**When the code first passes.** After every change and merge the harness tests a clean export of that copy, until
one passes every test the round requires and breaks none that passed at the round's start. It logs what the round had
spent by that change (`first_pass` in `epochs.jsonl`), so the spend after it (`usd_after_pass`) needs no replay. This
happens in every condition; only `+stop` acts on it. Agents are not told the result. The official test run before and
after each round uses a clean export too, so ignored files an agent leaves behind (such as a compiled extension) can't
change which tests exist.

### Chained (long-horizon) runs

Single SWE-CI tasks are often solved in one to four epochs, which leaves little time for code to
oscillate. With `chain_stages` > 1 a run follows the task's own history instead: the first-parent
commits between the base and the target that changed `tests/` are candidate milestones, and
`chain_stages` of them, spread evenly and ending at the target, become stages. Stage 1 starts from the
base code with the first milestone's tests. When a stage's tests pass, or it has used its share of the
remaining epochs, the harness swaps in the next milestone's tests (committed as `harness`, not as an
agent edit) and the agents carry on from the code as they left it. The prompt says the test suite was
updated. Each stage's "should pass" set is what the milestone's own code passes in the task image;
milestones that pass nothing there are skipped. SWE-CI has at most five tasks per repository with
non-contiguous ranges, which is why stages come from commit history rather than from several tasks.
In this mode the task picker downloads every `code.zip` and picks tasks from distinct repositories
with the most test-changing commits.

### Chain health

When a stage's tests arrive the harness records how they fare against the code the agents wrote:
how many are new, how many carried over from the last stage, how many carried-over tests passed before
and fail now (the upstream test changed in a way that clashes with the agents' design), and how many
cannot even be collected. When the stage ends it records how many are still missing or erroring. A stage
where 20% or more of its tests are still unrunnable at the end counts as broken. Tests run with
`--continue-on-collection-errors`, so one unimportable test module no longer hides the rest of the suite.

## Metrics (`pilot/metrics.py`)

- **Undo event**: an edit deletes a non-trivial line that an earlier in-run edit added, or re-adds a line an
  earlier edit removed. One event per (edit, earlier edit) pair. It is **cross-agent** when the two edits
  came from different agent instances. Events are split by relation: `sibling`, `lineage` (ancestor or
  descendant), `cousin`, `cross_epoch` and `self`.
- **Strict counting** (default): lines are compared by their tokens, so reindents, spacing, quote style and
  trailing commas don't count. Moves and reorders (removed and added again in one edit, in any file, or by
  the same agent within one epoch), rewraps of up to 6 lines (bracket-only lines and split commas
  included) and extensions that keep every token of a line
  (`f(a)` to `f(a, retries=3)`) are not undos. Pure additions never are, including new lines inside an old
  block. `detect_undos(edits, strict=False)` gives the first pilot detector for comparison.
- **Who wrote a line** comes from the run's git history when it is available (`detect_undos(edits, repo=...)`,
  `pilot/history.py`): `git blame` names the author of each removed line, and a revert needs the earlier
  removal in the agent's own working copy. `compute_run_metrics` and the replay both use it. Without `repo`,
  lines are matched by text only, which miscounts the same text written in separate copies.
- **Overwrite** = a delete event, **revert** = a re-add event, both cross-agent.
- **Same-line churn**: lines touched 2+ times within 3 epochs (moves and reformatting excluded).
- **Depth**: maximum depth reached, and effective depth (deepest level whose agents edited code or delegated).
- **ANC**: SWE-CI's average normalized change in passing target tests.
- **Cost**: tokens and USD from every API call.

This detector is deliberately simple. The main study should validate it on hand-labelled events.

### Test replay (`pilot/replay.py`, workflow `replay`)

Splits each cross-agent overwrite of a saved run by what it did to the tests, with no model calls. From the
run's `history.bundle` it takes B (code just before the overwriting edit), E (right after it) and A (the
overwriting agent's last commit that round, i.e. what it handed back). Each state's tests run twice; tests
whose result differs are dropped as flaky. With broke = passing at B and not at A, and fixed = passing at A
and not at B: **breaking** if anything broke, **needed** if nothing broke and something was fixed,
**unneeded** if no test changed, **unknown** if a state could not be tested. The same split with E instead
of A is the edit-level check. **Wasted spend**: each agent's spend times the share of the lines it added that
another agent later overwrote in an unneeded overwrite (capped at 1), summed over agents; reported in USD, as
a share of the run's spend and per solved stage, within-round and overall. The pilot workflow starts the
replay by itself once its results are saved; it can also be started from Actions > replay with a pilot run's
id. Results go to the `results` branch under `runs/<id>/replay`.

## Setup

1. Add a repository secret (Settings → Secrets and variables → Actions): `OPENROUTER_API_KEY` for the
   default `openrouter` provider, or `ANTHROPIC_API_KEY` with `provider=anthropic`. Both go through the
   Anthropic SDK; OpenRouter is reached at its Anthropic-compatible Messages endpoint
   (`https://openrouter.ai/api/v1/messages`) and the model id is mapped to `anthropic/claude-opus-5.5`.
   With OpenRouter, the cost it reports for each call is what counts against the epoch budget.
   Non-Claude models work too: pass the full OpenRouter id, e.g. `deepseek/deepseek-v4.1-flash`.
   Claude-only settings (cache breakpoints) are then left out; set `effort` to `none` if the model rejects it.
   The workflow's first step is a preflight that checks the model id and does one tool-call round trip,
   so a model that can't use tools fails in a minute instead of after the matrix starts.
2. Actions → **pilot** → Run workflow. Defaults: auto-pick 3 tasks, `["C0","C3"]`, seeds `[1,2]`,
   `claude-opus-5-5` at `high` effort, 6 epochs, $1.00 per epoch, 4 jobs at a time.
3. Each cell is one job (6-hour GitHub limit; the harness stops starting epochs after 320 minutes). The
   **report** job writes the table and both verdicts to the run summary and uploads `pilot-report`.
   Each cell also uploads its logs, every agent's trajectory and a git bundle of the full history.
   The report job also commits all of it to the `results` branch under `runs/<run id>/`.

**Cost ceiling with defaults**: 12 runs × 6 epochs × $1.00 = **$72** at most. To test the pipeline
cheaply first, run with one task id, `seeds=[1]`, `max_epochs=1`.

GitHub Actions minutes are free in public repositories. The `ci` workflow runs the offline tests (fake model,
no Docker, no API key) on every push.

## Local use

```bash
pip install -r requirements.txt
python -m pytest -q tests                       # offline
python -m pilot.swe_ci --n 3                    # list the auto-picked tasks
python -m pilot.run --task-id <id> --condition C3 --seed 1 --max-epochs 1   # needs Docker and an API key
python -m pilot.report runs
```

## Isolation

Each agent with its own copy works in a separate repository, holding only the history it started from, with no remote.
Every agent also has its own container, with only its copy mounted, always at `/workspace/repo`. So it cannot read other
agents' branches, folders or `/tmp`. (Up to run 50909979351 agents shared one git store and one container, and could.)
The harness collects all commits in `store.git`, which no container mounts; `history.bundle` is made from it.

Agents run in the task's Docker image with **no network** (`--network none`), and the container mounts
only that agent's working copy. The target commit, the dataset (whose `code.zip` holds the full upstream
history), run metadata and every agent's transcript stay outside it. Without this, agents in the first
test run downloaded the upstream project and copied the answer.

In `spawn_mode=forced`, an agent that is allowed to delegate cannot edit files or finish until it has
called `spawn_agents`: edit tools return an error, bash file changes are undone, and it is reminded.

## Known limits

- The model API has no sampling seed, so "seed" is a replicate label (it only changes the order of the
  failing-test list).
- Refusal fallbacks to another model are off, so one model does all the work; refusals end the agent and are logged.
- Merge conflicts are not auto-resolved: the merge is aborted and the parent sees the child's diff.
- The test list uses JUnit names (`tests.test_x::test_name`), not pytest node ids.
