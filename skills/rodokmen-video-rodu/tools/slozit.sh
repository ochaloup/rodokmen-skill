#!/bin/bash
# slozit.sh <scena.html> <vypravec_pauzy.wav> <začátek hlasu s> <vystup.mp4>: obraz, hudba tišší pod hlasem, dvouprůchodové MP4
set -e
TU=$(cd "$(dirname "$0")" && pwd); SC=$1; HLAS=$2; OD=$3; VEN=$4; P=$(mktemp -d); trap 'rm -rf "$P"' EXIT
node "$TU/render_hd.mjs" "$SC" "$P/obraz.mp4" --casti 4
T=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$P/obraz.mp4")
python3 -I "$TU/hudba.py" "$P/hudba.wav" "$T"
MS=$(python3 -I -c "import sys; print(round(float(sys.argv[1]) * 1000))" "$OD")
ffmpeg -v error -y -i "$HLAS" -i "$P/hudba.wav" -filter_complex "[0:a]aresample=48000,adelay=$MS:all=1,apad=whole_dur=$T,asplit=2[h][k];[1:a]volume=-15dB[m];[m][k]sidechaincompress=threshold=0.02:ratio=4:attack=80:release=900[md];[h][md]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]" -map "[a]" -ac 1 -t "$T" "$P/zvuk.wav"
BR=$(python3 -I -c "import sys; print(min(620, int(25.6e6 * 8 / float(sys.argv[1]) / 1000 - 135)))" "$T")  # web unese nejvýš 25 MiB
for p in 1 2; do ffmpeg -v error -y -i "$P/obraz.mp4" -i "$P/zvuk.wav" -map 0:v -map 1:a -c:v libx264 -preset slow -b:v ${BR}k -pass $p -passlogfile "$P/log" -c:a aac -b:a 128k -movflags +faststart "$P/ven.mp4"; done
mv "$P/ven.mp4" "$VEN"; ls -la "$VEN"
