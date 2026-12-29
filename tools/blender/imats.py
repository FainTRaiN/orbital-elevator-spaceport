"""One table drives both the light bake (Blender) and the walk-through shader (web)."""
import bpy
import mats

FLAT, HULL, WIN, LIT, SOLAR, DECK, GROUND, PAL, CORE, TILE, WOOD, STRIPE, SCREENS, WATER, NOISE, PANEL, WEAVE, HAZ, ROOMS = range(19)
T = {}


def m(name, t, c, r=.5, metal=0.0, e=None, s=0.0, p=(0, 0, 0, 0), q=(0, 0, 0, 0), cls='o', gi=False, two=False):
    T[name] = dict(t=t, c=tuple(c), r=r, m=metal, e=tuple(e or (0, 0, 0)), s=s, p=tuple(p), q=tuple(q), cls=cls, gi=gi, two=two)


# exterior: pattern sizes in BU (10 m)
m('HullW', HULL, (.68, .685, .68), .38, 0, p=(1.7, .85, .6, .13), q=(.16, .66, 0, 0)); m('HullG', HULL, (.34, .355, .38), .42, .15, p=(1.7, .85, .6, .16), q=(.12, .72, 0, 0)); m('HullD', HULL, (.135, .145, .16), .46, .2, p=(1.7, .85, .45, .10), q=(.12, .72, 0, 0))
m('Graphite', FLAT, (.040, .043, .049), .46, .35, p=(.3, 0, 0, 0)); m('Mech', FLAT, (.24, .25, .265), .42, .55, p=(.35, 0, 0, 0)); m('Titan', FLAT, (.52, .53, .55), .30, 1.0, p=(.15, 0, 0, 0)); m('Cable', FLAT, (.13, .135, .145), .5, .2, p=(.1, 0, 0, 0))
m('Grown', NOISE, (.80, .805, .81), .27, 0, p=(.35, .16, 0, 0)); m('Gold', FLAT, (.90, .62, .30), .26, 1.0, p=(.08, 0, 0, 0)); m('Solar', SOLAR, (.016, .027, .09), .17, .35); m('Radiator', STRIPE, (.60, .61, .62), .38, .15, p=(.22, .12, .36, 0))
m('FloorGloss', TILE, (.055, .058, .066), .11, 0, p=(.15, .0006, .03, .08)); m('Cloth', PAL, (.22, .20, .19), .82, 0, p=(1, 0, 0, 0)); m('Skin', PAL, (.46, .29, .20), .55, 0, p=(7, 0, 0, 0)); m('Hair', PAL, (.05, .035, .025), .5, 0, p=(8, 0, 0, 0))
m('ScreenWall', SCREENS, (.006, .010, .018), .2, 0, (.10, .50, 1.0), .5); m('Deck', DECK, (.135, .142, .155), .48, .1); m('Ground', GROUND, (.06, .12, .03), .9); m('Water', WATER, (.012, .06, .075), .08); m('Foliage', PAL, (.10, .16, .04), .8, 0, p=(9, 0, 0, 0)); m('Path', FLAT, (.42, .39, .34), .8, p=(.15, 0, 0, 0))
m('Cont', PAL, (.42, .26, .16), .5, .1, p=(0, 1, 0, 0)); m('Ribbon', FLAT, (.030, .032, .038), .3, .7)
for n, c in (('W', (.82, .82, .80)), ('Y', (.80, .47, .035)), ('O', (.78, .17, .025)), ('N', (.022, .048, .14)), ('K', (.02, .021, .024))):
    m('Paint' + n, FLAT, c, .5, 0, p=(.06, 0, 0, 0))
W_ = (1.0, .60, .28); m('Win', WIN, (.02, .028, .04), .1, 0, W_, 4.4, (.42, .40, .80, 0), (.07, .13, .12, 0)); m('WinS', WIN, (.02, .028, .04), .1, 0, W_, 4.6, (.22, .26, .72, 0), (.13, .20, .12, 0)); m('WinCity', WIN, (.02, .028, .04), .1, 0, (1, .54, .22), 5.0, (.28, .30, .60, 0), (.16, .22, .14, 0)); m('WinBig', WIN, (.02, .028, .04), .1, 0, W_, 3.2, (1.2, 1.5, 1.0, 0), (.03, .04, .06, 1))
WARM = (1.0, .66, .36)
for n, c, s, gi in (('LWarm', WARM, 14, 0), ('LWhite', (.92, .96, 1), 14, 0), ('LCool', (.66, .86, 1), 14, 0), ('LCyan', (.22, .72, 1), 12, 0), ('LAmber', (1, .45, .08), 14, 0), ('LRed', (1, .04, .02), 16, 0), ('LGreen', (.08, 1, .30), 12, 0), ('LSun', (1, .88, .70), 9, 1), ('LRingSun', (1, .74, .44), 20, 1), ('LHalo', (.30, .66, 1), 7, 0), ('LIon', (.10, .42, 1), 3, 0), ('LBay', (.93, .97, 1), 4, 1), ('LBayWarm', WARM, 6, 1), ('LGal', (1, .86, .70), 5, 1)):
    m(n, LIT, c, .5, 0, c, s, (1 if n == 'LRed' else 0, 0, 0, 0), gi=bool(gi))
