"""Studio previews of the exact FNM buffers embedded in the game, not mockups.

blender -b --factory-startup -P tools/assetgen/render_assets.py -- characters
Boards: characters, costumes, weapons, vehicles, environment, map, map-props. PNGs go to docs/screenshots/.
FNM_MESHES and FNM_SHOTS override where the meshes are read from and the PNGs written to (for previews).
"""
from pathlib import Path
import math
import os
import struct
import sys
import bpy
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
import costume_models
import roster_models
import map_models

ROOT = Path(__file__).resolve().parents[2]
MESHES = Path(os.environ.get('FNM_MESHES', ROOT / 'assets' / 'cartoon' / 'meshes'))
SHOTS = Path(os.environ.get('FNM_SHOTS', ROOT / 'docs' / 'screenshots'))
CONVERT = Matrix.Rotation(math.pi / 2, 4, 'X')
BOARD = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'characters'
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)


def rgb(value):
    return tuple(((value >> s) & 255) / 255 for s in (16, 8, 0))


def paint(kind):
    name = 'RuntimeMaterial' + str(kind)
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = .47 if kind == 6 else .74
    shader.inputs['Metallic'].default_value = .2 if kind == 6 else 0
    colors = mat.node_tree.nodes.new('ShaderNodeVertexColor')
    colors.layer_name = 'RuntimeColor'
    mat.node_tree.links.new(colors.outputs['Color'], shader.inputs['Base Color'])
    return mat


def mesh(name, xf=None, tint=0xffffff, second=0xffffff):
    data = (MESHES / (name + '.fnmesh')).read_bytes()
    magic, count, index_count = struct.unpack_from('<4sII', data)
    assert magic == b'FNM1'
    vertices = [struct.unpack_from('<6f8B', data, 12 + i * 32) for i in range(count)]
    indices = struct.unpack_from('<' + 'I' * index_count, data, 12 + count * 32)
    geometry = bpy.data.meshes.new(name)
    geometry.from_pydata([v[:3] for v in vertices], [], [indices[i:i+3] for i in range(0, index_count, 3)])
    geometry.update()
    for face in geometry.polygons:
        face.use_smooth = True
    geometry.normals_split_custom_set_from_vertices([v[3:6] for v in vertices])
    colors = geometry.color_attributes.new(name='RuntimeColor', type='BYTE_COLOR', domain='POINT')
    tints = {0: (1, 1, 1), 255: rgb(tint), 128: rgb(second)}
    for color, v in zip(colors.data, vertices):
        color.color_srgb = (*[v[6+k]/255 * tints[v[9]][k] for k in range(3)], 1)
    kinds = sorted({v[11] for v in vertices})
    for kind in kinds:
        geometry.materials.append(paint(kind))
    for face in geometry.polygons:
        face.material_index = kinds.index(vertices[face.vertices[0]][11])
    obj = bpy.data.objects.new(name, geometry)
    bpy.context.collection.objects.link(obj)
    obj.matrix_world = CONVERT @ (xf if xf is not None else Matrix.Identity(4))
    return obj


def tr(position):
    return Matrix.Translation(Vector(position))


def character(x, palette, hair):
    shirt, accent, pants, skin, hair_color, bag = palette
    base = tr((x, 0, 0)) @ Matrix.Rotation(-.15, 4, 'Y')
    for name, y, color in [('CharTorso',.93,shirt),('CharTrim',.93,accent),('CharPelvis',.93,pants),('CharBackpack',.93,bag),('CharHead',1.505,skin),(hair,1.505,hair_color)]:
        mesh(name, base @ tr((0,y,0)), color)
    for side in (-1,1):
        for name, y, color in [('CharArmUp',1.43,shirt),('CharArmLow',1.14,shirt),('CharHand',.87,skin)]:
            mesh(name, base @ tr((side*.25,y,0)), color)
        for name, y, color in [('CharLegUp',.9,pants),('CharLegLow',.47,pants),('CharBoot',.07,0x4b4139)]:
            mesh(name, base @ tr((side*.105,y,0)), color)


