"""What this mod draws. Every function builds one thing and returns it; make.py turns it into files for the game:
python3 make.py captain look shows it, python3 make.py captain writes it. Copy an example, change it, look again."""

from wear import *
from beasts import *
from houses import House, GM, PC, foundation, ruin
from shots import *
import anim as A, work, functools

SIZE = 0.60  # how large people are. 0.55 is as tall as the soldiers of the game (38 pixels), 0.6 a little taller, 0.8 only when a mod replaces all of them


# ================================================================ units
def captain():
    """a person: coat in the player's color, breastplate, open helmet with a plume, sword and round shield"""
    f = Fig(dict(male=1.0, muscle=0.75, weight=0.50), dict(head=1.20, hand=1.30, shoulder=1.14, leg=0.98, limb=1.12))
    M = f.M
    h = f.hd  # body; then parts enlarged so that they read from far above
    coat_, steel, dark, brass = M.pc(), M.metal('#c3ccd8', rough=0.26), M.metal('#5f6873', rough=0.42), M.metal('#d8a840', rough=0.3)
    linen = M('#e6dcc6', noise=0.05)
    leather = M('#5b3a22', rough=0.45, spec=0.6)
    sole = M('#1d130d')
    wood = M('#7a4f2b', pat='grain', scale=30, col2='#4a2e18')
    # from the skin outwards: trousers, boots, coat with an open skirt, belt, breastplate, shoulders
    f.shell(bottoms(f, 0.58, 1.9), 0.010, linen, sm=4, disp=0.006 * crease(f.ul * 2.8 + f.C[:, 0] * 6))
    boot(f, leather, sole, top=1.10, cuff=0.030, cuffm=M('#7a5232', rough=0.5))
    coat(f, coat_, brass, hem=0.36, flare=0.060, sleeve=1.70, lap=linen, collar=0, folds=8)
    f.shell(waistband(f, 0.595, 0.034), 0.030, leather, sm=6)
    x, dx, _ = section(f, 0.595)
    f.add(
        'hips',
        move(prism([(-0.022, -0.018), (0.022, -0.018), (0.022, 0.018), (-0.022, 0.018)], 0.014), rot=(90, 0, 90)),
        brass,
        loc=(x + dx + 0.022, 0, 0.595 - f.P['hips'][2]),
    )
    cuirass(f, steel, brass, hem=0.635, point=0.035, t=0.024)
    lames(f, steel, brass, n=2, a=-0.32, b=0.48, t=0.024)
    face(f, M(SKINS[1], noise=0.03, rough=0.5, emit=0.10), brow='#4a2c14', stubble=0.5)
    mop(f, M('#6a4020', pat='grain', scale=60, col2='#3a2210'), length=0.05, vol=0.006)
    helm(f, steel, brass, brow=0.028, cheek=-0.034, nape=-0.050, t=0.013, peak=0.018)
    z = h['top'] + 0.020
    plume(
        f,
        'head',
        [
            (h['front'] * 0.55, 0, z - 0.024),
            (0.040, 0, z + 0.034),
            (-0.015, 0, z + 0.050),
            (-0.075, 0, z + 0.026),
            (-0.115, 0, z - 0.040),
            (-0.130, 0, z - 0.115),
        ],
        0.026,
        coat_,
        dens=0.014,
    )
    sword(f, 'haR', L=0.40, w=0.036, steel=steel, gold=brass, grip=leather, loc=tuple(f.gr['R']), guard=0.060, tip=0.24)
    k = f.gr['L']
    shield(
        f,
        'haL',
        'round',
        0.135,
        coat_,
        steel,
        boss=brass,
        emblem=lambda y, z: abs(y) < 0.16 or abs(z) < 0.16,
        memb=linen,
        bulge=0.040,
        loc=(k[0] + 0.035, k[1] + 0.010, k[2] + 0.01),
        back=wood,
    )
    return A.pack(f, dict(A.STANCE), A.attack_slash(A.STANCE), wk=dict(armR=6, armL=5), scale=SIZE)


