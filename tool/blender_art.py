"""Story pictures built as small 3D sets in Blender, rendered, then cut
down to pixel art.  Run:  blender -b -P tool/blender_art.py -- [name ...]
Output: assets/images/illustrations/<name>.png (pixelating is done by
tool/pixelate.py, which needs Pillow and so runs outside Blender)."""
import math
import random
import sys

import bpy
from mathutils import Vector

RAW = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp'
NAMES = sys.argv[sys.argv.index('--') + 2:] if '--' in sys.argv else []


def reset(seed):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(seed)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = 96
    s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y = 480, 270
    s.view_settings.view_transform = 'Standard'
    s.view_settings.look = 'None'
    return s


def mat(color, rough=0.9, emit=0.0, grain=0.0, scale=6.0):
    """[grain] mottles the colour and roughens the surface, so stone and
    bark do not look like plastic."""
    m = bpy.data.materials.new('m')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*color, 1)
        b.inputs['Emission Strength'].default_value = emit
    if grain:
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = scale
        noise.inputs['Detail'].default_value = 6
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = 0.3
        ramp.color_ramp.elements[1].position = 0.7
        ramp.color_ramp.elements[0].color = (*[c * (1 - grain) for c in color], 1)
        ramp.color_ramp.elements[1].color = (*[min(1, c * (1 + grain)) for c in color], 1)
        nt.links.new(noise.outputs[0], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.6
        nt.links.new(noise.outputs[0], bump.inputs['Height'])
        nt.links.new(bump.outputs[0], b.inputs['Normal'])
    return m


def shades(color, n=6, spread=0.18, grain=0.0, **k):
    return [mat(tuple(max(0, c * (1 + random.uniform(-spread, spread))) for c in color),
                grain=grain, **k)
            for _ in range(n)]


def box(loc, size, mats, rot=(0, 0, 0), bevel=0.03):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    if bevel:
        o.modifiers.new('b', 'BEVEL').width = bevel
    o.data.materials.append(random.choice(mats))
    return o


def wall(x0, x1, y, z0, z1, mats, bw=0.9, bh=0.45, depth=0.8, ruin=0.0, top=None):
    """Courses of stone blocks. [ruin] eats the top edge unevenly."""
    row = 0
    z = z0
    while z < z1:
        x = x0 - (bw / 2 if row % 2 else 0)
        while x < x1:
            w = bw * random.uniform(0.8, 1.2)
            limit = (top(x) if top else z1) - random.uniform(0, ruin)
            if z + bh <= limit + 0.01:
                j = random.uniform(-0.03, 0.03)
                box((x + w / 2, y + j, z + bh / 2), (w - 0.03, depth, bh - 0.03), mats,
                    rot=(0, 0, random.uniform(-0.02, 0.02)))
            x += w
        z += bh
        row += 1


def column(x, y, h, mats, r=0.45, broken=False):
    n = int(h / 0.6)
    for i in range(n):
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=14, radius=r * random.uniform(0.94, 1.0), depth=0.58,
            location=(x + random.uniform(-0.03, 0.03), y, 0.3 + i * 0.6),
            rotation=(random.uniform(-0.03, 0.03), 0, random.uniform(0, 3)))
        bpy.context.object.data.materials.append(random.choice(mats))
    if not broken:
        box((x, y, n * 0.6 + 0.15), (r * 2.6, r * 2.6, 0.3), mats)


