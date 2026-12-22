"""Run one (task, condition, seed) cell of the pilot.

Each epoch follows SWE-CI's CI loop: run the tests, hand the root agent the
tests that should pass but do not, let the agent tree work, run the tests again.
"""

from __future__ import annotations

import argparse
import json
import random
import shutil
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .agent import EpochTree
from .config import RunSettings, parse_condition
from .design_log import DesignLog
from .llm import LLM
from .metrics import compute_run_metrics
from .sandbox import DockerSandbox, LocalSandbox, Sandbox
from .workspace import Workspace

ROOT_TASK = """The repository is being maintained through a continuous-integration loop (epoch {epoch} of up to {max_epochs}).
{updated}These {n_fail} tests are expected to pass but currently do not:
{fail_list}
{more}
Most recent test output (tail):
{tail}

Make as many of these tests pass as you can in this epoch, with changes that keep the code easy to evolve.
Do not edit tests/. Finish with a short report."""

TESTS_UPDATED = "The test suite was updated since the last epoch with new requirements.\n"


@dataclass
class Stage:
    """One set of requirements: the tests to hand the agents and the ones that should pass."""
    label: str
    target_passed: set[str]
    tests_dir: Path | None = None   # None: keep the tests already in the workspace


def failing_targets(outcomes: dict[str, str], target_passed: set[str]) -> list[str]:
    return sorted(t for t in target_passed if outcomes.get(t) != "passed")


def n_passing(outcomes: dict[str, str], target_passed: set[str]) -> int:
    return sum(1 for t in target_passed if outcomes.get(t) == "passed")


def status_counts(outcomes: dict[str, str], target: set[str]) -> dict[str, int]:
    """How the stage's target tests fare against the agents' code. "missing" = not even
    collected (e.g. the test module fails to import)."""
    c = Counter(outcomes.get(t, "missing") for t in target)
    return {k: c.get(k, 0) for k in ("passed", "failed", "error", "skipped", "missing")}


def stage_start_health(outcomes: dict[str, str], target: set[str], prev_target: set[str] | None,
                       prev_outcomes: dict[str, str] | None) -> dict:
    """Chain health when a stage's tests arrive: do they still apply to the code the agents wrote?

    carried_broken counts tests that were already targets, passed when the previous stage
    ended, and fail now: the upstream test changed in a way that clashes with the agents' code.
    """
    counts = status_counts(outcomes, target)
    prev_target = prev_target or set()
    carried = target & prev_target
    broken = sum(1 for t in carried if (prev_outcomes or {}).get(t) == "passed" and outcomes.get(t) != "passed")
    n = max(1, len(target))
    return {"start": counts, "new": len(target - prev_target), "carried": len(carried),
            "carried_broken": broken,
            "collected_start": round((n - counts["missing"]) / n, 3) if target else None}


def yoked_budgets(c0_epochs: list[dict], min_usd: float = 0.005, min_turns: int = 10) -> dict:
    """Per-stage epoch budgets copied from a C0 run: the mean spend and turns of C0's epochs in
    each stage, plus a "default" (C0's mean epoch) for stages C0 never needed an epoch for."""
    by_stage: dict[int, list[dict]] = {}
    for ep in c0_epochs:
        by_stage.setdefault(int(ep.get("stage", 1)), []).append(ep)

    def mean(eps: list[dict]) -> list:
        usd = sum(e["cost_usd"] for e in eps) / len(eps)
        turns = sum(e["turns"] for e in eps) / len(eps)
        return [round(max(min_usd, usd), 5), max(min_turns, round(turns))]

    out = {str(k): mean(v) for k, v in sorted(by_stage.items())}
    if c0_epochs:
        out["default"] = mean(c0_epochs)
    return out


