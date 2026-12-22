#!/usr/bin/env sh
set -eu

APP_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
PLAN="$APP_DIR/tests/performance/shopeasy-readonly.jmx"

if [ -n "${JMETER_BIN:-}" ]; then
    jmeter_bin=$JMETER_BIN
elif command -v jmeter >/dev/null 2>&1; then
    jmeter_bin=$(command -v jmeter)
elif [ -x "$HOME/.local/opt/apache-jmeter-5.6.3/bin/jmeter" ]; then
    jmeter_bin="$HOME/.local/opt/apache-jmeter-5.6.3/bin/jmeter"
else
    echo "JMeter 5.6.3 is required. Set JMETER_BIN to its executable." >&2
    exit 1
fi

results_root=${JMETER_RESULTS_DIR:-"$APP_DIR/tests/performance/results"}
run_id=$(date -u +%Y%m%dT%H%M%SZ)
run_dir="$results_root/$run_id"
mkdir -p "$run_dir"

"$jmeter_bin" \
    -n \
    -t "$PLAN" \
    -Jhost="${JMETER_HOST:-192.168.49.2}" \
    -Jport="${JMETER_PORT:-30080}" \
    -Jprotocol="${JMETER_PROTOCOL:-http}" \
    -Jthreads="${JMETER_THREADS:-3}" \
    -Jrampup="${JMETER_RAMPUP:-5}" \
    -Jduration="${JMETER_DURATION:-30}" \
    -l "$run_dir/results.jtl" \
    -e \
    -o "$run_dir/report"

printf '\nJMeter results: %s\n' "$run_dir/results.jtl"
printf 'HTML report: %s\n' "$run_dir/report/index.html"
