"""Where commands run: inside the SWE-CI task's Docker image, or locally for tests.

The run directory is bind-mounted at the same path inside the container, so a
worktree path means the same thing on the host and in the container. Git and
file edits happen on the host; bash and pytest happen in the container.
"""

from __future__ import annotations

import os
import subprocess
import uuid
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

MAX_OUTPUT_CHARS = 12000


@dataclass
class CmdResult:
    returncode: int
    output: str
    timed_out: bool = False


def _truncate(text: str, limit: int = MAX_OUTPUT_CHARS) -> str:
    if len(text) <= limit:
        return text
    half = limit // 2
    return text[:half] + f"\n... [{len(text) - limit} chars truncated] ...\n" + text[-half:]


class Sandbox:
    def run(self, command: str, cwd: Path, timeout: int) -> CmdResult:  # pragma: no cover
        raise NotImplementedError

    def close(self) -> None:
        pass

    def run_tests(self, cwd: Path, reports_dir: Path, timeout: int) -> dict:
        """Run the task's tests in `cwd`; return {nodeid: outcome} plus raw summary."""
        reports_dir.mkdir(parents=True, exist_ok=True)
        report = reports_dir / f"junit-{uuid.uuid4().hex[:8]}.xml"
        cmd = (
            "PYTHONPATH=src:. PYTHONDONTWRITEBYTECODE=1 python -m pytest tests "
            "-p no:cacheprovider -q --color=no --tb=no --disable-warnings --continue-on-collection-errors "
            f"--rootdir=. --junitxml={report}"
        )
        res = self.run(cmd, cwd, timeout)
        outcomes = parse_junit(report) if report.exists() else {}
        return {
            "returncode": res.returncode,
            "timed_out": res.timed_out,
            "outcomes": outcomes,
            "n_passed": sum(1 for o in outcomes.values() if o == "passed"),
            "n_total": len(outcomes),
            "tail": res.output[-2000:],
        }


def parse_junit(path: Path) -> dict[str, str]:
    outcomes: dict[str, str] = {}
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError:
        return outcomes
    for case in root.iter("testcase"):
        name = f"{case.get('classname', '')}::{case.get('name', '')}"
        tags = {child.tag for child in case}
        if "failure" in tags:
            outcome = "failed"
        elif "error" in tags:
            outcome = "error"
        elif "skipped" in tags:
            outcome = "skipped"
        else:
            outcome = "passed"
        outcomes[name] = outcome
    return outcomes


class LocalSandbox(Sandbox):
    """Runs commands directly on the host. Used by the offline tests."""

    def run(self, command: str, cwd: Path, timeout: int) -> CmdResult:
        try:
            p = subprocess.run(["bash", "-c", command], cwd=cwd, capture_output=True,
                               text=True, timeout=timeout)
            return CmdResult(p.returncode, _truncate(p.stdout + p.stderr))
        except subprocess.TimeoutExpired as e:
            out = (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            return CmdResult(124, _truncate(out + f"\n[timed out after {timeout}s]"), timed_out=True)


class DockerSandbox(Sandbox):
    """One long-lived container per run, with the run directory mounted at the same path.

    The container has no network: agents must not be able to fetch the project's
    upstream code (which contains the answer). Only the workspace is mounted; the
    target commit and the dataset stay outside the container.
    """

    def __init__(self, image: str, mount_dir: Path, network: str = "none"):
        self.image = image
        self.mount_dir = mount_dir.resolve()
        self.name = f"pilot-{uuid.uuid4().hex[:10]}"
        uid, gid = os.getuid(), os.getgid()
        subprocess.run([
            "docker", "run", "-d", "--init", "--rm", "--name", self.name, "--network", network,
            "--user", f"{uid}:{gid}", "-e", "HOME=/tmp", "-e", "PYTHONDONTWRITEBYTECODE=1",
            "-v", f"{self.mount_dir}:{self.mount_dir}",
            "--entrypoint", "tail", image, "-f", "/dev/null",
        ], check=True, capture_output=True, text=True)

    def run(self, command: str, cwd: Path, timeout: int) -> CmdResult:
        try:
            p = subprocess.run(
                ["docker", "exec", "-w", str(cwd.resolve()), self.name, "bash", "-c", command],
                capture_output=True, text=True, timeout=timeout)
            return CmdResult(p.returncode, _truncate(p.stdout + p.stderr))
        except subprocess.TimeoutExpired:
            # Kill whatever is still running in that directory's process tree.
            subprocess.run(["docker", "exec", self.name, "bash", "-c",
                            "pkill -f pytest || true"], capture_output=True)
            return CmdResult(124, f"[timed out after {timeout}s]", timed_out=True)

    def close(self) -> None:
        try:
            subprocess.run(["docker", "rm", "-f", self.name], capture_output=True, timeout=120)
        except subprocess.TimeoutExpired:
            print(f"warning: could not remove container {self.name} in 120 s", flush=True)
