"""Four original costume kits for Fightnight's segmented runtime rig.

Comet (retro space courier), Rivet (junkyard knight), Echo (hoodie and
headphones) and Mirage (desert nomad) are new silhouettes, not palette swaps.
A kit replaces only the classic parts listed in KITS; the head, hands and the
limbs it leaves alone stay shared, so every costume keeps the gameplay pivots,
weapon IK and animation of the classic adventurer.

``build(globals())`` is called by build_assets.py after character_models.
Positions are local to the same Y-up / -Z-forward segment pivots.
"""
import math
from types import SimpleNamespace

import character_models

# Classic part -> costume mesh. 'Headgear' is drawn on the head bone.
KITS = {
    'comet': {'CharTorso': 'CometTorso', 'CharTrim': 'CometTrim', 'CharArmUp': 'CometArmUp',
              'CharBoot': 'CometBoot', 'CharBackpack': 'CometPack', 'Headgear': 'CometHelmet'},
    'rivet': {'CharTorso': 'RivetTorso', 'CharTrim': 'RivetTrim', 'CharArmUp': 'RivetArmUp',
              'CharPelvis': 'RivetPelvis', 'CharLegLow': 'RivetShin', 'CharBackpack': 'RivetPack',
              'Headgear': 'RivetHelm'},
    'echo': {'CharTorso': 'EchoTorso', 'CharTrim': 'EchoTrim', 'CharLegUp': 'EchoLegUp',
             'CharBoot': 'EchoBoot', 'CharBackpack': 'EchoPack', 'Headgear': 'EchoPhones'},
    'mirage': {'CharTorso': 'MirageTorso', 'CharTrim': 'MirageTrim', 'CharArmUp': 'MirageArmUp',
               'CharArmLow': 'MirageArmLow', 'CharBoot': 'MirageBoot', 'CharBackpack': 'MiragePack',
               'Headgear': 'MirageGoggles'},
}

# Menu palettes, identical to Outfit::preset in crates/fn-core/src/game/actor.rs.
# hair is (style, colour); style 0 hides the hair under a closed helmet.
PRESETS = {
    'comet': {'shirt': 0xf1eee6, 'accent': 0x2f5fb8, 'pants': 0xe4e0d8, 'backpack': 0xd9dce2,
              'skin': 0xe8b48a, 'hair': (0, 0x5a3a1e), 'boots': 0xf4f1ea, 'headgear': 0xf1eee6},
    'rivet': {'shirt': 0x7b5236, 'accent': 0xc23b2e, 'pants': 0x4a4d52, 'backpack': 0x5b7a5f,
              'skin': 0xc98f67, 'hair': (0, 0x24252c), 'boots': 0x3c3530, 'headgear': 0x8d9aa4},
    'echo': {'shirt': 0x7b4fd6, 'accent': 0x6a42c0, 'pants': 0x2e3440, 'backpack': 0x22262e,
             'skin': 0x9c6a45, 'hair': (1, 0x1d1d22), 'boots': 0xf1f1ee, 'headgear': 0xf2c94c},
    'mirage': {'shirt': 0x4f7f86, 'accent': 0xc7512f, 'pants': 0x6b5a3a, 'backpack': 0x8a5a33,
               'skin': 0xc98f67, 'hair': (3, 0x302820), 'boots': 0x7a5236, 'headgear': 0x5a3a24},
}

GROUPS = [mesh for kit in KITS.values() for mesh in kit.values()]


def profile(rows):
    """Pad (y, width, front, back[, x, z]) rows to the six columns form() takes."""
    return [tuple(row) + (0.0,) * (6 - len(row)) for row in rows]


def section(rows, y):
    for a, b in zip(rows, rows[1:]):
        if y <= b[0]:
            t = max(0.0, min(1.0, (y - a[0]) / (b[0] - a[0])))
            return [a[i] + (b[i] - a[i]) * t for i in range(6)]
    return list(rows[-1])


def resample(rows, count):
    """Evenly re-slice a profile so a sculpt function has rows to bend."""
    bottom, top = rows[0][0], rows[-1][0]
    return [tuple([y] + section(rows, y)[1:])
            for y in (bottom + (top - bottom) * k / (count - 1) for k in range(count))]


def surface(rows, x, y, side=-1, lift=0.0):
    """The point of a profile's front (side -1) or back (+1) at (x, y), raised by lift."""
    _, width, front, back, cx, cz = section(rows, y)
    u = min(1.0, abs(x - cx) / width)
    return (x, y, cz + side * ((front if side < 0 else back) * math.sqrt(1 - u * u) + lift))


# The classic upper and lower sleeve profiles, for kits that dress them rather than reshape them.
CLASSIC_ARM = profile([(.030, .023, .023, .023), (.021, .054, .055, .054), (.004, .073, .075, .074),
                       (-.035, .081, .080, .076), (-.091, .076, .073, .071), (-.175, .067, .065, .063),
                       (-.243, .055, .056, .055, 0, .002), (-.289, .054, .055, .053, 0, .002)])