def guardian():
    """a body that is no human: boulders on an empty skeleton"""
    f = biped(leg=0.27, torso=0.44, neck=0.03, sw=0.205, hw=0.088, ua=0.165, fa=0.165, ank=0.055, shz=0.86)
    M = f.M
    P = f.P  # leg, trunk, shoulders and so on in tiles; P holds the joints
    stone = M('#a9a798', col2='#66665f', pat='cracks', scale=8, noise=0.16, freq=11, rough=0.95, spec=0.10, bump=0.16)
    deep = M('#6f7069', col2='#454743', pat='cracks', scale=10, noise=0.18, freq=11, rough=0.95, spec=0.10, bump=0.16)
    moss = M('#5f7d33', col2='#3c5522', noise=0.30, freq=24, rough=1.0, spec=0.04, bump=0.30)
    glow = M('#ffc04d', emit=1.7, noise=0)
    iron = M.metal('#4d5560', rough=0.45)
    gold = M.metal('#d8a840', rough=0.3)
    cloth = M.pc()
    n_ = [0]

    def rock(c, r, joint, m=stone, n=15, lo=0.80, hi=0.95, green=0.0):
        """an egg cut flat from many sides, so it keeps hard edges. green: how much of its top is moss"""
        n_[0] += 1
        c, r = np.array(c, float), np.array(r, float)
        f.sculpt([egg(c, r, j=joint, m=m), *chisel(c, r, n=n, lo=lo, hi=hi, seed=n_[0], j=joint)], res=0.0095, smooth_=0)
        if green:
            f.sculpt(
                [
                    egg(c + [0, 0, 0.010], r * 1.02, j=joint, m=moss),
                    *chisel(c + [0, 0, 0.010], r * 1.02, n=n, lo=lo + 0.02, hi=hi + 0.02, seed=n_[0], j=joint),
                    cut((0.10, 0.05, -1), -(c[2] + r[2] * (1 - green)), joint),
                ],
                res=0.0095,
                smooth_=0,
            )

    hz, cz = P['hips'][2], P['chest'][2]
    rock((0, 0, hz + 0.02), (0.115, 0.150, 0.085), 'hips', deep)
    rock((0.005, 0, hz + 0.125), (0.125, 0.150, 0.085), 'spine', deep)
    rock((0.0, 0, cz + 0.125), (0.165, 0.225, 0.150), 'chest', n=18, green=0.24)
    for a, s in (('L', 1), ('R', -1)):
        S, E, H, K, F, hp = P['sh' + a], P['el' + a], P['ha' + a], P['kn' + a], P['ft' + a], P['hp' + a]
        rock(S + [0, s * 0.035, 0.030], (0.105, 0.105, 0.095), 'sh' + a, green=0.34)
        rock((S + E) / 2 + [0, s * 0.030, -0.035], (0.066, 0.066, 0.085), 'sh' + a, deep)
        rock((E + H) / 2 + [0.01, s * 0.030, 0.0], (0.090, 0.088, 0.115), 'el' + a)
        rock(H + [0.018, s * 0.030, -0.055], (0.092, 0.082, 0.078), 'ha' + a, deep)
        f.add('el' + a, lathe([(0.088, -0.014), (0.096, -0.010), (0.096, 0.010), (0.088, 0.014)], 9), iron, loc=(0.01, s * 0.030, -0.150), hard=30)
        rock((hp + K) / 2 + [0, s * 0.012, -0.005], (0.078, 0.076, 0.095), 'hp' + a, deep)
        rock((K + F) / 2 + [0, s * 0.012, -0.005], (0.084, 0.080, 0.090), 'kn' + a)
        rock(F + [0.035, s * 0.012, -0.010], (0.108, 0.080, 0.048), 'ft' + a, deep)
        f.add(
            'sh' + a,
            move(prism([(-0.075, 0), (0.075, 0), (0.060, -0.105), (0, -0.135), (-0.060, -0.105)], 0.012), rot=(90, 0, 0)),
            cloth,
            loc=(0, s * (0.145 if s > 0 else 0.133), 0.050),
            rot=(s * 6, 0, 0),
        )
    c = P['head'] + np.array([0.055, 0, 0.060])
    rock(c, (0.095, 0.090, 0.092), 'head', n=16, green=0.30)
    rock(c + [0.052, 0, 0.030], (0.050, 0.088, 0.026), 'head', deep, n=10)
    f.sym(
        'head',
        move(prism([(-0.017, -0.010), (0.017, -0.006), (0.017, 0.010), (-0.017, 0.010)], 0.016), rot=(90, 0, 90)),
        glow,
        loc=(0.133, 0.036, 0.056),
    )
    f.add('chest', move(prism([(0, -0.052), (0.030, 0), (0, 0.052), (-0.030, 0)], 0.014), rot=(90, 0, 90)), glow, loc=(0.142, 0, 0.115))
    for x, t in ((0.118, 4), (-0.118, -4)):  # a cloth with a gold hem, front and back
        f.add(
            'hips',
            move(prism([(-0.078, 0.030), (0.078, 0.030), (0.086, -0.150), (0, -0.205), (-0.086, -0.150)], 0.012), rot=(90, 0, 90)),
            cloth,
            loc=(x, 0, 0.040),
            rot=(0, t, 0),
        )
        f.add(
            'hips',
            move(prism([(0.086, -0.128), (0.089, -0.150), (0, -0.207), (-0.089, -0.150), (-0.086, -0.128), (0, -0.182)], 0.017), rot=(90, 0, 90)),
            gold,
            loc=(x - 0.002, 0, 0.040),
            rot=(0, t, 0),
        )
    f.add(
        'hips',
        move(lathe([(0.150, -0.022), (0.160, -0.016), (0.160, 0.016), (0.150, 0.022)], 14), sc=(0.82, 1.02, 1)),
        cloth,
        loc=(0, 0, 0.060),
        hard=30,
    )
    rest = {
        'lL.f': 10,
        'lL.k': 10,
        'lR.f': -8,
        'lR.k': 10,
        'lL.o': 7,
        'lR.o': 7,
        'aR.f': 10,
        'aR.o': 14,
        'aR.e': 26,
        'aL.f': 10,
        'aL.o': 14,
        'aL.e': 26,
        'sp.f': 6,
        'hd.f': -4,
    }
    return A.pack(f, rest, A.attack_hammer(rest), A.walk(rest, A=24, K=40, arm=16, sway=7, lean=3), scale=SIZE * 1.1)


