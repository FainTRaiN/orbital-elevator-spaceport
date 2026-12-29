"""blender -b --factory-startup -P iassets.py -- <out dir> : sky, star catalogue and Earth maps for the web."""
import bpy, sys, os, math
import numpy as np
OUT = sys.argv[sys.argv.index('--') + 1]; TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'textures', ''); LST = math.radians(61.0)


def px(p, w=None, h=None, cs=None):
    im = bpy.data.images.load(p)
    if cs:
        im.colorspace_settings.name = cs
    if w:
        im.scale(w, h)
    W, H = im.size; a = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(H, W, 4)[..., :3]


def save(a, name, q=90):
    H, W = a.shape[:2]; im = bpy.data.images.new(name, W, H, alpha=False); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.concatenate([np.clip(a, 0, 1), np.ones((H, W, 1), np.float32)], 2).astype(np.float32).ravel()); im.filepath_raw = os.path.join(OUT, name); im.file_format = 'JPEG'; bpy.context.scene.render.image_settings.quality = q; im.save(quality=q); print(name, os.path.getsize(os.path.join(OUT, name)) // 1024, 'KB', flush=True)


srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-9), 1 / 2.4) - .055)
a = px(TEX + 'milkyway_clean_4k.exr', cs='Linear Rec.709'); g = a.mean(2, keepdims=True); a = np.maximum(g + (a - g) * 1.15, 0)**1.6 * np.array([.86, .94, 1.12]) * .20; print('sky max', a.max(), np.percentile(a, 99.9)); save(srgb(np.clip(a / .30, 0, 1)).astype(np.float32), 'sky.jpg', 93)
save(px(TEX + 'earth_day_8k.jpg', 4096, 2048, 'Non-Color'), 'earth_day.jpg', 90); save(px(TEX + 'earth_night_8k.png', 4096, 2048, 'Non-Color'), 'earth_night.jpg', 88); save(px(TEX + 'earth_clouds_8k.png', 4096, 2048, 'Non-Color'), 'earth_clouds.jpg', 88)
A = np.load(TEX + 'stars_hyg.npy').astype(float); A = A[A[:, 3] < 7.3]; c, s = math.cos(LST), math.sin(LST); e = A[:, :3]; P = np.stack([-e[:, 0] * s + e[:, 1] * c, e[:, 2], e[:, 0] * c + e[:, 1] * s], 1); mag = A[:, 3]; b = np.clip(10 * 10**(-.4 * .72 * (mag - 2.2)), .02, 90); t = (np.clip(A[:, 4], -.3, 1.8) + .3) / 2.1; K = np.array([[.62, .75, 1], [.92, .95, 1], [1, .93, .82], [1, .78, .54], [1, .62, .36]]); col = np.stack([np.interp(t, np.linspace(0, 1, 5), K[:, i]) for i in range(3)], 1)
np.column_stack([P[:, 0], P[:, 2], -P[:, 1], col, b]).astype(np.float32).tofile(os.path.join(OUT, 'stars.bin')); print('stars', len(P))
