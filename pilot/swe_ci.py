"""Fetch and prepare SWE-CI tasks (https://huggingface.co/datasets/skylenage-ai/SWE-CI).

A task has a repository snapshot (code.zip, a git repo), a Docker image with its
environment (image.tar.gz), a base commit and a target commit. As in SWE-CI, the
agents start from the base commit with the target commit's tests; the goal is
to make the target's passing tests pass.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import shutil
import subprocess
import tarfile
import zipfile
from pathlib import Path

HF_REPO = "skylenage-ai/SWE-CI"


def download_metadata(dest: Path, splitting: str = "default") -> list[dict]:
    from huggingface_hub import hf_hub_download
    path = hf_hub_download(HF_REPO, f"metadata/{splitting}.csv", repo_type="dataset", local_dir=dest)
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def download_task(dest: Path, task_id: str) -> Path:
    from huggingface_hub import snapshot_download
    snapshot_download(HF_REPO, repo_type="dataset", allow_patterns=[f"data/{task_id}/**"], local_dir=dest)
    return dest / "data" / task_id


def load_image(tar_gz: Path) -> str:
    with tarfile.open(tar_gz, "r:gz") as tar:
        manifest = json.load(tar.extractfile("manifest.json"))
    tag = manifest[0]["RepoTags"][0]
    if subprocess.run(["docker", "image", "inspect", tag], capture_output=True).returncode != 0:
        with gzip.open(tar_gz, "rb") as src:
            subprocess.run(["docker", "load"], stdin=src, check=True, capture_output=True)
    return tag


def _checkout_copy(repo: Path, sha: str, out: Path) -> None:
    subprocess.run(["git", "-C", str(repo), "checkout", "-q", "--force", "--detach", sha],
                   check=True, capture_output=True)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(repo, out, ignore=shutil.ignore_patterns(".git", ".github", ".gitattributes",
                                                             ".gitmodules"))


def open_repo(task_dir: Path, out_dir: Path) -> Path:
    """Extract a task's code.zip (a git repository with history) and return the repo path."""
    repo = out_dir / "_repo"
    if repo.exists():
        shutil.rmtree(repo)
    with zipfile.ZipFile(task_dir / "code.zip") as zf:
        zf.extractall(repo)
    # code.zip may wrap the repo in a single top-level folder
    entries = [p for p in repo.iterdir()]
    if not (repo / ".git").exists() and len(entries) == 1 and (entries[0] / ".git").exists():
        repo = entries[0]
    return repo


def _with_tests(code_dir: Path, tests_from: Path, out: Path) -> None:
    """out = code_dir without its tests, plus tests_from/tests."""
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(code_dir, out)
    for d in ("tests", "test"):
        if (out / d).exists():
            shutil.rmtree(out / d)
    shutil.copytree(tests_from / "tests", out / "tests")


def prepare_sources(task_dir: Path, meta: dict, out_dir: Path) -> tuple[Path, Path]:
    """Return (start_dir, target_dir): base code + target tests, and the full target code."""
    repo = open_repo(task_dir, out_dir)
    target = out_dir / "target"
    start = out_dir / "start"
    base = out_dir / "_base"
    _checkout_copy(repo, meta["target_sha"], target)
    _checkout_copy(repo, meta["current_sha"], base)
    _with_tests(base, target, start)
    shutil.rmtree(base)
    return start, target


# ---------- chained (long-horizon) runs ----------
# SWE-CI has at most 5 tasks per repository, and their commit ranges are not contiguous.
# A chained run therefore follows one task's own history: the commits between the base
# and the target that changed tests/ become milestones. Each stage hands the agents the
# milestone's tests, so the code base keeps evolving toward new requirements over many
# epochs, on top of what the agents themselves wrote in earlier stages.

def _git_out(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True,
                          text=True).stdout


def commits_changing_tests(repo: Path, current_sha: str, target_sha: str) -> list[str]:
    """First-parent commits after current_sha up to target_sha that changed tests/, oldest first.

    target_sha is always the last entry.
    """
    revs = _git_out(repo, "rev-list", "--reverse", "--first-parent", target_sha, f"^{current_sha}").split()
    out = []
    for c in revs:
        parents = _git_out(repo, "rev-list", "--parents", "-n", "1", c).split()[1:]
        if not parents:
            continue
        if _git_out(repo, "diff", "--name-only", parents[0], c, "--", "tests").strip():
            out.append(c)
    full_target = _git_out(repo, "rev-parse", target_sha).strip()
    if not out or out[-1] != full_target:
        out.append(full_target)
    return out


def pick_milestones(commits: list[str], k: int) -> list[str]:
    """k commits spread evenly over the list, always ending with its last entry."""
    if k <= 1 or len(commits) <= 1:
        return commits[-1:]
    if len(commits) <= k:
        return list(commits)
    n = len(commits)
    idx = sorted({round(i * n / k) - 1 for i in range(1, k + 1)})
    return [commits[i] for i in idx if i >= 0]


def build_chain(repo: Path, current_sha: str, target_sha: str, k: int, out_dir: Path) -> tuple[Path, list[dict]]:
    """Return (start_dir, stages). Stage i = {"sha", "code": full code at the milestone}.

    start_dir is the base code with the first milestone's tests.
    """
    commits = commits_changing_tests(repo, current_sha, target_sha)
    milestones = pick_milestones(commits, k)
    stages = []
    for i, sha in enumerate(milestones, 1):
        code = out_dir / "stages" / f"s{i}"
        _checkout_copy(repo, sha, code)
        if not (code / "tests").is_dir():
            continue
        stages.append({"sha": sha, "code": code, "n_test_commits": len(commits)})
    if not stages:
        raise SystemExit("No milestone has a tests/ directory")
    base = out_dir / "_base"
    _checkout_copy(repo, current_sha, base)
    start = out_dir / "start"
    _with_tests(base, stages[0]["code"], start)
    shutil.rmtree(base)
    return start, stages


