"""Original houses and street furniture for the island's towns.

The houses are shells only: the game lays out their walls, floors and roofs as colliders from the same
measurements (`HOUSES` here, `ModelSpec` in crates/fn-core/src/world/buildings.rs) and furnishes them like
its other houses. Local frame: metres, origin at the ground centre of the footprint, door on +Z.
Tinted parts take the colours the game picks for each placed copy: alpha 255 is the wall (or body)
colour, alpha 128 the roof (or accent) colour.
"""
import math

FLOOR_Y, WALL_T = .28, .28
DOOR_W, DOOR_H = 1.5, 2.35

# Windows are (centre along the wall, width, sill, head) above the floor. The front and back walls run along x
# over the whole width; the sides run along z between them. `door` is the x of the front door.
HOUSES = {
    'MapBungalow': dict(hx=5.0, hz=4.0, wall_h=3.0, door=-1.4, rise=2.8, eaves=.6,
                        front=[(-3.5, 1.2, .95, 2.15), (2.25, 2.6, .8, 2.2)],
                        back=[(-2.5, 1.3, .95, 2.15), (2.5, 1.3, .95, 2.15)],
                        left=[(.6, 1.3, .95, 2.15)], right=[(.8, 1.3, .95, 2.15)]),
    'MapCottage': dict(hx=4.0, hz=3.5, wall_h=3.0, door=0.0, rise=3.0, eaves=.5,
                       front=[(-2.45, 1.2, .95, 2.15), (2.45, 1.2, .95, 2.15)],
                       back=[(-1.8, 1.2, .95, 2.15), (1.8, 1.2, .95, 2.15)],
                       left=[], right=[(0.0, 1.2, .95, 2.15)]),
    'MapDiner': dict(hx=6.0, hz=4.0, wall_h=3.2, door=-3.4, rise=0.0, eaves=0.0,
                     front=[(1.55, 6.9, .9, 2.5)],
                     back=[(-2.5, 1.0, 1.3, 2.3), (2.5, 1.0, 1.3, 2.3)],
                     left=[(0.0, 2.4, .9, 2.5)], right=[(0.0, 2.4, .9, 2.5)]),
}
PROPS = ('MapMailbox', 'MapHydrant', 'MapTrashBin', 'MapDumpster', 'MapPicnicTable', 'MapVending',
         'MapBusStop', 'MapCone', 'MapPortaPotty', 'MapTires', 'MapPropane', 'MapHoop')
GROUPS = tuple(HOUSES) + PROPS
# What the tinted parts look like in map.glb, where nothing picks a colour for them.
PREVIEW_TINT = {255: 0xf2e7c8, 128: 0xc24a3c}


