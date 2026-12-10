#!/usr/bin/env bash
# Render the Saal sound theme: synthesize, match loudness, encode .oga (+ .mp3 previews).
# Usage: render.sh OUT_DIR
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="$1"
raw="$out/raw"; theme="$out/Saal"; prev="$out/mp3"
mkdir -p "$raw" "$theme/stereo" "$prev"

python3 "$here/make_sounds.py" "$raw" >/dev/null

targets=$(python3 -c "
import importlib.util,sys
spec=importlib.util.spec_from_file_location('m','$here/make_sounds.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
for k,v in m.LOUDNESS.items(): print(k,v)")

while read -r name target; do
  wav="$raw/$name.wav"
  read -r lufs tp < <(ffmpeg -nostdin -hide_banner -nostats -i "$wav" -af ebur128=peak=true -f null - 2>&1 \
    | awk '/^ +I:/{i=$2} /^ +Peak:/{p=$2} END{print i, p}')
  # sounds under ~0.4 s can't be measured in LUFS; give those a fixed, quiet peak instead.
  # Everything else is matched by loudness but never peaks above -9 dBTP, so short,
  # strike-heavy sounds (like the bell) can't come out sharp.
  gain=$(python3 -c "l=$lufs; p=$tp; print(-15.0-p if l < -60 else min($target-l, -9.0-p))")
  ffmpeg -nostdin -loglevel error -y -i "$wav" -af "volume=${gain}dB" -c:a libvorbis -q:a 5 "$theme/stereo/$name.oga"
  ffmpeg -nostdin -loglevel error -y -i "$wav" -af "volume=${gain}dB" -ar 48000 "$raw/$name.norm.wav"
  ffmpeg -nostdin -loglevel error -y -i "$raw/$name.norm.wav" -c:a libmp3lame -b:a 160k "$prev/$name.mp3"
  printf '%-22s %6.1f LUFS -> %6.1f (gain %+.1f dB)\n' "$name" "$lufs" "$target" "$gain"
done <<< "$targets"

# silent events: encode as-is, no loudness matching
for name in $(python3 -c "
import importlib.util
spec=importlib.util.spec_from_file_location('m','$here/make_sounds.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
print(' '.join(m.SILENT))"); do
  ffmpeg -nostdin -loglevel error -y -i "$raw/$name.wav" -c:a libvorbis -q:a 5 "$theme/stereo/$name.oga"
  printf '%-22s silent\n' "$name"
done

cat > "$theme/index.theme" <<'EOF'
[Sound Theme]
Name=Saal
Comment=Deep windchime sounds for Firn
Inherits=ocean,freedesktop
Directories=stereo

[stereo]
OutputProfile=stereo
EOF