def blob(loc, r, mats, squash=0.75):
    """A clump of leaves: a lumpy sphere."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=loc)
    o = bpy.context.object
    for v in o.data.vertices:
        v.co *= random.uniform(0.75, 1.2)
    o.scale.z = squash
    o.data.materials.append(random.choice(mats))
    return o


def foliage(center, spread, n, r, mats):
    for _ in range(n):
        p = Vector(center) + Vector((random.gauss(0, spread[0]), random.gauss(0, spread[1]),
                                     random.gauss(0, spread[2])))
        blob(p, r * random.uniform(0.5, 1.2), mats)


def vine(x, y, z, length, mats):
    for i in range(int(length / 0.22)):
        blob((x + math.sin(i * 0.7) * 0.08, y, z - i * 0.22), random.uniform(0.09, 0.17), mats)


def trunk(x, y, h, mats, r=0.4):
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=r, radius2=r * 0.55, depth=h,
                                    location=(x, y, h / 2),
                                    rotation=(random.uniform(-0.08, 0.08), random.uniform(-0.08, 0.08), 0))
    bpy.context.object.data.materials.append(random.choice(mats))


def ground(mats, size=90, bumps=0.35):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=90, size=size)
    o = bpy.context.object
    for v in o.data.vertices:
        v.co.z = (math.sin(v.co.x * 0.9) * math.cos(v.co.y * 0.7) * bumps
                  + random.uniform(-0.04, 0.04))
    o.data.materials.append(mats[0])
    bpy.ops.object.shade_smooth()
    return o


def sun(rot, color, strength):
    bpy.ops.object.light_add(type='SUN', rotation=rot)
    l = bpy.context.object.data
    l.color, l.energy, l.angle = color, strength, 0.05


def lamp(loc, color, watts, radius=0.3):
    bpy.ops.object.light_add(type='POINT', location=loc)
    l = bpy.context.object.data
    l.color, l.energy, l.shadow_soft_size = color, watts, radius


def sky(scene, top, low=None, strength=1.0):
    """A sky that runs from [low] at the bottom of the frame to [top]."""
    w = bpy.data.worlds.new('w')
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes['Background']
    bg.inputs[1].default_value = strength
    coord = nt.nodes.new('ShaderNodeTexCoord')
    split = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (*(low or top), 1)
    ramp.color_ramp.elements[1].position = 0.95
    ramp.color_ramp.elements[1].color = (*top, 1)
    nt.links.new(coord.outputs['Window'], split.inputs[0])
    nt.links.new(split.outputs['Y'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    scene.world = w


def haze(density, color=(1, 1, 1), size=80):
    """Air you can see light in: shafts, depth, distance."""
    bpy.ops.mesh.primitive_cube_add(size=size, location=(0, 0, size / 2 - 2))
    o = bpy.context.object
    m = bpy.data.materials.new('haze')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes['Principled BSDF'])
    v = nt.nodes.new('ShaderNodeVolumeScatter')
    v.inputs['Color'].default_value = (*color, 1)
    v.inputs['Density'].default_value = density
    nt.links.new(v.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
    o.data.materials.append(m)


def camera(scene, loc, look, lens=32):
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object
    cam.data.lens = lens
    d = Vector(look) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam



def mesh(verts, faces, material):
    """Many small shapes as one object: thousands of grass blades cost
    nothing this way."""
    me = bpy.data.meshes.new('mesh')
    me.from_pydata(verts, [], faces)
    o = bpy.data.objects.new('mesh', me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(material)
    return o


def blades(area, n, h, mats, w=0.05):
    """Grass, weeds or wheat: upright slivers facing the camera."""
    x0, x1, y0, y1 = area
    for m in mats:
        verts, faces = [], []
        for _ in range(n // len(mats)):
            x, y = random.uniform(x0, x1), random.uniform(y0, y1)
            hh = h * random.uniform(0.5, 1.3)
            lean = random.uniform(-0.12, 0.12)
            z = math.sin(x * 0.9) * math.cos(y * 0.7) * GROUND_BUMPS[0]
            k = len(verts)
            verts += [(x - w, y, z), (x + w, y, z), (x + lean, y, z + hh)]
            faces.append((k, k + 1, k + 2))
        mesh(verts, faces, m)


GROUND_BUMPS = [0.35]


def rocks(area, n, size, mats):
    x0, x1, y0, y1 = area
    for _ in range(n):
        r = size * random.uniform(0.4, 1.2)
        bpy.ops.mesh.primitive_ico_sphere_add(
            subdivisions=1, radius=r,
            location=(random.uniform(x0, x1), random.uniform(y0, y1), r * 0.25))
        o = bpy.context.object
        for v in o.data.vertices:
            v.co *= random.uniform(0.7, 1.15)
        o.scale.z = random.uniform(0.5, 0.8)
        o.data.materials.append(random.choice(mats))


def tree(x, y, h, bark, leaf, r=None):
    r = r or h * 0.32
    trunk(x, y, h * 0.7, bark, r=h * 0.045)
    for _ in range(3):  # boughs
        a = random.uniform(0, 6.3)
        bpy.ops.mesh.primitive_cone_add(
            vertices=6, radius1=h * 0.02, radius2=0.02, depth=r * 1.2,
            location=(x + math.cos(a) * r * 0.4, y + math.sin(a) * r * 0.4, h * 0.6),
            rotation=(math.sin(a) * 1.0, -math.cos(a) * 1.0, 0))
        bpy.context.object.data.materials.append(random.choice(bark))
    foliage((x, y, h * 0.82), (r * 0.5, r * 0.5, r * 0.3), 16, r * 0.55, leaf)


def pine(x, y, h, bark, leaf):
    trunk(x, y, h * 0.3, bark, r=h * 0.03)
    for i in range(5):
        bpy.ops.mesh.primitive_cone_add(
            vertices=9, radius1=h * (0.24 - i * 0.04), radius2=0, depth=h * 0.3,
            location=(x, y, h * (0.3 + i * 0.15)), rotation=(0, 0, random.uniform(0, 3)))
        bpy.context.object.data.materials.append(random.choice(leaf))


def hills(y, height, material, seed, width=160, bumps=5.0):
    """A far ridge: a wall of ground whose top edge wanders."""
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.3) for _ in range(3)]
    verts, faces = [], []
    n = 120
    for i in range(n + 1):
        x = -width / 2 + width * i / n
        t = i / n * bumps
        z = height * (0.55 + 0.25 * math.sin(t * 2 + ph[0]) + 0.14 * math.sin(t * 5.3 + ph[1])
                      + 0.06 * math.sin(t * 13 + ph[2]))
        verts += [(x, y, -1), (x, y, z)]
        if i:
            k = len(verts)
            faces.append((k - 4, k - 2, k - 1, k - 3))
    return mesh(verts, faces, material)


def water(y0, y1, color, level=0.0, width=200):
    m = mat(color, rough=0.12, grain=0.35, scale=1.4)
    return mesh([(-width / 2, y0, level), (width / 2, y0, level),
                 (width / 2, y1, level), (-width / 2, y1, level)], [(0, 1, 2, 3)], m)


def disk(loc, r, color, emit):
    """Sun or moon."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc)
    bpy.context.object.data.materials.append(mat(color, emit=emit))


def stars(n, emit=6):
    m = mat((1, 0.97, 0.85), emit=emit)
    verts, faces = [], []
    for _ in range(n):
        x, z, s = random.uniform(-260, 260), random.uniform(10, 200), random.uniform(0.25, 0.6)
        k = len(verts)
        verts += [(x - s, 300, z - s), (x + s, 300, z - s), (x + s, 300, z + s), (x - s, 300, z + s)]
        faces.append((k, k + 1, k + 2, k + 3))
    mesh(verts, faces, m)


def cloud(x, y, z, size, color, emit=0.0):
    m = [mat(color, emit=emit)]
    for _ in range(9):
        o = blob((x + random.gauss(0, size * 1.6), y, z + random.gauss(0, size * 0.2)),
                 size * random.uniform(0.6, 1.2), m, squash=0.45)
        o.scale.x = 2.2
        o.visible_shadow = False  # or the whole land sits in cloud shadow


def window(x, y, z, w=0.35, h=0.5, glow=10, color=(1.0, 0.7, 0.3)):
    box((x, y, z), (w, 0.08, h), [mat(color, emit=9)], bevel=0)
    if glow:
        lamp((x, y - 0.5, z), color, glow)


def house(x, y, w, d, h, walls, roof, lit=True, chimney=True):
    box((x, y, h / 2), (w, d, h), walls)
    e = 0.35
    v = [(x - w / 2 - e, y - d / 2 - e, h), (x + w / 2 + e, y - d / 2 - e, h),
         (x + w / 2 + e, y + d / 2 + e, h), (x - w / 2 - e, y + d / 2 + e, h),
         (x - w / 2 - e, y, h + w * 0.42), (x + w / 2 + e, y, h + w * 0.42)]
    mesh(v, [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], random.choice(roof))
    box((x - w * 0.18, y - d / 2 - 0.03, h * 0.38), (0.6, 0.1, h * 0.76), roof, bevel=0)  # door
    if chimney:
        box((x + w * 0.28, y, h + w * 0.3), (0.5, 0.5, 1.4), walls)
    if lit:
        window(x + w * 0.2, y - d / 2 - 0.04, h * 0.55)


