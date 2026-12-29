"""blender -b --factory-startup -P film.py -- <frame dir> <out.mp4> : PNG frames -> H.264, untouched colour, short fades."""
import bpy, os, sys
src, out = sys.argv[sys.argv.index('--') + 1:][:2]
fs = sorted(f for f in os.listdir(src) if f.startswith('f_') and f.endswith('.png')); n = len(fs)
sc = bpy.data.scenes.new('EDIT'); r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = 1920, 1080, 100, 24
v = sc.view_settings; v.view_transform = 'Standard'; v.look = 'None'; v.exposure = 0; v.gamma = 1
sc.sequencer_colorspace_settings.name = 'sRGB'
s = sc.sequence_editor_create().strips.new_image('film', os.path.join(src, fs[0]), 1, 1)
for f in fs[1:]:
    s.elements.append(f)
s.frame_final_duration = n; s.blend_type = 'ALPHA_OVER'
for fr, a in ((1, 0.0), (14, 1.0), (n - 20, 1.0), (n, 0.0)):
    s.blend_alpha = a; s.keyframe_insert('blend_alpha', frame=fr)
sc.frame_start, sc.frame_end = 1, n; r.use_sequencer = True; r.use_compositing = False
r.image_settings.media_type = 'VIDEO'; r.image_settings.file_format = 'FFMPEG'; g = r.ffmpeg
g.format = 'MPEG4'; g.codec = 'H264'; g.constant_rate_factor = 'PERC_LOSSLESS'; g.ffmpeg_preset = 'GOOD'; g.gopsize = 24; g.audio_codec = 'NONE'
r.use_file_extension = False; r.filepath = out
bpy.ops.render.render(animation=True, scene=sc.name); print('DONE film', n, os.path.getsize(out), flush=True)
