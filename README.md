# Do agent hierarchies make code oscillate? Pilot

Pilot for a study of whether nesting depth in multi-agent coding systems causes agents to undo each
other's work over long-horizon maintenance. It compares two conditions on 3 [SWE-CI](https://github.com/SKYLENAGE-AI/SWE-CI)
tasks × 2 replicates:

| ID | Topology | Max depth | Agents per epoch | Workspace |
|---|---|---|---|---|
| C0 | Single agent | 0 | 1 | shared |
| C3 | Nested | 2 | up to 7 (3 children per spawn) | worktree per agent, merged back |

C1, C2 and C4 from the proposal are defined in `pilot/config.py` too, so the main study can reuse the harness.

The pilot answers two questions before the main runs are paid for:

1. **Do agents really nest?** Share of C3 runs and epochs that reach depth 2. If they don't, rerun with
   `spawn_mode=forced` (scripted spawning).
2. **Is oscillation frequent enough to measure?** Cross-agent undo events per run. Fewer than about 20 per
   run means the main study is underpowered at this scale.

It also measures cost per run, which sets how many repos and seeds the main study can afford.

## How a run works

Each run follows SWE-CI's CI loop for up to `max_epochs` epochs:

1. Run the target commit's tests on the current code inside the task's Docker image.
2. Give a root agent the tests that should pass but don't.
3. The root agent works with bash and file tools. In C3 it also has `spawn_agents`; sub-agents get only
   the instructions their parent writes, work in their own git worktree, and are merged back when they finish.
4. Run the tests again, log the epoch, repeat.

All agents use the same model, effort, prompts and tools. Each epoch has one USD budget shared by every
agent in the tree, the same in both conditions, so differences are not just extra compute.

Every file change, whether made through `write_file`, `edit_file` or bash, is committed under the acting
agent's name and logged to `edits.jsonl`. Changes to `tests/` are reverted.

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

## Metrics (`pilot/metrics.py`)

- **Undo event**: an edit deletes a non-trivial line that an earlier in-run edit added, or re-adds a line an
  earlier edit removed. One event per (edit, earlier edit) pair. It is **cross-agent** when the two edits
  came from different agent instances. Events are split by relation: `sibling`, `lineage` (ancestor or
  descendant), `cousin`, `cross_epoch` and `self`.
- **Same-line churn**: lines touched 2+ times within 3 epochs.
- **Depth**: maximum depth reached, and effective depth (deepest level whose agents edited code or delegated).
- **ANC**: SWE-CI's average normalized change in passing target tests.
- **Cost**: tokens and USD from every API call.

This detector is deliberately simple. The main study should validate it on hand-labelled events.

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

Agents run in the task's Docker image with **no network** (`--network none`), and the container mounts
only the agents' worktrees. The target commit, the dataset (whose `code.zip` holds the full upstream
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