CLASSIC_FOREARM = profile([(0, .054, .055, .055), (-.035, .060, .060, .056), (-.090, .064, .059, .056),
                           (-.155, .055, .053, .049), (-.228, .044, .044, .042), (-.271, .040, .041, .040)])


def costume_tools(api):
    """The construction helpers every costume kit shares (this module's and roster_models')."""
    bpy = api['bpy']
    Matrix, Vector = api['Matrix'], api['Vector']
    finish = api['finish_object']
    box, cylinder = api['box'], api['cylinder']
    mesh, form = character_models.sculpt_tools(api)[:2]

    def raw(verts, faces, mat):
        """A surface whose winding is already outward (shells skip normal recalculation)."""
        data = bpy.data.meshes.new('costume_surface')
        data.from_pydata(verts, [], faces)
        data.update()
        obj = bpy.data.objects.new('costume_surface', data)
        bpy.context.collection.objects.link(obj)
        return finish(obj, mat)

    def thicken(obj, thickness):
        solid = obj.modifiers.new('cloth_thickness', 'SOLIDIFY')
        solid.thickness = thickness
        solid.offset = -1
        solid.use_even_offset = True
        return obj

    def ellipsoid(center, radii, theta, phi):
        """theta is the azimuth (0 faces forward, -Z), phi the elevation."""
        return (center[0] + radii[0] * math.cos(phi) * math.sin(theta),
                center[1] + radii[1] * math.sin(phi),
                center[2] - radii[2] * math.cos(phi) * math.cos(theta))

    def shell(center, radii, mat, keep, thickness=.01, columns=32, rows=16):
        """Part of an ellipsoid with real thickness: helmets, pauldrons, greaves."""
        index, verts, faces = {}, [], []

        def vert(i, j):
            phi = -math.pi / 2 + math.pi * j / rows
            key = ('pole', j) if j in (0, rows) else (i % columns, j)
            if key not in index:
                index[key] = len(verts)
                verts.append(ellipsoid(center, radii, -math.pi + math.tau * (i % columns) / columns, phi))
            return index[key]

        for i in range(columns):
            for j in range(rows):
                theta = -math.pi + math.tau * (i + .5) / columns
                phi = -math.pi / 2 + math.pi * (j + .5) / rows
                if keep(theta, phi):
                    face = tuple(dict.fromkeys((vert(i, j), vert(i, j + 1), vert(i + 1, j + 1), vert(i + 1, j))))
                    if len(face) >= 3:
                        faces.append(face)
        return thicken(raw(verts, faces, mat), thickness)

    def panel(rows, bottom, top, mat, lift=.006, thickness=.008, crown=0.0, columns=12, steps=8, side=-1):
        """A garment or armour layer that follows a profile between two horizontal edges.

        bottom and top are (x0, x1, y); crown domes the middle of the panel outward.
        Returns the edge points so rivets and seams can follow the outline.
        """
        (bx0, bx1, by), (tx0, tx1, ty) = bottom, top
        verts = []
        for j in range(steps + 1):
            v = j / steps
            x0, x1, y = bx0 + (tx0 - bx0) * v, bx1 + (tx1 - bx1) * v, by + (ty - by) * v
            for i in range(columns + 1):
                u = i / columns
                bulge = crown * math.sin(math.pi * u) * math.sin(math.pi * v) ** .6
                verts.append(surface(rows, x0 + (x1 - x0) * u, y, side, lift + bulge))
        faces = []
        for j in range(steps):
            for i in range(columns):
                a = j * (columns + 1) + i
                quad = (a, a + columns + 1, a + columns + 2, a + 1)
                faces.append(quad if side < 0 else quad[::-1])
        thicken(raw(verts, faces, mat), thickness)
        return verts, columns + 1

    def torus(center, rx, rz, minor, mat, tilt=0.0, majors=28, minors=8):
        """An elliptical ring; tilt raises the front of the ring and lowers the back."""
        cx, cy, cz = center
        verts, faces = [], []
        for i in range(majors):
            t = math.tau * i / majors
            sx, sz = math.sin(t), -math.cos(t)
            for k in range(minors):
                a = math.tau * k / minors
                verts.append((cx + (rx + minor * math.cos(a)) * sx,
                              cy + tilt * math.cos(t) + minor * math.sin(a),
                              cz + (rz + minor * math.cos(a)) * sz))
        for i in range(majors):
            n = (i + 1) % majors
            for k in range(minors):
                m = (k + 1) % minors
                faces.append((i * minors + k, n * minors + k, n * minors + m, i * minors + m))
        return mesh(verts, faces, mat)

    def plate(pos, size, mat, rotation=None, bevel=.008):
        obj = box((0, 0, 0), size, mat, bevel)
        transform = Matrix.Translation(Vector(pos))
        if rotation is not None:
            transform = transform @ rotation
        obj.matrix_world = api['TO_BLENDER'] @ transform
        return obj

    def disc(center, normal, radius, depth, mat, segments=20):
        n = Vector(normal).normalized() * (depth / 2)
        c = Vector(center)
        return cylinder(tuple(c - n), tuple(c + n), radius, radius, mat, segments)

    def rot(axis, angle):
        return Matrix.Rotation(angle, 4, axis)

    def quilted(period, depth, top):
        """Horizontal padded baffles, fading out above `top`."""
        def sculpt(x, y, z, a):
            fade = max(0.0, 1 - max(0.0, y - top) / .04)
            k = 1 + depth * fade * math.sin(math.pi * (((y + .02) / period) % 1.0)) ** .6
            return x * k, y, z * k
        return sculpt

    def band_on(rows, y0, y1, grow, mat, sides=28):
        """A ring that stands `grow` proud of a profile between two heights."""
        a, b = section(rows, y0), section(rows, y1)
        form(profile([(y0, a[1] + grow, a[2] + grow, a[3] + grow), (y1, b[1] + grow, b[2] + grow, b[3] + grow)]),
             mat, sides)

    return SimpleNamespace(raw=raw, thicken=thicken, ellipsoid=ellipsoid, shell=shell, panel=panel, torus=torus,
                           plate=plate, disc=disc, rot=rot, quilted=quilted, band_on=band_on)


