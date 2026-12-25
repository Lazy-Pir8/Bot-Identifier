#!/bin/sh
# Copies finished answers of the bot lab to data/external/bot_lab/answers. Usage: sh scripts/collect_lab.sh FOLDER_OF_THE_INSTANCES
cd "$(dirname "$0")/.." || exit 1
A=data/external/bot_lab/answers
for d in "$1"/*/; do n=claude_$(basename "$d"); mkdir -p "$A/$n"; cp "$d"/answers/*.json "$A/$n/" 2>/dev/null; done
[ -d data/external/other_ai/answers ] && mkdir -p "$A/gemini" && cp data/external/other_ai/answers/*.json "$A/gemini/" 2>/dev/null
find "$A" -name "account_*.json" | wc -l