def ranger():
    """an archer: string and arrow follow the hand that draws the bow. His arrow is a thing of its own, see arrow()"""
    f = Fig(dict(male=1.0, muscle=0.55, weight=0.42), dict(head=1.22, hand=1.32, shoulder=1.10, leg=1.0, limb=1.08))
    M = f.M
    pc = M.pc()
    lea = M('#5b3a22', rough=0.45, spec=0.6)
    wood = M('#8a5a30', pat='grain', scale=30, spec=0.7)
    st = M.metal('#dfe6ee', rough=0.2)
    linen = M('#e6dcc6', noise=0.05)
    brass = M.metal('#d8a840', rough=0.3)
    C = f.C
    f.shell(bottoms(f, 0.58, 1.6), 0.012, M('#7d7358', noise=0.08), sm=4, disp=0.006 * crease(f.ul * 3))
    boot(f, lea, M('#1d130d'), top=1.05, cuff=0.03)
    coat(f, pc, brass, hem=0.42, flare=0.045, sleeve=1.55, lap=linen, collar=0, folds=7)
    f.shell(waistband(f, 0.595, 0.032), 0.028, lea, sm=6)
    f.trim(f.shell(cuffs(f, 1.35, 1.85), 0.014, lea, sm=5), 0.005, brass)  # bracers
    face(f, M(SKINS[1], noise=0.03, rough=0.5, emit=0.10), brow='#6a4a20', stubble=0.3)
    mop(f, M('#9a6a2c', pat='grain', scale=55, col2='#5f3d16'), length=0.05, vol=0.008)
    hood(f, pc, M('#2a211a'), point=0.08)
    bow(f, wood, linen, st, M('#f4ecd8', noise=0.04), quiver=lea, rim=brass)
    return A.archer(f, scale=SIZE)


def gunman():
    """a gunner, with fire and smoke at the muzzle"""
    f = Fig(dict(male=1.0, muscle=0.55, weight=0.45), dict(head=1.22, hand=1.34, shoulder=1.10, leg=0.98, limb=1.10))
    M = f.M
    pc = M.pc()
    lea = M('#4a2e1c', rough=0.45, spec=0.6)
    wood = M('#6a3f22', pat='grain', scale=30, col2='#3e2210', spec=0.6)
    iron = M.metal('#59606c', rough=0.35)
    brass = M.metal('#d8a840', rough=0.3)
    linen = M('#ece2cc', noise=0.06)
    C = f.C
    f.shell(bottoms(f, 0.58, 1.3), 0.018, linen, sm=5, disp=0.009 * crease(f.ul * 3))
    boot(f, lea, M('#120b07'), top=1.30, cuff=0.02)
    coat(f, pc, brass, hem=0.40, flare=0.05, sleeve=1.70, lap=linen, collar=0, folds=7)
    f.shell(waistband(f, 0.592, 0.038), 0.030, lea, sm=7)
    face(f, M(SKINS[1], noise=0.04, rough=0.6, emit=0.08), brow='#2a1a10', stubble=0.5)
    mop(f, M('#2a1a12', pat='grain', scale=55, col2='#120a06'), vol=0.010, length=0.05)
    hat(f, M('#3a2c22', noise=0.08), h=0.066, r0=0.078, r1=0.064, brim=0.076, band=pc, tilt=-9, wave=0.030)
    gun(f, wood, iron, brass)
    return A.gunner(f, scale=SIZE)


def lancer():
    """a rider: a person on a horse, drawn as one unit"""
    q = horse(coat='#7a4a2a', dark='#3a2214', H=0.46, fat=1.10)
    M = q.M
    steel = M.metal('#c3ccd8', rough=0.26)
    brass = M.metal('#d8a840', rough=0.3)
    tack(q, M.pc(), brass, M('#4a2c1a', rough=0.45, spec=0.6))
    f = Fig(dict(male=1.0, muscle=0.7, weight=0.45), dict(head=1.24, hand=1.34, shoulder=1.12, limb=1.12))
    M = f.M
    pc = M.pc()
    st = M.metal('#c3ccd8', rough=0.26)
    br = M.metal('#d8a840', rough=0.3)
    lea = M('#5b3a22', rough=0.45, spec=0.6)
    h = f.hd
    f.shell(bottoms(f, 0.58, 1.6), 0.012, M('#b9a98a', noise=0.06), sm=4)
    boot(f, lea, M('#1d130d'), top=1.0, cuff=0.025)
    f.shell(top(f, 0.56, 1.75, 0.40), 0.014, pc, sm=5, disp=0.006 * crease(f.ua * 3 + f.C[:, 0] * 6) * (f.arm > 0.5))
    cuirass(f, st, br, hem=0.62)
    lames(f, st, br, n=2)
    face(f, M(SKINS[2], noise=0.03, rough=0.5, emit=0.10), brow='#3a2212')
    helm(f, st, br, brow=0.028, cheek=-0.034, nape=-0.055, t=0.013, peak=0.055, cone_=True)
    k = tuple(f.gr['R'])
    polearm(f, 'haR', 0.34, 0.78, M('#7a4f2b', pat='grain', scale=40), blade(0.16, 0.030, 0.012, 0.5, leaf=0.4), st, r=0.0125, loc=k)
    f.add('haR', move(prism([(0, -0.075), (0.170, -0.040), (0, -0.005)], 0.006), rot=(90, 0, 0)), pc, loc=(k[0] + 0.58, k[1], k[2] - 0.012))
    hb = {**RIDEB, 'aR.f': 24, 'aR.o': 30, 'aR.e': 66, 'aR.aim': 74}
    thrust = A.keys(
        [
            (0, {}),
            (0.32, {'aR.f': -10, 'aR.e': 96, 'aR.aim': 12, 'sp.t': -24}),
            (0.52, {'aR.f': 66, 'aR.o': 14, 'aR.e': 14, 'aR.aim': 2, 'sp.t': 22, 'sp.f': 14}),
            (0.66, {'aR.f': 60}),
            (1, hb),
        ],
        15,
        base=hb,
    )
    return {**ride(q, f, hb, thrust, hs=0.72), 'kind': 'unit'}  # scale 0.88 is the size of the game's knights, hs the rider's part of it


