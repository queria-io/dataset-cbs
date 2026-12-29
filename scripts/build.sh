#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
if [ "${1:-}" = --local ]; then
    if [ ! -d shared/macros ]; then
        git clone --depth=1 https://github.com/queria-io/dataset-shared.git shared
    fi
    mkdir -p target
    export DBT_PROFILES_DIR="$PWD/ci" DBT_SEND_ANONYMOUS_USAGE_STATS=false
    exec uv run --locked python main.py
fi
exec shared/scripts/build-fdl.sh "$@"