def tower(x, y, r, h, stone, lit=True, roof=None, flag=None):
    for i in range(int(h / 0.7)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=r * random.uniform(0.97, 1.0),
                                            depth=0.68, location=(x, y, 0.35 + i * 0.7),
                                            rotation=(0, 0, random.uniform(0, 3)))
        bpy.context.object.data.materials.append(random.choice(stone))
    for i in range(10):  # battlements
        a = i / 10 * 6.283
        box((x + math.cos(a) * r, y + math.sin(a) * r, h + 0.3), (r * 0.42, r * 0.42, 0.6), stone,
            rot=(0, 0, a))
    if roof:
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=r * 1.15, radius2=0, depth=r * 2.4,
                                        location=(x, y, h + r * 1.2))
        bpy.context.object.data.materials.append(random.choice(roof))
    if lit:
        for z in (h * 0.45, h * 0.78):
            window(x + random.uniform(-0.3, 0.3) * r, y - r - 0.02, z, w=r * 0.28, h=r * 0.5, glow=6)
    if flag:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=2.4, location=(x, y, h + 1.6))
        bpy.context.object.data.materials.append(random.choice(stone))
        mesh([(x, y, h + 2.8), (x + 1.3, y, h + 2.55), (x, y, h + 2.1)], [(0, 1, 2)], mat(flag))


def figure(x, y, cloak, h=1.7):
    """A traveller seen from behind: cloak, hood, staff."""
    m = [mat(cloak)]
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=h * 0.24, radius2=h * 0.1, depth=h * 0.8,
                                    location=(x, y, h * 0.4))
    bpy.context.object.data.materials.append(m[0])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=h * 0.13, location=(x, y, h * 0.88))
    bpy.context.object.data.materials.append(m[0])
    bpy.ops.mesh.primitive_cylinder_add(radius=0.03, depth=h * 1.05, location=(x + h * 0.27, y, h * 0.52))
    bpy.context.object.data.materials.append(mat((0.2, 0.13, 0.07)))


def fire(x, y, size=0.4, watts=400):
    for i in range(5):
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=size * random.uniform(0.3, 0.6), radius2=0,
                                        depth=size * random.uniform(1, 2.2),
                                        location=(x + random.uniform(-size, size) * 0.4, y, size * 0.8))
        bpy.context.object.data.materials.append(mat((1.0, 0.45 + i * 0.08, 0.1), emit=14))
    lamp((x, y - 0.3, size * 1.4), (1.0, 0.55, 0.2), watts, radius=0.5)


def tent(x, y, cloth, r=1.6, h=2.2):
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r, radius2=0.05, depth=h, location=(x, y, h / 2),
                                    rotation=(0, 0, random.uniform(0, 1)))
    bpy.context.object.data.materials.append(random.choice(cloth))
    mesh([(x - 0.35, y - r * 0.88, 0), (x + 0.35, y - r * 0.88, 0), (x, y - r * 0.6, h * 0.55)], [(0, 1, 2)],
         mat((0.03, 0.02, 0.02)))


def wagon(x, y, wood, cover):
    box((x, y, 0.75), (2.6, 1.3, 0.35), wood)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.72, depth=2.4, location=(x, y, 1.25),
                                        rotation=(0, math.pi / 2, 0))
    bpy.context.object.data.materials.append(random.choice(cover))
    for dx in (-0.85, 0.85):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.5, depth=0.12, location=(x + dx, y - 0.72, 0.5),
                                            rotation=(math.pi / 2, 0, 0))
        bpy.context.object.data.materials.append(random.choice(wood))


def ship(x, y, hull, sail, s=1.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=1, location=(x, y, 0.1))
    o = bpy.context.object
    o.scale = (3.4 * s, 0.9 * s, 0.9 * s)
    o.data.materials.append(random.choice(hull))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.07 * s, depth=5.4 * s, location=(x, y, 2.9 * s))
    bpy.context.object.data.materials.append(random.choice(hull))
    v = [(x - 1.7 * s, y, 1.6 * s), (x + 1.7 * s, y, 1.6 * s), (x + 1.4 * s, y - 0.5 * s, 3.2 * s),
         (x + 1.5 * s, y, 5.0 * s), (x - 1.5 * s, y, 5.0 * s), (x - 1.4 * s, y - 0.5 * s, 3.2 * s)]
    mesh(v, [(0, 1, 2, 5), (5, 2, 3, 4)], sail)


def dragon(x, y, z, s, color):
    """Far off and dark: a body, a neck, a tail and two spread wings."""
    m = mat(color)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(x, y, z))
    o = bpy.context.object
    o.scale = (2.4 * s, 0.7 * s, 0.6 * s)
    o.data.materials.append(m)
    v = [(x + 2 * s, y, z), (x + 4.6 * s, y, z + 1.0 * s), (x + 5.4 * s, y, z + 0.7 * s), (x + 4.4 * s, y, z + 0.5 * s),
         (x - 2 * s, y, z), (x - 6.5 * s, y, z - 0.6 * s), (x - 2.2 * s, y, z - 0.4 * s),
         (x + 1.2 * s, y, z + 0.3 * s), (x - 0.5 * s, y, z + 4.2 * s), (x - 3.6 * s, y, z + 3.0 * s),
         (x - 2.4 * s, y, z + 2.0 * s), (x - 4.4 * s, y, z + 1.4 * s), (x - 1.4 * s, y, z + 0.3 * s)]
    mesh(v, [(0, 1, 2, 3), (4, 5, 6), (7, 8, 9, 10), (10, 9, 11, 12), (7, 10, 12)], m)


# --- sets -----------------------------------------------------------------
# Everything is built looking down +Y from a camera near (0, -14, 2).

GRASS = (0.10, 0.24, 0.06)
BARK = (0.16, 0.11, 0.07)
STONE = (0.5, 0.48, 0.42)


def meadow(color=GRASS, n=9000, area=(-22, 22, -13, 14), h=0.3):
    ground(shades(tuple(c * 0.8 for c in color), n=1, grain=0.3))
    blades(area, n, h, shades(color, n=5, spread=0.35))