def count_test_commits(task_dir: Path, meta: dict, scratch: Path) -> int:
    repo = open_repo(task_dir, scratch)
    try:
        if subprocess.run(["git", "-C", str(repo), "cat-file", "-e", f"{meta['target_sha']}:tests"],
                          capture_output=True).returncode != 0:
            return 0
        return len(commits_changing_tests(repo, meta["current_sha"], meta["target_sha"]))
    except subprocess.CalledProcessError:
        return 0
    finally:
        shutil.rmtree(scratch / "_repo", ignore_errors=True)


def select_chain_tasks(rows: list[dict], data: Path, n: int, k: int, max_gap: int = 400) -> list[tuple[str, int]]:
    """Pick n tasks from distinct repositories with the longest test-changing histories.

    Tasks with fewer than k such commits are used only if not enough have k; their runs
    simply get fewer stages.
    """
    from huggingface_hub import snapshot_download
    pool = [r for r in rows if r.get("test_gap", "").isdigit() and 0 < int(r["test_gap"]) <= max_gap]
    snapshot_download(HF_REPO, repo_type="dataset", local_dir=data,
                      allow_patterns=[f"data/{r['task_id']}/code.zip" for r in pool])
    scored = []
    for r in pool:
        c = count_test_commits(data / "data" / r["task_id"], r, data / "_scratch")
        print(f"{r['task_id']}: gap {r['test_gap']}, {c} test-changing commits", flush=True)
        scored.append((c, r))
    scored.sort(key=lambda x: (-x[0], x[1]["task_id"]))
    chosen, seen = [], set()
    for c, r in scored:
        repo = r.get("repo_name") or r["task_id"].rsplit("__", 2)[0]
        if c < 2 or repo in seen:
            continue
        chosen.append((r["task_id"], c))
        seen.add(repo)
        if len(chosen) == n:
            break
    return chosen


def select_tasks(rows: list[dict], n: int = 3, quantile: float = 0.8, max_gap: int = 400) -> list[str]:
    """Pick n tasks from distinct repositories whose test gap is nearest the given quantile.

    Easy tasks get solved in one or two epochs, which leaves no room for oscillation
    (first DeepSeek runs: median gap ~25, all solved by epoch 2). The pilot therefore
    targets the upper part of the gap distribution, capped to keep test runs tractable.
    """
    def repo_of(r):
        for k in ("repo", "repo_name", "repository"):
            if r.get(k):
                return r[k]
        return r["task_id"].rsplit("-", 1)[0]

    pool = [r for r in rows if r.get("test_gap", "").isdigit() and 0 < int(r["test_gap"]) <= max_gap]
    gaps = sorted(int(r["test_gap"]) for r in pool)
    target = gaps[min(len(gaps) - 1, int(quantile * len(gaps)))]
    pool.sort(key=lambda r: (abs(int(r["test_gap"]) - target), r["task_id"]))
    chosen, seen = [], set()
    for r in pool:
        if repo_of(r) in seen:
            continue
        chosen.append(r["task_id"])
        seen.add(repo_of(r))
        if len(chosen) == n:
            break
    return chosen


def gap_summary(rows: list[dict]) -> str:
    gaps = sorted(int(r["test_gap"]) for r in rows if r.get("test_gap", "").isdigit())
    q = lambda f: gaps[min(len(gaps) - 1, int(f * len(gaps)))]
    return f"test_gap over {len(gaps)} tasks: min {gaps[0]}, p25 {q(.25)}, median {q(.5)}, p75 {q(.75)}, p80 {q(.8)}, p90 {q(.9)}, max {gaps[-1]}"


def main() -> None:
    ap = argparse.ArgumentParser(description="Select pilot tasks from SWE-CI metadata")
    ap.add_argument("--out", default="data")
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--gap-quantile", type=float, default=0.8)
    ap.add_argument("--task-ids", default="", help="comma-separated override")
    ap.add_argument("--chain-stages", type=int, default=0,
                    help="if > 1, pick tasks with at least this many test-changing commits")
    args = ap.parse_args()
    rows = download_metadata(Path(args.out))
    print(f"metadata columns: {list(rows[0].keys())}; {len(rows)} tasks", flush=True)
    print(gap_summary(rows), flush=True)
    ids = [t.strip() for t in args.task_ids.split(",") if t.strip()]
    if not ids and args.chain_stages > 1:
        picked = select_chain_tasks(rows, Path(args.out), args.n, args.chain_stages)
        print(f"chain picks (task, test-changing commits): {picked}", flush=True)
        ids = [t for t, _ in picked]
        if not ids:
            raise SystemExit("No task has two or more test-changing commits to chain")
    if not ids:
        ids = select_tasks(rows, args.n, quantile=args.gap_quantile)
    known = {r["task_id"] for r in rows}
    missing = [t for t in ids if t not in known]
    if missing:
        raise SystemExit(f"Unknown task ids: {missing}")
    for r in rows:
        if r["task_id"] in ids:
            print(json.dumps(r))
    print("TASKS=" + json.dumps(ids))


if __name__ == "__main__":
    main()
