#!/bin/sh
# Read months of Reddit in pieces, keep what we need, compute every signal.
# Keeps the laptop awake while it runs (keep it plugged in, with the lid open).
# Months already finished are skipped, so it can simply be started again.
# A month cut off by a restart goes on from its last saved state, at most a few minutes old.
#
# Usage: sh scripts/read_months.sh [MONTH ...]     log: logs/read_months.log
# BIG_DISK=/another/disk/folder sh scripts/read_months.sh ...     the months go there, with a link in data/external,
#                                                              and all comments are kept
cd "$(dirname "$0")/.." || exit 1
[ $# -gt 0 ] || set -- 2025-10 2025-12 2025-11 2025-09
if [ -z "$AWAKE" ]; then
    AWAKE=1 exec systemd-inhibit --what=sleep:idle --why="Reading Reddit data" sh scripts/read_months.sh "$@"
fi
for month in "$@"; do
    folder="data/external/stream_$month"
    [ -f "$folder/signals.parquet" ] && echo "$month is already done" && continue
    if [ ! -f "$folder/complete" ]; then
        [ -z "$BIG_DISK" ] || [ -d "$BIG_DISK" ] || { echo "$BIG_DISK is not there"; exit 1; }
        if ls "$folder"/temporary/state_* > /dev/null 2>&1; then
            echo "$month goes on"
        elif [ -n "$BIG_DISK" ]; then
            rm -rf "$BIG_DISK/stream_$month" "$folder"      # an unfinished run of this script
            mkdir "$BIG_DISK/stream_$month" && ln -s "$BIG_DISK/stream_$month" "$folder" || exit 1
        else
            rm -rf "$folder"
        fi
        .venv/bin/python scripts/stream_month.py "$month" "$folder" || exit 1
    fi
    KEEP_ALL=$BIG_DISK .venv/bin/python scripts/month_signals.py "$folder" || exit 1
done >> logs/read_months.log 2>&1