def temple_ruin(s):
    """A forgotten temple door in deep forest, sun on the steps."""
    stone = shades((0.55, 0.52, 0.42), grain=0.3)
    moss = shades((0.12, 0.26, 0.07), spread=0.3)
    leaf = shades((0.05, 0.22, 0.06), n=8, spread=0.5)
    bark = shades(BARK, grain=0.4)
    ground(shades((0.16, 0.15, 0.07), n=1, grain=0.4))
    blades((-12, 12, -13, -1.2), 7000, 0.35, moss)
    top = lambda x: 5.4 - abs(x) * 0.42
    wall(-8, -1.3, 0, 0, 6, stone, ruin=1.0, top=top)
    wall(1.3, 8, 0, 0, 6, stone, ruin=1.0, top=top)
    wall(-1.3, 1.3, 0, 3.6, 5.6, stone, ruin=0.3)
    box((0, 0.1, 3.45), (3.6, 1.1, 0.5), stone)
    box((0, 3, 2), (6, 5, 4), [mat((0.01, 0.01, 0.012))])
    for i in range(5):
        box((0, -1.0 - i * 0.75, 0.62 - i * 0.15), (5.2 - i * 0.1, 0.8, 0.3), stone, bevel=0.05)
    column(-2.6, -1.2, 3.6, stone)
    column(2.6, -1.2, 2.2, stone, broken=True)
    column(-4.6, -2.2, 1.4, stone, broken=True)
    column(4.9, -2.6, 0.8, stone, broken=True)
    rocks((-8, -2.6, -8, -1.5), 14, 0.5, stone)
    rocks((2.6, 8, -8, -1.5), 14, 0.5, stone)
    for _ in range(70):
        x = random.uniform(-8, 8)
        blob((x, -0.45, random.uniform(0.2, max(0.4, top(x) - 0.6))), random.uniform(0.12, 0.34), moss, squash=0.6)
    for x in (-6.5, -4.2, -2.4, -1.0, 0.4, 1.1, 3.6, 5.8):
        vine(x, -0.5, top(x) + 0.2, random.uniform(1.2, 3.2), leaf)
    for x, y in ((-7.5, -4), (7.2, -3.2), (-5.5, 4), (5, 5), (9.5, -7), (-10, -8)):
        trunk(x, y, 12, bark, r=0.6)
    for x, y in ((-12, 6), (12, 8), (-3, 10), (4, 12), (-16, 0), (16, 2)):
        tree(x, y, 11, bark, leaf)
    foliage((0, 0, 9.0), (7, 4, 0.9), 70, 1.6, leaf)
    foliage((-8, -5, 0.6), (1.5, 2, 0.4), 30, 0.6, leaf)
    foliage((8, -5, 0.6), (1.5, 2, 0.4), 30, 0.6, leaf)
    figure(1.1, -3.6, (0.1, 0.25, 0.24))
    sun((math.radians(38), 0, math.radians(-28)), (1.0, 0.85, 0.58), 9)
    sky(s, (0.2, 0.4, 0.5), (0.5, 0.62, 0.5), 0.5)
    haze(0.007, (0.85, 1.0, 0.7))
    camera(s, (0.8, -13, 1.9), (0, 0, 2.6), lens=30)


def countryside(s, hour='day'):
    """Shared backdrop: far ridges and a sky for the open-air pictures."""
    tones = {
        'day': ((0.25, 0.5, 0.85), (0.75, 0.85, 0.85), 1.0, (1.0, 0.95, 0.85), 6, 50),
        'gold': ((0.35, 0.5, 0.75), (1.0, 0.75, 0.45), 0.8, (1.0, 0.75, 0.45), 7, 20),
        'dusk': ((0.16, 0.1, 0.3), (0.95, 0.4, 0.25), 0.5, (1.0, 0.45, 0.25), 4, 8),
        'grey': ((0.3, 0.34, 0.42), (0.6, 0.63, 0.64), 1.0, (0.85, 0.9, 1.0), 3.0, 40),
        'night': ((0.02, 0.03, 0.12), (0.12, 0.14, 0.34), 0.8, (0.55, 0.65, 1.0), 2.2, 40),
        'red': ((0.1, 0.02, 0.06), (0.75, 0.14, 0.08), 0.6, (1.0, 0.35, 0.2), 2.5, 12),
    }
    top, low, strength, light, power, height = tones[hour]
    sky(s, top, low, strength)
    sun((math.radians(90 - height), 0, math.radians(-40)), light, power)
    far = [c * 0.5 + l * 0.5 for c, l in zip((0.2, 0.35, 0.3), low)]
    hills(120, 26, mat(tuple(far)), 1)
    hills(70, 13, mat(tuple(c * 0.6 + l * 0.25 for c, l in zip((0.15, 0.3, 0.15), low))), 2)


