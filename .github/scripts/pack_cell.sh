#!/usr/bin/env bash
# Copies a finished (or interrupted) cell's logs into out/$NAME for upload.
d=/tmp/pilot/cell/run
mkdir -p "out/$NAME"
cp -r "$d/logs" "$d/trajectories" "out/$NAME/" 2>/dev/null || true
cp "$d/run.json" "$d/metrics.json" "out/$NAME/" 2>/dev/null || true
# full git history with per-agent authors, collected by the harness, for later re-analysis
git -C "$d/store.git" bundle create "$PWD/out/$NAME/history.bundle" --all 2>/dev/null || true
