#!/bin/sh
# Packs a part of the data, encrypts it for the key of the owner, uploads it as a private Kaggle dataset, downloads it again and compares. Deletes only its own packed pieces.
# Usage: PUB=key.pub STAGE=folder sh scripts/to_kaggle.sh pack NAME FOLDER PATH...     PATHs inside FOLDER -> STAGE/NAME/
#        STAGE=folder KAGGLE_USER=name sh scripts/to_kaggle.sh send NAME               upload, private
#        STAGE=folder KAGGLE_USER=name sh scripts/to_kaggle.sh check NAME              piece by piece: download, compare with the sums made while packing
# To get it back: cat NAME.tar.zst.age.* | age -d -i KEYFILE | zstd -d | tar x
set -eu
what=$1 name=$2 out="$STAGE/$2" sums="docs/results/backup/$2.sha256"
case $what in
pack)
  shift 2; from=$1; shift; mkdir -p docs/results/backup; mkdir "$out"
  files=$(cd "$from" && find "$@" -name .venv -prune -o -type f -print | wc -l)
  tar -C "$from" --exclude=.venv -c "$@" | zstd -q -3 -T2 | age -r "$(cat "$PUB")" | split -b 1900M - "$out/$name.tar.zst.age."
  (cd "$out" && sha256sum "$name".tar.zst.age.*) > "$sums"
  echo "$name: $files files, $(du -sh "$out" | cut -f1), $(wc -l < "$sums") pieces";;
send)
  printf '{"title": "%s", "id": "%s/%s", "licenses": [{"name": "other"}]}\n' "$name" "$KAGGLE_USER" "$name" > "$out/dataset-metadata.json"
  kaggle datasets create -p "$out" -t;;
check)
  get="$STAGE/$name.back"; mkdir -p "$get"
  while read -r sum file; do
    kaggle datasets download "$KAGGLE_USER/$name" -f "$file" -p "$get" --force -q
    [ "$(sha256sum < "$get/$file" | cut -d' ' -f1)" = "$sum" ] && echo "$file same" || { echo "$file DIFFERENT"; exit 1; }
    rm "$get/$file"
  done < "$sums"; rmdir "$get"; echo "$name: everything came back the same";;
esac