def crossroads(s):
    countryside(s, 'gold')
    bark, leaf = shades(BARK, grain=0.4), shades((0.08, 0.3, 0.07), n=8, spread=0.45)
    wood, thatch = shades((0.3, 0.2, 0.12), grain=0.4), shades((0.5, 0.38, 0.16), grain=0.3)
    plaster = shades((0.7, 0.62, 0.48), grain=0.2)
    stone = shades(STONE, grain=0.3)
    meadow(area=(-30, 30, -13, 40), n=16000)
    dirt = mat((0.42, 0.32, 0.2), grain=0.3)
    mesh([(-1.2, -14, 0.36), (1.2, -14, 0.36), (0.9, 40, 0.36), (-0.9, 40, 0.36)], [(0, 1, 2, 3)], dirt)
    mesh([(-40, 0.2, 0.37), (40, 0.2, 0.37), (40, 2.0, 0.37), (-40, 2.0, 0.37)], [(0, 1, 2, 3)], dirt)
    house(6.5, 6, 6, 4.5, 2.8, plaster, thatch)
    house(11, 9, 3.5, 3, 2.2, wood, thatch, lit=False, chimney=False)
    # well
    for i in range(3):
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.9, depth=0.3, location=(-4.5, 4, 0.5 + i * 0.3))
        bpy.context.object.data.materials.append(random.choice(stone))
    for dx in (-0.8, 0.8):
        box((-4.5 + dx, 4, 1.9), (0.14, 0.14, 2.0), wood)
    mesh([(-5.7, 3.2, 2.8), (-3.3, 3.2, 2.8), (-3.3, 4.8, 2.8), (-5.7, 4.8, 2.8), (-5.7, 4, 3.5), (-3.3, 4, 3.5)],
         [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], thatch[0])
    # signpost
    box((1.9, -0.6, 1.4), (0.16, 0.16, 2.8), wood)
    box((2.5, -0.6, 2.5), (1.4, 0.08, 0.3), wood, rot=(0, 0.1, 0))
    box((1.4, -0.6, 2.05), (1.2, 0.08, 0.3), wood, rot=(0, -0.08, 0))
    for x, y, h in ((-9, 7, 7), (-13, 12, 8), (13, 5, 7.5), (17, 14, 9), (-18, 4, 7), (3, 16, 8)):
        tree(x, y, h, bark, leaf)
    for x, y in ((-22, 22), (22, 26), (-8, 28), (9, 30)):
        pine(x, y, 9, bark, leaf)
    rocks((-10, 10, -8, -2), 10, 0.3, stone)
    wagon(-9, 2.6, wood, shades((0.75, 0.68, 0.5)))
    fire(-7.2, -1.5, 0.3, 120)
    figure(0.3, -1.5, (0.1, 0.3, 0.3))
    cloud(-30, 200, 70, 9, (1, 0.9, 0.8), emit=0.6)
    cloud(40, 220, 90, 11, (1, 0.9, 0.8), emit=0.6)
    disk((70, 250, 62), 9, (1.0, 0.9, 0.6), 8)
    haze(0.004, (1.0, 0.9, 0.75), size=260)
    camera(s, (0, -19, 3.0), (0.6, 4, 2.8), lens=30)


def harvest(s):
    countryside(s, 'day')
    bark, leaf = shades(BARK, grain=0.4), shades((0.08, 0.32, 0.07), n=8, spread=0.45)
    ground(shades((0.5, 0.4, 0.14), n=1, grain=0.3))
    blades((-30, 30, -13, 30), 26000, 0.9, shades((0.8, 0.6, 0.16), n=6, spread=0.25), w=0.04)
    house(-7, 10, 6, 4.5, 2.8, shades((0.36, 0.24, 0.14), grain=0.4), shades((0.55, 0.42, 0.18), grain=0.3))
    tree(-1.5, 12, 8, bark, leaf)
    tree(12, 9, 9, bark, leaf)
    for x in (-24, -16, 20, 28, 4):
        pine(x, 30 + x % 5, 9, bark, leaf)
    for x in range(-12, 13, 3):  # stooks
        tent(x + 0.7, 3 + (x % 2) * 2.5, shades((0.75, 0.56, 0.18)), r=0.7, h=1.4)
    figure(3.5, -1, (0.5, 0.12, 0.1))
    for i in range(4):
        cloud(-70 + i * 50, 220, 80 + (i % 2) * 22, 10, (1, 1, 1), emit=0.8)
    haze(0.003, (1, 0.95, 0.8), size=260)
    camera(s, (0, -14, 2.8), (0, 4, 2.6), lens=30)


def toll_gate(s):
    countryside(s, 'grey')
    stone, wood = shades((0.33, 0.33, 0.35), grain=0.35), shades((0.25, 0.17, 0.1), grain=0.4)
    meadow((0.14, 0.2, 0.1), area=(-30, 30, -13, 30), n=12000)
    mesh([(-40, -3.4, 0.37), (40, -3.4, 0.37), (40, -0.6, 0.37), (-40, -0.6, 0.37)], [(0, 1, 2, 3)],
         mat((0.3, 0.25, 0.2), rough=0.4, grain=0.3))
    tower(5.5, 2.4, 1.9, 9, stone, flag=(0.6, 0.1, 0.12))
    wall(7, 16, 3, 0, 3.2, stone, ruin=0.5)
    box((5.4, -0.6, 1.2), (0.3, 0.3, 2.4), wood)
    box((0.8, -0.6, 2.0), (9.4, 0.18, 0.22), [mat((0.6, 0.12, 0.12))], rot=(0, -0.03, 0))
    box((-3.8, -0.6, 1.0), (0.3, 0.3, 2.0), wood)
    for i, x in enumerate((-13, -8.5)):
        wagon(x, -2.2, wood, shades((0.7, 0.64, 0.48)))
    for x, c in ((-5.6, (0.12, 0.3, 0.3)), (2.6, (0.1, 0.1, 0.14)), (3.6, (0.1, 0.1, 0.14))):
        figure(x, -2.0, c)
    rocks((-20, 20, -9, -5), 12, 0.3, stone)
    for x, y in ((-18, 12), (17, 14), (-9, 20), (0, 24)):
        pine(x, y, 8, shades(BARK), shades((0.07, 0.17, 0.1), spread=0.3))
    for i in range(5):
        cloud(-80 + i * 40, 200, 75 + (i % 2) * 18, 13, (0.45, 0.47, 0.5))
    haze(0.006, (0.8, 0.85, 0.9), size=260)
    camera(s, (-1, -19, 2.4), (1.5, 3, 4.6), lens=30)


def war_camp(s):
    countryside(s, 'dusk')
    bark, leaf = shades((0.06, 0.04, 0.05)), shades((0.05, 0.07, 0.08), spread=0.3)
    cloth = shades((0.42, 0.36, 0.3), grain=0.2)
    meadow((0.1, 0.1, 0.09), area=(-30, 30, -13, 30), n=9000)
    spots = [(-9, 3), (-4, 7), (2, 3.5), (7, 8), (11, 2.5), (-13, 9), (0, 12), (14, 12)]
    for x, y in spots:
        tent(x, y, cloth)
    for x, y in ((-6.5, 1.5), (4.6, 1), (9.4, 5), (-1.4, 8.5)):
        fire(x, y, 0.4, 900)
    for x, y in ((-5.4, 0.9), (5.8, 0.6), (0.4, -1.5)):
        figure(x, y, (0.07, 0.06, 0.08))
    box((13.5, 0, 2.6), (0.12, 0.12, 5.2), shades(BARK))
    mesh([(13.6, 0, 5.1), (15.6, 0, 4.8), (15.5, 0, 3.9), (13.6, 0, 4.0)], [(0, 1, 2, 3)], mat((0.6, 0.1, 0.12)))
    for x in range(-28, 30, 4):
        pine(x + (x % 3), 22 + (x % 7), 10, bark, leaf)
    for i in range(4):
        cloud(-70 + i * 50, 220, 60 + (i % 2) * 25, 10, (1.0, 0.45, 0.25), emit=1.2)
    haze(0.008, (1.0, 0.6, 0.45), size=260)
    camera(s, (0, -14, 2.4), (1, 4, 2.6), lens=30)


