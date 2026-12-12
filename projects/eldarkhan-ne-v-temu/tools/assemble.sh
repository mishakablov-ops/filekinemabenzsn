#!/bin/bash
# Сборка MP4: кадры comp (00000.jpg…) + голос + бит (с приглушением под голос) + звуки → −14 LUFS, 1080×1920, 30 к/с.
# assemble.sh FRAMES_DIR VOICE.wav MUSIC.wav SFX.wav OUT.mp4
set -e
F=$1; V=$2; M=$3; S=$4; O=$5
ffmpeg -loglevel error -y -i "$V" -i "$M" -i "$S" -filter_complex \
 "[1:a]volume=0.32[m];[0:a]asplit=2[v][vs];[m][vs]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=250[md];\
  [v][md][2:a]amix=inputs=3:normalize=0:weights=1 1 0.55,loudnorm=I=-14:TP=-1.5:LRA=9[a]" -map "[a]" -ar 48000 -ac 2 /tmp/mix_$$.wav
ffmpeg -loglevel error -y -framerate 30 -i "$F/%05d.jpg" -i /tmp/mix_$$.wav -c:v libx264 -preset slow -crf 18 \
 -maxrate 10M -bufsize 20M -pix_fmt yuv420p -profile:v high -c:a aac -b:a 192k -shortest -movflags +faststart "$O"
rm -f /tmp/mix_$$.wav