def run_cell(settings: RunSettings, start_dir: Path, run_dir: Path, sandbox: Sandbox,
             target_passed: set[str] | None = None, llm: LLM | None = None,
             stages: list[Stage] | None = None) -> dict:
    """Run the CI loop. With several stages (a chained run) the epochs are spread over them:
    a stage ends when its tests pass or its share of the remaining epochs is used, then the
    next stage's tests replace tests/ and the agents carry on from the code as it is."""
    t_start = time.time()
    stages = stages or [Stage("target", set(target_passed or ()))]
    run_dir.mkdir(parents=True, exist_ok=True)
    ws = Workspace.create(run_dir, start_dir)
    reports = run_dir / "wt" / ".reports"  # inside the harness container's mount; agents don't see it
    traj_dir = run_dir / "trajectories"
    traj_dir.mkdir(exist_ok=True)
    logs = run_dir / "logs"
    llm = llm or LLM(settings.model, settings.effort, logs / "llm_calls.jsonl", provider=settings.provider)
    rng = random.Random(settings.seed)
    design_log = DesignLog(logs / "design_log.jsonl") if settings.design_log else None

    def test_commit(sha: str) -> tuple[dict, list[str]]:
        """Test a clean export of a commit. Returns the result and the files the run generated.

        Never the working copy: ignored leftovers there change which tests exist (an agent that
        builds yarl's C extension adds about 500 parametrized tests to every later run).
        """
        d = ws.export(sha, run_dir / "wt" / ".checks" / sha[:12])
        before = {p for p in d.rglob("*") if p.is_file()}
        try:
            r = sandbox.run_tests(d, reports, settings.test_timeout_s)
            made = [str(p.relative_to(d)) for p in d.rglob("*") if p.is_file() and p not in before]
        finally:
            shutil.rmtree(d, ignore_errors=True)
        return r, made

    def round_check(target: set[str], start: dict[str, str]):
        """Does a commit pass every required test and break none that passed at the round's start?"""
        passed_before = {t for t, o in start.items() if o == "passed"}

        def check(sha: str) -> bool:
            t0 = time.time()
            out = test_commit(sha)[0]["outcomes"]
            missing = failing_targets(out, target)
            broken = [t for t in passed_before if out.get(t) != "passed"]
            ws.log_event(type="check", epoch=epoch, commit=sha, failing=len(missing), broken=len(broken),
                         seconds=round(time.time() - t0, 1))
            return not missing and not broken
        return check

    def test() -> dict:
        r, made = test_commit(ws.publish(ws.main))
        ws.ignore_generated(made)
        return r

    if stages[0].tests_dir is not None:
        ws.replace_tests(stages[0].tests_dir, stages[0].label)

    meta = {"settings": settings.to_dict(), "status": "running",
            "p_star": len(stages[-1].target_passed), "stages": []}
    res = test()
    meta["p0"] = n_passing(res["outcomes"], stages[0].target_passed)

    si = 0
    stage_rec = {"stage": 1, "label": stages[0].label, "p_star": len(stages[0].target_passed),
                 "p0": meta["p0"], "start_epoch": 1, "epochs": 0, "solved": False,
                 "health": stage_start_health(res["outcomes"], stages[0].target_passed, None, None)}
    allowance = max(1, settings.max_epochs // len(stages))
    just_updated = False
    (run_dir / "run.json").write_text(json.dumps(meta, indent=1))

    def close_stage(solved: bool) -> None:
        target = stages[si].target_passed
        stage_rec["solved"] = solved
        stage_rec["final_passed"] = n_passing(res["outcomes"], target)
        end = status_counts(res["outcomes"], target)
        stage_rec["health"]["end"] = end
        # share of the stage's tests that were still not even runnable (missing or erroring)
        # when the stage ended: high values flag a chain the agents' code no longer fits
        stage_rec["health"]["unrunnable_end"] = (round((end["missing"] + end["error"]) / len(target), 3)
                                                 if target else None)
        meta["stages"].append(dict(stage_rec))

    epoch = 0
    spent_usd = 0.0
    while True:
        cur = stages[si]
        failing = failing_targets(res["outcomes"], cur.target_passed)
        if not failing or stage_rec["epochs"] >= allowance:
            # stage over: solved, or out of epochs for it
            if si + 1 >= len(stages):
                break
            close_stage(not failing)
            prev_target, prev_outcomes = stages[si].target_passed, res["outcomes"]
            si += 1
            cur = stages[si]
            if cur.tests_dir is not None:
                ws.replace_tests(cur.tests_dir, cur.label)
                just_updated = True
            res = test()
            remaining = settings.max_epochs - epoch
            allowance = max(1, remaining // (len(stages) - si))
            health = stage_start_health(res["outcomes"], cur.target_passed, prev_target, prev_outcomes)
            stage_rec = {"stage": si + 1, "label": cur.label, "p_star": len(cur.target_passed),
                         "p0": n_passing(res["outcomes"], cur.target_passed), "start_epoch": epoch + 1,
                         "epochs": 0, "solved": False, "health": health}
            print(f"stage {si + 1}/{len(stages)} ({cur.label}): {stage_rec['p0']}/{stage_rec['p_star']} "
                  f"passing at start ({health['new']} new, {health['carried_broken']} carried-over broken, "
                  f"{health['start']['missing']} not collected), {allowance} epochs allowed", flush=True)
            continue
        if epoch >= settings.max_epochs:
            meta["status"] = "max_epochs"
            break
        if (time.time() - t_start) / 60 > settings.deadline_min:
            meta["status"] = "deadline"
            break
        cell_left = settings.cell_budget_usd - spent_usd if settings.cell_budget_usd > 0 else None
        if cell_left is not None and cell_left <= 0:
            meta["status"] = "cell_budget"
            break
        epoch += 1
        stage_rec["epochs"] += 1
        shown = failing[:]
        rng.shuffle(shown)  # replicate-specific ordering; the only seeded randomness
        shown = sorted(shown[:60])
        task = ROOT_TASK.format(
            epoch=epoch, max_epochs=settings.max_epochs, n_fail=len(failing),
            updated=TESTS_UPDATED if just_updated else "",
            fail_list="\n".join(f"- {t}" for t in shown),
            more=f"(and {len(failing) - len(shown)} more)" if len(failing) > len(shown) else "",
            tail=res["tail"][-1500:])
        just_updated = False
        n_before = n_passing(res["outcomes"], cur.target_passed)
        usd, turns = settings.budget_for(si + 1)
        if cell_left is not None:
            usd = min(usd, cell_left)
        tree = EpochTree(settings, ws, sandbox, llm, epoch, traj_dir, budget=(usd, turns),
                         design_log=design_log, check=round_check(cur.target_passed, res["outcomes"]))
        tree.run(task)
        spent_usd += tree.budget.spent_usd
        res = test()
        n_after = n_passing(res["outcomes"], cur.target_passed)
        rec = tree.summary() | {
            "stage": si + 1, "stage_p0": stage_rec["p0"], "stage_p_star": stage_rec["p_star"],
            "n_passed_before": n_before, "n_passed_after": n_after,
            "gap_after": len(failing_targets(res["outcomes"], cur.target_passed)),
            "usd_after_pass": (round(tree.budget.spent_usd - tree.first_pass["usd"], 6)
                               if tree.first_pass else None),
            "tests_total": res["n_total"], "test_returncode": res["returncode"],
            "elapsed_min": round((time.time() - t_start) / 60, 1),
        }
        with (logs / "epochs.jsonl").open("a") as f:
            f.write(json.dumps(rec) + "\n")
        print(json.dumps(rec), flush=True)
        for n in tree.nodes.values():
            print(f"  agent {n.id} depth={n.depth} turns={n.turns} tools={n.tool_calls} edits={n.edits} "
                  f"spawned={len(n.spawned)} cost=${n.cost_usd:.4f} end={n.end_reason}", flush=True)

    last_solved = not failing_targets(res["outcomes"], stages[si].target_passed)
    close_stage(last_solved)
    if si + 1 == len(stages) and last_solved:
        meta["status"] = "solved"
    elif meta["status"] == "running":
        meta["status"] = "max_epochs"

    (run_dir / "run.json").write_text(json.dumps(meta, indent=1))
    metrics = compute_run_metrics(run_dir)
    (run_dir / "metrics.json").write_text(json.dumps(metrics, indent=1))
    return metrics


def main() -> None:
    ap = argparse.ArgumentParser(description="Run one pilot cell on an SWE-CI task")
    ap.add_argument("--task-id", required=True)
    ap.add_argument("--condition", required=True,
                    help="C0-C4, optionally with flags, e.g. C3+sib or C3+log (see pilot/config.py)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="/tmp/pilot",
                    help="work directory; keep it neutral, agents can see paths under it")
    ap.add_argument("--model", default="claude-opus-5-5",
                    help="Anthropic id; with --provider openrouter it is mapped to anthropic/<name> "
                         "unless it already contains '/'")
    ap.add_argument("--provider", default="anthropic", choices=["anthropic", "openrouter"])
    ap.add_argument("--effort", default="high")
    ap.add_argument("--max-epochs", type=int, default=6)
    ap.add_argument("--epoch-budget-usd", type=float, default=1.0)
    ap.add_argument("--cell-budget-usd", type=float, default=0.0,
                    help="hard spend cap for the whole run, 0 = none; reaching it ends the run (status cell_budget)")
    ap.add_argument("--max-turns-per-epoch", type=int, default=150,
                    help="model turns per epoch, shared by all agents (matched across conditions)")
    ap.add_argument("--spawn-mode", default="natural", choices=["natural", "forced"])
    ap.add_argument("--deadline-min", type=float, default=320.0,
                    help="no new epoch starts after this many minutes, counted from process start "
                         "(setup such as milestone test runs included)")
    ap.add_argument("--chain-stages", type=int, default=0,
                    help="if > 1, chain this many milestones from the task's own history (long-horizon run)")
    ap.add_argument("--yoke-from", default="",
                    help="C0 run directory (with logs/epochs.jsonl) of the same task and seed: copy its "
                         "per-stage spend as this run's epoch budgets (spend matching)")
    ap.add_argument("--local", action="store_true", help="run commands on the host instead of Docker")
    args = ap.parse_args()
    parse_condition(args.condition)  # fail fast on a bad id
    t_process = time.time()

    from . import swe_ci
    data = Path(args.data)
    rows = swe_ci.download_metadata(data)
    meta = next(r for r in rows if r["task_id"] == args.task_id)
    task_dir = swe_ci.download_task(data, args.task_id)
    # Neutral path: agents see paths under it, so it must not name the task or the commits.
    work = Path(args.out).resolve() / "cell"
    work.mkdir(parents=True, exist_ok=True)
    chained = args.chain_stages > 1
    if chained:
        repo = swe_ci.open_repo(task_dir, work / "src")
        start, chain = swe_ci.build_chain(repo, meta["current_sha"], meta["target_sha"],
                                          args.chain_stages, work / "src")
        codes = [st["code"] for st in chain]
    else:
        start, target = swe_ci.prepare_sources(task_dir, meta, work / "src")
        codes = [target]

    settings = RunSettings(task_id=args.task_id, condition=args.condition, seed=args.seed,
                           model=args.model, provider=args.provider, effort=args.effort, max_epochs=args.max_epochs,
                           epoch_budget_usd=args.epoch_budget_usd,
                           cell_budget_usd=args.cell_budget_usd,
                           max_turns_per_epoch=args.max_turns_per_epoch, spawn_mode=args.spawn_mode,
                           deadline_min=args.deadline_min,  # reduced by setup time below
                           extra={"task_meta": meta, "chain_stages": args.chain_stages})
    if args.yoke_from:
        from .metrics import read_jsonl
        c0 = read_jsonl(Path(args.yoke_from) / "logs" / "epochs.jsonl")
        if not c0:
            raise SystemExit(f"--yoke-from {args.yoke_from}: no epochs.jsonl to copy budgets from")
        settings.budget_mode = "yoked"
        settings.stage_budgets = yoked_budgets(c0)
        print(f"yoked budgets from C0 (stage: [usd, turns]): {settings.stage_budgets}", flush=True)
    image = None if args.local else swe_ci.load_image(task_dir / "image.tar.gz")

    def make_sandbox(mount: Path) -> Sandbox:
        return LocalSandbox() if args.local else DockerSandbox(image, mount)

    # 1. Target tests in their own container: the target code is never visible to agents.
    stages: list[Stage] = []
    tsb = make_sandbox(work / "src")
    try:
        for i, code in enumerate(codes, 1):
            tgt = tsb.run_tests(code, work / "src" / "reports" / f"s{i}", settings.test_timeout_s)
            passed = {t for t, o in tgt["outcomes"].items() if o == "passed"}
            label = f"milestone {i}" if chained else "target"
            sha = chain[i - 1]["sha"][:10] if chained else meta["target_sha"][:10]
            print(f"{label} ({sha}): passes {len(passed)} / {tgt['n_total']} tests", flush=True)
            if not passed:
                if i == len(codes):
                    raise SystemExit("Target commit passes no tests in this environment; check the task "
                                     "setup.\n" + tgt["tail"])
                continue  # this milestone does not run in the task image; skip it
            stages.append(Stage(label, passed, tests_dir=code / "tests" if chained else None))
    finally:
        tsb.close()
    if chained:
        if stages[0].tests_dir == codes[0] / "tests":
            stages[0].tests_dir = None  # start_dir already holds the first milestone's tests
        settings.extra["milestones"] = [{"label": st.label, "p_star": len(st.target_passed)} for st in stages]
        print(f"chained run: {len(stages)} stages over {chain[0]['n_test_commits']} test-changing commits",
              flush=True)
    # 2. The harness's container mounts all working copies (run/wt); each agent gets its own
    #    container with only its own copy (Sandbox.for_agent). Logs, trajectories
    #    and run metadata stay outside it, so agents can't read each other's transcripts.
    settings.deadline_min = args.deadline_min - (time.time() - t_process) / 60
    print(f"setup took {(time.time() - t_process) / 60:.1f} min; epochs may start for "
          f"{settings.deadline_min:.0f} more min", flush=True)
    run_dir = work / "run"
    (run_dir / "wt").mkdir(parents=True, exist_ok=True)
    sandbox = make_sandbox(run_dir / "wt")
    try:
        metrics = run_cell(settings, start, run_dir, sandbox, stages=stages)
    finally:
        sandbox.close()
    print(json.dumps(metrics, indent=1), flush=True)


if __name__ == "__main__":
    main()
