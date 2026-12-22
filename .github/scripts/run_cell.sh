#!/usr/bin/env bash
# Runs one (task, condition, seed) cell on a GitHub runner and packs its logs into out/.
# Env: TASK COND SEED PROVIDER MODEL EFFORT EPOCHS BUDGET SPAWN CHAIN [YOKE_FROM] [CELL_BUDGET]
#      and the API key secret for PROVIDER.
set -uo pipefail
if [ "$PROVIDER" = "openrouter" ] && [ -z "${OPENROUTER_API_KEY:-}" ]; then
  echo "::error::Add the OPENROUTER_API_KEY repository secret"; exit 1; fi
if [ "$PROVIDER" = "anthropic" ] && [ -z "${ANTHROPIC_API_KEY:-}" ]; then
  echo "::error::Add the ANTHROPIC_API_KEY repository secret"; exit 1; fi
yoke=()
if [ -n "${YOKE_FROM:-}" ]; then yoke=(--yoke-from "$YOKE_FROM"); fi
python -m pilot.run --task-id "$TASK" --condition "$COND" --seed "$SEED" \
  --provider "$PROVIDER" --model "$MODEL" --effort "$EFFORT" --max-epochs "$EPOCHS" \
  --epoch-budget-usd "$BUDGET" --spawn-mode "$SPAWN" --chain-stages "$CHAIN" \
  --cell-budget-usd "${CELL_BUDGET:-0}" --deadline-min 300 --out /tmp/pilot "${yoke[@]}"