def burnt_temple(s):
    countryside(s, 'grey')
    ash = shades((0.36, 0.34, 0.31), n=1, grain=0.5)
    char = shades((0.05, 0.045, 0.05), grain=0.5)
    ground(ash)
    blades((-25, 25, -13, 25), 3000, 0.25, shades((0.2, 0.19, 0.17), n=3))
    for x, y, h, b in ((-7, 3, 6.5, False), (-3.5, 5, 7, False), (3.5, 5, 7.4, False), (7.5, 3, 5.4, True),
                       (-10, 8, 3, True), (11, 8, 2, True), (0.5, 9, 4.4, True)):
        column(x, y, h, char, r=0.5, broken=b)
    rocks((-12, 12, -6, 10), 50, 0.45, char)
    for _ in range(14):
        x = random.uniform(-10, 10)
        box((x, random.uniform(-3, 8), 0.2), (random.uniform(1, 3), 0.25, 0.25), char,
            rot=(0, random.uniform(-0.2, 0.2), random.uniform(0, 3)))
    for x, y in ((-2, 0.5), (4, -2), (-6, -3)):
        fire(x, y, 0.12, 40)
    figure(1.2, -1.5, (0.08, 0.08, 0.1))
    blob((1.9, -1.8, 0.25), 0.25, [mat((0.03, 0.03, 0.03))])
    disk((20, 250, 55), 10, (1, 0.96, 0.85), 5)
    for i in range(4):
        cloud(-70 + i * 45, 210, 80 + (i % 2) * 14, 12, (0.6, 0.58, 0.55))
    haze(0.014, (0.85, 0.82, 0.76), size=260)
    camera(s, (0, -14, 2.2), (0, 4, 3.2), lens=30)


def dragon_ridge(s):
    countryside(s, 'red')
    bark, leaf = shades((0.04, 0.03, 0.03)), shades((0.05, 0.04, 0.04), spread=0.3)
    meadow((0.07, 0.06, 0.05), area=(-30, 30, -13, 30), n=7000)
    for x in range(-30, 31, 3):
        pine(x + (x % 4), 14 + (x % 9), 9 + x % 3, bark, leaf)
    for x in range(-34, 36, 3):  # the fire line along the near ridge
        fire(x, 34 + (x % 5), 1.3, 1500)
    house(-7, 3, 4.6, 3.6, 2.4, shades((0.07, 0.05, 0.05)), shades((0.05, 0.04, 0.04)))
    figure(4.5, -1, (0.05, 0.05, 0.06))
    dragon(6, 60, 25, 3.0, (0.02, 0.012, 0.015))
    for i in range(5):
        cloud(-80 + i * 42, 215, 70 + (i % 2) * 22, 11, (0.9, 0.2, 0.12), emit=0.9)
    haze(0.003, (1.0, 0.4, 0.25), size=260)
    camera(s, (0, -14, 2.4), (0, 4, 5.6), lens=30)


def plague_farm(s):
    countryside(s, 'grey')
    bark = shades((0.08, 0.07, 0.07), grain=0.4)
    meadow((0.13, 0.17, 0.11), area=(-30, 30, -13, 30), n=11000)
    house(1, 5, 7, 5, 2.8, shades((0.2, 0.19, 0.18), grain=0.4), shades((0.1, 0.1, 0.11), grain=0.4))
    wagon(9, 1.5, shades((0.15, 0.12, 0.1)), shades((0.72, 0.68, 0.55)))
    for x, y in ((-9, 3), (-14, 9), (14, 7), (-4, 12), (19, 2)):  # bare trees
        trunk(x, y, 5, bark, r=0.3)
        for _ in range(7):
            a = random.uniform(0, 6.3)
            bpy.ops.mesh.primitive_cone_add(vertices=5, radius1=0.09, radius2=0.01, depth=3,
                                            location=(x + math.cos(a) * 0.9, y, 5.4 + random.uniform(-1, 1)),
                                            rotation=(0, math.cos(a) * 0.9, 0))
            bpy.context.object.data.materials.append(bark[0])
    for x in range(-12, 13, 2):  # a fence, leaning
        box((x, -2.5, 0.8), (0.14, 0.14, 1.4), bark, rot=(random.uniform(-0.15, 0.15), random.uniform(-0.15, 0.15), 0))
    box((0, -2.5, 1.0), (24, 0.08, 0.12), bark)
    figure(-2.5, -4.2, (0.1, 0.12, 0.12))
    for i in range(5):
        cloud(-80 + i * 40, 200, 72 + (i % 2) * 16, 13, (0.38, 0.4, 0.4))
    haze(0.012, (0.75, 0.82, 0.78), size=260)
    camera(s, (0, -14, 2.2), (0, 4, 2.8), lens=30)


