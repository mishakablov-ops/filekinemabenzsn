"""Сборка MP4 на ПК без отдельного ffmpeg: кадры PNG + WAV через секвенсор Blender (06.12.2026).
    blender -b --factory-startup --python assemble_vse.py -- --seq DIR --shot z01 --wav zvuk.wav --out out.mp4
H.264 высокого качества (CRF ~18, GOP 30), AAC 192k, 1920x1080, 30 к/с."""
import os, sys, glob, argparse
import bpy

argv = sys.argv[sys.argv.index('--') + 1:]
ap = argparse.ArgumentParser()
ap.add_argument('--seq', required=True)
ap.add_argument('--shot', required=True)
ap.add_argument('--wav', default='')
ap.add_argument('--out', required=True)
ap.add_argument('--fps', type=int, default=30)
a = ap.parse_args(argv)
frames = sorted(f for f in glob.glob(os.path.join(a.seq, a.shot + '_*.png')) if '.part' not in f)
sc = bpy.context.scene
sc.render.fps = a.fps
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
ed = sc.sequence_editor_create()
strips = ed.strips if hasattr(ed, 'strips') else ed.sequences
im = strips.new_image('frames', frames[0], 1, 1)
for f in frames[1:]:
    im.elements.append(os.path.basename(f))
if a.wav:
    strips.new_sound('zvuk', a.wav, 2, 1)
sc.frame_start, sc.frame_end = 1, len(frames)
r = sc.render
try:
    r.image_settings.media_type = 'VIDEO'
except Exception:
    pass
r.image_settings.file_format = 'FFMPEG'
ff = r.ffmpeg
ff.format = 'MPEG4'
ff.codec = 'H264'
ff.constant_rate_factor = 'HIGH'
ff.ffmpeg_preset = 'GOOD'
ff.gopsize = 30
ff.audio_codec = 'AAC' if a.wav else 'NONE'
ff.audio_bitrate = 192
ff.audio_channels = 'STEREO'
ff.audio_mixrate = 48000
r.use_sequencer = True
r.filepath = a.out
bpy.ops.render.render(animation=True)
print('ASSEMBLED', a.out, len(frames), 'frames', flush=True)