m('Core', CORE, (.02, .2, 1), .5, 0, (.15, .45, 1), 3.0)
for n, k, ar in (('Glass', .05, 0), ('GlassDome', .05, 0), ('GlassClear', .012, .75), ('IGlass', .030, 0), ('IGlassF', .035, 0)):          # ar: coated for the view, mirrors that much less at a slant
    m(n, FLAT, (.93, .97, 1), .03, 0, p=(k, ar, 0, 0), cls='g')
for n, c, s in (('LHolo', (.12, .62, 1), 1.5), ('LHolo2', (.45, .85, 1), 2.2), ('LHoloA', (1, .55, .16), 2.0)):
    m(n, LIT, c, .5, 0, c, s, cls='a')
for n, c in (('PlumeBlue', (.10, .32, 1)), ('PlumeWarm', (1, .45, .12)), ('PlumeSmall', (.10, .32, 1))):
    m(n, LIT, c, .5, 0, c, 14, cls='p')
# interior: pattern sizes in metres
m('IFloor', TILE, (.58, .575, .56), .13, 0, p=(1.5, .005, .10, .05)); m('IFloorD', TILE, (.060, .064, .072), .09, 0, p=(1.5, .005, .03, .10)); m('IFloorH', TILE, (.27, .275, .285), .40, 0, p=(6.0, .022, .22, .08)); m('IStoneP', TILE, (.46, .44, .40), .72, 0, p=(.9, .011, .28, .16)); m('IStone', NOISE, (.62, .60, .56), .42, 0, p=(2.4, .10, 0, 0))
m('IPlankP', WOOD, (.40, .255, .145), .52, 0, p=(.16, .007, 0, .22)); m('IPlank', WOOD, (.41, .275, .165), .60, 0, p=(0, 0, 0, .26)); m('IWood', WOOD, (.46, .28, .15), .46, 0, p=(.24, .034, 0, .16)); m('IWoodP', WOOD, (.43, .265, .145), .40, 0, p=(0, 0, 0, .14))
m('IWall', PANEL, (.79, .785, .765), .48, 0, p=(2.4, 1.2, .007, .035)); m('IWallG', PANEL, (.40, .41, .425), .48, 0, p=(2.4, 1.2, .008, .06)); m('IDarkW', PANEL, (.095, .10, .11), .5, 0, p=(3.0, 1.5, .010, .10)); m('IShell', FLAT, (.85, .85, .84), .20, 0, p=(0, 0, 0, 0)); m('IDark', FLAT, (.032, .034, .039), .34, 0, p=(.12, 0, 0, 0)); m('IVisor', FLAT, (.008, .009, .012), .05)
m('IMetal', FLAT, (.66, .67, .69), .24, 1.0, p=(.05, 0, 0, 0)); m('IGold', FLAT, (.92, .64, .32), .24, 1.0, p=(.05, 0, 0, 0)); m('ICarpet', WEAVE, (.070, .105, .145), .96, 0, p=(.5, 0, 0, .05)); m('IFab', PAL, (.24, .22, .20), .90, 0, p=(2, 2, 0, 0)); m('ICase', PAL, (.30, .24, .20), .34, 0, p=(5, 0, 0, 0)); m('IBottle', PAL, (.20, .22, .14), .07, 0, p=(6, 0, 0, 0)); m('IFlow', PAL, (.75, .50, .50), .7, 0, p=(4, 0, 0, 0), two=True); m('ILeaf', PAL, (.085, .15, .035), .55, 0, p=(3, 3, 0, 0), two=True); m('ILeafC', PAL, (.085, .15, .035), .55, 0, p=(3, 3, 1, 0), two=True); m('ILily', FLAT, (.055, .17, .045), .35, 0, p=(.3, 0, 0, 0), two=True)
m('IGrass', GROUND, (.050, .100, .024), .95, 0, p=(1, 0, 0, 0)); m('ISoil', NOISE, (.055, .038, .025), .95, 0, p=(9, .4, 0, 0)); m('IBark', NOISE, (.145, .10, .066), .9, 0, p=(14, .45, 0, 0)); m('IRock', NOISE, (.29, .285, .27), .85, 0, p=(3.0, .30, 0, 0)); m('IPot', FLAT, (.74, .73, .70), .46, 0, p=(.03, 0, 0, 0)); m('IShoe', FLAT, (.030, .026, .025), .38, 0, p=(.7, 0, 0, 0)); m('IEye', FLAT, (.012, .008, .006), .06); m('ILip', FLAT, (.38, .15, .13), .5, 0, p=(.2, 0, 0, 0)); m('IWater', WATER, (.010, .050, .058), .05); m('IBelt', STRIPE, (.050, .052, .056), .6, .3, p=(.09, .35, .4, 1)); m('IHaz', HAZ, (.80, .47, .035), .5)
for n, c, s, gi in (('ILitW', (1, .78, .55), 7, 1), ('ILitN', (1, .95, .88), 7, 1), ('ILitC', (.22, .72, 1), 6, 0), ('ILitA', (1, .50, .12), 7, 0), ('ILitG', (.15, 1, .38), 5, 0), ('ILitR', (1, .08, .04), 6, 0), ('ILitH', (.93, .97, 1), 24, 1)):
    m(n, LIT, c, .5, 0, c, s, gi=bool(gi))