def costume(x, name, turn=-.15):
    """A costume kit in its menu palette, with the classic parts it keeps."""
    kit = {**costume_models.KITS, **roster_models.KITS}[name]
    palette = {**costume_models.PRESETS, **roster_models.PRESETS}[name]
    base = tr((x, 0, 0)) @ Matrix.Rotation(turn, 4, 'Y')
    part = lambda classic: kit.get(classic, classic)
    style, hair = palette['hair']
    for piece, y, color in [('CharTorso',.93,'shirt'),('CharTrim',.93,'accent'),('CharPelvis',.93,'pants'),
                            ('CharBackpack',.93,'backpack'),('CharHead',1.505,'skin'),('Headgear',1.505,'headgear')]:
        mesh(part(piece), base @ tr((0,y,0)), palette[color])
    if style:
        mesh('Hair%d' % style, base @ tr((0,1.505,0)), hair)
    for side in (-1,1):
        for piece, y, color in [('CharArmUp',1.43,'shirt'),('CharArmLow',1.14,'shirt'),('CharHand',.87,'skin')]:
            mesh(part(piece), base @ tr((side*.25,y,0)), palette[color])
        for piece, y, color in [('CharLegUp',.9,'pants'),('CharLegLow',.47,'pants'),('CharBoot',.07,'boots')]:
            mesh(part(piece), base @ tr((side*.105,y,0)), palette[color])


if BOARD == 'costumes':
    for i, name in enumerate(costume_models.KITS):
        costume((i-1.5)*1.15, name)
    camera_pos, focus, scale = (3,9,3.7), (0,0,1.0), 5.75
elif BOARD == 'costumes-back':
    for i, name in enumerate(costume_models.KITS):
        costume((i-1.5)*1.15, name, math.pi-.35)
    camera_pos, focus, scale = (3,9,3.7), (0,0,1.0), 5.75
elif BOARD in ('roster', 'roster-back'):
    # the ten kits of roster_models in a row
    for i, name in enumerate(roster_models.KITS):
        costume((i - 4.5) * 1.05, name, -.15 if BOARD == 'roster' else math.pi - .35)
    camera_pos, focus, scale = (0,14,4.2), (0,0,1.0), 11
elif BOARD == 'characters':
    palettes = [(0x287e78,0xd7b44e,0x696d4b,0xc98f67,0x302820,0xb96140), (0x56715a,0xc99b65,0x38464c,0x9c6a45,0x242526,0xd2ac6b), (0x506d9b,0xe8dcc0,0x394657,0xe8b48a,0x704c29,0xc98242), (0xb54b57,0xe3bd78,0x343d4b,0xc98f67,0x302820,0x495c6b)]
    for i, palette in enumerate(palettes):
        character((i-1.5)*1.15, palette, ['Hair1','Hair2','Hair3','Hair1'][i])
    camera_pos, focus, scale = (3,9,3.7), (0,0,1.0), 5.75