def farmhand(tool='none', woman=False):
    """a worker. Every tool is a set of pictures of its own, and so is every load he carries home"""
    f = Fig(
        dict(male=0.0 if woman else 1.0, muscle=0.5, weight=0.5, ideal=0.8),
        dict(head=1.26, hand=1.36, shoulder=1.04 if woman else 1.10, leg=0.95, limb=1.10),
    )
    M = f.M
    pc = M.pc()
    C = f.C
    linen = M('#e9e0cb', noise=0.05)
    brown = M('#6b4a2c', noise=0.12)
    dark = M('#4a2e1c', rough=0.4, spec=0.7)
    sole = M('#1a100a')
    hair = M('#7a4520' if woman else '#5a3820', pat='grain', scale=55, col2='#3a2210')
    if woman:
        skirt(f, 0.60, 0.10, 0.120, brown, folds=9, amp=0.026, mhem=dark, hemw=0.03, p=0.85)
        skirt(f, 0.605, 0.20, 0.100, linen, folds=8, amp=0.020, gap=(180, 128), p=0.85, pad=0.026)
        f.shell(top(f, 0.59, 1.30, 0.42), 0.012, linen, sm=4, disp=0.004 * crease(f.ua * 4))
        f.trim(f.shell(np.maximum(top(f, 0.59, 0.20, 0.34), C[:, 2] - (f.P['shL'][2] - 0.01)), 0.020, pc, sm=6), 0.006, dark)
        boot(f, dark, sole, top=1.70)
        face(f, M(SKINS[0], noise=0.03, rough=0.5, emit=0.08), brow='#6a3a1a', lips=1.2, blush=0.6)
        mop(f, hair, length=0.05, vol=0.012)
        e = f.hd['eye']
        f.trim(
            f.shell(
                np.where(
                    f.headw > 0.45,
                    np.where(C[:, 0] < f.P['head'][0] + 0.035, f.P['head'][2] + e[2] + 0.010 - C[:, 2], 0.055 + f.P['head'][2] + e[2] - C[:, 2]),
                    9.0,
                ),
                0.024,
                pc,
                sm=14,
                hide=None,
            ),
            0.005,
            linen,
        )  # a cloth over the hair
    else:
        f.shell(bottoms(f, 0.58, 1.20), 0.014, brown, sm=5, disp=0.007 * crease(f.ul * 3 + C[:, 0] * 6))
        f.shell(greaves(f, 1.10, 1.9), 0.008, linen)
        boot(f, dark, sole, top=1.74)
        f.shell(top(f, 0.57, 1.50, 0.42), 0.013, linen, sm=4, disp=0.007 * crease(f.ua * 3.4 + C[:, 0] * 7))
        skirt(f, 0.59, 0.47, 0.030, pc, folds=7, amp=0.012)
        f.trim(f.shell(np.maximum(top(f, 0.56, 0.14, 0.34), C[:, 2] - 0.90), 0.024, pc, sm=6), 0.006, dark)
        f.shell(waistband(f, 0.575, 0.030), 0.032, dark, sm=6)
        face(f, M(SKINS[1], noise=0.03, rough=0.5, emit=0.08), brow='#4a2a14', stubble=0.25)
        mop(f, hair, vol=0.010)
        hat(f, M('#c9a55a', pat='thatch', scale=60, col2='#8a6a2c', noise=0.1), h=0.085, r0=0.078, r1=0.060, brim=0.062, band=pc, tilt=-5)
    work.tool(f, tool)
    return {**work.workpack(f, tool, work.WB, SIZE * 0.96), 'kind': 'unit'}


for t_ in work.TOOLS:
    globals()['farmhand_' + t_] = functools.partial(farmhand, t_)
    globals()['farmwife_' + t_] = functools.partial(farmhand, t_, True)  # farmhand_axe, farmwife_carry_food and so on