# windows with a room behind each pane: bay, floor, share lit, room depth in uv units
m('IRoom', ROOMS, (.34, .33, .31), .3, 0, (1, .58, .27), 4.6, (3.2, 3.4, .66, 4.6), (.030, .045, .10, 0)); m('WinR', ROOMS, (.30, .31, .33), .3, 0, W_, 4.4, (.42, .40, .80, .62), (.05, .10, .12, 0)); m('WinCityR', ROOMS, (.30, .31, .33), .3, 0, (1, .54, .22), 5.0, (.28, .30, .60, .42), (.12, .16, .14, 0))
m('HullT', HULL, (.34, .355, .38), .42, .15, p=(1.7, .85, .6, .16), q=(.12, .72, 1, 0))          # HullG too slender to throw a shadow across the ring: the sun's disc is wider
m('Nozzle', NOISE, (.60, .53, .46), .30, 1.0, p=(1.6, .22, 0, 0)); m('LensG', LIT, (.08, 1, .30), .5, 0, (.08, 1, .30), .45); m('LensR', LIT, (1, .04, .02), .5, 0, (1, .04, .02), .6)          # the parked shuttle: bare bells, dimmed wing lights
m('HeatK', TILE, (.105, .110, .122), .46, 0, p=(.040, .0016, .10, .45))          # its belly, seen from below: tiles of 40 cm, as grey as black ones look under work lights

# how bright they look, where that is not how much light they give: a lamp as wide as a street would drown the picture in glare, and by day a lit room is no lantern
SHOWN = dict(LRingSun=6, IRoom=2.4, WinR=2.3, WinCityR=2.6)

NAMES = list(T)
for n in NAMES:                 # Blender stand-ins, so mb.mesh() can assign slots
    if n not in mats.DEF:
        mats.DEF[n] = mats.light(T[n]['c'], T[n]['s']) if T[n]['t'] == LIT else mats.flat(T[n]['c'], T[n]['r'], T[n]['m'])


def key(mat):
    k = mat.name[3:] if mat.name.startswith('SP_') else mat.name
    k = k.split('.')[0]
    return k if k in T else ('PlumeBlue' if k.startswith('Plume') else 'HullG')


def bake_nodes(emit=True):
    """Average colour and emission only: quick to trace, identical bounce."""
    for mt in bpy.data.materials:
        if not mt.name.startswith('SP_') or mt.node_tree is None:
            continue
        d = T[key(mt)]; t = mt.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial'); mt.cycles.emission_sampling = 'NONE'
        if d['cls'] != 'o':
            s = t.nodes.new('ShaderNodeBsdfTransparent'); s.inputs[0].default_value = (.95, .97, .98, 1); t.links.new(s.outputs[0], o.inputs[0]); continue
        a = d['c'] if d['m'] < .9 else tuple(.62 * v for v in d['c']); s = t.nodes.new('ShaderNodeBsdfDiffuse'); s.inputs[0].default_value = (*a, 1); last = s.outputs[0]
        if key(mt) == 'ILeafC':          # a card is about half leaf, half gap
            v = t.nodes.new('ShaderNodeBsdfTransparent'); x = t.nodes.new('ShaderNodeMixShader'); x.inputs[0].default_value = .5; t.links.new(v.outputs[0], x.inputs[1]); t.links.new(last, x.inputs[2]); last = x.outputs[0]
        if d['s'] and emit:
            k = {WIN: .22, ROOMS: .22, SCREENS: .4}.get(d['t'], 1.0); e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*d['e'], 1); e.inputs[1].default_value = d['s'] * k
            if d['t'] == LIT:
                last = e.outputs[0]
            else:
                x = t.nodes.new('ShaderNodeAddShader'); t.links.new(last, x.inputs[0]); t.links.new(e.outputs[0], x.inputs[1]); last = x.outputs[0]
            if d['gi']:
                mt.cycles.emission_sampling = 'FRONT'
        t.links.new(last, o.inputs[0])
