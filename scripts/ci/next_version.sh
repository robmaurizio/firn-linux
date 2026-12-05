#!/usr/bin/env bash
# Print the next Firn version: YY.MM.DD in Minneapolis time, plus .1, .2 ...
# if a release with that date already exists. Needs tags fetched.
set -euo pipefail
base=$(TZ=America/Chicago date +%y.%m.%d)
v=$base
n=0
while git rev-parse -q --verify "refs/tags/$v" >/dev/null; do
  n=$((n + 1))
  v="$base.$n"
done
echo "$v"
