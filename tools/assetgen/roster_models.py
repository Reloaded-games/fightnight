"""Ten more original costume kits for Fightnight's segmented runtime rig.

Astra (astronaut), Bastion (storybook knight), Kage (ninja), Corsair (pirate),
Ember (firefighter), Dusty (frontier rider), Coral (scuba diver), Girder
(construction worker), Ronin (samurai) and Volt (neon street runner) are
generic battle-royale archetypes drawn in the house style; none copies a
character from another game. Like costume_models, a kit replaces only the
classic parts listed in KITS, so every costume keeps the classic pivots, weapon
IK and animation.

``build(globals())`` is called by build_assets.py after costume_models.
Positions are local to the same Y-up / -Z-forward segment pivots.
"""
import math

import character_models
from costume_models import CLASSIC_ARM, CLASSIC_FOREARM, costume_tools, profile, resample, section, surface

# Classic part -> costume mesh. 'Headgear' is drawn on the head bone.
KITS = {
    'astra': {'CharTorso': 'AstraTorso', 'CharTrim': 'AstraTrim', 'CharArmUp': 'AstraArmUp',
              'CharArmLow': 'AstraArmLow', 'CharBoot': 'AstraBoot', 'CharBackpack': 'AstraPack',
              'Headgear': 'AstraHelmet'},
    'bastion': {'CharTorso': 'BastionTorso', 'CharTrim': 'BastionTrim', 'CharArmUp': 'BastionArmUp',
                'CharArmLow': 'BastionArmLow', 'CharLegLow': 'BastionGreave', 'CharBoot': 'BastionSabaton',
                'CharBackpack': 'BastionPack', 'Headgear': 'BastionHelm'},
    'kage': {'CharTorso': 'KageTorso', 'CharTrim': 'KageTrim', 'CharArmLow': 'KageWrap',
             'CharLegLow': 'KageShin', 'CharBoot': 'KageTabi', 'CharBackpack': 'KageBlade',
             'Headgear': 'KageHood'},
    'corsair': {'CharTorso': 'CorsairCoat', 'CharTrim': 'CorsairSash', 'CharArmLow': 'CorsairCuff',
                'CharLegLow': 'CorsairBootTop', 'CharBoot': 'CorsairBoot', 'CharBackpack': 'CorsairPack',
                'Headgear': 'CorsairHat'},
    'ember': {'CharTorso': 'EmberCoat', 'CharTrim': 'EmberTrim', 'CharArmUp': 'EmberArmUp',
              'CharArmLow': 'EmberArmLow', 'CharLegLow': 'EmberShin', 'CharBoot': 'EmberBoot',
              'CharBackpack': 'EmberTank', 'Headgear': 'EmberHelmet'},
    'dusty': {'CharTorso': 'DustyVest', 'CharTrim': 'DustyBandana', 'CharPelvis': 'DustyBelt',
              'CharBoot': 'DustyBoot', 'CharBackpack': 'DustyBedroll', 'Headgear': 'DustyHat'},
    'coral': {'CharTorso': 'CoralSuit', 'CharTrim': 'CoralTrim', 'CharArmUp': 'CoralArmUp',
              'CharLegLow': 'CoralShin', 'CharBoot': 'CoralBoot', 'CharBackpack': 'CoralTanks',
              'Headgear': 'CoralMask'},
    'girder': {'CharTorso': 'GirderVest', 'CharTrim': 'GirderTrim', 'CharPelvis': 'GirderBelt',
               'CharLegLow': 'GirderShin', 'CharBoot': 'GirderBoot', 'CharBackpack': 'GirderPack',
               'Headgear': 'GirderHat'},
    'ronin': {'CharTorso': 'RoninDo', 'CharTrim': 'RoninTrim', 'CharArmUp': 'RoninSode',
              'CharPelvis': 'RoninKusazuri', 'CharLegLow': 'RoninSuneate', 'CharBackpack': 'RoninBanner',
              'Headgear': 'RoninKabuto'},
    'volt': {'CharTorso': 'VoltJacket', 'CharTrim': 'VoltTrim', 'CharArmUp': 'VoltArmUp',
             'CharArmLow': 'VoltArmLow', 'CharLegUp': 'VoltLegUp', 'CharBoot': 'VoltBoot',
             'CharBackpack': 'VoltPack', 'Headgear': 'VoltVisor'},
}

# Menu palettes, as in costume_models; hair is (style, colour) and style 0 hides the hair
# under a closed helmet or hood. glider is the colour suggested for the kit's glider.
PRESETS = {
    'astra': {'shirt': 0xeef0ee, 'accent': 0xe0662e, 'pants': 0xe4e7e6, 'backpack': 0xdadee2,
              'skin': 0xa8714b, 'hair': (0, 0x2a2420), 'boots': 0xeceeed, 'headgear': 0xf4f4f1, 'glider': 0x2f6fd0},
    'bastion': {'shirt': 0x3f63b8, 'accent': 0xd8b04a, 'pants': 0x4a4f5a, 'backpack': 0x3f63b8,
                'skin': 0xe8b48a, 'hair': (0, 0x6a4a2a), 'boots': 0xc4ccd4, 'headgear': 0xc4ccd4, 'glider': 0xd8b04a},
    'kage': {'shirt': 0x23474f, 'accent': 0xc8312f, 'pants': 0x1f3a40, 'backpack': 0x2a2422,
             'skin': 0xc98f67, 'hair': (0, 0x1d1d22), 'boots': 0x1f2a2e, 'headgear': 0x23474f, 'glider': 0xc8312f},
    'corsair': {'shirt': 0x7c2d34, 'accent': 0xe3b34c, 'pants': 0xe8dcc0, 'backpack': 0x9a6a42,
                'skin': 0xc98f67, 'hair': (2, 0x3a2418), 'boots': 0x3b2a22, 'headgear': 0x2a2a30, 'glider': 0x7c2d34},
    'ember': {'shirt': 0xd2b048, 'accent': 0x2b2b2e, 'pants': 0xd2b048, 'backpack': 0xc9362e,
              'skin': 0x9c6a45, 'hair': (0, 0x1d1d22), 'boots': 0x222428, 'headgear': 0xc9362e, 'glider': 0xd94a3a},
    'dusty': {'shirt': 0xd9cba8, 'accent': 0xb83a2e, 'pants': 0x3d5a80, 'backpack': 0x8a6a4a,
              'skin': 0xc98f67, 'hair': (1, 0x6a4022), 'boots': 0x6b4128, 'headgear': 0x8a6a46, 'glider': 0xb83a2e},
    'coral': {'shirt': 0x1f2a36, 'accent': 0x22b8c8, 'pants': 0x1f2a36, 'backpack': 0xf2c230,
              'skin': 0x9c6a45, 'hair': (0, 0x1d1d22), 'boots': 0x1f2a36, 'headgear': 0x1f2a36, 'glider': 0x22b8c8},
    'girder': {'shirt': 0x5b7fa8, 'accent': 0x4a6488, 'pants': 0x3f4a52, 'backpack': 0x8a5a33,
               'skin': 0xe8b48a, 'hair': (3, 0x704c29), 'boots': 0xb07a3c, 'headgear': 0xf2c230, 'glider': 0xf47a20},
    'ronin': {'shirt': 0x8e2a2a, 'accent': 0x2a2d3a, 'pants': 0x2a2d3a, 'backpack': 0xe9e2cf,
              'skin': 0xc98f67, 'hair': (0, 0x1d1d22), 'boots': 0x2a2522, 'headgear': 0x2a2522, 'glider': 0x8e2a2a},
    'volt': {'shirt': 0x2c3150, 'accent': 0xff4fd8, 'pants': 0x1e2233, 'backpack': 0x3a3f55,
             'skin': 0x9c6a45, 'hair': (1, 0xd8d0ff), 'boots': 0xf1f1ee, 'headgear': 0x1c1f2c, 'glider': 0x40f0ff},
}

GROUPS = [mesh for kit in KITS.values() for mesh in kit.values()]

# Sampling (section / surface / band_on) needs rows in rising y.
ARM, FORE = sorted(CLASSIC_ARM), sorted(CLASSIC_FOREARM)
THIGH = profile([(-.430, .064, .068, .066, 0, .002), (-.335, .071, .075, .072, 0, .002), (-.222, .087, .092, .089, 0, .001),
                 (-.120, .101, .105, .106), (-.050, .098, .099, .105), (0, .089, .094, .099)])
SHIN = profile([(-.400, .047, .050, .049), (-.337, .049, .053, .052, 0, .002), (-.235, .057, .062, .062, 0, .003),
                (-.151, .067, .069, .072, 0, .003), (-.067, .071, .074, .077, 0, .002), (0, .064, .067, .068)])
PELVIS = profile([(-.125, .164, .103, .104), (-.075, .181, .114, .118), (-.019, .177, .110, .112),
                  (.026, .168, .108, .109), (.058, .163, .106, .106)])
SHIRT = profile([(-.010, .162, .108, .108), (.034, .170, .112, .110), (.120, .175, .118, .115), (.245, .195, .133, .121),
                 (.355, .224, .147, .127), (.414, .238, .139, .129), (.457, .221, .123, .120), (.493, .159, .099, .098),
                 (.512, .109, .079, .078)])


def grown(rows, grow):
    return [(r[0], r[1] + grow, r[2] + grow, r[3] + grow, r[4], r[5]) for r in rows]


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def spaced(a, b, count):
    return [a + (b - a) * k / (count - 1) for k in range(count)]


