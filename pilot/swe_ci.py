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
    shutil.copytree(repo, out, ignore=shutil.ignore_patterns(".git", ".github", ".gitignore",
                                                             ".gitattributes", ".gitmodules"))


def prepare_sources(task_dir: Path, meta: dict, out_dir: Path) -> tuple[Path, Path]:
    """Return (start_dir, target_dir): base code + target tests, and the full target code."""
    repo = out_dir / "_repo"
    if repo.exists():
        shutil.rmtree(repo)
    with zipfile.ZipFile(task_dir / "code.zip") as zf:
        zf.extractall(repo)
    # code.zip may wrap the repo in a single top-level folder
    entries = [p for p in repo.iterdir()]
    if not (repo / ".git").exists() and len(entries) == 1 and (entries[0] / ".git").exists():
        repo = entries[0]
    target = out_dir / "target"
    start = out_dir / "start"
    _checkout_copy(repo, meta["target_sha"], target)
    _checkout_copy(repo, meta["current_sha"], start)
    for d in ("tests", "test"):
        if (start / d).exists():
            shutil.rmtree(start / d)
    shutil.copytree(target / "tests", start / "tests")
    return start, target


def select_tasks(rows: list[dict], n: int = 3, lo: int = 10, hi: int = 80) -> list[str]:
    """Pick n tasks with a moderate test gap from distinct repositories, nearest the median gap."""
    def repo_of(r):
        for k in ("repo", "repo_name", "repository"):
            if r.get(k):
                return r[k]
        return r["task_id"].rsplit("-", 1)[0]

    pool = [r for r in rows if r.get("test_gap", "").isdigit() and lo <= int(r["test_gap"]) <= hi]
    if len(pool) < n:
        pool = [r for r in rows if r.get("test_gap", "").isdigit()]
    gaps = sorted(int(r["test_gap"]) for r in pool)
    median = gaps[len(gaps) // 2]
    pool.sort(key=lambda r: (abs(int(r["test_gap"]) - median), r["task_id"]))
    chosen, seen = [], set()
    for r in pool:
        if repo_of(r) in seen:
            continue
        chosen.append(r["task_id"])
        seen.add(repo_of(r))
        if len(chosen) == n:
            break
    return chosen


def main() -> None:
    ap = argparse.ArgumentParser(description="Select pilot tasks from SWE-CI metadata")
    ap.add_argument("--out", default="data")
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--task-ids", default="", help="comma-separated override")
    args = ap.parse_args()
    rows = download_metadata(Path(args.out))
    print(f"metadata columns: {list(rows[0].keys())}; {len(rows)} tasks", flush=True)
    ids = [t.strip() for t in args.task_ids.split(",") if t.strip()] or select_tasks(rows, args.n)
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