# ================================================================ buildings, effects, ground
def lodge():
    """a building two tiles wide and deep: stone below, timber above, a round stair tower"""
    b = House('lodge')
    wall = GM('#d9ccb0', noise=0.16, freq=7, rough=0.9)
    stone = GM('#9b968a', pat='rubble', scale=8.5, col2='#4a463d', noise=0.22, bump=0.35, rough=0.9)
    beam = GM('#5a3a20', pat='grain', scale=14, col2='#33200f', noise=0.2)
    roof = GM('#7c4a34', noise=0.26, freq=8, rough=0.7)
    lit = GM('#ffd67a', pat='quilt', scale=17, col2='#5a3c14', emit=0.42, noise=0.05)
    door = GM('#6b4426', pat='planks', scale=16, col2='#33200f', noise=0.18)
    brass = GM.metal('#d9a93a', rough=0.28)
    b.STY = dict(b.STY, ivy=0.7, weeds=1.2, flower=('#f2d24a', '#ffffff'))
    b.ground(stone, -0.45, -0.45, 0, 0.42, 0.42, 0.03)  # a broken path in front of the corner that looks at the camera
    b.box(stone, 0.12, 0.16, 0, 1.30, 1.10, 0.46)
    up = (0.12, 0.16, 0.69, 0.59)
    b.box(wall, 0.12, 0.16, 0.46, 1.38, 1.18, 0.42, plain=True)  # middle x, y, foot z, size; the upper floor stands out a little
    for f, w in (('R', 0.69), ('L', 0.59)):  # timber frame on the two walls that show
        for u in np.linspace(-w + 0.03, w - 0.03, 5):
            b.put(up, f, u, 0.67, box(0.050, 0.036, 0.42), beam, 0.004)
        for z in (0.48, 0.86):
            b.put(up, f, 0, z, box(2 * w, 0.042, 0.050), beam, 0.006)
    b.gable(roof, 0.12, 0.16, 0.88, 1.38, 1.18, 0.66, 'x', ov=0.10, end=wall)
    low = (0.12, 0.16, 0.65, 0.55)
    b.door(low, 'R', -0.18, 0, 0.27, 0.34, beam, door, knob=brass, step=stone)
    b.window(low, 'R', 0.30, 0.16, 0.15, 0.17, beam, lit, flat=True)
    b.window(low, 'L', 0.05, 0.16, 0.15, 0.17, beam, lit, flat=True)
    for u in (-0.42, -0.08, 0.46):
        b.window(up, 'R', u, 0.58, 0.15, 0.19, beam, lit, flat=True)
    b.window(up, 'L', 0, 0.58, 0.16, 0.19, beam, lit, flat=True)
    b.cyl(stone, -0.58, 0.56, 0, 0.27, 1.16)
    b.cone(roof, -0.58, 0.56, 1.20, 0.36, 0.62)
    b.finial(brass, -0.58, 0.56, 1.78, 0.035)
    b.window((-0.58, 0.56, 0.27, 0.27), -135, 0, 0.66, 0.11, 0.22, beam, lit)
    b.banner((-0.58, 0.56, 0.27, 0.27), -163, 0, 1.08, 0.20, 0.50, brass)
    b.banner(up, 'R', 0.18, 0.90, 0.20, 0.42, brass, d=0.05)
    b.chimney(stone, 0.52, 0.42, 1.10, 0.52, 0.16, beam)
    b.flag(beam, 0.12, 0.16, 1.52, 0.40, 0.30)
    b.barrel(0.60, -0.66)
    b.barrel(0.76, -0.56, 0, 0.085, 0.20)
    b.logs(-0.78, -0.22, 0, 3, 0.40, 0.050, 90)
    b.bush(0.86, -0.36, 0, 0.11, seed=2)
    return b


def sparks():
    """an effect of 30 frames: a flash, a ring that runs over the ground, sparks that fly up"""
    from effects import Canvas, ARCANE

    r = np.random.default_rng(4)
    a = r.uniform(0, 2 * np.pi, 34)
    v = r.uniform(28, 92, 34)
    up = r.uniform(60, 150, 34)

    def frame(i, zoom):
        t = i / 29
        c = Canvas(zoom=zoom)
        fade = (1 - t) ** 0.8
        c.ring(12 + 92 * t**0.55, 0.95 * fade, 4 * (1 - t) + 1, glow=5)
        c.ring(8 + 70 * t**0.7, 0.5 * fade, 2)
        if t < 0.28:
            k = 1 - t / 0.28
            c.shape([(-9 * k, 0), (0, -170 * (0.4 + 0.6 * k)), (9 * k, 0), (0, 5)], 1.1 * k, glow=9)
        for q, w, h in zip(a, v, up):
            p = c.ground(w * t**0.6, np.array([q]))[0] + [0, -(h * t - 150 * t * t)]
            p[1] = min(p[1], c.ground(w * t**0.6, np.array([q]))[0][1])
            c.line([p, p + [0, 5 * (1 - t)]], fade, 2)
        return c.finish(ARCANE)

    return dict(kind='effect', frames=30, draw=frame, at=(120, 200))


# ================================================================ shots, their trail and their hit
def arrow():
    """a long arrow with colored feathers"""
    f = flyer()
    M = f.M
    arrowlike(f, M('#a5753f', noise=0.1), M.metal('#dfe6ee', rough=0.15), M('#f4ecd8', noise=0.04), L=0.56, r=0.0105, head=(0.12, 0.030))
    spun(f, [(-0.145, 0.0135), (-0.125, 0.0135)], M.pc(), 6)
    return shot(f, speed=7, arc=0.05, sound='arrow', shadow='arrow')


def beam():
    """a bolt of light"""
    f = flyer()
    beamlike(f, '#1fb4ff', L=0.42, w=0.040)
    return shot(f, speed=14, arc=0, sound='laser', trail='none', hit='flash')


def rocket():
    """a rocket with a band in the player's color, smoke behind it and an explosion at the end"""
    f = flyer()
    M = f.M
    rocketlike(
        f,
        M('#cfd4da', noise=0.05, spec=0.8, rough=0.35),
        M('#c8322a', noise=0.04, spec=0.8, rough=0.3),
        M.pc(),
        M.metal('#59616c', rough=0.4),
        s=1.35,
        small=4,
    )
    return shot(f, speed=5.5, arc=0.12, sound='rocket', trail='puff', density=0.17, hit='burst')


def hatchet():
    """a thrown axe that turns head over heels"""
    f = flyer()
    M = f.M
    st = M.metal('#dfe6ee', rough=0.15)
    f.add('root', rod(-0.17, 0.13, 0.013, 6), M('#7a4f2b', pat='grain', scale=40))
    f.add(
        'root',
        move(prism([(0.045, 0.012), (0.100, 0.012), (0.135, 0.085), (0.085, 0.110), (0.020, 0.085)], 0.018, -0.009), rot=(90, 0, 0)),
        st,
        hard=20,
    )
    f.add('root', move(prism([(0.050, -0.012), (0.095, -0.012), (0.085, -0.045), (0.060, -0.045)], 0.016, -0.008), rot=(90, 0, 0)), st, hard=20)
    spun(f, [(-0.165, 0.016), (-0.125, 0.016)], M.pc(), 6)
    return shot(f, 'whirl', speed=7, arc=0.12, sound='axe', shadow='axe')


