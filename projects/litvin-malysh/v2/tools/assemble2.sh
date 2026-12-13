#!/bin/bash
# Сборка MP4 v2: кадры comp2 (00000.jpg…) + голос + звуки → −14,0 LUFS, 1080×1920, 30 к/с, без музыки.
# assemble.sh FRAMES_DIR VOICE.wav SFX.wav OUT.mp4
set -e
F=$1; V=$2; S=$3; O=$4
ffmpeg -loglevel error -y -i "$V" -i "$S" -filter_complex \
 "[0:a][1:a]amix=inputs=2:normalize=0:weights=1 0.8,loudnorm=I=-12.6:TP=-1.5:LRA=9,volume=0.2dB[a]" -map "[a]" -ar 48000 -ac 2 /tmp/mix_$$.wav
ffmpeg -loglevel error -y -framerate 30 -i "$F/%05d.jpg" -i /tmp/mix_$$.wav -c:v libx264 -preset slow -crf 18 \
 -maxrate 10M -bufsize 20M -pix_fmt yuv420p -profile:v high -c:a aac -b:a 192k -shortest -movflags +faststart "$O"
rm -f /tmp/mix_$$.wav