elif BOARD == 'weapons':
    names = ['WpnAr','WpnShotgun','WpnSniper','WpnSmg','WpnPistol','WpnRocket']
    for i, name in enumerate(names):
        # Side-on profile with the muzzle facing left; two rows of three.
        mesh(name, tr(((i%3-1)*1.65, .82+(1-i//3)*.75, 0)) @ Matrix.Rotation(math.pi/2,4,'Y'))
    camera_pos, focus, scale = (1.5,8,5.5), (0,0,1.2), 5.4
elif BOARD == 'vehicles':
    for i, name in enumerate(['VehicleBody','VehicleSport']):
        base = tr(((i-.5)*3.0,0,0)) @ Matrix.Rotation(-.25,4,'Y')
        mesh(name, base, [0xf1b942,0x4aaeb7][i])
        for x in (-1.02,1.02):
            for z in (-1.02,1.05):
                mesh('VehicleWheel', base @ tr((x,.47,z)))
    camera_pos, focus, scale = (7,10,7), (0,0,1), 9.2
elif BOARD == 'environment':
    for i, name in enumerate(['Crate','Barrel','HayBale','Stump','Rock0','Rock1','Rock2','Boulder']):
        mesh(name,tr(((i%4-1.5)*3.8,0,(i//4)*4.7)),0xe1e5e7)
    camera_pos, focus, scale = (13,20,15), (0,-2,1), 19
elif BOARD == 'map':
    # the three houses in the first wall/roof colours the game can pick, doors toward the camera
    for name, x, z, wall, roof in [('MapBungalow',-12.5,0,0xf2e7c8,0xc24a3c),('MapCottage',0,1,0xa9d8ee,0x3f5f94),('MapDiner',13.5,0,0xa8e6cf,0xd6453a)]:
        mesh(name, tr((x,0,z)) @ Matrix.Rotation(-.35,4,'Y'), wall, roof)
    camera_pos, focus, scale = (12,-34,17), (0,0,2.6), 39
elif BOARD == 'map-back':
    for name, x, z, wall, roof in [('MapBungalow',-12.5,0,0xf2e7c8,0xc24a3c),('MapCottage',0,1,0xa9d8ee,0x3f5f94),('MapDiner',13.5,0,0xa8e6cf,0xd6453a)]:
        mesh(name, tr((x,0,z)) @ Matrix.Rotation(math.pi-.35,4,'Y'), wall, roof)
    camera_pos, focus, scale = (12,-34,17), (0,0,2.6), 39
elif BOARD == 'map-props':
    colors = {'MapTrashBin':0x3e7e4e,'MapDumpster':0x2f6fb0,'MapVending':0xd6453a,'MapBusStop':0x2f8f8a,'MapPortaPotty':0x3a7dc4}
    for i, name in enumerate(map_models.PROPS):
        mesh(name, tr(((i%6-2.5)*3.3,0,(i//6)*4.6-2.3)) @ Matrix.Rotation(-.3,4,'Y'), colors.get(name,0xffffff))
    camera_pos, focus, scale = (5,-14,8), (0,0,.9), 22
else:
    raise ValueError('choose characters, costumes, costumes-back, weapons, vehicles, environment, map, map-back or map-props')

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x, scene.render.resolution_y = 1800, 1100
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.world.use_nodes = True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value = (.095,.12,.18,1)
scene.world.node_tree.nodes.get('Background').inputs[1].default_value = .45
scene.view_settings.view_transform = 'AgX'
bpy.ops.mesh.primitive_plane_add(size=200)
floor = bpy.context.object
floor.location.z = -.008
mat = bpy.data.materials.new('StudioFloor')
mat.diffuse_color = (.075,.10,.16,1)
floor.data.materials.append(mat)
# (the studio lights scale with the board: houses need them further out, with the power to match)
reach = 6.0 if BOARD.startswith('map') and BOARD != 'map-props' else 2.2 if BOARD == 'map-props' else 1.0
for pos, power, size in [((1,5,8),1900,6),((-5,1,4),1300,5),((3,-4,6),2100,5)]:
    bpy.ops.object.light_add(type='AREA', location=tuple(c * reach for c in pos))
    light = bpy.context.object
    light.data.energy, light.data.shape, light.data.size = power * reach * reach, 'DISK', size * reach
    light.rotation_euler = (Vector(focus)-light.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=camera_pos)
camera = bpy.context.object
camera.rotation_euler = (Vector(focus)-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type, camera.data.ortho_scale = 'ORTHO', scale
scene.camera = camera
scene.render.filepath = str(SHOTS / ('models-' + BOARD + '.png'))
bpy.ops.render.render(write_still=True)
print('RENDERED', scene.render.filepath, flush=True)
