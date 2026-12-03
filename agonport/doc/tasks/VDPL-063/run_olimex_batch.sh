#!/usr/bin/env bash
# Run the frozen single-lease series after scheduler checkout.
set -eu

if (( $# != 4 )); then
    echo "Usage: $0 SERIES_DIR CONFIG EVIDENCE OPERATOR" >&2
    exit 2
fi

series=$1 config=$2 evidence=$3 operator=$4
fixture_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
bench=/Agon/mystuff/olimex-bench
python=$bench/.venv/bin/python
runner=$bench/scripts/olimex_bench.py
guard=$fixture_dir/present/run_job.sh

order=$("$python" -c 'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["order"]))' "$series/series.json")
mapfile -t labels <<< "$order"
if (( ${#labels[@]} != 8 )); then
    echo "Expected the frozen presentation, weapon and typed-plot arms." >&2
    exit 1
fi
pin="$series/vdpl-manifest.json"

for label in "${labels[@]}"; do
    job="$series/$label.job.json"
    read -r hash < "$series/$label.job.sha256"
    arm_evidence="$evidence/$label"
    for phase in stage install-mainboard "run-$label"; do
        bash "$guard" "$pin" "$job" "$hash" "$phase" "$config" "$arm_evidence" "$operator"
    done
    "$python" "$fixture_dir/score_olimex_batch.py" "$series" "$evidence" "$label"
done

for phase in restore-mainboard handback; do
    "$python" "$runner" --job "$job" --sha256 "$hash" --config "$config" \
        --out "$arm_evidence" --operator "$operator" "$phase"
done