def build(api):
    Matrix, Vector = api['Matrix'], api['Vector']
    begin = api['begin']
    box, cylinder, sphere = api['box'], api['cylinder'], api['sphere']
    material = api['material']
    mesh, form, tube, patch = character_models.sculpt_tools(api)
    tools = costume_tools(api)
    ellipsoid, shell, panel, torus = tools.ellipsoid, tools.shell, tools.panel, tools.torus
    plate, disc, rot, quilted, band_on = tools.plate, tools.disc, tools.rot, tools.quilted, tools.band_on

    suit, trim, pants = api['CLOTH'], api['TRIM'], api['PANTS']
    dark, strap, steel = api['DARK'], api['STRAP'], api['STEEL']
    white, black = api['WHITE'], api['BLACK']
    boot = material('boot_recolor', (.89, .91, .90), 11, True)
    boot_fold = material('boot_fold_shadow', (.72, .74, .74), 11, True)
    fold = material('outfit_woven_shadow', (.69, .75, .73), 11, True)
    headgear = material('headgear_recolor', (.96, .96, .95), 11, True)
    painted = material('painted_metal_recolor', (.96, .96, .96), 6, True, spec=.35)
    classic_arm, classic_forearm = CLASSIC_ARM, CLASSIC_FOREARM

    # ---- Comet: quilted courier suit, flip-up visor helmet, twin-tank jetpack ----------------
    orange = material('comet_orange', 0xf07a2a, 11)
    console = material('comet_console', 0x3b4452, 6, spec=.45)
    cyan = material('comet_light', 0x7fe3ff, 9)
    beacon = material('comet_beacon', 0xff5a4a, 9)
    visor = material('comet_visor', 0x9fd8ff, 7, spec=.9)
    comet_sole = material('comet_sole', 0x59606b, 11)
    comet = profile([(-.020, .170, .118, .116), (.040, .180, .124, .120), (.120, .186, .128, .124),
                     (.240, .204, .141, .130), (.350, .232, .153, .134), (.410, .244, .146, .134),
                     (.455, .226, .128, .124), (.490, .166, .104, .103), (.512, .112, .082, .081)])

    begin('CometTorso')
    form(resample(comet, 27), suit, 28, quilted(.105, .035, .40))
    form(profile([(-.034, .176, .122, .120), (.004, .185, .129, .125)]), dark, 28)
    box((0, .300, -.168), (.130, .085, .040), console, .012)
    for x, light in [(-.036, cyan), (0, beacon), (.036, cyan)]:
        sphere((x, .312, -.189), (.011, .011, .006), light, 12, 8)
    box((0, .282, -.189), (.085, .009, .006), orange, .002)
    for s in (-1, 1):
        tube([surface(comet, s * .118, y, -1, .014) for y in (.02, .10, .18, .26, .34, .40)],
             [.009] * 6, orange, 8)

    begin('CometTrim')
    # A metal helmet seal on a padded collar and a mission emblem above the console.
    torus((0, .502, 0), .128, .108, .026, steel, 0, 28, 10)
    torus((0, .531, 0), .107, .090, .016, trim, 0, 28, 8)
    emblem = Vector(surface(comet, 0, .396, -1, .004))
    disc(emblem, (0, .25, -1), .036, .012, trim)
    disc(emblem + Vector((0, .002, -.007)), (0, .25, -1), .025, .004, white)
    tube([tuple(emblem + Vector(p)) for p in [(-.016, -.012, -.011), (-.004, -.003, -.011), (.009, .008, -.011)]],
         [.002, .004, .007], orange, 8)

    begin('CometArmUp')
    form(resample(classic_arm, 18), suit, 20, quilted(.09, .045, .02))
    form(profile([(-.122, .0915, .088, .086), (-.150, .0885, .085, .083)]), orange, 20)
    shell((0, -.030, 0), (.094, .095, .094), orange, lambda t, p: p > -.25, .01, 28, 12)

    begin('CometBoot')
    moon = profile([(.115, .062, .064, .066), (.088, .073, .077, .078), (.055, .070, .075, .076),
                    (.020, .074, .092, .078, 0, -.006), (-.012, .080, .128, .080, 0, -.014),
                    (-.044, .084, .170, .084, 0, -.016), (-.062, .084, .174, .085, 0, -.016)])
    form(moon, boot, 24)
    # Every sole ends where the classic boot's does (-.083): the rig plants feet by that depth.
    form(profile([(-.056, .088, .180, .089, 0, -.016), (-.083, .090, .184, .090, 0, -.016)]), comet_sole, 24)
    sphere((0, -.036, -.150), (.072, .040, .042), orange, 16, 8)
    torus((0, .100, 0), .071, .073, .017, orange, 0, 24, 8)
    for y in (.038, .006):
        tube([surface(moon, x, y, -1, .004) for x in (-.07, -.035, 0, .035, .07)], [.012] * 5, strap, 8, .4)
        box((.040, y, surface(moon, .040, y, -1, .012)[2]), (.020, .022, .008), steel, .003)

    begin('CometPack')
    box((0, .300, .200), (.200, .260, .100), suit, .030)
    for s in (-1, 1):
        x = s * .088
        cylinder((x, .17, .272), (x, .42, .272), .056, .056, painted, 20)
        sphere((x, .42, .272), (.056, .040, .056), painted, 20, 8)
        sphere((x, .17, .272), (.056, .030, .056), painted, 20, 8)
        for y in (.22, .36):
            torus((x, y, .272), .057, .057, .007, steel, 0, 20, 6)
        cylinder((x, .145, .272), (x, .095, .272), .032, .046, steel, 16)
        cylinder((x, .098, .272), (x, .092, .272), .038, .038, cyan, 16)
        tube([(s * .12, .36, .16), (s * .15, .47, .11), (s * .165, .505, 0),
              (s * .155, .47, -.105), (s * .142, .40, -.135), (s * .136, .335, -.145)],
             [.013] * 6, strap, 8)
        box((s * .136, .330, -.150), (.026, .020, .010), steel, .003)
    box((0, .310, .256), (.052, .120, .020), console, .006)
    sphere((0, .350, .268), (.012, .012, .008), beacon, 10, 6)

    begin('CometHelmet')
    center, radii = (0, .148, .004), (.150, .162, .152)

    def open_face(theta, phi):
        if abs(theta) < .98 and phi < .34:
            return False
        lowest = -.55 - .35 * min(1.0, max(0.0, abs(theta) - 1.7))
        return phi > lowest

    shell(center, radii, headgear, open_face, .012, 36, 18)
    big = tuple(r * 1.055 for r in radii)
    shell(center, big, visor, lambda t, p: abs(t) < 1.02 and .36 < p < .84, .006, 36, 18)
    rim = tuple(r * 1.062 for r in radii)
    tube([ellipsoid(center, rim, t, .36) for t in [-1.02 + 2.04 * k / 8 for k in range(9)]],
         [.007] * 9, steel, 8)
    crest = tuple(r * 1.015 for r in radii)
    arc = [.92 + (math.pi - 1.17) * k / 8 for k in range(9)]
    tube([(0, center[1] + crest[1] * math.sin(p), center[2] - crest[2] * math.cos(p)) for p in arc],
         [.012] * 9, orange, 8)
    for s in (-1, 1):
        cylinder((s * .140, .135, .004), (s * .172, .135, .004), .052, .046, console, 20)
        cylinder((s * .171, .135, .004), (s * .178, .135, .004), .030, .030, orange, 20)
    cylinder((.166, .170, .030), (.190, .340, .070), .006, .004, steel, 8)
    sphere((.190, .345, .070), (.013, .013, .013), beacon, 10, 6)

    # ---- Rivet: riveted scrap armour over a padded gambeson, boiler pack, bucket helm ----------
    plate_metal = material('rivet_plate', 0x9aa5ad, 6, spec=.55)
    rust = material('rivet_rust', 0xb5653b, 6, spec=.3)
    brass = material('rivet_brass', 0xcf9f4a, 6, spec=.5)
    plume = material('rivet_plume', 0xd2452f, 11)
    rivet = profile([(-.010, .166, .112, .112), (.040, .176, .118, .116), (.120, .182, .124, .120),
                     (.240, .200, .137, .125), (.350, .228, .150, .130), (.414, .242, .142, .131),
                     (.457, .225, .126, .122), (.493, .162, .102, .100), (.512, .110, .080, .079)])

    def stud(point, normal=(0, 0, -1), radius=.009):
        n = Vector(normal).normalized()
        sphere(tuple(Vector(point) + n * radius * .3), (radius, radius, radius), brass, 10, 6)

    begin('RivetTorso')
    form(rivet, suit, 24)
    for s in (-1, 1):
        for x in (.07, .14):
            tube([surface(rivet, s * x, y, 1, .002) for y in (.02, .12, .22, .32, .42)], [.003] * 5, fold, 6)
    for y0, y1, grow, metal in [(.040, .118, .017, rust), (.104, .196, .013, plate_metal)]:
        a, b = section(rivet, y0), section(rivet, y1)
        form(profile([(y0, a[1] + grow, a[2] + grow, a[3] + grow), (y1, b[1] + grow, b[2] + grow, b[3] + grow)]),
             metal, 28)
        for x in (-.13, -.065, 0, .065, .13):
            stud(surface(rivet, x, (y0 + y1) / 2, -1, grow + .002))
    edge, width = panel(rivet, (-.150, .150, .195), (-.192, .192, .472), plate_metal, .018, .012, .028, 14, 9)
    for k in range(0, width, 2):
        stud(edge[k])
        stud(edge[-1 - k])
    for j in range(2, 9, 2):
        stud(edge[j * width])
        stud(edge[j * width + width - 1])
    boss = Vector(surface(rivet, 0, .33, -1, .046))
    cylinder(tuple(boss + Vector((0, 0, .010))), tuple(boss + Vector((0, 0, -.010))), .046, .046, brass, 6)
    cylinder(tuple(boss + Vector((0, 0, -.008))), tuple(boss + Vector((0, 0, -.013))), .019, .019, dark, 12)

    begin('RivetTrim')
    # A padded collar in the outfit colour under a two-lame steel gorget.
    torus((0, .486, 0), .156, .118, .030, trim, 0, 28, 10)
    form(profile([(.468, .172, .118, .118), (.500, .150, .106, .106), (.528, .118, .088, .088)]), plate_metal, 24)
    form(profile([(.522, .124, .093, .093), (.552, .104, .080, .080), (.566, .094, .073, .073)]), rust, 24)
    for k in range(8):
        t = math.tau * (k + .5) / 8
        stud((.152 * math.sin(t), .503, -.108 * math.cos(t)), (math.sin(t), .4, -math.cos(t)), .008)

    begin('RivetArmUp')
    form(classic_arm, suit, 20)
    shell((0, -.012, 0), (.112, .098, .112), plate_metal, lambda t, p: p > -.05, .012, 32, 14)
    form(profile([(-.078, .094, .094, .094), (-.014, .109, .109, .109)]), rust, 24)
    for k in range(6):
        t = math.tau * k / 6
        point = ellipsoid((0, -.012, 0), (.112, .098, .112), t, .35)
        stud(point, (math.sin(t), .5, -math.cos(t)), .008)
    sphere((0, .088, 0), (.028, .016, .028), brass, 12, 6)

    begin('RivetPelvis')
    form(profile([(-.125, .164, .103, .104), (-.075, .181, .114, .118), (-.019, .177, .110, .112),
                  (.026, .168, .108, .109), (.058, .163, .106, .106)]), pants, 24)
    # A belt cut from an old tyre, tread blocks and all.
    form(profile([(-.008, .192, .126, .126), (.050, .188, .123, .123)]), dark, 28)
    for k in range(20):
        t = math.tau * (k + .5) / 20
        if abs(math.sin(t)) < .22 and math.cos(t) > 0:
            continue
        plate((.197 * math.sin(t), .021, -.131 * math.cos(t)), (.022, .050, .010), dark,
              rot('Y', math.pi - t), 0)
    plate((0, .021, -.139), (.075, .058, .016), brass, None, .006)
    plate((0, .021, -.148), (.040, .030, .006), dark, None, .002)
    for s in (-1, 1):
        plate((s * .092, -.058, -.128), (.100, .110, .012), plate_metal, rot('Y', s * .38) @ rot('X', .12), .008)
        stud((s * .062, -.012, -.142), (s * .38, 0, -1), .007)
        stud((s * .118, -.012, -.124), (s * .38, 0, -1), .007)

    begin('RivetShin')
    form(profile([(0, .064, .067, .068), (-.067, .071, .074, .077, 0, .002), (-.151, .067, .069, .072, 0, .003),
                  (-.235, .057, .062, .062, 0, .003), (-.337, .049, .053, .052, 0, .002), (-.400, .047, .050, .049)]),
         pants, 22)
    shell((0, -.200, -.004), (.081, .214, .086), plate_metal, lambda t, p: abs(t) < 1.25 and abs(p) < 1.12, .010, 30, 16)
    shell((0, -.004, -.032), (.072, .070, .064), rust, lambda t, p: abs(t) < 1.5, .010, 24, 12)
    for s in (-1, 1):
        for y in (-.07, -.30):
            stud(ellipsoid((0, -.200, -.004), (.081, .214, .086), s * 1.05, math.asin((y + .200) / .214)),
                 (s, 0, -.5), .007)

    begin('RivetPack')
    cylinder((0, .12, .245), (0, .42, .245), .105, .105, painted, 20)
    sphere((0, .42, .245), (.105, .050, .105), painted, 20, 8)
    sphere((0, .12, .245), (.105, .030, .105), painted, 20, 8)
    for y in (.17, .37):
        torus((0, y, .245), .108, .108, .008, steel, 0, 24, 6)
    plate((-.072, .270, .325), (.070, .080, .010), rust, rot('Y', -.73), .004)
    disc((.03, .30, .350), (0, 0, 1), .041, .010, brass)
    disc((.03, .30, .356), (0, 0, 1), .033, .006, white)
    plate((.038, .305, .360), (.004, .028, .003), dark, rot('Z', -.6), 0)
    cylinder((.070, .40, .300), (.085, .66, .310), .022, .022, steel, 12)
    cylinder((.085, .655, .310), (.087, .690, .310), .034, .030, dark, 12)
    cylinder((.105, .24, .245), (.150, .24, .245), .008, .008, steel, 8)
    cylinder((.150, .24, .245), (.150, .19, .245), .012, .012, plume, 8)
    for s in (-1, 1):
        tube([(s * .115, .30, .16), (s * .125, .46, .12), (s * .150, .505, 0), (s * .150, .480, -.090)],
             [.014] * 4, strap, 8)

    begin('RivetHelm')
    helm = profile([(-.010, .124, .150, .128, 0, -.012), (.055, .133, .160, .134, 0, -.012),
                    (.140, .137, .162, .138, 0, -.012), (.215, .133, .154, .135, 0, -.012),
                    (.268, .122, .140, .124, 0, -.012), (.305, .092, .106, .094, 0, -.012),
                    (.330, .046, .052, .047, 0, -.012), (.338, .006, .006, .006, 0, -.012)])
    form(helm, painted, 28)
    form(profile([(-.016, .128, .155, .132, 0, -.012), (.012, .130, .158, .134, 0, -.012)]), steel, 28)
    tube([surface(helm, x, .158, -1, .002) for x in [-.09 + .18 * k / 8 for k in range(9)]],
         [.012] * 9, black, 8, .55)
    tube([surface(helm, 0, y, -1, .008) for y in (.300, .250, .200, .150, .100, .050)], [.014] * 6, steel, 10)
    for s in (-1, 1):
        for x in (.036, .062):
            for y in (.072, .100):
                sphere(surface(helm, s * x, y, -1, .001), (.0075, .0075, .004), black, 8, 6)
        for y in (.03, .12, .21):
            stud(surface(helm, s * .128, y, -1, .001), (s, 0, -.3), .007)
    tube([(0, .330, -.075), (0, .370, -.030), (0, .385, .030), (0, .370, .090), (0, .330, .140), (0, .270, .170)],
         [.010, .026, .032, .030, .022, .006], plume, 10, .38)

    # ---- Echo: oversized hoodie, baggy cargo pants, high-tops, sling bag and headphones -----------
    print_ink = material('echo_print', 0xf7d54a, 0)
    sole_white = material('echo_sole', 0xf3f1ea, 0)
    badge = material('echo_badge', 0xe2483d, 0)
    led = material('echo_led', 0x55f0dc, 9)
    can = material('echo_can', 0x2fb3a8, 6, spec=.5)
    hoodie = profile([(-.070, .188, .126, .124), (-.030, .196, .132, .128), (.060, .199, .135, .130),
                      (.160, .201, .137, .129), (.270, .215, .146, .131), (.360, .236, .150, .133),
                      (.420, .248, .142, .133), (.460, .232, .126, .123), (.495, .170, .104, .102),
                      (.515, .114, .080, .080)])

    begin('EchoTorso')
    form(hoodie, suit, 28)
    form(profile([(-.082, .184, .122, .120), (-.034, .199, .135, .131)]), fold, 28)
    panel(hoodie, (-.125, .125, .020), (-.085, .085, .160), suit, .006, .010, .004, 12, 6)
    for s in (-1, 1):
        tube([surface(hoodie, s * (.125 - .04 * v), .020 + .14 * v, -1, .009) for v in (0, .5, 1)],
             [.003] * 3, fold, 6)
        string = [surface(hoodie, s * .035, y, -1, .008) for y in (.488, .450, .410, .372)]
        tube(string, [.0055] * 4, white, 8)
        cylinder(string[-1], tuple(Vector(string[-1]) + Vector((0, -.022, -.002))), .0075, .0065, dark, 8)
    star = []
    for k in range(10):
        a = math.pi / 2 + k * math.pi / 5
        r = .042 if k % 2 == 0 else .018
        star.append(surface(hoodie, -.100 + r * math.cos(a), .360 + r * math.sin(a), -1, .006))
    patch(star, .006, print_ink)

    begin('EchoTrim')
    # The hood is down: a soft roll round the neck and a fold of fabric on the shoulder blades.
    tube([(-.105, .470, -.075), (-.142, .505, .020), (-.112, .540, .105), (0, .555, .142),
          (.112, .540, .105), (.142, .505, .020), (.105, .470, -.075)],
         [.018, .042, .052, .058, .052, .042, .018], trim, 12)
    sphere((0, .455, .150), (.160, .085, .045), trim, 20, 10)
    sphere((0, .505, .168), (.100, .036, .026), fold, 16, 8)

    begin('EchoLegUp')
    form(profile([(0, .098, .103, .106), (-.050, .112, .112, .114), (-.130, .116, .116, .115),
                  (-.240, .108, .108, .105), (-.340, .096, .097, .095), (-.430, .088, .090, .088)]), pants, 22)
    for s in (-1, 1):
        a = s * .9
        plate((.122 * math.sin(a), -.215, -.122 * math.cos(a)), (.072, .110, .022), pants, rot('Y', math.pi - a), .010)
        plate((.130 * math.sin(a), -.152, -.130 * math.cos(a)), (.078, .030, .014), fold, rot('Y', math.pi - a), .006)
    tube([(-.065, -.368, .082), (0, -.384, .092), (.065, -.368, .082)], [.004, .006, .004], fold, 6)
    tube([(-.080, -.420, -.060), (0, -.432, -.078), (.080, -.420, -.060)], [.004, .006, .004], fold, 6)

    begin('EchoBoot')
    high = profile([(.125, .058, .060, .062), (.095, .064, .068, .068), (.055, .066, .072, .070),
                    (.020, .069, .086, .071, 0, -.006), (-.015, .073, .128, .073, 0, -.014),
                    (-.045, .075, .166, .075, 0, -.016), (-.058, .075, .170, .076, 0, -.016)])
    form(high, boot, 24)
    torus((0, .125, 0), .062, .064, .015, boot_fold, 0, 24, 8)
    form(profile([(-.050, .082, .178, .082, 0, -.016), (-.066, .085, .184, .085, 0, -.016),
                  (-.078, .082, .180, .082, 0, -.016)]), sole_white, 24)
    form(profile([(-.0785, .080, .177, .080, 0, -.016), (-.083, .076, .170, .076, 0, -.016)]), dark, 24)
    sphere((0, -.040, -.150), (.070, .032, .036), sole_white, 16, 8)
    for y in (.070, .045, .020, -.005):
        tube([surface(high, x, y, -1, .003) for x in (-.032, 0, .032)], [.004] * 3, white, 8)
    plate((0, .135, -.058), (.055, .040, .016), boot_fold, rot('X', .25), .006)
    plate((0, .100, .068), (.030, .050, .012), badge, None, .004)
    for s in (-1, 1):
        cylinder((s * .067, .030, .012), (s * .078, .030, .012), .022, .022, badge, 16)

    begin('EchoPack')
    bag = Matrix.Translation(Vector((.030, .270, .182))) @ rot('Z', .45)
    plate((.030, .270, .182), (.250, .140, .085), suit, rot('Z', .45), .035)
    tube([tuple(bag @ Vector((x, .035, .043))) for x in (-.11, 0, .11)], [.004] * 3, dark, 6)
    box(tuple(bag @ Vector((.07, .035, .050))), (.012, .026, .006), steel, .002)

    sling = [(.142, .330, .160), (.165, .470, .100), (.168, .506, 0)]
    sling += [surface(hoodie, x, y, -1, .013) for x, y in [(.145, .450), (.060, .320), (-.050, .200), (-.150, .090)]]
    sling += [(-.207, .030, -.040), (-.172, .070, .120), (-.085, .216, .168)]
    tube(sling, [.011] * len(sling), strap, 8)
    cylinder((.130, .330, .232), (.130, .430, .232), .022, .022, can, 12)
    cylinder((.130, .430, .232), (.130, .452, .232), .018, .016, white, 12)

    begin('EchoPhones')
    band = [(.150 * math.sin(t), .125 + .205 * math.cos(t), .004) for t in [-1.33 + 2.66 * k / 10 for k in range(11)]]
    tube(band, [.012] * 11, headgear, 10)
    tube([(.140 * math.sin(t), .125 + .192 * math.cos(t), .004) for t in [-.7 + 1.4 * k / 6 for k in range(7)]],
         [.010] * 7, dark, 8)
    for s in (-1, 1):
        cylinder((s * .124, .112, .004), (s * .166, .112, .004), .050, .054, headgear, 20)
        cylinder((s * .113, .112, .004), (s * .127, .112, .004), .050, .047, dark, 20)
        cylinder((s * .165, .112, .004), (s * .171, .112, .004), .034, .034, led, 20)
        cylinder((s * .170, .112, .004), (s * .173, .112, .004), .022, .022, dark, 16)
        cylinder((s * .147, .190, .004), (s * .150, .150, .004), .009, .009, steel, 8)

    # ---- Mirage: poncho over a tunic, wrapped scarf, wrapped forearms, satchel and goggles ----------
    sand = material('mirage_poncho', 0xd9b77e, 11)
    stripe_rust = material('mirage_stripe_rust', 0xa9472f, 11)
    stripe_teal = material('mirage_stripe_teal', 0x2f7f7b, 11)
    wrap = material('mirage_wrap', 0xe8dfca, 11)
    leather = material('mirage_leather', 0x7a4a2c, 11)
    amber = material('mirage_lens', 0xffa83a, 7, spec=.9)
    fitting = material('mirage_brass', 0xc99a45, 6, spec=.5)
    tunic = profile([(-.085, .184, .124, .121), (-.020, .172, .114, .113), (.040, .170, .112, .110),
                     (.120, .175, .117, .114), (.245, .193, .131, .119), (.355, .222, .145, .125),
                     (.414, .236, .137, .127), (.457, .219, .121, .118), (.493, .157, .098, .097),
                     (.512, .108, .078, .077)])
    poncho = profile([(.268, .276, .180, .174), (.300, .274, .178, .172), (.360, .266, .172, .166),
                      (.420, .247, .156, .152), (.462, .214, .134, .132), (.500, .168, .110, .110),
                      (.532, .116, .086, .088)])

    begin('MirageTorso')
    form(tunic, suit, 24)
    form(poncho, sand, 28)
    band_on(poncho, .280, .294, .003, stripe_rust)
    band_on(poncho, .302, .311, .003, stripe_teal)
    band_on(poncho, .318, .326, .003, stripe_rust)
    band_on(tunic, .000, .050, .004, leather, 24)
    plate((.120, .012, -.104), (.060, .065, .030), leather, rot('Y', .5), .008)
    box((.123, .028, -.122), (.016, .012, .006), fitting, .002)

    begin('MirageTrim')
    torus((0, .512, .004), .148, .124, .032, trim, 0, 28, 10)
    torus((0, .548, 0), .128, .108, .029, trim, -.008, 28, 10)
    torus((0, .578, -.004), .108, .092, .024, fold, 0, 28, 10)
    left = [surface(poncho, x, y, -1, .008) for x, y in [(.040, .520), (.058, .440), (.066, .360)]]
    right = [surface(poncho, x, y, -1, .008) for x, y in [(.122, .355), (.118, .440), (.106, .520)]]
    patch(left + right, .012, trim, True)
    for x in (.072, .088, .104, .118):
        top = surface(poncho, x, .357, -1, .010)
        tube([top, (x, .335, top[2] - .002), (x, .318, top[2] - .004)], [.004, .004, .002], trim, 6)

    begin('MirageArmUp')
    form(classic_arm, suit, 20)
    drape = profile([(-.032, .020, .020, .020), (-.046, .064, .064, .064), (-.080, .090, .090, .090),
                     (-.130, .097, .097, .097), (-.172, .099, .099, .099)])
    form(drape, sand, 24)
    band_on(drape, -.150, -.156, .002, stripe_teal, 24)
    band_on(drape, -.161, -.170, .002, stripe_rust, 24)

    begin('MirageArmLow')
    form(classic_forearm, suit, 20)
    band_on(classic_forearm, -.045, -.135, .006, leather, 20)
    box((0, -.090, -.068), (.034, .026, .008), fitting, .003)
    helix = []
    for k in range(28):
        f = k / 27
        y = -.140 - .118 * f
        a = math.tau * 2.2 * f
        _, w, front, back, _, _ = section(classic_forearm, y)
        r = (w + front + back) / 3 + .007
        helix.append((r * math.sin(a), y, -r * math.cos(a)))
    tube(helix, [.010] * len(helix), wrap, 6)

    begin('MirageBoot')
    soft = profile([(.130, .057, .059, .060), (.095, .058, .061, .062), (.057, .053, .057, .059),
                    (.024, .060, .066, .066, 0, -.004), (-.008, .066, .110, .066, 0, -.012),
                    (-.041, .069, .162, .070, 0, -.014), (-.065, .069, .166, .071, 0, -.014)])
    form(soft, boot, 24)
    form(profile([(-.060, .073, .170, .075, 0, -.014), (-.083, .074, .171, .075, 0, -.014)]), leather, 24)
    torus((0, .105, 0), .062, .064, .010, wrap, 0, 24, 6)
    torus((0, .076, 0), .060, .063, .010, wrap, -.006, 24, 6)
    torus((0, .047, -.004), .058, .062, .009, wrap, -.010, 24, 6)
    tube([surface(soft, x, -.002, -1, .003) for x in (-.064, -.032, 0, .032, .064)], [.011] * 5, leather, 8, .4)

    begin('MiragePack')
    plate((0, .165, .180), (.240, .170, .090), suit, None, .030)
    plate((0, .215, .228), (.250, .080, .012), leather, None, .004)
    box((0, .186, .236), (.030, .030, .008), fitting, .003)
    cylinder((-.200, .345, .245), (.200, .345, .245), .068, .068, stripe_rust, 20)
    for s in (-1, 1):
        cylinder((s * .201, .345, .245), (s * .206, .345, .245), .056, .056, sand, 20)
        cylinder((s * .120 - .012, .345, .245), (s * .120 + .012, .345, .245), .072, .072, leather, 20)
    cylinder((0, .120, .225), (0, .120, .265), .050, .050, stripe_teal, 20)
    cylinder((0, .170, .245), (0, .188, .245), .010, .010, fitting, 10)

    begin('MirageGoggles')
    torus((0, .198, .006), .124, .117, .011, headgear, .018, 28, 8)
    for s in (-1, 1):
        c = Vector((s * .047, .222, -.118))
        d = Vector((s * .28, .25, -.93)).normalized()
        cylinder(tuple(c), tuple(c + d * .026), .037, .034, leather, 20)
        cylinder(tuple(c + d * .022), tuple(c + d * .030), .037, .037, fitting, 20)
        cylinder(tuple(c + d * .028), tuple(c + d * .033), .029, .029, amber, 20)
    tube([(-.016, .226, -.138), (0, .230, -.141), (.016, .226, -.138)], [.006] * 3, fitting, 8)
