"""Tests-only replay: what each cross-agent overwrite did to the tests.

No model calls. For every edit that overwrote another agent's lines (strict detector),
the saved git history (history.bundle) gives three code states:
  B  the code just before the overwriting edit (the commit's first parent);
  E  the code right after it (the edit's own commit);
  A  the overwriting agent's finished code for that round: its last commit, which is
     what a sub-agent hands to its parent and, for the root, the round's final code.
Each state's tests run `reps` times in the task's image; a test whose outcome differs
between runs of the same state is flaky and left out.

  broke = tests passing at B and not at A;  fixed = tests passing at A and not at B
  breaking: broke is not empty;  needed: broke empty, fixed not;  unneeded: both empty;
  unknown: B or A collected no tests (could not be run).
The same split with E in place of A is reported as an edit-level check.
Reverts (lines put back after another agent removed them) are listed with no test split.

Wasted spend: each agent's spend times the share of the lines it added that another agent later
overwrote in an unneeded overwrite (capped at 1), summed over agents; reported for within-round
overwrites and for all of them, in USD, as a share of the run's spend and per solved stage.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import io
import tarfile
from collections import Counter
from pathlib import Path

from .metrics import detect_undos, read_jsonl, tokens
from .sandbox import LocalSandbox, Sandbox


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True,
                          text=True).stdout


def _has_commit(repo: Path, rev: str) -> bool:
    return subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "-q", rev + "^{commit}"],
                          capture_output=True).returncode == 0


def open_history(bundle: Path, dest: Path) -> Path:
    if dest.exists():
        shutil.rmtree(dest)
    subprocess.run(["git", "clone", "-q", "--mirror", str(bundle), str(dest)], check=True,
                   capture_output=True)
    return dest


def last_commits(repo: Path) -> dict[str, str]:
    """agent id -> its latest commit (children are listed before parents in topo order)."""
    out: dict[str, str] = {}
    for line in _git(repo, "rev-list", "--exclude=refs/edits/*", "--all", "--topo-order", "--format=%an").splitlines():
        if line.startswith("commit "):
            sha = line.split()[1]
        elif line and line not in out:
            out[line] = sha
    return out


def export_state(repo: Path, sha: str, root: Path) -> Path:
    out = root / sha[:12]
    if not out.exists():
        out.mkdir(parents=True)
        data = subprocess.run(["git", "-C", str(repo), "archive", sha], check=True,
                              capture_output=True).stdout
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            tar.extractall(out, filter="data")
    return out


def stable_outcomes(runs: list[dict[str, str]]) -> tuple[dict[str, str], set[str]]:
    """Outcomes that agree across all runs of one state, and the flaky tests."""
    names = set().union(*runs) if runs else set()
    stable, flaky = {}, set()
    for t in names:
        seen = {r.get(t, "missing") for r in runs}
        if len(seen) == 1:
            stable[t] = seen.pop()
        else:
            flaky.add(t)
    return stable, flaky


def classify(before: dict[str, str] | None, after: dict[str, str] | None,
             flaky: set[str]) -> tuple[str, list[str], list[str]]:
    if not before or not after:
        return "unknown", [], []
    p_b = {t for t, o in before.items() if o == "passed" and t not in flaky}
    p_a = {t for t, o in after.items() if o == "passed" and t not in flaky}
    broke, fixed = sorted(p_b - p_a), sorted(p_a - p_b)
    if broke:
        return "breaking", broke, fixed
    return ("needed" if fixed else "unneeded"), broke, fixed


def replay_cell(cell: Path, sandbox_for, work: Path, reps: int = 2, timeout: int = 1200) -> dict:
    """`sandbox_for(mount_dir)` returns a Sandbox that can see `mount_dir`."""
    edits = read_jsonl(cell / "logs" / "edits.jsonl")
    events_log = read_jsonl(cell / "logs" / "events.jsonl")
    parents = {e["agent"]: e["parent"] for e in events_log if e["type"] == "agent_start"}
    by_seq = {e["seq"]: e for e in edits}
    repo = open_history(cell / "history.bundle", work / "history.git")
    undos = [u for u in detect_undos(edits, repo=repo) if u.cross_agent]
    overwrites = [u for u in undos if u.kind == "delete"]

    last = last_commits(repo)
    states_dir = work / "states"
    states_dir.mkdir(parents=True, exist_ok=True)

    plan: dict[int, dict] = {}
    for u in overwrites:
        if u.by_seq in plan:
            continue
        c = by_seq[u.by_seq]["commit"]
        if not _has_commit(repo, c) or not _has_commit(repo, c + "^1"):
            # older runs: the agent moved its branch away from this commit, so the bundle
            # lacks it; the overwrite stays in the counts with an unknown test effect
            plan[u.by_seq] = None
            print(f"[warn] commit {c[:10]} (edit {u.by_seq}) is not in history.bundle; labelled unknown",
                  flush=True)
            continue
        plan[u.by_seq] = {"E": c, "B": _git(repo, "rev-parse", c + "^1").strip(),
                          "A": last.get(u.by_agent, c)}
    shas = sorted({s for p in plan.values() if p for s in p.values()})
    results: dict[str, dict] = {}
    sandbox: Sandbox = sandbox_for(states_dir)
    try:
        for i, sha in enumerate(shas, 1):
            d = export_state(repo, sha, states_dir)
            # reports go under the mounted directory so the container can write them
            runs = [sandbox.run_tests(d, states_dir / "_reports" / sha[:12], timeout)["outcomes"]
                    for _ in range(reps)]
            stable, flaky = stable_outcomes(runs)
            results[sha] = {"outcomes": stable, "flaky": sorted(flaky)}
            print(f"[{i}/{len(shas)}] {sha[:10]}: {sum(o == 'passed' for o in stable.values())} "
                  f"passed, {len(flaky)} flaky", flush=True)
            shutil.rmtree(d, ignore_errors=True)
    finally:
        sandbox.close()

    rows = []
    for u in undos:
        row = {"kind": "overwrite" if u.kind == "delete" else "revert", "file": u.file,
               "by_agent": u.by_agent, "of_agent": u.of_agent, "by_epoch": u.by_epoch,
               "of_epoch": u.of_epoch, "within_round": u.by_epoch == u.of_epoch,
               "relation": u.relation(parents), "n_lines": u.n_lines}
        if u.kind == "delete" and plan[u.by_seq] is None:
            row.update(commit=by_seq[u.by_seq]["commit"], test_effect="unknown", broke=[], fixed=[],
                       test_effect_edit="unknown", broke_edit=[], fixed_edit=[], missing_commit=True)
        elif u.kind == "delete":
            p = plan[u.by_seq]
            flaky = set(results[p["B"]]["flaky"]) | set(results[p["A"]]["flaky"]) | set(results[p["E"]]["flaky"])
            b = results[p["B"]]["outcomes"]
            cls, broke, fixed = classify(b, results[p["A"]]["outcomes"], flaky)
            cls_e, broke_e, fixed_e = classify(b, results[p["E"]]["outcomes"], flaky)
            row.update(commit=p["E"], before=p["B"], agent_final=p["A"], test_effect=cls,
                       broke=broke, fixed=fixed, test_effect_edit=cls_e, broke_edit=broke_e,
                       fixed_edit=fixed_e)
        rows.append(row)
    meta = json.loads((cell / "run.json").read_text()) if (cell / "run.json").exists() else {}
    costs = {e["agent"]: e.get("cost_usd", 0.0) for e in events_log if e["type"] == "agent_end"}
    solved = sum(1 for st in meta.get("stages", []) if st.get("solved")) or None
    summary = summarize(rows)
    summary["spend"] = wasted_spend(rows, edits, costs, solved)
    return {"events": rows, "summary": summary, "states_tested": len(shas), "reps": reps}


def wasted_spend(rows: list[dict], edits: list[dict], costs: dict[str, float],
                 stages_solved: int | None) -> dict:
    added = Counter()
    for e in edits:
        added[e["agent"]] += sum(1 for line in e["added"] if tokens(line))
    total = sum(costs.values())
    out = {"run_usd": round(total, 4), "stages_solved": stages_solved,
           "usd_per_solved_stage": round(total / stages_solved, 4) if stages_solved else None}
    for scope in ("within_round", "all"):
        lost = Counter()
        for r in rows:
            if (r["kind"] == "overwrite" and r.get("test_effect") == "unneeded"
                    and (scope == "all" or r["within_round"])):
                lost[r["of_agent"]] += r["n_lines"]
        usd = sum(costs.get(a, 0.0) * min(1.0, n / added[a]) for a, n in lost.items() if added[a])
        out[f"wasted_usd_{scope}"] = round(usd, 4)
        out[f"wasted_share_{scope}"] = round(usd / total, 4) if total else None
        out[f"wasted_per_solved_stage_{scope}"] = round(usd / stages_solved, 4) if stages_solved else None
    return out


def summarize(rows: list[dict]) -> dict:
    out: dict[str, dict] = {}
    for scope in ("within_round", "cross_round", "all"):
        sel = [r for r in rows if scope == "all" or r["within_round"] == (scope == "within_round")]
        ow = [r for r in sel if r["kind"] == "overwrite"]
        out[scope] = {"reverts": sum(r["kind"] == "revert" for r in sel), "overwrites": len(ow),
                      **{f"overwrite_{k}": v for k, v in Counter(r["test_effect"] for r in ow).items()},
                      **{f"edit_level_{k}": v for k, v in Counter(r["test_effect_edit"] for r in ow).items()}}
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cell", help="a saved run cell: logs/, history.bundle, run.json")
    ap.add_argument("--task-id", required=True)
    ap.add_argument("--data", default="data")
    ap.add_argument("--work", default="/tmp/replay")
    ap.add_argument("--out", required=True)
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--timeout", type=int, default=1200)
    ap.add_argument("--local", action="store_true", help="run tests on the host instead of Docker")
    args = ap.parse_args()

    if args.local:
        sandbox_for = lambda mount: LocalSandbox()  # noqa: E731
    else:
        from . import swe_ci
        from .sandbox import DockerSandbox
        image = swe_ci.load_image(swe_ci.download_task(Path(args.data), args.task_id) / "image.tar.gz")
        sandbox_for = lambda mount: DockerSandbox(image, mount)  # noqa: E731
    res = replay_cell(Path(args.cell), sandbox_for, Path(args.work), reps=args.reps, timeout=args.timeout)
    Path(args.out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res["summary"], indent=1))


if __name__ == "__main__":
    main()