def build(api):
    Vector = api['Vector']
    begin = api['begin']
    box, cylinder, sphere = api['box'], api['cylinder'], api['sphere']
    material = api['material']
    mesh, form, tube, patch = character_models.sculpt_tools(api)
    tools = costume_tools(api)
    thicken, ellipsoid, shell, panel, torus = tools.thicken, tools.ellipsoid, tools.shell, tools.panel, tools.torus
    plate, disc, rot, band_on = tools.plate, tools.disc, tools.rot, tools.band_on

    suit, trim, pants = api['CLOTH'], api['TRIM'], api['PANTS']
    dark, strap, steel = api['DARK'], api['STRAP'], api['STEEL']
    white, black = api['WHITE'], api['BLACK']
    boot = material('boot_recolor', (.89, .91, .90), 11, True)
    boot_fold = material('boot_fold_shadow', (.72, .74, .74), 11, True)
    fold = material('outfit_woven_shadow', (.69, .75, .73), 11, True)
    pants_fold = material('trouser_fold_shadow', (.69, .74, .69), 11, True)
    headgear = material('headgear_recolor', (.96, .96, .95), 11, True)
    headgear_fold = material('headgear_fold_shadow', (.70, .71, .72), 11, True)
    painted = material('painted_metal_recolor', (.96, .96, .96), 6, True, spec=.35)
    accent_fold = material('accent_fold_shadow', (.74, .74, .74), 11, True)

    # ---- helpers ----------------------------------------------------------------------------

    def ring(rows, y, grow, minor, mat, sides=24):
        _, w, f, b, cx, cz = section(rows, y)
        torus((cx, y, cz), w + grow, max(f, b) + grow, minor, mat, 0, sides, 8)

    def loop(points):
        return points + [points[0]]

    def circle(center, radius, axis, count=20):
        """Points round a circle facing `axis` ('x', 'y' or 'z')."""
        cx, cy, cz = center
        out = []
        for k in range(count):
            a = math.tau * k / count
            u, v = radius * math.cos(a), radius * math.sin(a)
            out.append({'x': (cx, cy + u, cz + v), 'y': (cx + u, cy, cz + v), 'z': (cx + u, cy + v, cz)}[axis])
        return out

    def sheet(point, params, steps, mat, thickness, closed=True):
        """A thin surface swept over params x [0, 1]: brims, neck guards, mask skirts."""
        verts, faces = [], []
        for p in params:
            for j in range(steps + 1):
                verts.append(point(p, j / steps))
        n = len(params)
        for i in range(n if closed else n - 1):
            a, b = i, (i + 1) % n
            for j in range(steps):
                faces.append((a * (steps + 1) + j, b * (steps + 1) + j, b * (steps + 1) + j + 1, a * (steps + 1) + j + 1))
        return thicken(mesh(verts, faces, mat), thickness)

    def around(count, start=0.0, end=math.tau):
        return [start + (end - start) * k / count for k in range(count)]

    def meridian(center, radii, theta, phi0, phi1, count, radius, mat, scale=1.012):
        r = tuple(v * scale for v in radii)
        tube([ellipsoid(center, r, theta, p) for p in spaced(phi0, phi1, count)], [radius] * count, mat, 8)

    def shoulder_straps(lift_rows, mat, radius=.012, x=.168, lift=.028, ys=(.42, .34)):
        for s in (-1, 1):
            pts = [(s * .10, .40, .16), (s * .14, .47, .11), (s * x, .505, 0), (s * (x - .006), .48, -.085)]
            pts += [surface(lift_rows, s * (x - .025), y, -1, lift) for y in ys]
            tube(pts, [radius] * len(pts), mat, 8)

    # ---- Astra: EVA suit, hard upper torso, life-support pack, round helmet with a gold sun visor ----
    astra_blue = material('astra_blue', 0x2f6fd0, 11)
    astra_orange = material('astra_orange', 0xe0662e, 11)
    console = material('astra_console', 0x404a58, 6, spec=.45)
    hose = material('astra_hose', 0xd7dbe0, 11)
    lamp = material('astra_lamp', 0xfff1c4, 9)
    green_led = material('astra_led_green', 0x6bf07a, 9)
    red_led = material('astra_led_red', 0xff5a4a, 9)
    blue_led = material('astra_led_blue', 0x7fd0ff, 9)
    gold_visor = material('astra_sun_visor', 0xc98a2a, 7, spec=.9)
    comm_cap = material('astra_comm_cap', 0x5b4433, 11)
    astra_sole = material('astra_sole', 0x4c525c, 11)
    astra = profile([(-.020, .178, .124, .122), (.040, .188, .130, .126), (.130, .194, .135, .130),
                     (.250, .214, .150, .136), (.350, .240, .162, .140), (.410, .252, .154, .140),
                     (.455, .233, .135, .130), (.490, .171, .109, .107), (.512, .116, .085, .084)])

    begin('AstraTorso')
    form(resample(astra, 18), suit, 28)
    panel(astra, (-.165, .165, .205), (-.195, .195, .445), suit, .010, .012, .014, 14, 8)
    band_on(astra, .190, .204, .006, fold)
    band_on(astra, -.022, .012, .012, steel)
    band_on(astra, .012, .022, .008, astra_blue)
    z0 = surface(astra, 0, .300, -1, .024)[2]
    box((0, .300, z0 - .020), (.150, .090, .050), console, .012)
    for x, light in [(-.045, green_led), (-.015, red_led), (.015, blue_led), (.045, green_led)]:
        sphere((x, .320, z0 - .045), (.009, .009, .005), light, 10, 6)
    box((0, .282, z0 - .046), (.090, .012, .004), dark, .002)
    for s in (-1, 1):
        cylinder((s * .052, .286, z0 - .044), (s * .052, .286, z0 - .056), .011, .011, steel, 12)
    for s, collar in [(-1, astra_blue), (1, red_led)]:
        p = Vector(surface(astra, s * .115, .222, -1, .004))
        cylinder(tuple(p + Vector((0, 0, .010))), tuple(p + Vector((0, 0, -.032))), .022, .022, steel, 16)
        cylinder(tuple(p + Vector((0, 0, -.012))), tuple(p + Vector((0, 0, -.022))), .026, .026, collar, 16)
        tube([surface(astra, s * .150, y, -1, .003) for y in (.03, .10, .17)], [.005] * 3, fold, 6)

    begin('AstraTrim')
    torus((0, .506, 0), .136, .114, .030, steel, 0, 30, 10)
    torus((0, .540, 0), .118, .098, .018, trim, 0, 28, 8)
    for k in range(4):
        t = math.tau * (k + .5) / 4
        plate((.166 * math.sin(t), .506, -.144 * math.cos(t)), (.036, .050, .022), trim, rot('Y', math.pi - t), .006)
    patch_at = Vector(surface(astra, -.110, .380, -1, .022))
    disc(patch_at, (0, .2, -1), .034, .010, trim, 24)
    disc(patch_at + Vector((0, .002, -.006)), (0, .2, -1), .026, .004, white, 20)
    sphere(tuple(patch_at + Vector((0, .002, -.010))), (.010, .010, .003), astra_blue, 10, 6)
    flag = Vector(surface(astra, .110, .385, -1, .022))
    plate(tuple(flag), (.060, .040, .006), astra_blue, rot('X', -.2), .002)
    for dy in (-.008, .008):
        plate(tuple(flag + Vector((.008, dy, -.004))), (.044, .006, .004), white, rot('X', -.2), 0)

    begin('AstraArmUp')
    astra_arm = grown(ARM, .012)
    form(astra_arm, suit, 20)
    ring(astra_arm, -.040, .004, .010, steel, 24)
    for y in (-.215, -.240, -.265):
        ring(astra_arm, y, .002, .010, fold, 20)
    band_on(astra_arm, -.140, -.120, .004, astra_orange, 20)
    plate((0, -.078, -.091), (.050, .034, .006), astra_blue, None, .002)

    begin('AstraArmLow')
    astra_fore = grown(FORE, .010)
    form(astra_fore, suit, 20)
    for y in (-.020, -.045):
        ring(astra_fore, y, .002, .009, fold, 20)
    band_on(astra_fore, -.262, -.228, .010, steel, 20)
    band_on(astra_fore, -.224, -.210, .006, astra_blue, 20)
    plate((0, -.130, .070), (.066, .086, .010), white, None, .004)
    for y in (-.110, -.130, -.150):
        box((0, y, .076), (.044, .005, .004), dark, 0)

    begin('AstraBoot')
    eva = profile([(-.058, .087, .182, .088, 0, -.018), (-.042, .087, .178, .087, 0, -.018),
                   (-.012, .085, .150, .085, 0, -.016), (.022, .081, .110, .083, 0, -.010),
                   (.060, .079, .085, .083), (.100, .077, .081, .081), (.130, .070, .072, .074)])
    form(eva, boot, 24)
    ring(eva, .118, .002, .016, steel, 24)
    form(profile([(-.083, .093, .192, .093, 0, -.018), (-.052, .091, .188, .092, 0, -.018)]), astra_sole, 24)
    tube([surface(eva, x, .030, -1, .006) for x in (-.08, -.04, 0, .04, .08)], [.016] * 5, astra_blue, 8, .4)
    plate((0, -.018, .076), (.090, .050, .014), steel, None, .004)
    sphere((0, -.044, -.172), (.074, .030, .036), astra_sole, 16, 8)

    begin('AstraPack')
    plate((0, .270, .218), (.300, .350, .150), painted, None, .040)
    cylinder((-.150, .445, .218), (.150, .445, .218), .074, .074, painted, 24)
    for s in (-1, 1):
        cylinder((s * .150, .445, .218), (s * .156, .445, .218), .062, .062, console, 24)
    for k in range(5):
        box((0, .135 + .032 * k, .294), (.200, .010, .006), dark, .002)
    box((0, .340, .296), (.120, .060, .010), console, .006)
    for x, light in [(-.035, green_led), (0, blue_led), (.035, red_led)]:
        sphere((x, .345, .302), (.009, .009, .005), light, 10, 6)
    cylinder((.110, .500, .240), (.122, .680, .240), .006, .004, steel, 8)
    sphere((.122, .684, .240), (.012, .012, .012), red_led, 10, 6)
    for s in (-1, 1):
        port = Vector(surface(astra, s * .115, .222, -1, .004)) + Vector((0, 0, -.030))
        pts = [(s * .120, .400, .150), (s * .160, .470, .100), (s * .180, .503, 0), (s * .178, .480, -.085)]
        pts += [surface(astra, s * .182, .420, -1, .034), surface(astra, s * .172, .340, -1, .034),
                surface(astra, s * .148, .270, -1, .030), tuple(port)]
        tube(pts, [.014] * len(pts), hose, 8)

    begin('AstraHelmet')
    shell((0, .148, .004), (.142, .160, .136), comm_cap, lambda t, p: p > .26, .008, 28, 14)
    center, radii = (0, .150, .010), (.180, .192, .184)

    def visor_open(t, p):
        return (t / 1.06) ** 2 + (p / .64) ** 2 < 1

    shell(center, radii, headgear, lambda t, p: not visor_open(t, p) and p > -.86, .014, 36, 18)
    rim = tuple(r * 1.012 for r in radii)
    tube(loop([ellipsoid(center, rim, 1.06 * math.cos(a), .64 * math.sin(a)) for a in around(28)]),
         [.011] * 29, dark, 8)
    big = tuple(r * 1.045 for r in radii)
    shell(center, big, gold_visor, lambda t, p: abs(t) < 1.0 and .66 < p < 1.18, .006, 36, 18)
    frame = tuple(r * 1.055 for r in radii)
    tube([ellipsoid(center, frame, t, .66) for t in spaced(-1.0, 1.0, 11)], [.008] * 11, steel, 8)
    for s in (-1, 1):
        disc(ellipsoid(center, frame, s * 1.04, .80), (s, .3, -.2), .020, .012, steel, 16)
        box((s * .186, .225, -.040), (.040, .055, .100), console, .012)
        disc((s * .186, .225, -.091), (0, 0, -1), .018, .006, lamp, 16)
    form(profile([(-.058, .124, .110, .120, 0, .008), (-.020, .130, .118, .126, 0, .008),
                  (.016, .120, .114, .120, 0, .008)]), headgear_fold, 28)

    # ---- Bastion: steel cuirass under a tabard, layered pauldrons, greaves, round shield and sword --
    plate_steel = material('bastion_plate', 0xc3cbd2, 6, spec=.65)
    mail = material('bastion_mail', 0x7d868e, 6, spec=.4)
    gold = material('bastion_gold', 0xd9b04a, 6, spec=.55)
    leather = material('bastion_leather', 0x5a3a24, 11)
    plume_white = material('bastion_plume_white', 0xf1ede2, 11)
    plume_blue = material('bastion_plume_blue', 0x3f63b8, 11)
    shield_paint = material('shield_paint_recolor', (.95, .95, .95), 0, True)
    knight = profile([(-.015, .170, .116, .114), (.040, .177, .121, .117), (.130, .185, .129, .121),
                      (.250, .206, .152, .129), (.350, .231, .165, .133), (.410, .243, .153, .133),
                      (.455, .225, .131, .124), (.490, .165, .105, .103), (.512, .113, .081, .080)])

    begin('BastionTorso')
    form(knight, plate_steel, 28)
    tube([surface(knight, 0, y, -1, .002) for y in (.36, .40, .44, .47)], [.008] * 4, plate_steel, 8)
    panel(knight, (-.150, .150, -.020), (-.120, .120, .330), suit, .008, .010, 0, 12, 8)
    panel(knight, (-.150, .150, -.020), (-.130, .130, .360), suit, .008, .010, 0, 12, 8, 1)
    for s in (-1, 1):
        tube([surface(knight, s * (.150 - .030 * v), -.020 + .350 * v, -1, .009) for v in (0, .33, .66, 1)],
             [.006] * 4, gold, 6)
    tube([surface(knight, x, .330, -1, .009) for x in spaced(-.12, .12, 7)], [.006] * 7, gold, 6)
    diamond = [(0, .250), (.050, .180), (0, .110), (-.050, .180)]
    patch([surface(knight, x, y, -1, .010) for x, y in diamond], .006, gold)
    patch([surface(knight, x * .5, .180 + (y - .180) * .5, -1, .016) for x, y in diamond], .004, white)
    band_on(knight, -.012, .028, .024, leather)
    buckle = surface(knight, 0, .008, -1, .034)
    box((0, .008, buckle[2]), (.050, .046, .012), gold, .004)

    begin('BastionTrim')
    form(profile([(.462, .182, .126, .124), (.495, .158, .110, .108), (.525, .126, .092, .092), (.552, .108, .083, .083)]),
         plate_steel, 26)
    torus((0, .468, 0), .182, .128, .014, trim, 0, 28, 8)
    torus((0, .552, 0), .110, .085, .012, trim, 0, 28, 8)
    for s in (-1, 1):
        disc(surface(knight, s * .100, .440, -1, .034), (0, .3, -1), .022, .010, trim, 18)

    begin('BastionArmUp')
    form(grown(ARM, .006), mail, 20)
    shell((0, -.008, 0), (.118, .104, .118), plate_steel, lambda t, p: p > -.12, .012, 32, 14)
    torus((0, -.020, 0), .118, .118, .008, gold, 0, 28, 6)
    for y0, r0 in [(-.050, .104), (-.095, .102)]:
        form(profile([(y0 - .050, r0 + .010, r0 + .012, r0 + .012), (y0, r0, r0 + .002, r0 + .002)]), plate_steel, 26)
        torus((0, y0 - .050, 0), r0 + .010, r0 + .012, .006, gold, 0, 26, 6)
    for k in range(6):
        t = math.tau * k / 6
        sphere(ellipsoid((0, -.008, 0), (.120, .106, .120), t, .45), (.008, .008, .008), gold, 8, 6)

    begin('BastionArmLow')
    form(FORE, mail, 20)
    shell((0, -.008, .004), (.074, .070, .076), plate_steel, lambda t, p: p > -.55, .010, 24, 12)
    for s in (-1, 1):
        disc((s * .074, -.010, .004), (1, 0, 0), .036, .008, plate_steel, 18)
    vambrace = profile([(-.222, .054, .054, .050), (-.180, .060, .058, .054), (-.120, .068, .064, .060), (-.065, .066, .066, .062)])
    form(vambrace, plate_steel, 22)
    form(profile([(-.258, .068, .070, .066), (-.245, .066, .068, .064), (-.215, .052, .052, .050)]), plate_steel, 22)
    torus((0, -.258, 0), .068, .070, .007, gold, 0, 24, 6)
    band_on(vambrace, -.110, -.098, .004, leather, 22)
    band_on(vambrace, -.185, -.173, .004, leather, 22)

    begin('BastionGreave')
    form(SHIN, pants, 22)
    greave = profile([(-.405, .052, .056, .054), (-.340, .056, .060, .058), (-.240, .066, .072, .070, 0, .002),
                      (-.150, .074, .080, .078, 0, .003), (-.070, .077, .081, .080, 0, .002), (-.030, .073, .077, .076)])
    form(greave, plate_steel, 24)
    tube([surface(greave, 0, y, -1, .002) for y in (-.37, -.28, -.19, -.10)], [.006] * 4, plate_steel, 8)
    shell((0, -.004, -.018), (.078, .080, .074), plate_steel, lambda t, p: abs(t) < 1.9 and p > -.9, .010, 28, 14)
    for s in (-1, 1):
        disc((s * .074, -.006, -.010), (1, 0, 0), .034, .008, plate_steel, 18)
    ring(greave, -.385, .004, .006, gold, 24)

    begin('BastionSabaton')
    sabaton = profile([(-.060, .072, .165, .075, 0, -.014), (-.035, .072, .158, .074, 0, -.014),
                       (.000, .070, .112, .072, 0, -.012), (.035, .068, .080, .072, 0, -.006),
                       (.075, .066, .072, .070), (.110, .062, .066, .066)])
    form(sabaton, painted, 24)
    for y in (.045, .018, -.010, -.036):
        tube([surface(sabaton, x, y, -1, .003) for x in (-.07, -.035, 0, .035, .07)], [.008] * 5, plate_steel, 8, .5)
    form(profile([(-.083, .077, .172, .078, 0, -.014), (-.058, .076, .170, .078, 0, -.014)]), leather, 24)
    ring(sabaton, .100, .004, .007, gold, 24)

    begin('BastionPack')
    disc((0, .270, .262), (0, 0, 1), .190, .028, shield_paint, 32)
    tube(loop(circle((0, .270, .270), .192, 'z', 32)), [.014] * 33, plate_steel, 8)
    sphere((0, .270, .282), (.044, .044, .024), plate_steel, 16, 8)
    for s in (-1, 1):
        plate((s * .062, .222, .279), (.150, .036, .006), gold, rot('Z', -s * .78), .002)
    cylinder((-.190, .480, .215), (.150, .030, .215), .026, .020, leather, 12)
    plate((-.205, .500, .215), (.130, .022, .026), gold, rot('Z', .65), .006)
    cylinder((-.212, .510, .215), (-.258, .576, .215), .016, .016, leather, 10)
    sphere((-.264, .585, .215), (.024, .024, .024), gold, 12, 8)
    for s in (-1, 1):
        tube([(s * .10, .420, .200), (s * .14, .480, .120), (s * .168, .505, 0), (s * .160, .470, -.090),
              surface(knight, s * .135, .400, -1, .034)], [.012] * 5, leather, 8)

    begin('BastionHelm')
    hc, hr = (0, .152, .008), (.164, .180, .170)

    def bastion_open(t, p):
        return abs(t) < .92 and -.62 < p < .36

    shell(hc, hr, painted, lambda t, p: not bastion_open(t, p) and p > -.78, .013, 36, 18)
    edge = tuple(r * 1.01 for r in hr)
    outline = [(t, .36) for t in spaced(-.92, .92, 9)] + [(.92, p) for p in spaced(.24, -.50, 5)]
    outline += [(t, -.62) for t in spaced(.92, -.92, 9)] + [(-.92, p) for p in spaced(-.50, .24, 5)]
    tube(loop([ellipsoid(hc, edge, t, p) for t, p in outline]), [.010] * (len(outline) + 1), plate_steel, 8)
    visor = tuple(r * 1.06 for r in hr)
    shell(hc, visor, painted, lambda t, p: abs(t) < .96 and .38 < p < .86, .010, 36, 18)
    for p in (.50, .58):
        tube([ellipsoid(hc, tuple(r * 1.072 for r in hr), t, p) for t in spaced(-.7, .7, 9)], [.006] * 9, black, 6)
    for s in (-1, 1):
        disc(ellipsoid(hc, tuple(r * 1.03 for r in hr), s * 1.20, .25), (s, .2, -.2), .022, .010, gold, 16)
    meridian(hc, hr, 0, .95, 2.70, 10, .010, painted)
    top = ellipsoid(hc, hr, 0, 2.0)
    cylinder(top, (0, top[1] + .060, top[2] + .010), .018, .014, gold, 12)
    for dx, feather in [(-.032, plume_white), (0, plume_blue), (.032, plume_white)]:
        y0, z0 = top[1] + .050, top[2] + .010
        tube([(dx * .3, y0, z0), (dx, y0 + .080, z0 + .015), (dx * 1.6, y0 + .160, z0 + .055), (dx * 2.2, y0 + .210, z0 + .110)],
             [.020, .032, .028, .008], feather, 10, .45)
    form(profile([(-.060, .128, .116, .128, 0, .010), (-.020, .138, .124, .136, 0, .010), (.050, .136, .124, .134, 0, .010)]),
         mail, 28)

    # ---- Kage: wrapped gi, sash, arm and shin wraps, split-toe boots, sheathed blade, hood and mask --
    kage_mesh = material('kage_undershirt', 0x1d2226, 11)
    kage_leather = material('kage_leather', 0x2a2422, 11)
    kage_cord = material('kage_cord', 0xb3262e, 11)
    kage_wrap = material('kage_grip_wrap', 0xd7cfc2, 11)
    gi = profile([(-.012, .172, .116, .114), (.040, .178, .120, .116), (.120, .182, .124, .119),
                  (.245, .199, .137, .124), (.355, .226, .149, .129), (.414, .239, .141, .130),
                  (.457, .221, .124, .120), (.493, .159, .100, .099), (.512, .110, .080, .079)])

    begin('KageTorso')
    form(gi, suit, 26)
    patch([surface(gi, x, y, -1, .003) for x, y in [(-.070, .480), (.070, .480), (0, .330)]], .004, kage_mesh)
    panel(gi, (-.020, .015, .250), (.070, .105, .480), fold, .005, .008, 0, 6, 6)
    panel(gi, (.080, .125, .030), (-.110, -.070, .480), fold, .008, .008, 0, 6, 10)
    for s in (-1, 1):
        tube([surface(gi, s * .145, y, -1, .002) for y in (.07, .15, .23)], [.003, .004, .002], fold, 6)
        tube([surface(gi, s * .090, y, 1, .002) for y in (.10, .22, .34)], [.003, .004, .002], fold, 6)

    begin('KageTrim')
    band_on(gi, -.012, .062, .016, trim)
    band_on(gi, .020, .030, .020, accent_fold)
    knot = Vector(surface(gi, -.160, .025, -1, .024))
    sphere(tuple(knot), (.030, .028, .022), trim, 14, 8)
    tube([tuple(knot), tuple(knot + Vector((-.018, -.050, .004))), tuple(knot + Vector((-.026, -.095, .012)))],
         [.020, .018, .010], trim, 10, .4)
    tube([tuple(knot), tuple(knot + Vector((.006, -.045, -.004))), tuple(knot + Vector((.002, -.080, .002)))],
         [.018, .016, .009], trim, 10, .4)

    begin('KageWrap')
    form(FORE, suit, 20)
    band_on(FORE, -.205, -.070, .010, kage_leather, 20)
    for s in (-1, 1):
        tube([surface(FORE, s * .034, -.085, -1, .013), surface(FORE, -s * .034, -.135, -1, .013),
              surface(FORE, s * .034, -.185, -1, .013)], [.004] * 3, kage_cord, 6)
    for y in (-.228, -.244, -.260):
        ring(FORE, y, .003, .006, kage_wrap, 20)

    begin('KageShin')
    form(SHIN, pants, 22)
    for chirality in (-1, 1):
        coil = []
        for k in range(30):
            f = k / 29
            y = -.045 - .320 * f
            a = chirality * math.tau * 2.0 * f
            _, w, front, back, _, _ = section(SHIN, y)
            r = (w + front + back) / 3 + .006
            coil.append((r * math.sin(a), y, -r * math.cos(a)))
        tube(coil, [.006] * len(coil), pants_fold, 6)
    ring(SHIN, -.030, .004, .008, kage_leather, 22)
    ring(SHIN, -.385, .004, .008, kage_leather, 22)

    begin('KageTabi')
    tabi = profile([(-.060, .070, .164, .072, 0, -.014), (-.042, .070, .160, .071, 0, -.014),
                    (-.012, .067, .115, .067, 0, -.012), (.020, .061, .070, .064, 0, -.004),
                    (.050, .055, .059, .060), (.085, .057, .060, .061), (.120, .055, .057, .058)])
    form(tabi, boot, 24)
    plate((0, -.032, -.172), (.006, .044, .026), dark, None, .002)
    form(profile([(-.083, .074, .169, .075, 0, -.014), (-.058, .073, .168, .074, 0, -.014)]), dark, 24)
    for y in (.070, .090):
        ring(tabi, y, .004, .006, kage_leather, 24)
    for y in (.035, .065, .095):
        box((0, y, .062), (.018, .008, .006), steel, .002)

    begin('KageBlade')
    foot, mouth = Vector((-.150, .050, .165)), Vector((.130, .470, .176))
    d = (mouth - foot).normalized()
    cylinder(tuple(foot), tuple(mouth), .022, .026, painted, 12)
    cylinder(tuple(foot - d * .010), tuple(foot + d * .030), .025, .023, steel, 12)
    disc(tuple(mouth + d * .008), tuple(d), .040, .010, steel, 24)
    grip0, grip1 = mouth + d * .014, mouth + d * .150
    cylinder(tuple(grip0), tuple(grip1), .019, .017, kage_wrap, 12)
    for k in range(5):
        sphere(tuple(grip0 + (grip1 - grip0) * ((k + .5) / 5)), (.021, .010, .021), black, 8, 4)
    sphere(tuple(grip1 + d * .010), (.020, .020, .020), steel, 10, 6)
    cord_at = foot + (mouth - foot) * .78
    cylinder(tuple(cord_at - d * .012), tuple(cord_at + d * .012), .029, .029, kage_cord, 12)
    box((-.070, .100, .150), (.100, .070, .050), painted, .015)
    sling = [(.100, .430, .160), (.140, .490, .100), (.165, .505, 0), (.150, .470, -.100)]
    sling += [surface(gi, x, y, -1, .020) for x, y in [(.080, .360), (-.060, .220), (-.150, .110)]]
    sling += [(-.195, .070, .020), (-.170, .060, .130)]
    tube(sling, [.010] * len(sling), kage_leather, 8)

    begin('KageHood')
    kc, kr = (0, .150, .012), (.160, .174, .170)

    def eye_slit(t, p):
        return abs(t) < 1.02 and -.08 < p < .30

    def lower_face(t, p):
        return abs(t) < 1.25 and p < -.08

    shell(kc, kr, headgear, lambda t, p: not eye_slit(t, p) and not lower_face(t, p) and p > -.95, .012, 36, 18)
    shell(kc, (kr[0] + .004, kr[1] + .004, kr[2] + .006), headgear_fold, lambda t, p: lower_face(t, p) and p > -.95,
          .010, 36, 18)
    for p, mat in [(.30, headgear_fold), (-.08, headgear_fold)]:
        tube([ellipsoid(kc, tuple(r * 1.012 for r in kr), t, p) for t in spaced(-1.02, 1.02, 11)], [.006] * 11, mat, 6)
    sphere((0, .200, .186), (.034, .030, .024), headgear_fold, 12, 8)
    for s in (-1, 1):
        tube([(s * .010, .200, .192), (s * .045, .150, .225), (s * .062, .080, .236)], [.016, .014, .006], kage_cord, 8, .35)
    form(profile([(-.050, .120, .110, .130, 0, .012), (-.010, .128, .118, .136, 0, .012), (.020, .124, .120, .135, 0, .012)]),
         headgear, 28)

    # ---- Corsair: open long coat with tails, sash and cravat, turned-back cuffs, bucket boots, tricorn --
    linen = material('corsair_linen', 0xf1ead8, 11)
    waistcoat = material('corsair_waistcoat', 0xb8863a, 11)
    boot_leather = material('corsair_leather', 0x3b2a22, 11)
    cuff_leather = material('corsair_leather_cuff', 0x5a3f2e, 11)
    brass = material('corsair_brass', 0xd9a441, 6, spec=.55)
    sole_brown = material('corsair_sole', 0x24180f, 11)
    keg_wood = material('keg_wood_recolor', (.95, .95, .95), 3, True)
    keg_end = material('keg_end_grain', 0x8a6440, 3)
    parchment = material('corsair_parchment', 0xe8d9b0, 11)
    ribbon = material('corsair_ribbon', 0xb3262e, 11)
    coat = profile([(-.015, .176, .120, .120), (.040, .180, .122, .120), (.120, .184, .126, .122),
                    (.245, .202, .140, .127), (.355, .229, .153, .131), (.414, .242, .145, .132),
                    (.457, .224, .127, .123), (.493, .162, .102, .101), (.512, .112, .080, .080)])
    tails = profile([(-.230, .212, .140, .205), (-.120, .200, .132, .176), (-.020, .184, .124, .144), (.080, .178, .122, .124)])

    begin('CorsairCoat')
    form(coat, suit, 28)
    panel(coat, (-.075, .075, -.015), (-.070, .070, .390), waistcoat, .005, .008, .004, 8, 8)
    panel(coat, (-.040, .040, .380), (-.072, .072, .480), linen, .006, .006, .004, 6, 4)
    for y in (.05, .13, .21, .29, .36):
        sphere(surface(coat, 0, y, -1, .012), (.008, .008, .005), brass, 8, 6)
    for s in (-1, 1):
        x0, x1 = sorted((s * .075, s * .118))
        panel(coat, (x0, x1, -.015), (x0, x1, .470), fold, .012, .010, 0, 3, 10)
        for y in (.08, .17, .26, .35):
            sphere(surface(coat, s * .128, y, -1, .016), (.011, .011, .006), brass, 10, 6)
        plate(surface(coat, s * .140, .030, -1, .016), (.075, .030, .012), fold, rot('Y', s * .55), .006)
    for x0, x1 in [(-.200, -.006), (.006, .200)]:
        panel(tails, (x0 * 1.08, x1 * 1.08, -.215), (x0, x1, .050), suit, .006, .012, .006, 8, 8, 1)
    baldric = [surface(coat, x, y, -1, .018) for x, y in [(.150, .450), (.060, .330), (-.050, .200), (-.150, .070)]]
    tube([(.170, .505, 0), (.165, .480, -.070)] + baldric + [(-.200, .040, -.010)], [.013] * 7, boot_leather, 8, .5)
    box(tuple(Vector(surface(coat, .005, .265, -1, .034))), (.034, .040, .010), brass, .003)

    begin('CorsairSash')
    band_on(coat, -.020, .048, .022, trim)
    knot = Vector(surface(coat, -.165, .015, -1, .028))
    sphere(tuple(knot), (.032, .030, .024), trim, 14, 8)
    tube([tuple(knot), tuple(knot + Vector((-.020, -.060, .004))), tuple(knot + Vector((-.030, -.115, .012)))],
         [.022, .020, .012], trim, 10, .4)
    tube([tuple(knot), tuple(knot + Vector((.004, -.050, -.004))), tuple(knot + Vector((-.002, -.090, .002)))],
         [.020, .018, .010], accent_fold, 10, .4)
    for y in (.455, .425, .395):
        tube([surface(coat, -.035, y, -1, .012), surface(coat, 0, y - .012, -1, .022), surface(coat, .035, y, -1, .012)],
             [.010, .016, .010], linen, 8, .6)

    begin('CorsairCuff')
    form(FORE, suit, 20)
    form(profile([(-.250, .074, .074, .072), (-.236, .080, .079, .077), (-.180, .076, .075, .072),
                  (-.150, .064, .062, .060), (-.140, .060, .058, .056)]), fold, 22)
    for y in (-.185, -.215):
        sphere((0, y, -.080), (.009, .009, .005), brass, 8, 6)
    ruffle = lambda x, y, z, a: (x * (1 + .14 * math.cos(8 * a)), y, z * (1 + .14 * math.cos(8 * a)))
    form(profile([(-.290, .050, .050, .050), (-.262, .062, .062, .062), (-.250, .058, .058, .058)]), linen, 24, ruffle)

    begin('CorsairBootTop')
    form(profile([(-.120, .060, .064, .066), (-.067, .071, .074, .077, 0, .002), (0, .064, .067, .068)]), pants, 22)
    shaft = profile([(-.405, .054, .058, .056), (-.330, .058, .062, .061, 0, .002), (-.240, .066, .071, .071, 0, .003),
                     (-.150, .072, .077, .078, 0, .003), (-.100, .074, .078, .080, 0, .002)])
    form(shaft, boot_leather, 22)
    form(profile([(-.150, .076, .080, .082, 0, .002), (-.120, .086, .090, .092, 0, .002), (-.085, .092, .096, .098, 0, .002),
                  (-.075, .090, .094, .096, 0, .002)]), cuff_leather, 24)

    begin('CorsairBoot')
    cb = profile([(-.062, .070, .168, .072, 0, -.014), (-.050, .071, .166, .072, 0, -.014), (-.022, .070, .135, .071, 0, -.012),
                  (.012, .067, .088, .069, 0, -.006), (.045, .064, .070, .068), (.090, .062, .066, .066), (.130, .058, .060, .060)])
    form(cb, boot_leather, 24)
    form(profile([(-.083, .075, .173, .076, 0, -.014), (-.058, .074, .172, .075, 0, -.014)]), sole_brown, 24)
    box((0, -.071, .036), (.110, .024, .070), sole_brown, .004)
    tube([surface(cb, x, .018, -1, .004) for x in (-.07, -.035, 0, .035, .07)], [.012] * 5, cuff_leather, 8, .4)
    buckle_z = surface(cb, 0, .020, -1, .016)[2]
    box((0, .020, buckle_z), (.050, .040, .008), brass, .003)
    box((0, .020, buckle_z - .003), (.030, .022, .006), boot_leather, .002)

    begin('CorsairPack')
    cylinder((-.130, .200, .215), (.130, .200, .215), .088, .088, keg_wood, 20)
    cylinder((-.075, .200, .215), (.075, .200, .215), .097, .097, keg_wood, 20)
    for x, r in [(-.115, .092), (-.068, .100), (.068, .100), (.115, .092)]:
        cylinder((x - .007, .200, .215), (x + .007, .200, .215), r, r, dark, 20)
    for s in (-1, 1):
        disc((s * .131, .200, .215), (1, 0, 0), .080, .006, keg_end, 20)
    cylinder((-.160, .365, .222), (.160, .395, .228), .036, .036, parchment, 16)
    cylinder((-.012, .379, .225), (.012, .381, .225), .039, .039, ribbon, 16)
    shoulder_straps(coat, cuff_leather, .012)

    begin('CorsairHat')
    shell((0, .180, .006), (.150, .160, .157), headgear, lambda t, p: p > .08, .010, 32, 14)
    base_y = .180 + .160 * math.sin(.08)
    rin = (.150 * math.cos(.08), .157 * math.cos(.08))

    def tricorn(th, s):
        k = (th % (math.tau / 3)) - math.pi / 3
        outer = .190 + (.258 - .190) * (abs(k) / (math.pi / 3)) ** 1.6
        inner = 1 / math.sqrt((math.sin(th) / rin[0]) ** 2 + (math.cos(th) / rin[1]) ** 2)
        r = inner + (outer - inner) * s
        return (r * math.sin(th), base_y - .004 + .105 * s ** 1.8, .006 - r * math.cos(th))

    brim = around(48)
    sheet(tricorn, brim, 6, headgear, .008)
    tube(loop([tricorn(th, 1) for th in brim]), [.007] * 49, brass, 6)
    cockade = Vector(tricorn(-math.pi / 3, .55))
    disc(tuple(cockade), (-.8, .25, -.5), .030, .008, black, 16)
    disc(tuple(cockade + Vector((-.006, .002, -.004))), (-.8, .25, -.5), .010, .006, brass, 10)

    # ---- Ember: turnout coat with reflective bands, storm collar, air tank, rubber boots, fire helmet --
    lime = material('ember_reflective_lime', 0xd5e43c, 11)
    silver = material('ember_reflective_silver', 0xe4eaec, 6, spec=.9)
    knit = material('ember_knit_cuff', 0x2b2b2e, 11)
    nomex = material('ember_hood', 0x3a3b3e, 11)
    shield_black = material('ember_shield_leather', 0x1d1d1f, 11)
    badge_gold = material('ember_badge_gold', 0xd9a441, 6, spec=.55)
    turnout = profile([(-.020, .182, .126, .124), (.040, .190, .132, .128), (.130, .194, .135, .130),
                       (.250, .212, .148, .135), (.350, .236, .158, .138), (.410, .248, .150, .138),
                       (.455, .230, .132, .128), (.490, .168, .106, .104), (.512, .114, .083, .082)])

    def reflective(rows, y, grow, sides=28):
        band_on(rows, y - .020, y + .020, grow, lime, sides)
        band_on(rows, y - .007, y + .007, grow + .003, silver, sides)

    begin('EmberCoat')
    form(turnout, suit, 28)
    reflective(turnout, .045, .006)
    reflective(turnout, .175, .006)
    panel(turnout, (0, .050, -.020), (0, .050, .480), fold, .010, .010, 0, 5, 10)
    for y in (.100, .235, .310, .385):
        clasp = Vector(surface(turnout, .026, y, -1, .022))
        box(tuple(clasp), (.030, .016, .010), steel, .003)
        tube([tuple(clasp), tuple(clasp + Vector((-.032, 0, -.004)))], [.005, .005], steel, 6)
    radio = Vector(surface(turnout, -.120, .330, -1, .016))
    box(tuple(radio + Vector((0, 0, -.018))), (.045, .075, .034), black, .008)
    cylinder(tuple(radio + Vector((.012, .035, -.018))), tuple(radio + Vector((.012, .115, -.018))), .005, .004, black, 8)
    sphere(tuple(radio + Vector((-.010, .025, -.036))), (.006, .006, .003), red_led, 8, 6)

    begin('EmberTrim')
    form(profile([(.455, .172, .124, .124), (.490, .150, .110, .112), (.530, .128, .098, .100), (.575, .122, .096, .100)]),
         trim, 26)
    patch([(-.035, .538, -.100), (.045, .538, -.100), (.045, .498, -.112), (-.035, .498, -.112)], .010, trim)

    begin('EmberArmUp')
    ember_arm = grown(ARM, .014)
    form(ember_arm, suit, 20)
    reflective(ember_arm, -.150, .004, 20)

    begin('EmberArmLow')
    ember_fore = grown(FORE, .012)
    form(ember_fore, suit, 20)
    reflective(ember_fore, -.165, .004, 20)
    form(profile([(-.290, .042, .042, .041), (-.240, .046, .046, .045)]), knit, 18)

    begin('EmberShin')
    ember_shin = profile([(-.400, .056, .060, .059), (-.330, .060, .064, .064, 0, .002), (-.240, .068, .072, .073, 0, .003),
                          (-.150, .076, .080, .082, 0, .003), (-.067, .081, .084, .087, 0, .002), (0, .074, .077, .078)])
    form(ember_shin, pants, 22)
    reflective(ember_shin, -.235, .004, 22)
    patch([(-.046, .012, -.080), (.046, .012, -.080), (.058, -.012, -.089), (.050, -.095, -.092), (0, -.118, -.090),
           (-.050, -.095, -.092), (-.058, -.012, -.089)], .020, pants_fold)

    begin('EmberBoot')
    rubber = profile([(-.060, .075, .170, .077, 0, -.015), (-.045, .075, .166, .076, 0, -.015),
                      (-.015, .073, .135, .074, 0, -.013), (.020, .069, .090, .071, 0, -.006),
                      (.055, .066, .072, .070), (.100, .066, .070, .070), (.140, .064, .066, .066)])
    form(rubber, boot, 24)
    band_on(rubber, .100, .118, .004, lime, 24)
    for s in (-1, 1):
        tube([(s * .064, .132, -.012), (s * .080, .158, 0), (s * .064, .132, .012)], [.007] * 3, dark, 6)
    form(profile([(-.083, .080, .176, .081, 0, -.015), (-.055, .079, .174, .080, 0, -.015)]), dark, 24)
    sphere((0, -.036, -.166), (.072, .034, .034), boot_fold, 16, 8)

    begin('EmberTank')
    plate((0, .250, .150), (.240, .380, .030), dark, None, .010)
    cylinder((0, .060, .235), (0, .420, .235), .088, .088, painted, 24)
    sphere((0, .420, .235), (.088, .055, .088), painted, 24, 10)
    sphere((0, .060, .235), (.088, .030, .088), painted, 24, 8)
    for y in (.120, .360):
        torus((0, y, .235), .091, .091, .008, steel, 0, 24, 6)
    plate((0, .240, .324), (.060, .100, .004), white, None, .002)
    plate((0, .262, .327), (.060, .014, .003), red_led, None, 0)
    cylinder((0, .040, .235), (0, -.005, .235), .030, .030, steel, 16)
    torus((0, .000, .235), .036, .036, .008, black, 0, 16, 6)
    for s in (-1, 1):
        pts = [(s * .100, .430, .160), (s * .140, .485, .100), (s * .155, .505, 0), (s * .152, .480, -.090)]
        pts += [surface(turnout, s * .135, y, -1, .028) for y in (.40, .30, .20, .10)]
        tube(pts, [.014] * len(pts), black, 8, .55)
    tube([surface(turnout, x, .030, -1, .028) for x in spaced(-.17, .17, 7)], [.014] * 7, black, 8, .55)
    box(tuple(Vector(surface(turnout, 0, .030, -1, .044))), (.050, .036, .014), steel, .004)
    hose_pts = [(.040, .030, .240), (.110, .050, .190), (.150, .200, .165), (.160, .400, .150), (.185, .500, .040),
                (.182, .480, -.080), surface(turnout, .175, .410, -1, .040)]
    tube(hose_pts, [.012] * len(hose_pts), black, 8)
    box(tuple(Vector(surface(turnout, .172, .400, -1, .058))), (.040, .040, .030), steel, .008)

    begin('EmberHelmet')
    shell((0, .150, .008), (.146, .162, .150), nomex, lambda t, p: not (abs(t) < 1.0 and p < .42) and p > -.92, .010, 28, 14)
    dc, dr = (0, .172, .018), (.160, .168, .170)
    shell(dc, dr, painted, lambda t, p: p > .14, .012, 32, 14)
    for t0 in (-1.1, -.37, .37, 1.1):
        meridian(dc, dr, t0, .20, math.pi - .20, 11, .010, painted)
    dome_y = dc[1] + dr[1] * math.sin(.14)
    din = (dr[0] * math.cos(.14), dr[2] * math.cos(.14))

    def fire_brim(th, s):
        back = (1 - math.cos(th)) / 2
        reach = .050 + .115 * back
        x = (din[0] + reach * s) * math.sin(th)
        z = dc[2] - (din[1] + reach * s) * math.cos(th)
        return (x, dome_y + s * (.012 * (1 - back)) - .075 * back * s * s, z)

    sheet(fire_brim, brim, 6, painted, .010)
    tube(loop([fire_brim(th, 1) for th in brim]), [.009] * 49, painted, 6)
    outline = [(-.055, .300), (-.030, .312), (0, .318), (.030, .312), (.055, .300), (.058, .260), (.045, .225), (0, .200),
               (-.045, .225), (-.058, .260)]
    shield_z = lambda y: -.150 - (.300 - y) * .15
    patch([(x, y, shield_z(y)) for x, y in outline], .010, shield_black)
    patch([(x * .62, .262 + (y - .262) * .62, shield_z(y) - .006) for x, y in outline], .004, badge_gold)
    cylinder((0, .316, shield_z(.316) + .004), (0, .330, -.060), .008, .008, badge_gold, 8)

    # ---- Dusty: shirt and suede vest, bandana, wide belt with a big buckle, heeled boots and spurs ----
    suede = material('dusty_suede', 0x7d5233, 11)
    stitch = material('dusty_stitch', 0xd9b98a, 11)
    belt_leather = material('dusty_belt', 0x4a2e1e, 11)
    buckle_silver = material('dusty_buckle', 0xc9cdd2, 6, spec=.6)
    heel_wood = material('dusty_heel', 0x3a2418, 11)
    stripe_red = material('dusty_blanket_stripe', 0xb83a2e, 11)
    canvas = material('dusty_canteen_canvas', 0x9a8a62, 11)
    band_leather = material('dusty_hat_band', 0x3a2418, 11)

    begin('DustyVest')
    form(SHIRT, suit, 26)
    for y in (.12, .22, .32, .42):
        sphere(surface(SHIRT, 0, y, -1, .002), (.008, .008, .004), white, 8, 6)
    panel(SHIRT, (-.192, -.035, -.012), (-.170, -.080, .470), suede, .008, .009, .004, 8, 10)
    panel(SHIRT, (.035, .192, -.012), (.080, .170, .470), suede, .008, .009, .004, 8, 10)
    panel(SHIRT, (-.192, .192, -.012), (-.170, .170, .470), suede, .008, .009, .004, 12, 10, 1)
    for s in (-1, 1):
        tube([surface(SHIRT, s * (.035 + .045 * v), -.012 + .482 * v, -1, .010) for v in spaced(0, 1, 6)],
             [.003] * 6, stitch, 6)
        plate(surface(SHIRT, s * .120, .100, -1, .015), (.060, .008, .006), dark, None, .002)

    begin('DustyBandana')
    torus((0, .490, .004), .150, .112, .020, trim, 0, 28, 8)
    scarf = [(-.085, .475), (-.045, .415), (0, .350), (.045, .415), (.085, .475), (0, .468)]
    patch([surface(SHIRT, x, y, -1, .014) for x, y in scarf], .008, trim)
    sphere((0, .495, .125), (.030, .025, .020), trim, 12, 8)
    for s in (-1, 1):
        tube([(s * .010, .495, .130), (s * .030, .460, .148), (s * .040, .420, .152)], [.014, .012, .005], accent_fold, 8, .4)

    begin('DustyBelt')
    form(PELVIS, pants, 24)
    form(profile([(.000, .182, .120, .121), (.050, .176, .117, .117)]), belt_leather, 28)
    plate((0, .025, -.128), (.085, .060, .012), buckle_silver, None, .008)
    disc((0, .025, -.136), (0, 0, -1), .022, .004, gold, 16)
    for x in (-.140, -.070, .070, .140):
        box(surface(PELVIS, x, .025, -1, .014), (.012, .056, .006), belt_leather, .002)
    for s in (-1, 1):
        patch([surface(PELVIS, x, y, 1, .003) for x, y in [(s * .040, -.010), (s * .130, -.010), (s * .130, -.085),
                                                            (s * .085, -.100), (s * .040, -.085)]], -.006, pants_fold)

    begin('DustyBoot')
    cow = profile([(-.060, .068, .168, .070, 0, -.012), (-.040, .068, .164, .069, 0, -.012), (-.010, .064, .122, .066, 0, -.010),
                   (.020, .060, .076, .064, 0, -.004), (.060, .058, .064, .062), (.100, .060, .064, .064), (.140, .064, .068, .068)])

    def pointed(x, y, z, a):
        if z < -.09:
            x *= max(.45, 1 - .55 * (-z - .09) / .08)
        return x, y, z

    form(cow, boot, 24, pointed)
    form(profile([(-.083, .070, .172, .072, 0, -.012), (-.062, .071, .174, .072, 0, -.012)]), dark, 24, pointed)
    box((0, -.059, .036), (.090, .048, .060), heel_wood, .004)
    for s in (-1, 1):
        tube([surface(cow, s * x, y, -1, .002) for x, y in [(.004, .060), (.022, .080), (.040, .105), (.030, .130)]],
             [.003] * 4, stitch, 6)
        plate((s * .066, .150, 0), (.010, .030, .030), boot_fold, None, .003)
    torus((0, .030, -.004), .066, .072, .007, belt_leather, .020, 24, 6)
    cylinder((0, .026, .066), (0, .030, .110), .007, .006, buckle_silver, 8)
    disc((0, .030, .118), (1, 0, 0), .014, .006, buckle_silver, 12)
    for k in range(8):
        a = math.tau * k / 8
        tube([(0, .030 + .012 * math.sin(a), .118 + .012 * math.cos(a)),
              (0, .030 + .028 * math.sin(a), .118 + .028 * math.cos(a))], [.004, .001], buckle_silver, 5)

    begin('DustyBedroll')
    cylinder((-.180, .400, .215), (.180, .400, .215), .072, .072, suit, 20)
    for s in (-1, 1):
        disc((s * .181, .400, .215), (1, 0, 0), .066, .004, fold, 20)
        tube(loop(circle((s * .184, .400, .215), .036, 'x', 14)), [.004] * 15, fold, 6)
        cylinder((s * .100 - .008, .400, .215), (s * .100 + .008, .400, .215), .074, .074, stripe_red, 20)
        cylinder((s * .145 - .010, .400, .215), (s * .145 + .010, .400, .215), .077, .077, belt_leather, 20)
    shoulder_straps(SHIRT, belt_leather, .011, .165, .024)
    disc((0, .130, .175), (0, 0, 1), .064, .040, canvas, 24)
    cylinder((0, .190, .175), (0, .214, .175), .012, .012, steel, 10)

    begin('DustyHat')
    hat = profile([(.170, .150, .155, .160, 0, .010), (.215, .148, .152, .158, 0, .010), (.265, .142, .144, .150, 0, .010),
                   (.305, .132, .130, .138, 0, .010), (.335, .118, .112, .124, 0, .010), (.355, .098, .088, .104, 0, .010),
                   (.366, .060, .050, .066, 0, .010), (.370, .010, .010, .010, 0, .010)])

    def pinch(x, y, z, a):
        if y > .30:
            k = (y - .30) / .07
            y -= .022 * k * math.exp(-(x / .045) ** 2)
            x *= 1 - .10 * k * max(0.0, -math.sin(a))
        return x, y, z

    form(hat, headgear, 28, pinch)
    band_on(hat, .174, .204, .004, band_leather)
    for k in range(6):
        t = math.tau * (k + .5) / 6
        sphere(ellipsoid((0, .189, .010), (.156, 1, .162), t, 0), (.008, .008, .008), buckle_silver, 8, 6)

    def wide_brim(th, s):
        side = math.sin(th) ** 2
        rx, rz = .152 + .148 * s, .158 + .136 * s
        return (rx * math.sin(th), .172 + .060 * side * s ** 2.2 - .010 * (1 - side) * s, .010 - rz * math.cos(th))

    sheet(wide_brim, brim, 6, headgear, .009)
    tube(loop([wide_brim(th, 1) for th in brim]), [.006] * 49, headgear_fold, 6)

    # ---- Coral: wetsuit with panels, inflatable vest, twin tanks, dive boots, hood, mask and snorkel --
    teal = material('coral_panel', 0x2bb8c6, 11)
    bcd = material('coral_bcd', 0x3a4048, 11)
    yellow = material('coral_yellow', 0xf2c230, 11)
    rubber_grey = material('coral_rubber', 0x4a5058, 11)
    lens = material('coral_lens', 0x9fd8ff, 7, spec=.9)
    silicone = material('coral_silicone', 0x2c3e4a, 11)
    snorkel = material('coral_snorkel', 0xf28a2a, 11)
    wet = profile([(-.012, .162, .106, .106), (.034, .168, .110, .108), (.120, .172, .115, .112), (.245, .191, .129, .118),
                   (.355, .219, .142, .124), (.414, .233, .135, .126), (.457, .217, .120, .117), (.493, .156, .097, .096),
                   (.512, .107, .077, .076)])

    begin('CoralSuit')
    form(wet, suit, 26)
    for s in (-1, 1):
        x0, x1 = sorted((s * .135, s * .200))
        panel(wet, (x0, x1, .000), (x0, x1, .300), teal, .003, .006, 0, 4, 8)
        panel(wet, (x0, x1, .000), (x0, x1, .300), teal, .003, .006, 0, 4, 8, 1)
        x0, x1 = sorted((s * .030, s * .180))
        t0, t1 = sorted((s * .060, s * .150))
        panel(wet, (x0, x1, -.012), (t0, t1, .400), bcd, .016, .016, .010, 8, 8)
    panel(wet, (-.180, .180, -.012), (-.150, .150, .420), bcd, .016, .016, .010, 12, 8, 1)
    tube([surface(wet, 0, y, -1, .004) for y in (.00, .15, .30, .45, .50)], [.005] * 5, dark, 6)
    box(surface(wet, 0, .470, -1, .012), (.014, .030, .008), steel, .003)
    tube([surface(wet, x, .330, -1, .036) for x in spaced(-.14, .14, 5)], [.010] * 5, black, 8, .4)
    box(surface(wet, 0, .330, -1, .046), (.040, .030, .012), black, .004)
    band_on(wet, -.012, .055, .026, bcd)
    for s in (-1, 1):
        tube(loop(circle(surface(wet, s * .130, .290, -1, .034), .016, 'z', 12)), [.004] * 13, steel, 6)
        pocket = Vector(surface(wet, s * .150, .020, -1, .052))
        box(tuple(pocket), (.060, .050, .040), dark, .010)
        tube([tuple(pocket + Vector((-.020, .028, -.012))), tuple(pocket + Vector((0, .040, -.016))),
              tuple(pocket + Vector((.020, .028, -.012)))], [.006] * 3, yellow, 6)

    begin('CoralTrim')
    torus((0, .512, 0), .112, .084, .016, trim, 0, 28, 8)
    for s in (-1, 1):
        tube([surface(wet, s * .100, .400, -1, .036), (s * .130, .490, -.070), (s * .150, .512, 0), (s * .130, .490, .080),
              surface(wet, s * .100, .400, 1, .030)], [.020] * 5, trim, 8)
    octo = Vector(surface(wet, .140, .250, -1, .050))
    sphere(tuple(octo), (.030, .030, .020), yellow, 14, 8)
    tube([tuple(octo + Vector((0, .020, .008))), tuple(Vector(surface(wet, .160, .330, -1, .045))),
          (.160, .470, -.080), (.150, .505, -.010)], [.008] * 4, yellow, 6)

    begin('CoralArmUp')
    form(ARM, suit, 20)
    for y in (-.120, -.145):
        band_on(ARM, y - .006, y + .006, .004, teal, 20)

    begin('CoralShin')
    form(SHIN, pants, 22)
    patch([(-.041, .009, -.069), (.041, .009, -.069), (.053, -.013, -.077), (.045, -.090, -.079), (0, -.112, -.077),
           (-.045, -.090, -.079), (-.053, -.013, -.077)], .019, rubber_grey)
    band_on(SHIN, -.306, -.294, .004, teal, 22)

    begin('CoralBoot')
    neo = profile([(-.060, .069, .162, .071, 0, -.014), (-.040, .069, .158, .070, 0, -.014), (-.008, .066, .112, .066, 0, -.012),
                   (.022, .062, .070, .066, 0, -.004), (.060, .060, .064, .064), (.110, .062, .066, .066), (.135, .064, .068, .068)])
    form(neo, boot, 24)
    form(profile([(-.083, .075, .170, .077, 0, -.014), (-.054, .074, .168, .076, 0, -.014)]), rubber_grey, 24)
    sphere((0, -.040, -.150), (.072, .040, .040), rubber_grey, 16, 8)
    sphere((0, -.040, .045), (.068, .040, .034), rubber_grey, 16, 8)
    for s in (-1, 1):
        tube([(s * .068, .130, 0), (s * .066, .060, 0), (s * .066, .020, -.004)], [.004] * 3, dark, 6)
    ring(neo, .128, .002, .008, teal, 24)

    begin('CoralTanks')
    plate((0, .250, .140), (.220, .360, .020), dark, None, .006)
    for s in (-1, 1):
        x = s * .082
        cylinder((x, .050, .225), (x, .420, .225), .072, .072, painted, 22)
        sphere((x, .420, .225), (.072, .045, .072), painted, 22, 8)
        sphere((x, .050, .225), (.072, .026, .072), painted, 22, 8)
        for y in (.130, .330):
            torus((x, y, .225), .075, .075, .007, steel, 0, 22, 6)
        cylinder((x, .440, .225), (x, .475, .225), .018, .018, steel, 12)
        disc((s * .118, .475, .225), (1, 0, 0), .026, .014, black, 16)
    cylinder((-.100, .475, .225), (.100, .475, .225), .016, .016, steel, 12)
    cylinder((0, .475, .225), (0, .475, .280), .024, .024, steel, 14)
    tube([(.020, .485, .260), (.080, .530, .200), (.150, .530, .090), (.172, .510, 0), (.160, .470, -.090),
          (.140, .420, -.140)], [.012] * 6, black, 8)

    begin('CoralMask')
    mc, mr = (0, .150, .010), (.152, .170, .160)

    def face_open(t, p):
        return abs(t) < .98 and -.72 < p < .42

    shell(mc, mr, headgear, lambda t, p: not face_open(t, p) and p > -.95, .012, 36, 18)
    seal = tuple(r * 1.008 for r in mr)
    face_edge = [(t, .42) for t in spaced(-.98, .98, 9)] + [(.98, p) for p in spaced(.30, -.60, 5)]
    face_edge += [(t, -.72) for t in spaced(.98, -.98, 9)] + [(-.98, p) for p in spaced(-.60, .30, 5)]
    tube(loop([ellipsoid(mc, seal, t, p) for t, p in face_edge]), [.009] * (len(face_edge) + 1), headgear_fold, 6)

    def mask_outline(count=28):
        out = []
        for k in range(count):
            a = math.tau * k / count
            c, s = math.cos(a), math.sin(a)
            x = .088 * math.copysign(abs(c) ** .5, c)
            y = .152 + .056 * math.copysign(abs(s) ** .5, s)
            if y < .152 and abs(x) < .032:
                y -= .030 * (1 - abs(x) / .032)
            out.append((x, y))
        return out

    outline = mask_outline()
    lens_z = lambda x: -.150 + .9 * x * x
    face_z = lambda x: -.096 + .55 * x * x
    patch([(x, y, lens_z(x)) for x, y in outline], .006, lens)
    tube(loop([(x, y, lens_z(x) - .002) for x, y in outline]), [.009] * (len(outline) + 1), teal, 8)
    sheet(lambda k, s: lerp((outline[k][0], outline[k][1], lens_z(outline[k][0]) + .004),
                            (outline[k][0] * 1.10, .152 + (outline[k][1] - .152) * 1.12, face_z(outline[k][0])), s),
          list(range(len(outline))), 3, silicone, .006)
    strap_r = tuple(r * 1.035 for r in mr)
    tube([(-.094, .158, -.128)] + [ellipsoid(mc, strap_r, t, .06) for t in spaced(-1.25, -math.tau + 1.25, 14)]
         + [(.094, .158, -.128)], [.009] * 16, black, 6)
    sphere((-.006, .068, -.118), (.030, .020, .016), black, 12, 8)
    tube([(-.010, .070, -.128), (-.060, .068, -.138), (-.120, .080, -.100), (-.170, .130, -.050), (-.175, .220, -.030),
          (-.168, .330, -.010), (-.152, .385, .000)], [.014] * 7, snorkel, 10)
    box((-.172, .175, -.040), (.024, .030, .026), black, .006)
    form(profile([(-.055, .118, .106, .122, 0, .010), (-.015, .126, .114, .128, 0, .010), (.020, .124, .116, .130, 0, .010)]),
         headgear, 28)

    # ---- Girder: work shirt and hi-vis vest, tool belt, knee pads, work boots, tool pack, hard hat ----
    hivis = material('girder_hivis', 0xf47a20, 11)
    reflect = material('girder_reflective', 0xdfe4e6, 6, spec=.85)
    tool_leather = material('girder_tool_leather', 0x6a4528, 11)
    pouch_canvas = material('girder_pouch', 0x8a6a3e, 11)
    pouch_flap = material('girder_pouch_flap', 0x6e5230, 11)
    tape_yellow = material('girder_tape', 0xf2c230, 11)
    level_body = material('girder_level', 0xf2c230, 6, spec=.5)
    vial = material('girder_vial', 0x7cf26a, 7, spec=.9)
    blueprint = material('girder_blueprint', 0x3f6fb8, 11)
    pen_red = material('girder_pen_red', 0xd23a2e, 11)
    sticker_green = material('girder_sticker_green', 0x2fa24a, 11)

    begin('GirderVest')
    form(SHIRT, suit, 26)
    panel(SHIRT, (-.192, -.012, -.012), (-.168, -.060, .470), hivis, .008, .009, .004, 8, 10)
    panel(SHIRT, (.012, .192, -.012), (.060, .168, .470), hivis, .008, .009, .004, 8, 10)
    panel(SHIRT, (-.192, .192, -.012), (-.168, .168, .470), hivis, .008, .009, .004, 12, 10, 1)
    for y in (.085, .200):
        for x0, x1 in [(-.194, -.014), (.014, .194)]:
            panel(SHIRT, (x0, x1, y), (x0, x1, y + .028), reflect, .011, .004, .004, 8, 2)
        panel(SHIRT, (-.194, .194, y), (-.194, .194, y + .028), reflect, .011, .004, .004, 12, 2, 1)
    for s in (-1, 1):
        x0, x1 = sorted((s * .095, s * .125))
        panel(SHIRT, (x0, x1, .228), (x0, x1, .466), reflect, .011, .004, .004, 3, 6)
        panel(SHIRT, (x0, x1, .228), (x0, x1, .466), reflect, .011, .004, .004, 3, 6, 1)
    pocket = Vector(surface(SHIRT, -.120, .330, -1, .024))
    box(tuple(pocket), (.060, .070, .014), hivis, .006)
    cylinder(tuple(pocket + Vector((-.012, .020, .004))), tuple(pocket + Vector((-.012, .070, .004))), .006, .006, blueprint, 8)
    cylinder(tuple(pocket + Vector((.010, .020, .004))), tuple(pocket + Vector((.010, .062, .004))), .006, .006, pen_red, 8)

    begin('GirderTrim')
    torus((0, .505, 0), .132, .096, .014, trim, 0, 28, 8)
    for s in (-1, 1):
        patch([(s * .010, .512, -.080), (s * .065, .505, -.092), (s * .085, .462, -.112), (s * .040, .470, -.118)], .006, trim)

    begin('GirderBelt')
    form(PELVIS, pants, 24)
    form(profile([(.000, .182, .120, .121), (.048, .177, .117, .117)]), tool_leather, 28)
    plate((0, .024, -.126), (.055, .040, .010), steel, None, .004)
    for s in (-1, 1):
        box((s * .210, -.030, -.020), (.050, .095, .110), pouch_canvas, .012)
        box((s * .216, .012, -.020), (.044, .030, .114), pouch_flap, .008)
    cylinder((.205, .020, -.060), (.205, .100, -.060), .009, .009, steel, 8)
    cylinder((-.205, .020, .020), (-.205, .090, .020), .012, .010, pen_red, 8)
    box((.100, .020, -.140), (.055, .055, .030), tape_yellow, .010)

    begin('GirderShin')
    form(SHIN, pants, 22)
    shell((0, -.022, -.030), (.075, .090, .068), black, lambda t, p: abs(t) < 1.3, .012, 24, 12)
    band_on(SHIN, -.072, -.058, .006, strap, 22)
    band_on(SHIN, .010, .024, .006, strap, 22)

    begin('GirderBoot')
    work = profile([(-.060, .074, .170, .076, 0, -.014), (-.040, .074, .166, .075, 0, -.014), (-.008, .070, .118, .071, 0, -.012),
                    (.022, .064, .074, .068, 0, -.004), (.060, .062, .068, .066), (.110, .064, .068, .068), (.130, .066, .070, .070)])
    form(work, boot, 24)
    torus((0, .130, 0), .068, .072, .016, boot_fold, 0, 24, 8)
    sphere((0, -.036, -.150), (.074, .040, .045), boot_fold, 16, 8)
    for y in (.010, .035, .060, .085):
        tube([surface(work, x, y, -1, .004) for x in (-.032, 0, .032)], [.004] * 3, dark, 6)
    form(profile([(-.062, .078, .175, .079, 0, -.014), (-.054, .077, .173, .078, 0, -.014)]), pouch_canvas, 24)
    form(profile([(-.083, .080, .178, .081, 0, -.014), (-.062, .079, .176, .080, 0, -.014)]), dark, 24)

    begin('GirderPack')
    plate((0, .270, .205), (.290, .330, .140), suit, None, .035)
    plate((0, .190, .280), (.220, .140, .030), fold, None, .012)
    box((0, .262, .297), (.180, .010, .006), dark, .002)
    plate((.100, .320, .300), (.050, .500, .024), level_body, rot('Z', -.12), .006)
    for dy in (-.12, .12):
        plate((.100 - .12 * dy, .320 + dy, .313), (.030, .020, .006), vial, rot('Z', -.12), .002)
    cylinder((-.090, .300, .290), (-.070, .620, .290), .030, .030, blueprint, 16)
    for y, x in [(.299, -.090), (.621, -.070)]:
        cylinder((x, y, .290), (x, y + .004, .290), .026, .026, white, 16)
    shoulder_straps(SHIRT, strap, .012, .165, .022)

    begin('GirderHat')
    gc, gr = (0, .182, .008), (.158, .168, .168)
    shell(gc, gr, painted, lambda t, p: p > .07, .012, 36, 16)
    gy = gc[1] + gr[1] * math.sin(.07)
    gin = (gr[0] * math.cos(.07), gr[2] * math.cos(.07))

    def peak(th, s):
        front = max(0.0, math.cos(th)) ** 2
        reach = .022 + .060 * front
        x = (gin[0] + reach * s) * math.sin(th)
        z = gc[2] - (gin[1] + reach * s) * math.cos(th)
        return (x, gy - .012 * s * front, z)

    sheet(peak, brim, 4, painted, .010)
    meridian(gc, gr, 0, .25, math.pi - .30, 12, .014, painted)
    for s in (-1, 1):
        meridian(gc, gr, s * .42, .30, math.pi - .35, 10, .009, painted)
    torus((0, gy - .002, .008), .150, .160, .006, dark, 0, 28, 6)
    sticker = ellipsoid(gc, tuple(r * 1.01 for r in gr), .55, .50)
    plate(sticker, (.040, .030, .004), white, rot('Y', -.55) @ rot('X', .50), .002)
    for size in ((.024, .008, .003), (.008, .024, .003)):
        plate(sticker, size, sticker_green, rot('Y', -.55) @ rot('X', .50) @ api['Matrix'].Translation((0, 0, -.003)), 0)

    # ---- Ronin: laced lames, kimono collar, shoulder guards, plated skirt, shin splints, banner, kabuto --
    cord = material('ronin_cord', 0xd9a441, 11)
    iron = material('ronin_iron', 0x3a3a42, 6, spec=.45)
    lacquer = material('ronin_lacquer', 0x8e2a2a, 6, spec=.4)
    obi = material('ronin_obi', 0x2f3f6f, 11)
    bamboo = material('ronin_bamboo', 0xb8a26a, 3)
    crest_gold = material('ronin_crest', 0xd9b04a, 6, spec=.6)
    mon = material('ronin_mon', 0x2f3f6f, 11)
    do = profile([(-.020, .178, .124, .122), (.040, .184, .128, .124), (.130, .190, .132, .128), (.250, .208, .150, .132),
                  (.350, .234, .162, .136), (.410, .244, .152, .136), (.455, .226, .132, .126), (.490, .166, .106, .104),
                  (.512, .114, .082, .082)])

    def lame(rows, y0, y1, grow, mat, flare=.008, sides=28):
        a, b = section(rows, y0), section(rows, y1)
        form(profile([(y0, a[1] + grow + flare, a[2] + grow + flare, a[3] + grow + flare),
                      (y1, b[1] + grow, b[2] + grow, b[3] + grow)]), mat, sides)

    begin('RoninDo')
    form(do, suit, 26)
    for k in range(5):
        y0 = -.020 + .062 * k
        lame(do, y0, y0 + .068, .012, painted)
        for x in (-.12, -.06, 0, .06, .12):
            for side in (-1, 1):
                tube([surface(do, x, y0 + .016, side, .030), surface(do, x, y0 + .054, side, .022)], [.004] * 2, cord, 6)
    lame(do, .300, .440, .012, painted, .010)
    for s in (-1, 1):
        tube([surface(do, s * .110, .430, -1, .020), (s * .130, .500, -.060), (s * .130, .505, .060),
              surface(do, s * .110, .430, 1, .020)], [.014] * 4, obi, 8, .6)

    begin('RoninTrim')
    torus((0, .505, 0), .120, .090, .018, trim, 0, 28, 8)
    panel(do, (-.010, .030, .380), (-.115, -.075, .500), trim, .020, .008, 0, 4, 6)
    panel(do, (-.030, .010, .390), (.075, .115, .500), accent_fold, .016, .008, 0, 4, 6)

    begin('RoninSode')
    form(ARM, suit, 20)
    shell((0, -.004, 0), (.092, .064, .095), painted, lambda t, p: p > 0, .010, 28, 10)
    for k in range(3):
        y0 = -.010 - .055 * k
        r0 = .090 + .010 * k
        form(profile([(y0 - .062, r0 + .014, (r0 + .014) * 1.05, (r0 + .014) * 1.05), (y0, r0, r0 * 1.04, r0 * 1.04)]),
             painted, 24)
        for i in range(6):
            a = math.tau * i / 6 + math.tau / 12
            rr = r0 * 1.05 + .010
            tube([(rr * math.sin(a), y0 - .010, -rr * math.cos(a)),
                  ((rr + .010) * math.sin(a), y0 - .050, -(rr + .010) * math.cos(a))], [.004] * 2, cord, 6)

    begin('RoninKusazuri')
    form(PELVIS, pants, 24)
    form(profile([(.010, .184, .122, .123), (.058, .176, .118, .118)]), obi, 28)
    skirt = profile([(-.170, .215, .170, .175), (-.100, .200, .152, .158), (-.030, .188, .134, .138), (.020, .184, .126, .128)])
    for side in (-1, 1):
        for x0, x1 in [(-.205, -.012), (.012, .205)]:
            for k in range(3):
                yb = -.165 + .058 * k
                panel(skirt, (x0, x1, yb), (x0, x1, yb + .070), lacquer, .006 + .006 * (2 - k), .008, .006, 6, 3, side)
            for x in (x0 + .045, x1 - .045):
                tube([surface(skirt, x, y, side, .022) for y in (-.150, -.060, .010)], [.004] * 3, cord, 6)

    begin('RoninSuneate')
    form(SHIN, pants, 22)
    for x in (-.034, 0, .034):
        panel(SHIN, (x - .016, x + .016, -.360), (x - .016, x + .016, -.080), iron, .006, .008, .004, 2, 8)
    band_on(SHIN, -.110, -.098, .009, cord, 22)
    band_on(SHIN, -.340, -.328, .009, cord, 22)
    patch([(-.040, .006, -.070), (.040, .006, -.070), (.050, -.020, -.078), (.040, -.070, -.080), (0, -.085, -.079),
           (-.040, -.070, -.080), (-.050, -.020, -.078)], .016, iron)

    begin('RoninBanner')
    box((.130, .120, .175), (.050, .100, .045), painted, .010)
    box((.130, .400, .175), (.040, .040, .040), painted, .008)
    cylinder((.130, .080, .180), (.130, 1.070, .190), .012, .012, bamboo, 10)
    cylinder((.130, 1.062, .190), (.262, 1.062, .190), .008, .008, bamboo, 8)
    plate((.196, .925, .192), (.120, .260, .006), suit, None, .002)
    for z in (.1875, .1965):
        tube(loop(circle((.196, .945, z), .036, 'z', 20)), [.007] * 21, mon, 6)
        disc((.196, .945, z), (0, 0, 1), .011, .004, mon, 12)
    plate((0, .400, .155), (.220, .030, .010), obi, None, .004)

    begin('RoninKabuto')
    rc, rr = (0, .168, .010), (.162, .168, .170)
    shell(rc, rr, painted, lambda t, p: p > (.20 if abs(t) < .95 else -.02), .012, 32, 14)
    for k in range(10):
        th = -math.pi + math.tau * k / 10
        start = .22 if abs(th) < .95 else .02
        meridian(rc, rr, th, start, 1.40, 6, .005, painted, 1.006)
    torus((0, rc[1] + rr[1], rc[2]), .022, .022, .006, crest_gold, 0, 16, 6)
    top_y = rc[1] + rr[1] * math.sin(-.02)

    def shikoro(k):
        y_top = top_y - .036 * k
        rx0, rz0 = .158 + .013 * k, .166 + .013 * k

        def point(th, s):
            rx, rz = rx0 + .017 * s, rz0 + .017 * s
            return (rx * math.sin(th), y_top - .050 * s, rc[2] - rz * math.cos(th))
        return point

    neck = spaced(.95, math.tau - .95, 22)
    for k in range(3):
        sheet(shikoro(k), neck, 2, painted, .008, False)
        tube([shikoro(k)(th, 1) for th in neck], [.004] * len(neck), cord, 6)
    for s in (-1, 1):
        fold_at = shikoro(0)(s * .95, .4)
        plate(fold_at, (.012, .050, .044), painted, rot('Y', s * .5), .005)

    def visor_peak(th, s):
        bx, by, bz = ellipsoid(rc, rr, th, .20)
        return (bx + math.sin(th) * .045 * s, by - .012 * s, bz - math.cos(th) * .045 * s)

    sheet(visor_peak, spaced(-.95, .95, 12), 2, painted, .008, False)
    for s in (-1, 1):
        tube([(s * .012, .232, -.166), (s * .050, .272, -.186), (s * .085, .340, -.180), (s * .100, .400, -.150)],
             [.012, .012, .009, .004], crest_gold, 8, .4)
    disc((0, .222, -.168), (0, .3, -1), .022, .008, crest_gold, 16)

    # ---- Volt: cropped techwear with neon piping, high collar, light-up sneakers, battery pack, visor --
    neon = material('volt_neon_cyan', 0x3ff0ff, 9)
    neon_pink = material('volt_neon_magenta', 0xff4fd8, 9)
    visor_glass = material('volt_visor', 0xb04fd0, 7, spec=.9)
    midsole = material('volt_midsole', 0xf3f1ea, 0)
    volt = profile([(-.010, .168, .112, .112), (.034, .172, .114, .112), (.120, .176, .118, .115), (.245, .197, .134, .122),
                    (.355, .226, .148, .128), (.414, .240, .140, .130), (.457, .222, .124, .121), (.493, .160, .100, .099),
                    (.512, .110, .080, .079)])

    begin('VoltJacket')
    form(volt, suit, 26)
    tube([surface(volt, x, y, -1, .004) for x, y in [(-.060, -.005), (-.020, .120), (.020, .250), (.060, .380), (.085, .470)]],
         [.006] * 5, dark, 8)
    box(surface(volt, .085, .455, -1, .010), (.014, .028, .008), steel, .003)
    tube([surface(volt, x, .395 - .060 * (abs(x) / .21) ** 2, -1, .005) for x in spaced(-.21, .21, 9)], [.006] * 9, neon, 8)
    for s in (-1, 1):
        tube([surface(volt, s * .175, y, -1, .004) for y in (.020, .120, .220, .320)], [.005] * 4, neon, 6)
    band_on(volt, -.010, .010, .006, fold)
    band_on(volt, .012, .018, .007, neon)
    chest = Vector(surface(volt, -.105, .300, -1, .012))
    box(tuple(chest), (.070, .050, .012), fold, .004)
    for dx in (-.020, 0, .020):
        sphere(tuple(chest + Vector((dx, 0, -.008))), (.006, .006, .003), neon, 8, 6)
    tube([surface(volt, x, y, 1, .006) for x, y in [(-.050, .420), (.020, .310), (-.030, .290), (.050, .160)]],
         [.009] * 4, neon_pink, 8)

    begin('VoltTrim')
    form(profile([(.468, .165, .118, .118), (.500, .140, .104, .104), (.540, .126, .096, .098), (.578, .124, .096, .100)]),
         trim, 26)
    torus((0, .578, .002), .124, .098, .005, neon, 0, 28, 6)

    begin('VoltArmUp')
    form(ARM, suit, 20)
    shell((0, -.004, 0), (.094, .062, .094), fold, lambda t, p: p > .15, .010, 28, 10)
    torus((0, .005, 0), .090, .090, .006, neon, 0, 24, 6)
    band_on(ARM, -.150, -.142, .004, neon, 20)

    begin('VoltArmLow')
    form(FORE, suit, 20)
    band_on(FORE, -.200, -.090, .010, fold, 20)
    for side in (-1, 1):
        plate((0, -.145, side * .070), (.040, .070, .006), neon, None, .002)
    band_on(FORE, -.255, -.248, .006, neon, 20)

    begin('VoltLegUp')
    form(THIGH, pants, 22)
    for s in (-1, 1):
        stripe = []
        for y in spaced(-.400, -.020, 8):
            _, w, _, _, cx, cz = section(THIGH, y)
            stripe.append((s * (w + .003), y, cz))
        tube(stripe, [.006] * 8, neon, 6)
    for s in (-1, 1):
        box((s * .094, -.188, .011), (.027, .129, .095), pants, .010)

    begin('VoltBoot')
    sneaker = profile([(-.058, .072, .170, .074, 0, -.014), (-.040, .072, .166, .073, 0, -.014), (-.008, .068, .115, .069, 0, -.012),
                       (.022, .063, .072, .067, 0, -.004), (.060, .061, .067, .065), (.100, .062, .066, .066), (.125, .064, .068, .068)])
    form(sneaker, boot, 24)
    form(profile([(-.074, .080, .180, .081, 0, -.014), (-.052, .079, .178, .080, 0, -.014)]), midsole, 24)
    form(profile([(-.070, .0815, .1815, .0825, 0, -.014), (-.060, .0815, .1815, .0825, 0, -.014)]), neon, 24)
    form(profile([(-.083, .077, .176, .078, 0, -.014), (-.074, .079, .178, .080, 0, -.014)]), dark, 24)
    plate((0, .105, .070), (.030, .055, .014), neon_pink, None, .004)
    for y in (.010, .035, .060):
        tube([surface(sneaker, x, y, -1, .004) for x in (-.032, 0, .032)], [.004] * 3, white, 6)

    begin('VoltPack')
    plate((0, .280, .195), (.220, .320, .100), painted, None, .030)
    for k in range(3):
        plate((0, .190 + .070 * k, .248), (.140, .040, .010), neon if k < 2 else dark, None, .004)
    for s in (-1, 1):
        tube([(s * .090, .400, .220), (s * .140, .460, .170), (s * .170, .500, .050), (s * .170, .490, -.040)],
             [.010] * 4, black, 8)
        disc((s * .170, .487, -.050), (0, -.2, -1), .013, .010, neon, 12)
    plate((.080, .470, .210), (.012, .080, .050), dark, None, .004)

    begin('VoltVisor')
    vc, vr = (0, .150, .004), (.140, .150, .148)
    shell(vc, vr, visor_glass, lambda t, p: abs(t) < 1.30 and -.10 < p < .27, .008, 40, 20)
    for p in (-.10, .27):
        tube([ellipsoid(vc, tuple(r * 1.01 for r in vr), t, p) for t in spaced(-1.30, 1.30, 13)], [.005] * 13, neon, 6)
    for s in (-1, 1):
        cylinder((s * .128, .135, .004), (s * .165, .135, .004), .040, .038, headgear, 20)
        cylinder((s * .164, .135, .004), (s * .168, .135, .004), .028, .028, neon, 20)
    band = [(-.150, .150, .004)] + [ellipsoid(vc, (.150, .170, .165), t, .30) for t in spaced(-1.70, -math.tau + 1.70, 12)]
    band += [(.150, .150, .004)]
    tube(band, [.010] * len(band), headgear, 8)