def build(api):
    begin, box, cyl, sphere = api['begin'], api['box'], api['cylinder'], api['sphere']
    material, finish = api['material'], api['finish_object']
    bpy, bmesh, Matrix = api['bpy'], api['bmesh'], api['Matrix']

    def solid(verts, faces, mat):
        mesh = bpy.data.meshes.new('map_part')
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new('map_part', mesh)
        bpy.context.collection.objects.link(obj)
        return finish(obj, mat, smooth=False)

    def quads(rects, y, mat):
        """Upward-facing rectangles (x0, z0, x1, z1) at height y, for floors only ever seen from above."""
        verts, faces = [], []
        for x0, z0, x1, z1 in rects:
            i = len(verts)
            verts += [(x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0)]
            faces.append((i, i + 1, i + 2, i + 3))
        mesh = bpy.data.meshes.new('map_floor')
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        obj = bpy.data.objects.new('map_floor', mesh)
        bpy.context.collection.objects.link(obj)
        return finish(obj, mat, smooth=False)

    def block(lo, hi, mat):
        """An axis-aligned box from its low corner to its high corner."""
        return box(tuple((lo[i] + hi[i]) / 2 for i in range(3)), tuple(hi[i] - lo[i] for i in range(3)), mat, 0)

    def turned(pos, size, mat, rotation):
        bpy.ops.mesh.primitive_cube_add(size=1)
        obj = bpy.context.object
        obj.data.transform(Matrix.Diagonal((*size, 1)))
        return finish(obj, mat, pos, rotation, smooth=False)

    def prism(axis, a0, a1, poly, mat):
        """A convex outline extruded along an axis: `poly` is (z, y) along x, (x, y) along z, (x, z) along y."""
        def at(a, p):
            return {'x': (a, p[1], p[0]), 'z': (p[0], p[1], a), 'y': (p[0], a, p[1])}[axis]
        n = len(poly)
        verts = [at(a0, p) for p in poly] + [at(a1, p) for p in poly]
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        return solid(verts, faces, mat)

    def ring(pos, major, minor, mat, axis='y', segments=16, sides=6):
        bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=segments, minor_segments=sides)
        rotation = {'y': Matrix.Rotation(math.pi / 2, 4, 'X'), 'z': Matrix.Identity(4), 'x': Matrix.Rotation(math.pi / 2, 4, 'Y')}[axis]
        return finish(bpy.context.object, mat, pos, rotation)

    def shingles(axis, a0, a1, top, rise, ridge, eave, rows, mats):
        """Courses of shingles on both slopes of a gable whose ridge runs along `axis` (x or z) at `ridge` across it:
        wedges thick at their lower edge, so that every course casts a step."""
        length = math.hypot(eave, rise)
        for side in (-1, 1):
            n = (side * rise / length, eave / length)
            for i in range(rows):
                t0, t1 = i / rows, (i + 1) / rows
                p0 = (ridge + side * eave * (1 - t0), top + rise * t0)
                p1 = (ridge + side * eave * (1 - t1), top + rise * t1)
                poly = [p0, p1, (p1[0] + n[0] * .012, p1[1] + n[1] * .012), (p0[0] + n[0] * .055, p0[1] + n[1] * .055)]
                prism(axis, a0, a1, poly, mats[i % len(mats)])

    def wall_rects(length, height, openings):
        rects, cur = [], 0.0
        for u0, u1, v0, v1 in sorted(openings):
            if u0 > cur + 1e-4:
                rects.append((cur, u0, 0, height))
            if v0 > 1e-4:
                rects.append((u0, u1, 0, v0))
            if v1 < height - 1e-4:
                rects.append((u0, u1, v1, height))
            cur = u1
        if cur < length - 1e-4:
            rects.append((cur, length, 0, height))
        return rects

    def walls(spec, mat):
        """The four walls of a house, cut round its door and windows as the game cuts its colliders.
        Returns the openings as (wall, centre, width, sill, head, outward sign, is the door)."""
        hx, hz, h = spec['hx'], spec['hz'], spec['wall_h']
        lines = [('front', True, -hx, hx, hz - WALL_T / 2, 1), ('back', True, -hx, hx, -hz + WALL_T / 2, -1),
                 ('left', False, -hz + WALL_T, hz - WALL_T, -hx + WALL_T / 2, -1), ('right', False, -hz + WALL_T, hz - WALL_T, hx - WALL_T / 2, 1)]
        found = []
        for name, along_x, a0, a1, c, out in lines:
            ops = [(at - w / 2 - a0, at + w / 2 - a0, v0, v1) for at, w, v0, v1 in spec[name]]
            found += [(name, at, w, v0, v1, out, False) for at, w, v0, v1 in spec[name]]
            if name == 'front':
                d = spec['door']
                ops.append((d - DOOR_W / 2 - a0, d + DOOR_W / 2 - a0, 0, DOOR_H))
                found.append((name, d, DOOR_W, 0, DOOR_H, out, True))
            for u0, u1, v0, v1 in wall_rects(a1 - a0, h, ops):
                if along_x:
                    block((a0 + u0, FLOOR_Y + v0, c - WALL_T / 2), (a0 + u1, FLOOR_Y + v1, c + WALL_T / 2), mat)
                else:
                    block((c - WALL_T / 2, FLOOR_Y + v0, a0 + u0), (c + WALL_T / 2, FLOOR_Y + v1, a0 + u1), mat)
        return found

    def frame(spec, opening, trim, glass, shutter=None, mullions=1):
        """Jambs and head, and for a window a sill, glass and glazing bars. The faces lining the opening stand 2 mm into it."""
        name, at, w, v0, v1, out, door = opening
        along_x = name in ('front', 'back')
        c = (spec['hz'] if along_x else spec['hx']) - WALL_T / 2
        c *= out
        t = WALL_T / 2 + .05

        def piece(u0, u1, y0, y1, d0, d1, mat):
            if along_x:
                block((u0, y0, c + d0), (u1, y1, c + d1), mat)
            else:
                block((c + d0, y0, u0), (c + d1, y1, u1), mat)
        y0, y1 = FLOOR_Y + v0, FLOOR_Y + v1
        u0, u1 = at - w / 2, at + w / 2
        piece(u0 - .1, u0 + .002, y0, y1 + .12, -t, t, trim)
        piece(u1 - .002, u1 + .1, y0, y1 + .12, -t, t, trim)
        piece(u0 - .1, u1 + .1, y1 - .002, y1 + .12, -t, t, trim)
        if door:
            return
        piece(u0 - .14, u1 + .14, y0 - .1, y0 + .002, *((-t, t + .1) if out > 0 else (-t - .1, t)), trim)
        piece(u0 - .04, u1 + .04, y0 - .04, y1 + .04, -.01, .01, glass)
        for k in range(1, mullions + 1):
            u = u0 + w * k / (mullions + 1)
            piece(u - .03, u + .03, y0 - .02, y1 + .02, -.025, .025, trim)
        piece(u0 - .02, u1 + .02, (y0 + y1) / 2 - .03, (y0 + y1) / 2 + .03, -.025, .025, trim)
        if shutter is not None:
            sw = min(.55, w * .42)
            d = (t, t + .05) if out > 0 else (-t - .05, -t)
            for a, b in ((u0 - .1 - sw, u0 - .1), (u1 + .1, u1 + .1 + sw)):
                piece(a, b, y0, y1, *d, shutter)

    def gable(spec, roof_mats, under, wall, trim, top):
        """A gable roof with its ridge along x: shingled, with fascia, rake boards, gable ends, vents and gutters.
        The top of each slope is the plane of the game's roof colliders."""
        hx, hz, rise, ov = spec['hx'], spec['hz'], spec['rise'], spec['eaves']
        el, ew = hx + ov, hz + ov
        for side in (-1, 1):
            prism('x', -el, el, [(side * ew, top), (0, top + rise), (0, top + rise - .16), (side * ew, top - .16)], under)
        shingles('x', -el, el, top, rise, 0, ew, 6, roof_mats)
        block((-el - .06, top + rise - .07, -.16), (el + .06, top + rise + .1, .16), roof_mats[0])
        for s in (-1, 1):
            block((-el, top - .2, min(s * (ew + .03), s * (ew - .07))), (el, top + .03, max(s * (ew + .03), s * (ew - .07))), trim)
            cyl((-el, top - .05, s * (ew + .1)), (el, top - .05, s * (ew + .1)), .07, .07, gutter, 8)
        y_wall = top + rise * (ov / ew)
        ang = math.atan2(rise, ew)
        run = math.hypot(ew, rise)
        for s in (-1, 1):
            poly = [(-hz, top), (hz, top), (hz, y_wall - .14), (0, top + rise - .18), (-hz, y_wall - .14)]
            prism('x', min(s * (hx - WALL_T), s * hx), max(s * (hx - WALL_T), s * hx), poly, wall)
            cyl((s * (hx - .02), top + rise * .45, 0), (s * (hx + .05), top + rise * .45, 0), .3, .3, trim, 14)
            for t in (-1, 1):
                turned((s * (el + .02), top + rise / 2 + .05, t * ew / 2), (.07, .2, run + .1), trim, Matrix.Rotation(t * ang, 4, 'X'))

    def downspout(x, z, top, dz):
        cyl((x, top - .05, z), (x, .14, z), .05, .05, gutter, 6)
        cyl((x, .14, z), (x, .04, z + dz), .05, .05, gutter, 6)

    def strips(x0, x1, z0, z1, width, y, mats):
        """Floor boards (or tiles in one direction): strips along z, `width` wide, alternating materials."""
        rows = [[], []]
        k, x = 0, x0
        while x < x1 - .05:
            rows[k % 2].append((x, z0, min(x + width, x1), z1))
            k, x = k + 1, x + width
        for r, mat in zip(rows, mats):
            quads(r, y, mat)

    def checker(x0, x1, z0, z1, size, y, mats):
        rows = [[], []]
        i, x = 0, x0
        while x < x1 - .05:
            j, z = 0, z0
            while z < z1 - .05:
                rows[(i + j) % 2].append((x, z, min(x + size, x1), min(z + size, z1)))
                j, z = j + 1, z + size
            i, x = i + 1, x + size
        for r, mat in zip(rows, mats):
            quads(r, y, mat)

    def door_leaf(x, hz, mat, knob):
        """The front door, opened a quarter turn into the room, hinged on its jamb nearer the corner."""
        side = 1 if x <= 0 else -1
        hinge = x - side * DOOR_W / 2
        z = hz - WALL_T - .03
        block((min(hinge, hinge + side * .05), FLOOR_Y + .02, z - DOOR_W + .1), (max(hinge, hinge + side * .05), FLOOR_Y + DOOR_H - .04, z), mat)
        sphere((hinge + side * .09, FLOOR_Y + 1.05, z - DOOR_W + .25), (.035, .035, .035), knob, 8, 5)

    def flowers(x0, x1, y, z, box_mat):
        """A window box on the front wall (+Z) with shrubs and blooms."""
        block((x0, y, z), (x1, y + .22, z + .26), box_mat)
        block((x0 + .04, y + .22, z + .04), (x1 - .04, y + .24, z + .22), soil)
        n = max(3, int((x1 - x0) / .45))
        for i in range(n):
            x = x0 + .16 + i * (x1 - x0 - .32) / (n - 1)
            sphere((x, y + .3, z + .13), (.15, .12, .11), leaf, 8, 5)
            sphere((x + .04, y + .39, z + .17), (.06, .06, .06), blooms[i % len(blooms)], 6, 4)

    def rail(x0, x1, z0, z1, mat):
        """A porch railing from (x0, z0) to (x1, z1) on the deck: top and bottom rails with balusters."""
        along_x = abs(x1 - x0) > abs(z1 - z0)
        for y0, y1 in ((FLOOR_Y + .1, FLOOR_Y + .16), (FLOOR_Y + .82, FLOOR_Y + .9)):
            if along_x:
                block((x0, y0, z0 - .04), (x1, y1, z0 + .04), mat)
            else:
                block((x0 - .04, y0, z0), (x0 + .04, y1, z1), mat)
        n = int(abs((x1 - x0) if along_x else (z1 - z0)) / .3)
        for k in range(1, n):
            u = k / n
            x, z = x0 + (x1 - x0) * u, z0 + (z1 - z0) * u
            block((x - .025, FLOOR_Y + .16, z - .025), (x + .025, FLOOR_Y + .82, z + .025), mat)

    # shared palette: white parts take the colours the game picks for each copy
    walls_tint = material('map_wall_tint', 0xffffff, 13, True, .1)
    walls_shade = material('map_wall_tint_shade', 0xe2e2e2, 13, True, .1)
    roof_a = material('map_roof_tint', 0xffffff, 5, 128, .15)
    roof_b = material('map_roof_tint_shade', 0xd5d5d5, 5, 128, .15)
    accent = material('map_accent_tint', 0xffffff, 0, 128, .2)
    trim = material('map_trim_white', 0xf7f4ea, 0, False, .2)
    under = material('map_roof_underside', 0xe8e1d2, 13)
    stone = material('map_foundation_stone', 0x9d9b95, 12)
    boards = (material('map_floor_boards', 0xb98b56, 3), material('map_floor_boards_dark', 0xa77b4a, 3))
    glass = material('map_window_glass', 0x9fd3e8, 7, False, .9)
    gutter = material('map_gutter_metal', 0x9aa0a8, 6, False, .5)
    door_wood = material('map_door_wood', 0x8c5a35, 3)
    brass = material('map_brass_knob', 0xd9b14a, 6, False, .6)
    brick = material('map_chimney_brick', 0xa8553f, 4)
    cap = material('map_chimney_cap', 0x5c5c60, 12)
    deck = material('map_porch_deck', 0xa88556, 3)
    soil = material('map_soil', 0x4a3524)
    leaf = material('map_flower_leaves', 0x4c9a3a, 1)
    blooms = [material('map_bloom_' + str(i), c) for i, c in enumerate((0xff6f91, 0xffd23f, 0xfdfbf0, 0xff8a3d))]
    lamp = material('map_porch_lamp', 0xfff0b8, 9)
    dark = material('map_dark_metal', 0x2e3138, 6, False, .35)
    doormat = material('map_door_mat', 0x7b5a3a, 11)

    # ---------------------------------------------------------------- bungalow
    spec = HOUSES['MapBungalow']
    begin('MapBungalow')
    hx, hz, top = spec['hx'], spec['hz'], FLOOR_Y + spec['wall_h']
    door = spec['door']
    block((-hx - .1, -1.6, -hz - .1), (hx + .1, FLOOR_Y, hz + .1), stone)
    strips(-hx + WALL_T, hx - WALL_T, -hz + WALL_T, hz - WALL_T, .9, FLOOR_Y + .004, boards)
    block((-hx + .05, top - .2, -hz + .05), (hx - .05, top, hz - .05), under)
    shutters = material('map_shutter_green', 0x3e6e42)
    for opening in walls(spec, walls_tint):
        small_front = opening[0] == 'front' and not opening[6] and opening[2] < 2
        frame(spec, opening, trim, glass, shutters if small_front else None, 2 if opening[2] > 2 else 1)
    for sx in (-1, 1):
        for sz in (-1, 1):
            block((sx * hx - .17, FLOOR_Y, sz * hz - .17), (sx * hx + .17, top, sz * hz + .17), trim)
    # frieze boards under the eaves
    block((-hx - .04, top - .32, hz), (hx + .04, top - .2, hz + .04), trim)
    block((-hx - .04, top - .32, -hz - .04), (hx + .04, top - .2, -hz), trim)
    for s in (-1, 1):
        block((min(s * hx, s * (hx + .04)), top - .32, -hz), (max(s * hx, s * (hx + .04)), top - .2, hz), trim)
    gable(spec, (roof_a, roof_b), under, walls_tint, trim, top)
    downspout(hx - .4, hz + .7, top, .25)
    downspout(-hx + .4, -hz - .7, top, -.12)
    # chimney through the back slope
    block((2.6, top - .3, -1.9), (3.4, 6.0, -1.1), brick)
    block((2.5, 6.0, -2.0), (3.5, 6.12, -1.0), cap)
    cyl((3.0, 6.12, -1.5), (3.0, 6.3, -1.5), .14, .14, dark, 8)
    # front porch: a deck, two posts, railings either side of the steps and a little gable of its own
    px0, px1, pz = door - 2.5, door + 2.5, hz + 2.2
    block((px0, -1.0, hz + .1), (px1, FLOOR_Y, pz), deck)
    strips(px0 + .03, px1 - .03, hz + .05, pz - .03, .25, FLOOR_Y + .004, boards)
    for x in (px0 + .15, px1 - .15):
        block((x - .11, FLOOR_Y, pz - .26), (x + .11, 2.78, pz - .04), trim)
        block((x - .16, FLOOR_Y, pz - .31), (x + .16, FLOOR_Y + .3, pz + .01), trim)
    rail(px0 + .26, door - 1.0, pz - .15, pz - .15, trim)
    rail(door + 1.0, px1 - .26, pz - .15, pz - .15, trim)
    rail(px0 + .06, px0 + .06, hz + .1, pz - .3, trim)
    rail(px1 - .06, px1 - .06, hz + .1, pz - .3, trim)
    eave, prise, phalf = 2.78, .75, 2.7
    for side in (-1, 1):
        prism('z', hz, pz + .25, [(door + side * phalf, eave), (door, eave + prise), (door, eave + prise - .14), (door + side * phalf, eave - .14)], under)
    shingles('z', hz, pz + .27, eave, prise, door, phalf, 3, (roof_a, roof_b))
    prism('z', pz - .05, pz + .05, [(door - 2.55, eave), (door + 2.55, eave), (door, eave + .66)], walls_shade)
    block((door - 2.75, eave - .22, pz - .3), (door + 2.75, eave, pz + .02), trim)
    block((door - .12, eave + prise - .07, hz), (door + .12, eave + prise + .08, pz + .3), roof_a)
    cyl((door, eave + .3, pz + .05), (door, eave + .3, pz + .09), .17, .17, trim, 12)
    # porch lamp, house number, door, mat and a window box under the picture window
    block((door + 1.0, 2.05, hz), (door + 1.16, 2.28, hz + .1), dark)
    sphere((door + 1.08, 2.1, hz + .14), (.08, .1, .08), lamp, 8, 5)
    block((door - .2, 2.82, hz), (door + .2, 2.98, hz + .03), brass)
    door_leaf(door, hz, door_wood, brass)
    block((door - .55, FLOOR_Y + .012, hz + .2), (door + .55, FLOOR_Y + .03, hz + .8), doormat)
    at, w, v0, _ = spec['front'][1]
    flowers(at - w / 2 - .05, at + w / 2 + .05, FLOOR_Y + v0 - .36, hz, trim)
    # an air conditioner beside the right wall
    block((hx + .05, 0, -2.6), (hx + .7, .75, -1.6), material('map_ac_unit', 0xd9dcd8, 6, False, .4))
    cyl((hx + .7, .38, -2.1), (hx + .74, .38, -2.1), .3, .3, dark, 12)

    # ---------------------------------------------------------------- cottage
    spec = HOUSES['MapCottage']
    begin('MapCottage')
    hx, hz, top = spec['hx'], spec['hz'], FLOOR_Y + spec['wall_h']
    rise, ov = spec['rise'], spec['eaves']
    timber = material('map_cottage_timber', 0x6e4a2c, 3)
    fieldstone = material('map_fieldstone', 0xa49e92, 12)
    fieldstone_dark = material('map_fieldstone_dark', 0x8a857b, 12)
    block((-hx - .1, -1.6, -hz - .1), (hx + .1, FLOOR_Y, hz + .1), fieldstone)
    strips(-hx + WALL_T, hx - WALL_T, -hz + WALL_T, hz - WALL_T, .7, FLOOR_Y + .004, boards)
    block((-hx + .05, top - .2, -hz + .05), (hx - .05, top, hz - .05), under)
    shutters = material('map_shutter_blue', 0x2f4f7f)
    for opening in walls(spec, walls_tint):
        frame(spec, opening, timber, glass, shutters if opening[0] == 'front' and not opening[6] else None)
    for sx in (-1, 1):
        for sz in (-1, 1):
            block((sx * hx - .16, FLOOR_Y, sz * hz - .16), (sx * hx + .16, top, sz * hz + .16), timber)
    # half-timbering: a rail all round above the heads of the door and windows
    y0, y1 = FLOOR_Y + 2.5, FLOOR_Y + 2.62
    block((-hx - .03, y0, hz - .02), (hx + .03, y1, hz + .03), timber)
    block((-hx - .03, y0, -hz - .03), (hx + .03, y1, -hz + .02), timber)
    for s in (-1, 1):
        block((s * hx - .03, y0, -hz), (s * hx + .03, y1, hz), timber)
    gable(spec, (roof_a, roof_b), under, walls_tint, timber, top)
    downspout(hx - .4, hz + .6, top, .25)
    # a dormer over the door
    ez = hz + ov
    dz0, dz1 = .6, 2.1
    block((-.95, top + rise * (1 - dz1 / ez) - .3, dz0), (.95, 5.35, dz1), walls_tint)
    block((-.45, 4.72, dz1 - .02), (.45, 5.22, dz1 + .01), glass)
    for x0, x1, y0, y1 in ((-.55, -.45, 4.62, 5.3), (.45, .55, 4.62, 5.3), (-.55, .55, 4.62, 4.72), (-.55, .55, 5.22, 5.3), (-.03, .03, 4.72, 5.22)):
        block((x0, y0, dz1 - .03), (x1, y1, dz1 + .05), timber)
    for side in (-1, 1):
        prism('z', dz0 - .2, dz1 + .3, [(side * 1.25, 5.35), (0, 5.95), (0, 5.82), (side * 1.25, 5.22)], roof_a)
    prism('z', dz1, dz1 + .02, [(-.95, 5.35), (.95, 5.35), (0, 5.82)], walls_shade)
    block((-.1, 5.82, dz0 - .2), (.1, 5.98, dz1 + .32), timber)
    # a fieldstone chimney up the left gable end
    block((-hx - .8, -.3, -.65), (-hx - .02, 2.2, .65), fieldstone)
    prism('z', -.65, .65, [(-hx - .8, 2.2), (-hx - .02, 2.2), (-hx - .02, 2.75), (-hx - .7, 2.75)], fieldstone)
    block((-hx - .7, 2.75, -.45), (-hx - .02, 7.0, .45), fieldstone)
    for y in (1.1, 3.5, 5.0, 6.2):
        wide = y < 2.2
        block((-hx - (.82 if wide else .72), y, -.67 if wide else -.47), (-hx - .02, y + .12, .67 if wide else .47), fieldstone_dark)
    block((-hx - .8, 7.0, -.55), (-hx + .08, 7.14, .55), cap)
    for z in (-.18, .18):
        cyl((-hx - .36, 7.14, z), (-hx - .36, 7.32, z), .09, .09, dark, 8)
    # a round window in the right gable
    cyl((hx - .02, top + 1.35, 0), (hx + .03, top + 1.35, 0), .36, .36, glass, 16)
    ring((hx + .04, top + 1.35, 0), .38, .06, timber, 'x', 16, 5)
    # stoop, a hood on brackets over the door, a lantern and window boxes
    block((-1.1, -1.0, hz), (1.1, .14, hz + 1.0), fieldstone)
    for side in (-1, 1):
        prism('z', hz, hz + .85, [(side * 1.05, 2.78), (0, 3.18), (0, 3.06), (side * 1.05, 2.66)], roof_a)
        cyl((side * .9, 2.15, hz + .02), (side * .9, 2.7, hz + .62), .045, .045, timber, 4)
    prism('z', hz + .7, hz + .78, [(-.95, 2.7), (.95, 2.7), (0, 3.05)], walls_shade)
    block((1.0, 1.75, hz), (1.12, 2.0, hz + .1), dark)
    sphere((1.06, 1.82, hz + .16), (.07, .09, .07), lamp, 8, 5)
    door_leaf(spec['door'], hz, material('map_door_red', 0xb5463a, 3), brass)
    for at, w, v0, _ in spec['front']:
        flowers(at - w / 2 - .05, at + w / 2 + .05, FLOOR_Y + v0 - .36, hz, timber)

    # ---------------------------------------------------------------- diner
    spec = HOUSES['MapDiner']
    begin('MapDiner')
    hx, hz, top = spec['hx'], spec['hz'], FLOOR_Y + spec['wall_h']
    d = spec['door']
    chrome = material('map_chrome', 0xd8dde2, 6, False, .8)
    tiles = (material('map_tile_white', 0xf2f0ea), material('map_tile_black', 0x2b2d33))
    vinyl = material('map_booth_vinyl', 0xc8463e, 11, False, .3)
    formica = material('map_counter_top', 0xe9e2cf, 0, False, .4)
    neon = material('map_neon_tube', 0xff5fa2, 9)
    neon_blue = material('map_neon_tube_blue', 0x5fd8ff, 9)
    block((-hx - .1, -1.6, -hz - .1), (hx + .1, FLOOR_Y, hz + .1), stone)
    checker(-hx + WALL_T, hx - WALL_T, -hz + WALL_T, hz - WALL_T, .8, FLOOR_Y + .004, tiles)
    for opening in walls(spec, walls_tint):
        frame(spec, opening, chrome, glass, mullions=3 if opening[2] > 5 else 1 if opening[2] > 2 else 0)
    for sx in (-1, 1):
        for sz in (-1, 1):
            cyl((sx * hx, FLOOR_Y, sz * hz), (sx * hx, top + .6, sz * hz), .26, .26, chrome, 12)
    # an accent skirt and chrome bands round the walls (both broken by the door), then the flat roof and its parapet
    for y0, y1, mat, out in ((FLOOR_Y, FLOOR_Y + .55, accent, .04), (FLOOR_Y + .6, FLOOR_Y + .7, chrome, .06), (top - .25, top - .15, chrome, .06)):
        if y0 < FLOOR_Y + DOOR_H:
            block((-hx - out, y0, hz - .02), (d - .85, y1, hz + out), mat)
            block((d + .85, y0, hz - .02), (hx + out, y1, hz + out), mat)
        else:
            block((-hx - out, y0, hz - .02), (hx + out, y1, hz + out), mat)
        block((-hx - out, y0, -hz - out), (hx + out, y1, -hz + .02), mat)
        block((-hx - out, y0, -hz), (-hx + .02, y1, hz), mat)
        block((hx - .02, y0, -hz), (hx + out, y1, hz), mat)
    block((-hx - .15, top - .2, -hz - .15), (hx + .15, top + .12, hz + .15), under)
    for lo, hi in (((-hx - .15, top + .12, hz - .05), (hx + .15, top + .6, hz + .15)), ((-hx - .15, top + .12, -hz - .15), (hx + .15, top + .6, -hz + .05)),
                   ((-hx - .15, top + .12, -hz + .05), (-hx + .05, top + .6, hz - .05)), ((hx - .05, top + .12, -hz + .05), (hx + .15, top + .6, hz - .05))):
        block(lo, hi, walls_shade)
    for lo, hi in (((-hx - .2, top + .6, hz - .1), (hx + .2, top + .68, hz + .2)), ((-hx - .2, top + .6, -hz - .2), (hx + .2, top + .68, -hz + .1)),
                   ((-hx - .2, top + .6, -hz + .1), (-hx + .1, top + .68, hz - .1)), ((hx - .1, top + .6, -hz + .1), (hx + .2, top + .68, hz - .1))):
        block(lo, hi, accent)
    # on the roof: an air handler, a vent and the sign with a neon cup of coffee
    block((2.0, top + .12, -2.6), (3.6, top + 1.0, -1.2), material('map_air_handler', 0xbfc4c6, 6, False, .4))
    cyl((-3.0, top + .12, -2.0), (-3.0, top + .9, -2.0), .25, .25, chrome, 10)
    cyl((-3.0, top + .9, -2.0), (-3.0, top + 1.0, -2.0), .38, .38, chrome, 10)
    for x in (-1.6, 1.6):
        block((x - .08, top + .12, 3.12), (x + .08, top + 1.0, 3.28), dark)
    block((-2.3, top + .9, 3.1), (2.3, top + 2.5, 3.3), accent)
    block((-2.2, top + 1.0, 3.3), (2.2, top + 2.4, 3.32), material('map_sign_face', 0x23283a))
    ring((-.35, top + 1.62, 3.36), .36, .045, neon, 'z', 20, 5)
    ring((.17, top + 1.66, 3.36), .16, .04, neon, 'z', 14, 5)
    cyl((-.85, top + 1.24, 3.36), (.15, top + 1.24, 3.36), .04, .04, neon, 6)
    for x in (-.55, -.35, -.15):
        cyl((x, top + 2.05, 3.36), (x + .08, top + 2.3, 3.36), .03, .03, neon_blue, 5)
    for x, y in ((-1.6, 2.0), (1.15, 1.95), (1.6, 1.35), (-1.7, 1.3)):
        sphere((x, top + y, 3.36), (.09, .09, .03), neon_blue if x > 0 else neon, 6, 4)
    # a striped awning over the door, the door and the stoop
    for k in range(6):
        x0 = d - 1.2 + k * .4
        prism('x', x0, x0 + .4, [(hz + .02, 2.95), (hz + 1.05, 2.62), (hz + 1.05, 2.5), (hz + .02, 2.88)], accent if k % 2 == 0 else trim)
    block((d - 1.2, -1.0, hz), (d + 1.2, .14, hz + 1.0), stone)
    door_leaf(d, hz, chrome, dark)
    # inside: a counter with stools, a low cabinet, the grill under its hood, booths along the window band
    block((-5.0, FLOOR_Y, -2.5), (1.9, FLOOR_Y + .98, -1.8), accent)
    block((-5.05, FLOOR_Y + .98, -2.55), (1.95, FLOOR_Y + 1.05, -1.72), formica)
    block((-5.0, FLOOR_Y + .9, -1.75), (1.9, FLOOR_Y + .94, -1.72), chrome)
    for x in (-4.3, -3.2, -2.1, -1.0, .1, 1.2):
        cyl((x, FLOOR_Y, -1.3), (x, FLOOR_Y + .62, -1.3), .05, .05, chrome, 8)
        cyl((x, FLOOR_Y + .62, -1.3), (x, FLOOR_Y + .74, -1.3), .2, .2, vinyl, 12)
    block((-5.0, FLOOR_Y, -hz + WALL_T), (1.9, FLOOR_Y + 1.2, -hz + WALL_T + .37), material('map_back_cabinet', 0x9c6a3a, 3))
    for k in range(8):
        x = -4.7 + k * .8
        cyl((x, FLOOR_Y + 1.2, -3.53), (x, FLOOR_Y + 1.45, -3.53), .07, .06, (blooms[k % 4], glass, tiles[0])[k % 3], 8)
    block((3.2, FLOOR_Y, -hz + WALL_T), (5.5, FLOOR_Y + .95, -2.9), chrome)
    block((3.25, FLOOR_Y + .95, -hz + WALL_T + .05), (5.45, FLOOR_Y + 1.0, -2.95), dark)
    block((3.1, FLOOR_Y + 2.1, -hz + WALL_T), (5.6, FLOOR_Y + 2.6, -2.8), chrome)
    for c in (-.6, 1.75, 4.1):
        for side in (-1, 1):
            x0, x1 = (c - 1.15, c - .65) if side < 0 else (c + .65, c + 1.15)
            block((x0, FLOOR_Y, 2.0), (x1, FLOOR_Y + .48, hz - WALL_T), vinyl)
            bx0, bx1 = (x0, x0 + .14) if side < 0 else (x1 - .14, x1)
            block((bx0, FLOOR_Y + .48, 2.0), (bx1, FLOOR_Y + 1.15, hz - WALL_T), vinyl)
        cyl((c, FLOOR_Y, 2.9), (c, FLOOR_Y + .72, 2.9), .06, .06, chrome, 8)
        block((c - .5, FLOOR_Y + .72, 2.2), (c + .5, FLOOR_Y + .77, hz - WALL_T - .05), formica)
        block((c - .52, FLOOR_Y + .7, 2.18), (c + .52, FLOOR_Y + .72, hz - WALL_T - .03), chrome)

    # ---------------------------------------------------------------- street furniture (fronts face +Z)
    post_wood = material('map_post_wood', 0x7a5232, 3)
    rubber = material('map_rubber', 0x24272b)
    plank = material('map_picnic_plank', 0xb98b56, 3)
    plank_dark = material('map_picnic_plank_dark', 0x9c6f40, 3)
    body_tint = material('map_body_tint', 0xffffff, 6, True, .35)
    body_shade = material('map_body_tint_shade', 0xc8c8c8, 6, True, .35)
    plastic_tint = material('map_plastic_tint', 0xffffff, 0, True, .25)
    plastic_shade = material('map_plastic_tint_shade', 0xd2d2d2, 0, True, .25)
    label = material('map_label_white', 0xf2f0ea)

    begin('MapMailbox')
    mail_steel = material('map_mailbox_steel', 0x5b6670, 6, False, .5)
    flag_red = material('map_flag_red', 0xd6453a)
    block((-.05, 0, -.05), (.05, 1.0, .05), post_wood)
    block((-.09, .98, -.3), (.09, 1.02, .3), post_wood)
    block((-.11, 1.02, -.27), (.11, 1.14, .27), mail_steel)
    cyl((0, 1.14, -.27), (0, 1.14, .27), .11, .11, mail_steel, 14)
    block((-.115, 1.0, .26), (.115, 1.26, .29), mail_steel)
    sphere((0, 1.12, .3), (.02, .02, .02), dark, 6, 4)
    block((.12, 1.08, 0), (.14, 1.42, .04), flag_red)
    block((.12, 1.3, .04), (.14, 1.42, .22), flag_red)
    block((-.125, 1.15, -.12), (-.11, 1.22, .12), label)

    begin('MapHydrant')
    hydrant = material('map_hydrant_red', 0xd6453a, 6, False, .45)
    hydrant_cap = material('map_hydrant_cap', 0xf2c84b, 6, False, .45)
    cyl((0, 0, 0), (0, .06, 0), .21, .21, hydrant, 12)
    cyl((0, .06, 0), (0, .58, 0), .15, .14, hydrant, 12)
    cyl((0, .55, 0), (0, .63, 0), .19, .19, hydrant, 12)
    sphere((0, .66, 0), (.15, .12, .15), hydrant_cap, 12, 6)
    cyl((0, .74, 0), (0, .8, 0), .04, .05, hydrant_cap, 6)
    for x, z, r in ((.15, 0, .06), (-.15, 0, .06), (0, .14, .08)):
        cyl((0, .38, 0), (x * 1.6, .38, z * 1.6), r, r, hydrant, 10)
        cyl((x * 1.6, .38, z * 1.6), (x * 1.75, .38, z * 1.75), r + .02, r + .02, hydrant_cap, 6)

    begin('MapTrashBin')
    prism('x', -.27, .27, [(-.27, .06), (.28, .06), (.31, .9), (-.31, .9)], plastic_tint)
    block((-.3, .9, -.34), (.3, .96, .33), plastic_tint)
    block((-.31, .96, -.36), (.31, 1.02, .34), plastic_shade)
    block((-.25, .98, -.4), (.25, 1.04, -.34), plastic_shade)
    block((-.29, .86, -.38), (.29, .9, -.31), plastic_tint)
    cyl((-.3, .1, -.32), (.3, .1, -.32), .03, .03, dark, 6)
    for s in (-1, 1):
        cyl((s * .26, .1, -.32), (s * .33, .1, -.32), .1, .1, rubber, 12)
    block((-.2, .45, .29), (.2, .6, .31), label)

    begin('MapDumpster')
    lid = material('map_dumpster_lid', 0x2b2f33, 0, False, .2)
    prism('x', -.95, .95, [(-.5, .14), (.55, .14), (.6, 1.2), (-.55, 1.2)], body_tint)
    for x in (-.97, .97):
        block((x - .02, .4, -.45), (x + .02, .55, .45), body_shade)
        block((x - .03, .9, -.55), (x + .03, 1.0, .58), body_shade)
    for k in range(4):
        x = -.72 + k * .48
        prism('x', x - .05, x + .05, [(.55, .2), (.62, .2), (.66, 1.15), (.6, 1.15)], body_shade)
    block((-.98, 1.2, -.6), (.98, 1.24, .65), body_shade)
    for x in (-.48, .48):
        turned((x, 1.29, .03), (.92, .05, 1.26), lid, Matrix.Rotation(-.06, 4, 'X'))
    for x in (-.8, .8):
        for z in (-.38, .42):
            cyl((x, .14, z), (x, .06, z), .04, .04, dark, 6)
            cyl((x - .03, .06, z), (x + .03, .06, z), .06, .06, rubber, 8)
    block((-.4, .55, .565), (.4, .75, .6), label)

    begin('MapPicnicTable')
    for k in range(5):
        z = -.36 + k * .15
        block((-.9, .72, z), (.9, .77, z + .13), plank if k % 2 == 0 else plank_dark)
    for s in (-1, 1):
        for k in range(2):
            z = s * (.6 + k * .14) - .06
            block((-.9, .43, z), (.9, .47, z + .12), plank_dark if k else plank)
    for x in (-.65, .65):
        for s in (-1, 1):
            turned((x, .36, s * .33), (.08, .82, .09), plank_dark, Matrix.Rotation(-s * .62, 4, 'X'))
        block((x - .04, .37, -.85), (x + .04, .43, .85), plank_dark)
        block((x - .04, .66, -.4), (x + .04, .72, .4), plank_dark)

    begin('MapVending')
    vend_dark = material('map_vending_trim', 0x2b2f38, 6, False, .4)
    glow = material('map_vending_glow', 0xf4fbff, 9)
    button = material('map_button', 0xf2c84b)
    block((-.47, 0, -.38), (.47, 1.9, .38), body_tint)
    block((-.43, .52, .37), (.13, 1.72, .4), glass)
    for r, y in enumerate((.64, .92, 1.2, 1.48)):
        block((-.42, y - .04, .2), (.12, y - .02, .37), vend_dark)
        for k in range(4):
            x = -.35 + k * .14
            cyl((x, y, .3), (x, y + .17, .3), .045, .045, blooms[(k + r) % 4] if (k + r) % 3 else glass, 8)
    block((.18, .7, .38), (.43, 1.6, .4), vend_dark)
    for k in range(6):
        x, y = .22 + (k % 2) * .1, 1.05 + (k // 2) * .14
        block((x, y, .4), (x + .08, y + .08, .42), button)
    block((.24, .84, .4), (.37, .9, .42), dark)
    block((-.4, .15, .37), (.4, .42, .41), vend_dark)
    block((-.43, 1.74, .37), (.43, 1.86, .4), glow)

    begin('MapBusStop')
    pole = material('map_shelter_frame', 0x3a4f63, 6, False, .4)
    for x in (-1.55, 1.55):
        for z in (-.6, .55):
            block((x - .05, 0, z - .05), (x + .05, 2.45, z + .05), pole)
    block((-1.6, 2.4, -.72), (1.6, 2.5, .72), pole)
    turned((0, 2.56, 0), (3.4, .06, 1.6), glass, Matrix.Rotation(-.05, 4, 'X'))
    block((-1.5, .25, -.62), (1.5, 2.3, -.6), glass)
    block((-1.5, .2, -.66), (1.5, .28, -.56), pole)
    block((-1.5, 2.26, -.66), (1.5, 2.34, -.56), pole)
    block((1.54, .25, -.55), (1.56, 2.3, .5), glass)
    block((-1.52, .3, -.6), (-.9, 2.25, -.58), plastic_tint)
    for k in range(3):
        block((-1.2, .48, -.45 + k * .1), (1.2, .52, -.37 + k * .1), plank)
    for x in (-1.0, 1.0):
        block((x - .03, 0, -.45), (x + .03, .48, -.2), pole)
    block((-1.6, 2.5, .64), (1.6, 2.72, .72), plastic_tint)

    begin('MapCone')
    orange = material('map_cone_orange', 0xff7a1f, 0, False, .3)
    reflect = material('map_cone_band', 0xf6f6f2, 0, False, .6)
    block((-.2, 0, -.2), (.2, .04, .2), orange)
    cyl((0, .04, 0), (0, .72, 0), .16, .03, orange, 12)
    for y0, y1, r0, r1 in ((.3, .38, .118, .1), (.48, .55, .09, .075)):
        cyl((0, y0, 0), (0, y1, 0), r0 + .004, r1 + .004, reflect, 12)

    begin('MapPortaPotty')
    roof_white = material('map_potty_roof', 0xf2f0ea, 0, False, .3)
    block((-.58, 0, -.58), (.58, .08, .58), plastic_shade)
    block((-.55, .08, -.55), (.55, 2.12, .55), plastic_tint)
    for x in (-.56, .56):
        for k in range(3):
            z = -.38 + k * .38
            block((x - .02, .1, z - .04), (x + .02, 2.1, z + .04), plastic_shade)
    block((-.44, .14, .55), (.44, 2.0, .58), plastic_shade)
    for k in range(4):
        block((-.3, 1.7 + k * .06, .58), (.3, 1.73 + k * .06, .6), dark)
    block((.3, .95, .58), (.36, 1.2, .62), dark)
    block((.18, 1.4, .58), (.36, 1.46, .61), material('map_vacancy_green', 0x45b55a, 9))
    sphere((0, 2.12, 0), (.6, .16, .6), roof_white, 14, 6)

    begin('MapTires')
    for x, y, z in ((0, .12, 0), (0, .36, 0), (.03, .6, -.02)):
        ring((x, y, z), .33, .12, rubber, 'y', 16, 7)
        cyl((x, y - .04, z), (x, y + .04, z), .22, .22, dark, 12)
    ring((.62, .45, .1), .33, .12, rubber, 'x', 16, 7)
    cyl((.58, .45, .1), (.66, .45, .1), .22, .22, dark, 12)

    begin('MapPropane')
    tank = material('map_propane_tank', 0xf2f0ea, 6, False, .5)
    concrete = material('map_concrete', 0xb0ada6, 12)
    for x in (-.6, .6):
        block((x - .08, 0, -.36), (x + .08, .3, .36), concrete)
        block((x - .05, .3, -.3), (x + .05, .42, .3), tank)
    cyl((-.85, .82, 0), (.85, .82, 0), .45, .45, tank, 16)
    for x in (-.85, .85):
        sphere((x, .82, 0), (.24, .45, .45), tank, 16, 8)
    cyl((0, 1.25, 0), (0, 1.38, 0), .18, .2, gutter, 10)
    sphere((0, 1.4, 0), (.2, .1, .2), gutter, 10, 5)
    block((-.3, .78, .44), (.3, .9, .46), material('map_propane_stripe', 0x3a7d8c))

    begin('MapHoop')
    backboard = material('map_backboard', 0xf6f6f2, 0, False, .4)
    mark = material('map_backboard_mark', 0xd6453a)
    rim = material('map_rim_orange', 0xff7a1f, 6, False, .5)
    net = material('map_net', 0xf2f0ea)
    block((-.45, 0, -.75), (.45, .3, .15), material('map_hoop_base', 0x2b2d33))
    cyl((0, .3, -.3), (0, 3.0, -.3), .07, .07, dark, 10)
    cyl((0, 2.9, -.3), (0, 3.05, .05), .05, .05, dark, 8)
    block((-.6, 2.7, .05), (.6, 3.45, .1), backboard)
    for lo, hi in (((-.3, 2.9, .1), (.3, 2.94, .12)), ((-.3, 3.22, .1), (.3, 3.26, .12)), ((-.3, 2.9, .1), (-.26, 3.26, .12)), ((.26, 2.9, .1), (.3, 3.26, .12))):
        block(lo, hi, mark)
    ring((0, 2.95, .35), .22, .018, rim, 'y', 16, 4)
    block((-.04, 2.92, .1), (.04, 2.97, .14), rim)
    for k in range(8):
        a = k * math.tau / 8
        cyl((.22 * math.cos(a), 2.94, .35 + .22 * math.sin(a)), (.13 * math.cos(a + .4), 2.55, .35 + .13 * math.sin(a + .4)), .008, .008, net, 4)
    ring((0, 2.56, .35), .13, .01, net, 'y', 12, 3)