def capital(s):
    countryside(s, 'dusk')
    stone = shades((0.22, 0.18, 0.24), grain=0.3)
    roof = shades((0.2, 0.08, 0.14))
    meadow((0.08, 0.08, 0.1), area=(-30, 30, -30, 6), n=9000)
    wall(-24, 24, 16, 0, 5, stone, bw=1.6, bh=0.8, depth=1.5)
    for x in range(-22, 23, 4):
        window(x, 15.2, 2.6, w=0.5, h=0.9, glow=20)
    for x, r, h in ((-12, 2.2, 13), (-5, 2.6, 19), (1.5, 3.0, 25), (8, 2.5, 17), (15, 2.1, 12)):
        tower(x, 20, r, h, stone, roof=roof)
    box((1.5, 15.3, 2.2), (3.2, 0.4, 4.4), [mat((0.02, 0.015, 0.02))])
    for x, y, w in ((-15, 8, 5), (-9, 6, 4), (10, 7, 5), (16, 9, 4), (-20, 10, 4), (21, 6, 4)):
        house(x, y, w, 4, 2.6, shades((0.12, 0.1, 0.13)), shades((0.08, 0.06, 0.09)), lit=random.random() < 0.7)
    mesh([(-1.6, -40, 0.37), (1.6, -40, 0.37), (2.8, 15, 0.37), (0.2, 15, 0.37)], [(0, 1, 2, 3)],
         mat((0.2, 0.17, 0.18), grain=0.3))
    figure(0.6, 2, (0.08, 0.08, 0.1))
    disk((-60, 250, 40), 11, (1.0, 0.6, 0.3), 9)
    for i in range(4):
        cloud(-60 + i * 48, 220, 70 + (i % 2) * 28, 10, (1.0, 0.4, 0.25), emit=1.3)
    haze(0.006, (1.0, 0.55, 0.45), size=260)
    camera(s, (0, -34, 3.2), (1, 16, 10), lens=30)


def sails(s):
    countryside(s, 'day')
    water(-4, 400, (0.05, 0.22, 0.34), level=0.2)
    sand = shades((0.75, 0.66, 0.45), n=1, grain=0.25)
    GROUND_BUMPS[0] = 0.12
    g = ground(sand, bumps=0.12)
    g.scale.y = 0.2
    g.location = (0, -10, 0.25)
    rocks((-14, 14, -9, -4.5), 16, 0.4, shades((0.3, 0.3, 0.32), grain=0.4))
    hull, sail = shades((0.08, 0.06, 0.06)), mat((0.62, 0.1, 0.12), grain=0.2, scale=2)
    ship(-7, 14, hull, sail, 1.3)
    ship(6, 24, hull, sail, 1.4)
    ship(17, 44, hull, sail, 1.6)
    ship(-22, 60, hull, sail, 1.6)
    figure(-3.5, -5.5, (0.1, 0.3, 0.3))
    disk((-50, 250, 110), 9, (1, 1, 0.9), 9)
    for i in range(5):
        cloud(-80 + i * 42, 230, 70 + (i % 3) * 20, 11, (1, 1, 1), emit=0.9)
    haze(0.004, (0.85, 0.95, 1.0), size=260)
    camera(s, (0, -14, 2.6), (0, 6, 3.2), lens=30)


def night_village(s):
    countryside(s, 'night')
    stars(260)
    bark, leaf = shades((0.05, 0.05, 0.09)), shades((0.04, 0.09, 0.13), spread=0.3)
    meadow((0.06, 0.12, 0.16), area=(-30, 30, -13, 30), n=8000)
    dark, roof = shades((0.16, 0.15, 0.2), grain=0.3), shades((0.08, 0.08, 0.14))
    for i, (x, y, w) in enumerate(((-11, 5, 5), (-4, 8, 4.4), (4, 4, 5.4), (11, 9, 4.4), (17, 5, 4))):
        house(x, y, w, 4, 2.5, dark, roof, lit=(i == 2))
    for x in range(-28, 30, 5):
        pine(x + (x % 3), 18 + (x % 6), 9, bark, leaf)
    for x, y in ((-16, 2), (8, -1)):
        trunk(x, y, 4.5, bark, r=0.25)
    figure(1.5, -1.5, (0.05, 0.06, 0.09))
    haze(0.004, (0.5, 0.55, 0.9), size=260)
    camera(s, (0, -14, 2.4), (0, 4, 4.4), lens=30)


def the_door(s):
    countryside(s, 'red')
    stone = shades((0.16, 0.14, 0.17), grain=0.4)
    ground(shades((0.07, 0.05, 0.06), n=1, grain=0.5))
    for z in range(8):  # the frame
        box((-2.2, 4, 0.5 + z), (1.2, 1.2, 0.98), stone)
        box((2.2, 4, 0.5 + z), (1.2, 1.2, 0.98), stone)
    box((0, 4, 8.6), (6.6, 1.4, 1.2), stone)
    box((0, 4.3, 4), (3.2, 0.3, 8), [mat((0.01, 0.008, 0.01))])
    box((0.25, 4.1, 4), (0.09, 0.1, 7.8), [mat((1.0, 0.75, 0.4), emit=18)], bevel=0)  # the seam
    lamp((0.25, 3.2, 3), (1.0, 0.6, 0.3), 900, radius=0.2)
    for i in range(4):
        box((0, 2.6 - i * 0.9, 0.48 - i * 0.12), (7.4 + i, 0.9, 0.26), stone)
    rocks((-16, 16, -8, 12), 60, 0.4, stone)
    for x, r, h in ((-20, 1.8, 9), (-13, 1.4, 6), (15, 1.5, 7), (22, 2.0, 11)):
        tower(x, 30, r, h, shades((0.05, 0.03, 0.04)), lit=False, roof=shades((0.04, 0.02, 0.03)))
    for i in range(22):  # the ones who came
        figure(random.uniform(-9, 9), random.uniform(-6, -1.5), (0.04, 0.03, 0.04), h=random.uniform(1.4, 1.8))
    figure(0.3, 0.2, (0.1, 0.3, 0.3))
    for i in range(5):
        cloud(-80 + i * 42, 215, 70 + (i % 2) * 24, 11, (0.7, 0.12, 0.1), emit=0.8)
    haze(0.014, (0.9, 0.3, 0.25), size=260)
    camera(s, (0, -14, 2.0), (0, 4, 4.6), lens=30)


