#!/usr/bin/env bash
# Execute one frozen four-arm series under one commissioned bench slot.
set -eu
if (( $# != 4 )); then
    echo "Usage: $0 SERIES CONFIG EVIDENCE OPERATOR" >&2
    exit 2
fi
series=$1 config=$2 evidence=$3 operator=$4
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
bench=/Agon/mystuff/olimex-bench
python=$bench/.venv/bin/python
guard=$here/../../VDPL-063/present/run_job.sh
pin="$series/vdpl-manifest.json"
order=$("$python" -c 'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["order"]))' "$series/series.json")
mapfile -t labels <<< "$order"
if [[ "${labels[*]}" != "scale-blocking crop-blocking crop-nonblocking scale-nonblocking" ]]; then
    echo "Unexpected frozen weapon arm order" >&2
    exit 1
fi
for label in "${labels[@]}"; do
    job="$series/$label.job.json"
    read -r hash < "$series/$label.job.sha256"
    arm_evidence="$evidence/$label"
    for phase in stage install-mainboard "run-$label"; do
        bash "$guard" "$pin" "$job" "$hash" "$phase" "$config" "$arm_evidence" "$operator"
    done
    "$python" "$here/score.py" "$series" "$evidence" "$label"
done
for phase in restore-mainboard handback; do
    "$python" "$bench/scripts/olimex_bench.py" --job "$job" --sha256 "$hash" --config "$config" \
        --out "$arm_evidence" --operator "$operator" "$phase"
done
