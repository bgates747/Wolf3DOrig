#!/usr/bin/env bash
# Gate commissioning and dispatch while leaving recovery to the bench guide.
set -eu

if (( $# < 4 )); then
    echo "Usage: $0 PINNED_MANIFEST JOB SHA256 PHASE [OUTPUT | CONFIG [EVIDENCE OPERATOR]]" >&2
    exit 2
fi

fixture_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
bench=/Agon/mystuff/olimex-bench
python=$bench/.venv/bin/python
runner=$bench/scripts/olimex_bench.py
pin=$1 job=$2 hash=$3 phase=$4
shift 4

args=(--job "$job")
check_args=()
case "$phase" in
    prepare-job)
        if (( $# != 1 )); then exit 2; fi
        args+=(--write-job "$1")
        ;;
    preflight)
        if (( $# != 1 )); then exit 2; fi
        args+=(--sha256 "$hash" --config "$1")
        check_args+=(--config "$1")
        ;;
    stage|install-mainboard|run-*|attempt-run-*)
        if (( $# != 3 )); then exit 2; fi
        args+=(--sha256 "$hash" --config "$1" --out "$2" --operator "$3")
        check_args+=(--config "$1")
        ;;
    *)
        echo "Unsupported fixture phase. Use the commissioned procedure for recovery and handback." >&2
        exit 2
        ;;
esac

"$python" "$fixture_dir/check_job.py" --pinned-manifest "$pin" --job "$job" --sha256 "$hash" "${check_args[@]}" >&2 &&
    exec "$python" "$runner" "${args[@]}" "$phase"