def stoneball():
    """a stone for catapults"""
    f = flyer()
    M = f.M
    f.add('root', boulder(0.115, 9, (1.08, 1, 0.95), 20), M('#97907f', noise=0.22, pat='cracks', scale=14, col2='#4c453c'), hard=20)
    return shot(f, 'roll', speed=4, arc=0.4, shadow='rock', trail='smoke', density=0.2, hit='stone')


def zap():
    """a stroke of lightning"""
    f = flyer()
    lightning(f, '#8fb4ff')
    return shot(f, speed=12, arc=0, sound='laser', trail='none', hit='laser')


def acid():
    """a drop of acid, for creatures that spit"""
    f = flyer()
    spit(f, '#9be22c', '#4d7d12', light='#f3ffd0')
    return shot(f, speed=7.5, arc=0.12, sound='sling', trail='poison', density=0.3, hit='flash')


def crystal():
    """a splinter of crystal, for magic bows"""
    f = flyer()
    splinter(f, '#4fd8e8')
    return shot(f, speed=10, arc=0.04, sound='dart', trail='none')


def chime():
    """rings of sound, for bells, horns and singers"""
    f = flyer()
    rings(f, '#ffc93c')
    return shot(f, speed=9, arc=0, sound='chime', trail='none', hit='none')


def sting():
    """a sting with hooks and a band in the player's color, for insects and beasts"""
    f = flyer()
    M = f.M
    thorn(f, M('#c9b48a', noise=0.12, spec=0.5), M('#2a1c14', spec=0.8, rough=0.25), band=M.pc())
    return shot(f, speed=10, arc=0.03, sound='dart', trail='none')


def ember():
    """a gush of burning fuel, for flamethrowers, furnaces and torches"""
    f = flyer()
    clot(f)
    return shot(f, speed=6.5, arc=0.10, sound='fire', trail='fire', density=0.3, hit='flame')


def railshot():
    """a slug from a rail gun: metal with a band in the player's color, light behind it"""
    f = flyer()
    M = f.M
    slug(f, M.metal('#d8dee6', rough=0.25), M.pc(), '#38c8ff')
    return shot(f, speed=16, arc=0, sound='bolt', trail='none', hit='dust')


def sweep():
    """a wave that rolls over the ground"""
    f = flyer()
    crescents(f, '#30e0b0')
    return shot(f, speed=8, arc=0, sound='chime', trail='none', hit='none')


def burr():
    """a pod with thorns, for plants and beasts that throw. With fire=('#ff7a14', '#ffd45a') it is a burning heap from a sling"""
    f = flyer()
    M = f.M
    spiky(f, M('#6f8a2e', noise=0.20, pat='cracks', scale=16, col2='#39461a'), M('#efe3bd', noise=0.06, spec=0.5))
    return shot(f, 'roll', speed=4.5, arc=0.35, shadow='rock', trail='none', hit='soil')


def puff():
    """one cloud of smoke. A trail is a row of them, 0.17 tiles apart, so that they melt into one plume. Closer costs more, from 0.4 on they stand apart like pearls on a string"""
    from effects import clouds

    def frame(i, zoom):
        t = i / 15
        behind = dict(at=(-2 - 2 * t, 2 - 7 * t), r=6 + 7 * t, age=t, color='#a9a399', seed=3, churn=4)
        front = dict(at=(2 + 2 * t, -1 - 11 * t), r=5 + 7 * t, age=t, color='#d2ccc0', seed=7, churn=4)
        return clouds(72, 72, 36, 40, zoom, [behind, front])

    return dict(kind='effect', frames=16, draw=frame, at=(36, 40))


def orb():
    """a ball of magic that turns in itself, drawn around its middle. In scenario mods a shot can wear it: python3 make.py orb as s_athens_flag_SE 90"""
    from effects import Canvas, ARCANE

    def frame(i, zoom):
        t = 2 * np.pi * i / 30
        c = Canvas(64, 64, 32, 32, zoom)
        c.dot((0, 0), 9 + 0.8 * np.sin(2 * t), 0.52)
        for k in range(3):
            a = t + k * 2.094
            q = [((15 - 11 * u) * np.cos(a - 2.6 * u), 0.72 * (15 - 11 * u) * np.sin(a - 2.6 * u)) for u in np.linspace(0, 1, 12)]
            c.line(q, 0.74, 2.4)
        c.dot((0, 0), 4.2, 0.98)
        return c.soften(0.7).finish(ARCANE, 0.24)

    return dict(kind='effect', frames=30, draw=frame, at=(32, 32))


def flash():
    """where a beam hits: a star that is gone at once"""
    from effects import Canvas, VOLT

    def frame(i, zoom):
        t = i / 7
        c = Canvas(80, 80, 40, 40, zoom)
        k = (1 - t) ** 0.7
        for j in range(8):
            b = j * np.pi / 4 + 0.3
            L = (26 if j % 2 else 15) * (0.45 + 0.55 * min(1, t * 3)) * k
            c.shape(
                [
                    (3.4 * k * np.cos(b + 1.57), 3.4 * k * np.sin(b + 1.57)),
                    (L * np.cos(b), L * np.sin(b)),
                    (3.4 * k * np.cos(b - 1.57), 3.4 * k * np.sin(b - 1.57)),
                ],
                k,
                3,
            )
        c.dot((0, 0), 7 * k, 1.2 * k, 4)
        return c.finish(VOLT)

    return dict(kind='effect', frames=8, draw=frame, at=(40, 40))


