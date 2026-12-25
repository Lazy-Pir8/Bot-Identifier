#!/bin/sh
# Read months of Reddit in pieces, keep what we need, compute every signal.
# Keeps the laptop awake while it runs (keep it plugged in, with the lid open).
# Months already finished are skipped, so it can simply be started again.
# A month cut off by a restart starts again from its beginning.
#
# Usage: sh scripts/read_months.sh [MONTH ...]     log: logs/read_months.log
cd "$(dirname "$0")/.." || exit 1
[ $# -gt 0 ] || set -- 2025-10 2025-12 2025-11 2025-09
if [ -z "$AWAKE" ]; then
    AWAKE=1 exec systemd-inhibit --what=sleep:idle --why="Reading Reddit data" sh scripts/read_months.sh "$@"
fi
for month in "$@"; do
    folder="data/external/stream_$month"
    [ -f "$folder/signals.parquet" ] && echo "$month is already done" && continue
    if [ ! -f "$folder/complete" ]; then
        rm -rf "$folder"      # an unfinished run of this script
        .venv/bin/python scripts/stream_month.py "$month" "$folder" || exit 1
    fi
    .venv/bin/python scripts/month_signals.py "$folder" || exit 1
done >> logs/read_months.log 2>&1
