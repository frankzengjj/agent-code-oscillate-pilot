"""Run one (task, condition, seed) cell of the pilot.

Each epoch follows SWE-CI's CI loop: run the tests, hand the root agent the
tests that should pass but do not, let the agent tree work, run the tests again.
"""

from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

from .agent import EpochTree
from .config import CONDITIONS, RunSettings
from .llm import LLM
from .metrics import compute_run_metrics
from .sandbox import DockerSandbox, LocalSandbox, Sandbox
from .workspace import Workspace

ROOT_TASK = """The repository is being maintained through a continuous-integration loop (epoch {epoch} of up to {max_epochs}).
These {n_fail} tests are expected to pass but currently do not:
{fail_list}
{more}
Most recent test output (tail):
{tail}

Make as many of these tests pass as you can in this epoch, with changes that keep the code easy to evolve.
Do not edit tests/. Finish with a short report."""


def failing_targets(outcomes: dict[str, str], target_passed: set[str]) -> list[str]:
    return sorted(t for t in target_passed if outcomes.get(t) != "passed")


def run_cell(settings: RunSettings, start_dir: Path, run_dir: Path, sandbox: Sandbox,
             target_passed: set[str], llm: LLM | None = None) -> dict:
    t_start = time.time()
    run_dir.mkdir(parents=True, exist_ok=True)
    ws = Workspace.create(run_dir, start_dir)
    traj_dir = run_dir / "trajectories"
    traj_dir.mkdir(exist_ok=True)
    logs = run_dir / "logs"
    llm = llm or LLM(settings.model, settings.effort, logs / "llm_calls.jsonl", provider=settings.provider)
    rng = random.Random(settings.seed)

    meta = {"settings": settings.to_dict(), "status": "running", "p_star": len(target_passed)}
    res = sandbox.run_tests(ws.main, run_dir / "reports", settings.test_timeout_s)
    meta["p0"] = sum(1 for t in target_passed if res["outcomes"].get(t) == "passed")
    (run_dir / "run.json").write_text(json.dumps(meta, indent=1))

    for epoch in range(1, settings.max_epochs + 1):
        elapsed_min = (time.time() - t_start) / 60
        if elapsed_min > settings.deadline_min:
            meta["status"] = "deadline"
            break
        failing = failing_targets(res["outcomes"], target_passed)
        if not failing:
            meta["status"] = "solved"
            break
        shown = failing[:]
        rng.shuffle(shown)  # replicate-specific ordering; the only seeded randomness
        shown = sorted(shown[:60])
        task = ROOT_TASK.format(
            epoch=epoch, max_epochs=settings.max_epochs, n_fail=len(failing),
            fail_list="\n".join(f"- {t}" for t in shown),
            more=f"(and {len(failing) - len(shown)} more)" if len(failing) > len(shown) else "",
            tail=res["tail"][-1500:])
        n_before = sum(1 for t in target_passed if res["outcomes"].get(t) == "passed")
        tree = EpochTree(settings, ws, sandbox, llm, epoch, traj_dir)
        tree.run(task)
        res = sandbox.run_tests(ws.main, run_dir / "reports", settings.test_timeout_s)
        n_after = sum(1 for t in target_passed if res["outcomes"].get(t) == "passed")
        rec = tree.summary() | {
            "n_passed_before": n_before, "n_passed_after": n_after,
            "gap_after": len(failing_targets(res["outcomes"], target_passed)),
            "tests_total": res["n_total"], "test_returncode": res["returncode"],
            "elapsed_min": round((time.time() - t_start) / 60, 1),
        }
        with (logs / "epochs.jsonl").open("a") as f:
            f.write(json.dumps(rec) + "\n")
        print(json.dumps(rec), flush=True)
    else:
        meta["status"] = "max_epochs"
    if not failing_targets(res["outcomes"], target_passed):
        meta["status"] = "solved"

    (run_dir / "run.json").write_text(json.dumps(meta, indent=1))
    metrics = compute_run_metrics(run_dir)
    (run_dir / "metrics.json").write_text(json.dumps(metrics, indent=1))
    return metrics


def main() -> None:
    ap = argparse.ArgumentParser(description="Run one pilot cell on an SWE-CI task")
    ap.add_argument("--task-id", required=True)
    ap.add_argument("--condition", required=True, choices=sorted(CONDITIONS))
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="runs")
    ap.add_argument("--model", default="claude-opus-5-5",
                    help="Anthropic id; with --provider openrouter it is mapped to anthropic/<name> "
                         "unless it already contains '/'")
    ap.add_argument("--provider", default="anthropic", choices=["anthropic", "openrouter"])
    ap.add_argument("--effort", default="high")
    ap.add_argument("--max-epochs", type=int, default=6)
    ap.add_argument("--epoch-budget-usd", type=float, default=1.0)
    ap.add_argument("--spawn-mode", default="natural", choices=["natural", "forced"])
    ap.add_argument("--deadline-min", type=float, default=320.0)
    ap.add_argument("--local", action="store_true", help="run commands on the host instead of Docker")
    args = ap.parse_args()

    from . import swe_ci
    data = Path(args.data)
    rows = swe_ci.download_metadata(data)
    meta = next(r for r in rows if r["task_id"] == args.task_id)
    task_dir = swe_ci.download_task(data, args.task_id)
    work = Path(args.out).resolve() / f"{args.task_id}__{args.condition}__s{args.seed}"
    work.mkdir(parents=True, exist_ok=True)
    start, target = swe_ci.prepare_sources(task_dir, meta, work / "src")

    settings = RunSettings(task_id=args.task_id, condition=args.condition, seed=args.seed,
                           model=args.model, provider=args.provider, effort=args.effort, max_epochs=args.max_epochs,
                           epoch_budget_usd=args.epoch_budget_usd, spawn_mode=args.spawn_mode,
                           deadline_min=args.deadline_min, extra={"task_meta": meta})
    sandbox: Sandbox
    if args.local:
        sandbox = LocalSandbox()
    else:
        image = swe_ci.load_image(task_dir / "image.tar.gz")
        sandbox = DockerSandbox(image, work)
    try:
        tgt = sandbox.run_tests(target, work / "reports", settings.test_timeout_s)
        target_passed = {t for t, o in tgt["outcomes"].items() if o == "passed"}
        print(f"target passes {len(target_passed)} / {tgt['n_total']} tests", flush=True)
        if not target_passed:
            raise SystemExit("Target commit passes no tests in this environment; check the task setup.\n"
                             + tgt["tail"])
        metrics = run_cell(settings, start, work / "run", sandbox, target_passed)
    finally:
        sandbox.close()
    print(json.dumps(metrics, indent=1))


if __name__ == "__main__":
    main()