def burst():
    """an explosion: a flash, a ball of fire in dark smoke, splinters"""
    from effects import Canvas, BLAST, clouds, over

    r = np.random.default_rng(6)
    around = [
        (k * 2 * np.pi / 7 + r.uniform(-0.3, 0.3), r.uniform(0.55, 1.05), r.uniform(0.8, 1.25)) for k in range(7)
    ]  # direction, how far, how large
    inside = [(k * 2 * np.pi / 6 + r.uniform(-0.4, 0.4), r.uniform(0.2, 0.85), r.uniform(0.85, 1.25)) for k in range(6)]
    splinters = list(zip(r.uniform(np.pi * 1.02, np.pi * 1.98, 16), r.uniform(40, 92, 16)))

    def frame(i, zoom):
        t = i / 23
        size = (190, 190, 95, 132, zoom)
        grow = 1 - (1 - min(1, t * 2.2)) ** 2
        place = lambda a, d, w, h, up: (w * d * grow * np.cos(a), h * d * grow * np.sin(a) - 13 - up * t)
        puffs = []
        if t > 0.05:
            for k, (a, d, q) in enumerate(around):
                color = ('#6b6058', '#574d47', '#7d7268')[k % 3]
                puffs.append(dict(at=place(a, d, 44, 24, 44 * q), r=q * (9 + 17 * grow), age=(t - 0.12) / 0.88, color=color, seed=20 + k, churn=1.6))
        if t < 0.66:
            for k, (a, d, q) in enumerate(inside):
                color = ('#ff7a18', '#ff9a2a', '#f2500c')[k % 3]
                puffs.append(
                    dict(at=place(a, d, 34, 19, 20 * q), r=q * (9 + 17 * grow), age=0.06 + 1.4 * t, color=color, glow=1, seed=40 + k, churn=2.2)
                )
        c = Canvas(*size)
        if t < 0.14:
            for j in range(9):
                b = j * 0.698 + 0.2
                L = (50 if j % 2 else 32) * (1 - t * 3)
                c.shape(
                    [
                        (5 * np.cos(b + 1.57), 4 * np.sin(b + 1.57) - 12),
                        (L * np.cos(b), 0.8 * L * np.sin(b) - 12),
                        (5 * np.cos(b - 1.57), 4 * np.sin(b - 1.57) - 12),
                    ],
                    1.0,
                )
        for q, v in splinters:
            x, y = np.cos(q) * v * t * 1.3, np.sin(q) * v * 1.6 * t - 10 + 120 * t * t
            if y < 4:
                c.line([(x, y), (x - np.cos(q) * 6, y - np.sin(q) * 6 - 9 * t)], max(0, 0.95 - t * 0.9), 2)
        return over(clouds(*size, puffs), c.finish(BLAST, 0.3))

    return dict(kind='effect', frames=24, draw=frame, at=(95, 132), sound='explosion')


def scorch():
    """the mark that a shot leaves on the ground where it misses: a ragged burn with a few glowing crumbs that go out and fade. For S.marks in a data mod.
    Two pictures come back, the second one is a shadow: the only thing in the game that lets the ground shine through"""
    from effects import swirl

    def frame(i, zoom, look):
        t = i / 10
        w, h = 60 * zoom, 40 * zoom
        y, x = (np.mgrid[0:h, 0:w] + 0.5) / zoom
        u, v = (x - 30) / 11, (y - 20) / 5.5
        a, d = np.arctan2(v, u), np.hypot(u, v)
        edge = 0.55 + 1.0 * swirl(1.5 * np.cos(a) + 3.1 * look, 1.5 * np.sin(a) - 1.7 * look, 3, look % 5)  # another outline for every look
        burn = np.clip((edge - d) * 1.7, 0, 1) * (0.65 + 0.7 * swirl(x / 4 + 9 * look, y / 2, 2))
        dark = np.clip(230 * burn * min(1, (1 - t) / 0.55), 0, 230)
        im = np.zeros((h, w, 4), np.uint8)
        r = np.random.default_rng(1500 + look)
        for _ in range(11):
            b, far, size, last = r.uniform(0, 2 * np.pi), r.uniform(0.1, 1.0), r.uniform(0.6, 1.2), r.uniform(0.35, 1.1)
            if t < last:
                k = r.uniform(0.7, 1.1)
                c = ((255, 196, 96), (255, 132, 40), (168, 58, 22))[i] if i < 3 and last > 0.6 else (46 * k, 40 * k, 36 * k)
                im[np.abs(x - 30 - 11 * far * np.cos(b)) / 1.7 + np.abs(y - 20 - 5.5 * far * np.sin(b)) / 1.1 < size] = (*c, 255)
        return im, dark.astype(np.uint8)

    return dict(kind='effect', frames=11, looks=16, draw=frame, at=(30, 20), seconds=28)


