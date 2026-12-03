#!/usr/bin/env bash
set -eu
series=$1 config=$2 evidence=$3 operator=$4
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
bench=/Agon/mystuff/olimex-bench
job="$series/light-attribution.job.json"
read -r hash < "$series/light-attribution.job.sha256"
for phase in stage install-mainboard run-light-attribution; do
    bash "$here/../../VDPL-063/present/run_job.sh" "$series/vdpl-manifest.json" "$job" "$hash" \
        "$phase" "$config" "$evidence" "$operator"
done
"$bench/.venv/bin/python" "$here/calibration_score.py" "$series" "$evidence"
for phase in restore-mainboard handback; do
    "$bench/.venv/bin/python" "$bench/scripts/olimex_bench.py" --job "$job" --sha256 "$hash" \
        --config "$config" --out "$evidence" --operator "$operator" "$phase"
done
