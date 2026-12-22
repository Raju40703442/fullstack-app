#!/bin/sh
set -eu

if [ -n "${NEW_RELIC_LICENSE_KEY:-}" ]; then
    set -- newrelic-admin run-program "$@"
fi

if [ "$(id -u)" -eq 0 ]; then
    chown -R app:app /data
    exec gosu app "$@"
fi

exec "$@"