def rampart():
    """a stone wall with its corner posts and its gate, from three drawings. All run along x with their middle at 0. make.py turns them into the five pieces of a wall in all states (whole, under fire, being built)
    and into the four gates. It says how long a drawing has to be: length is the way from one piece to the next, which is longer across the corners of the tiles, and lap what it adds at both ends to reach the posts.
    left: how much still stands (1, 0.75, 0.5, 0.25). built: how far the workers are (up to 1)"""
    from houses import tone

    stone = GM('#a59d8e', noise=0.22, freq=7, bump=0.30, rough=0.9)
    timber = GM('#6b4a2b', pat='grain', scale=14, col2='#3a2615', noise=0.18)
    iron = GM.metal('#4d5157', rough=0.5)
    high, thick, wide = 0.80, 0.40, 0.72

    def courses(b, x0, length, deep, tall, n_rows, left, built, seed):
        """stones in rows, every other row shifted by half a stone. Under fire they fall from the top, in the hands of the workers they grow from the ground"""
        r = np.random.default_rng(seed)
        h = tall / n_rows
        n = max(2, round(length / 0.25))
        torn = r.random(6)
        top = lambda t: 1 if left == 1 else left + 0.55 * np.interp(t, np.linspace(0, 1, 6), torn) - 0.30  # how high it still is at this place
        for i in range(round(n_rows * built)):
            cuts = [k / n for k in range(n + 1)] if i % 2 == 0 else [0] + [(k + 0.5) / n for k in range(n)] + [1]
            for a, c in zip(cuts, cuts[1:]):
                shade = round(r.uniform(0.84, 1.08), 2)
                if i == 0 or (i + 0.5) / n_rows <= top((a + c) / 2):
                    b.box(tone(stone, shade), x0 + ((a + c) / 2 - 0.5) * length, 0, i * h, (c - a) * length, deep, h, plain=True)
        if left < 1:
            for side in (-1, 1):
                b.rubble(stone, x0, side * (deep / 2 + 0.07), 0, n=round(9 * (1 - left) * length) + 1, r=0.10 * length + 0.10, sz=0.055)

    def battlements(b, length, z):
        n = round(length / 0.33)
        for k in range(n):
            b.box(stone, ((k + 0.5) / n - 0.5) * length, -thick / 2 + 0.05, z, 0.17, 0.10, 0.13, plain=True)

    def run(b, length, lap, left=1, built=1):
        courses(b, 0, length + 2 * lap, thick, high, 6, left, built, 4)
        if built == 1:
            left == 1 and battlements(b, length, high)  # the first shots take them
        else:
            for x in (-0.3, 0.3):
                b.box(timber, x * length, -thick / 2 - 0.05, 0, 0.04, 0.04, high, plain=True)

    def post(b, left=1, built=1):
        courses(b, 0, wide, wide, 1.12, 8, left, built, 5)
        if built == 1 and left == 1:
            b.box(PC(0.8), 0, 0, 1.12, wide + 0.05, wide + 0.05, 0.06, plain=True)  # a band in the player's color
            for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                b.box(stone, x * 0.28, y * 0.28, 1.18, 0.18, 0.18, 0.14, plain=True)

    def door(b, length, lap, open=False, built=1):
        span = length + 2 * lap
        for x in (-1, 1):
            courses(b, x * (span / 2 - 0.17), 0.34, thick, 0.86, 6, 1, built, 12)
        if built == 1:
            b.box(stone, 0, 0, 0.86, span, thick, 0.14, plain=True)
            battlements(b, length, 1.0)
            foot, hole = 0.66 if open else 0.02, span - 0.68  # the grille is drawn up when somebody of the owner's comes
            for x in np.linspace(-hole / 2 + 0.05, hole / 2 - 0.05, round(hole / 0.13)):
                b.box(iron, x, 0, foot, 0.035, 0.035, 0.86 - foot, plain=True)
            for z in np.arange(foot + 0.08, 0.84, 0.18):
                b.box(iron, 0, 0, z, hole, 0.030, 0.030, plain=True)

    return dict(kind='wall', run=run, post=post, door=door)


def flagstones():
    """a ground texture without seams, 2048 pixels for ten by ten tiles"""
    from ground import waves, col, N

    g = np.random.default_rng(3)
    n = 46  # stones in a row, about four and a half for a tile
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    w = N / n
    bx, by = waves(5, 6, 30) * 7, waves(6, 6, 30) * 7
    px = (np.arange(n) + 0.5) * w
    P = np.stack(np.meshgrid(px, px), -1) + g.uniform(-0.30, 0.30, (n, n, 2)) * w
    X, Y = x + bx, y + by
    ci, cj = np.floor(X / w).astype(int), np.floor(Y / w).astype(int)
    d1 = np.full((N, N), 1e9, np.float32)
    d2 = d1.copy()
    who = np.zeros((N, N), int)
    for dj in (-1, 0, 1):  # the nearest and the second nearest stone of every pixel
        for di in (-1, 0, 1):
            i, j = ci + di, cj + dj
            q = P[j % n, i % n]
            d = np.hypot(q[..., 0] + (i // n) * N - X, q[..., 1] + (j // n) * N - Y).astype(np.float32)
            m = d < d1
            d2 = np.where(m, d1, np.minimum(d2, d))
            who = np.where(m, (j % n) * n + i % n, who)
            d1 = np.where(m, d, d1)
    edge = np.clip((d2 - d1 - 3) / 7, 0, 1)[..., None]
    tone = g.normal(1, 0.045, n * n)[who][..., None]
    pal = np.array([col(c) for c in ('#8d887b', '#938d7e', '#88847b', '#989283')])[g.integers(0, 4, n * n)[who]]
    stone = pal * tone * (1 + 0.05 * waves(7, 60, 400, 0.4) + 0.06 * waves(8, 8, 60))[..., None]
    joint = col('#6a6554') * (1 + 0.12 * waves(9, 30, 300, 0.4))[..., None]
    moss = np.clip(waves(10, 4, 22) * 0.5, 0, 1)[..., None]
    joint = joint * (1 - 0.7 * moss) + col('#5a6b2c') * 0.7 * moss
    return dict(kind='ground', picture=stone * edge + joint * (1 - edge))