def dawn(s, with_house=False):
    countryside(s, 'gold')
    bark, leaf = shades(BARK, grain=0.4), shades((0.08, 0.3, 0.07), n=8, spread=0.45)
    meadow(area=(-30, 30, -13, 40), n=18000)
    blades((-20, 20, -12, 10), 500, 0.5, shades((0.9, 0.8, 0.3), n=2), w=0.07)  # flowers
    mesh([(-40, -3.4, 0.37), (40, -3.4, 0.37), (40, -1.6, 0.37), (-40, -1.6, 0.37)], [(0, 1, 2, 3)],
         mat((0.5, 0.4, 0.26), grain=0.3))
    if with_house:
        house(3, 6, 6, 4.5, 2.8, shades((0.36, 0.24, 0.14), grain=0.4), shades((0.55, 0.42, 0.18), grain=0.3))
        tree(9.5, 8, 8, bark, leaf)
    else:
        tower(-7, 12, 2.2, 12, shades(STONE, grain=0.3), lit=False, roof=shades((0.3, 0.2, 0.3)))
        tree(4, 9, 8, bark, leaf)
    for x, y in ((-18, 16), (16, 18), (-10, 26), (24, 12), (-26, 10)):
        pine(x, y, 9, bark, leaf)
    figure(-2 if with_house else 6, -2.5, (0.1, 0.3, 0.3))
    disk((40, 250, 30), 12, (1.0, 0.85, 0.5), 9)
    for i in range(4):
        cloud(-70 + i * 50, 220, 75 + (i % 2) * 22, 10, (1, 0.85, 0.7), emit=0.8)
    haze(0.005, (1.0, 0.85, 0.65), size=260)
    camera(s, (0, -14, 2.6), (0, 4, 3.6), lens=30)


def chronicle(s):
    """The book that remembers, alone under the stars."""
    countryside(s, 'night')
    stars(320)
    bark, leaf = shades((0.05, 0.05, 0.09)), shades((0.04, 0.09, 0.13), spread=0.3)
    meadow((0.06, 0.12, 0.16), area=(-30, 30, -13, 30), n=9000)
    wood = shades((0.18, 0.12, 0.08), grain=0.4)
    box((0, 0, 0.75), (0.5, 0.5, 1.5), wood)
    box((0, 0, 1.6), (1.7, 0.12, 1.0), wood, rot=(-0.45, 0, 0))
    page = [mat((1.0, 0.92, 0.7), emit=7)]
    box((-0.42, -0.1, 1.62), (0.75, 0.06, 0.85), page, rot=(-0.45, 0, 0.12), bevel=0)
    box((0.42, -0.1, 1.62), (0.75, 0.06, 0.85), page, rot=(-0.45, 0, -0.12), bevel=0)
    lamp((0, -1.2, 2.3), (1.0, 0.85, 0.55), 220, radius=0.4)
    rocks((-8, 8, -6, 6), 16, 0.35, shades((0.1, 0.1, 0.14)))
    for x in range(-28, 30, 4):
        pine(x + (x % 3), 16 + (x % 8), 9, bark, leaf)
    figure(3.2, -1.0, (0.08, 0.1, 0.16))
    disk((-45, 250, 105), 9, (0.9, 0.93, 1.0), 6)
    haze(0.004, (0.55, 0.6, 0.95), size=260)
    camera(s, (0, -9, 1.9), (0, 2, 2.9), lens=30)


def arena(s, kind):
    """Battle backdrops: open ground low in the frame for the fighters."""
    hour = {'road': 'day', 'wild': 'grey', 'coast': 'day', 'night': 'night'}[kind]
    countryside(s, hour)
    dim = 0.45 if kind == 'night' else (0.7 if kind == 'wild' else 1.0)
    bark = shades(tuple(c * dim for c in BARK), grain=0.4)
    leaf = shades(tuple(c * dim for c in (0.07, 0.26, 0.08)), n=8, spread=0.4)
    if kind == 'coast':
        ground(shades((0.75, 0.66, 0.45), n=1, grain=0.25))
        water(9, 400, (0.05, 0.22, 0.34), level=0.3)
        ship(9, 30, shades((0.08, 0.06, 0.06)), mat((0.62, 0.1, 0.12)), 1.4)
        rocks((-16, 16, 2, 8), 22, 0.6, shades((0.3, 0.3, 0.32), grain=0.4))
    else:
        ground(shades(tuple(c * dim for c in (0.45, 0.36, 0.22)), n=1, grain=0.35))
        blades((-30, 30, 0, 30), 14000, 0.35, shades(tuple(c * dim for c in GRASS), n=5, spread=0.35))
        blades((-30, 30, -13, 0), 900, 0.25, shades(tuple(c * dim for c in GRASS), n=3))
        rocks((-16, 16, 1, 6), 14, 0.4, shades(tuple(c * dim for c in STONE), grain=0.4))
        for x in range(-28, 30, 4 if kind == 'wild' else 7):
            (pine if kind != 'road' else tree)(x + (x % 3), 9 + (x % 8), 9, bark, leaf)
    if kind == 'night':
        stars(260)
        disk((45, 250, 100), 9, (0.9, 0.93, 1.0), 6)
    else:
        for i in range(4):
            cloud(-70 + i * 50, 220, 80 + (i % 2) * 20, 10, (1, 1, 1) if hour == 'day' else (0.5, 0.52, 0.55),
                  emit=0.8 if hour == 'day' else 0)
    haze(0.005, (0.8, 0.85, 0.9), size=260)
    camera(s, (0, -14, 2.4), (0, 4, 4.4), lens=30)


SETS = {
    'prologue_ruin_visit': temple_ruin,
    'prologue_start': chronicle,
    'chapter1_harvest_intro': harvest,
    'event1_toll_trouble': toll_gate,
    'event2_envoy': war_camp,
    'event3_empty_ground': burnt_temple,
    'dragon_smoke': dragon_ridge,
    'event4_cough': plague_farm,
    'event5_kings_health': capital,
    'event6_strange_sails': sails,
    'event7_omens': night_village,
    'event8_revealed': the_door,
    'event8_survived': dawn,
    'event7_survival_coda': lambda s: dawn(s, with_house=True),
    'road_crossroads': crossroads,
    'arena_road': lambda s: arena(s, 'road'),
    'arena_wild': lambda s: arena(s, 'wild'),
    'arena_coast': lambda s: arena(s, 'coast'),
    'arena_night': lambda s: arena(s, 'night'),
}

for i, name in enumerate(NAMES or SETS):
    scene = reset(sum(map(ord, name)))
    GROUND_BUMPS[0] = 0.35
    SETS[name](scene)
    scene.render.filepath = f'{RAW}/{name}.png'
    bpy.ops.render.render(write_still=True)
    lights = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'POINT']
    if lights:  # a second frame with the fires and windows guttering
        for o in lights:
            o.data.energy *= random.uniform(0.5, 0.8)
        scene.render.filepath = f'{RAW}/{name}_b.png'
        bpy.ops.render.render(write_still=True)
