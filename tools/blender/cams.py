"""Named shots."""
import bpy, math
import shot


def aim(name, los, pitch, az, dist, lens, res, ctr=(0, 0, 5), roll=0.0, yaw=0.0):
    """Place the camera so ctr sits `los` deg below its horizon; the optical axis is pitched `pitch` deg down."""
    a, p, q, y = (math.radians(v) for v in (az, los, pitch, az + 180 + yaw))
    loc = (ctr[0] + dist * math.cos(p) * math.cos(a), ctr[1] + dist * math.cos(p) * math.sin(a), ctr[2] + dist * math.sin(p)); d = (math.cos(q) * math.cos(y), math.cos(q) * math.sin(y), -math.sin(q))
    return shot.cam(name, loc, tuple(loc[i] + d[i] * 100 for i in range(3)), lens, roll=roll, res=res)


def build():
    shot.cam('CAM_01_Hero', (-34, -92, 218), (-9, -24, 0), 20, roll=46, res=(2560, 1440))
    aim('CAM_02_Poster', 47, 61.5, -105, 325, 24, (1728, 2160))
    shot.cam('CAM_03_ThroughTheRing', (-22, -98, 345), (-11, -34, 0), 20, res=(2560, 1440))
    shot.cam('CAM_04_Ascent', (27, -46, -268), (1, 0, -62), 17.5, res=(2560, 1440)).data.shift_x = -.095
    for n in ('H1', 'H2', 'H3', 'H4'):
        o = bpy.data.objects.get(n)
        if o:
            bpy.data.cameras.remove(o.data)
    shot.cam('CAM_05_Pier', (40, -141, 47), (-6, -70, 20), 28, res=(2560, 1440))
    shot.cam('CAM_06_RingCity', (-34, -94, 38), (-49, -135, -40), 19, res=(2560, 1440))
    shot.cam('CAM_07_Core', (30, -62, 104), (0, 0, 92), 40, res=(2560, 1440))
    shot.cam('CAM_08_UnderTheRim', (118, -176, -76), (3, -8, 6), 25, res=(2560, 1440))
    shot.cam('CAM_10_ShuttleGates', (-86, -60, 34), (-62, -62, 18), 30, res=(2560, 1440))
    shot.cam('CAM_09_ControlGallery', (.14, -8.30, 53.18), (2.0, -60, 34.6), 18, res=(2560, 1440))
    bpy.context.scene.camera = bpy.data.objects['CAM_01_Hero']
