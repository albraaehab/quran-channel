#!/bin/bash
# Runs the render queue on GitHub Actions from here: keeps one run queued behind the running one, and returns as soon
# as a run finishes (with its video downloaded to build/delivered/) so it can be sent. Queue file: one spec per line.
# Usage: scripts/queue_runner.sh QUEUE_FILE
cd "$(dirname "$0")/.." || exit 1
Q="$1"; R=albraaehab/quran-channel; DONE=build/delivered/.handled
mkdir -p build/delivered; touch "$DONE"
while true; do
  runs=$(timeout 30 gh api "repos/$R/actions/runs?per_page=15" --jq '.workflow_runs[] | "\(.id)|\(.status)|\(.conclusion)|\(.display_title)"' 2>/dev/null) || { sleep 60; continue; }
  # a finished run not handled yet: download its video and stop, so the caller can send it
  while IFS='|' read -r id st concl title; do
    [ "$st" = completed ] || continue
    grep -q "^$id$" "$DONE" && continue
    echo "$id" >> "$DONE"
    [ "$concl" = cancelled ] && continue
    echo "FINISHED $id $concl $title"
    if [ "$concl" = success ]; then
      url=$(timeout 30 gh api "repos/$R/actions/runs/$id/artifacts" --jq '.artifacts[0].archive_download_url')
      if timeout 1800 gh api "$url" > "build/delivered/$id.zip" 2>/dev/null && (cd build/delivered && mkdir -p "$id" && unzip -o -q "$id.zip" -d "$id" && rm "$id.zip"); then
        echo "DOWNLOADED build/delivered/$id"; exit 0
      fi
      rm -f "build/delivered/$id.zip"
      echo "NOT DOWNLOADED $id (storage host not allowed here) — get it from https://github.com/$R/actions/runs/$id"
    fi
    [ "$concl" = success ] || exit 0   # a failure stops here so it can be looked at
  done <<< "$runs"
  # keep the queue moving: if nothing is waiting behind the running job, send the next spec
  if ! grep -q "|queued|\||pending|\||waiting|" <<< "$runs" && [ -s "$Q" ]; then
    next=$(head -1 "$Q"); sed -i '1d' "$Q"
    timeout 30 gh api -X POST "repos/$R/actions/workflows/render.yml/dispatches" -f ref=main -f "inputs[spec]=$next" && echo "QUEUED $next"
  fi
  sleep 60
done
