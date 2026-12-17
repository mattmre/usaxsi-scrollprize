#!/usr/bin/env bash
# Run in an activated Python environment from the source checkout.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
villa="${VILLA_ROOT:-$root/villa}"
output="${1:-$root/out_replay_demo}"
revision=e1fc3e4328d60b4e46c02f604e4ad1378db816dd

if [[ ! -e "$villa" ]]; then
    git clone --filter=blob:none --no-checkout https://github.com/ScrollPrize/villa.git "$villa"
    git -C "$villa" checkout --detach "$revision"
fi
if [[ "$(git -C "$villa" rev-parse HEAD)" != "$revision" ]] || [[ -n "$(git -C "$villa" status --porcelain)" ]]; then
    echo "Set VILLA_ROOT to a clean ScrollPrize/villa checkout at $revision." >&2
    exit 1
fi
python -m pip install "$root[dev]"
python -m pytest "$root/tests"
sheetlock2d info
python "$root/scripts/replay_demo.py" --villa-root "$villa" --out-dir "$output"
