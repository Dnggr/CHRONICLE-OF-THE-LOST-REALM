"""Story pictures built as small 3D sets in Blender, rendered, then cut
down to pixel art.  Run:  blender -b -P tool/blender_art.py -- [name ...]
Output: assets/images/illustrations/<name>.png (pixelating is done by
tool/pixelate.py, which needs Pillow and so runs outside Blender)."""
import pathlib
import math
import random
import sys

import bpy
from mathutils import Vector

RAW = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp'
KEEP_SKY = bool(__import__('os').environ.get('SKY'))
NAMES = sys.argv[sys.argv.index('--') + 2:] if '--' in sys.argv else []


def reset(seed):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(seed)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    # A picture shrunk to 240x135 (SKY=1) has no use for fine grain.
    s.cycles.samples = int(__import__('os').environ.get('SAMPLES', 24)) if KEEP_SKY else 64
    s.render.threads_mode = 'AUTO'
    s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y = (480, 270) if KEEP_SKY else (768, 432)
    # The sky is painted afterwards by tool/pixelate.py: render it clear.
    # SKY=1 keeps it, for the 240x135 pictures that ship
    # (straight shrink, no painted sky) so new ones match the old.
    s.render.film_transparent = not __import__('os').environ.get('SKY')
    INFO.clear()
    INFO.update(hour='day', interior=False, lights=[])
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
    for f in o.data.polygons:
        f.use_smooth = True
    return o


def foliage(center, spread, n, r, mats):
    clumps = []
    for _ in range(n):
        p = Vector(center) + Vector((random.gauss(0, spread[0]), random.gauss(0, spread[1]),
                                     random.gauss(0, spread[2])))
        k = r * random.uniform(0.5, 1.2)
        blob(p, k, mats)
        clumps.append((p, k))
    leaves(clumps, [paint_of(m) for m in mats], max(0.08, min(0.3, r * 0.13)))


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
    litter(paint_of(mats[0]), bumps, size)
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
    if max(top) < 0.01:
        INFO['interior'] = True  # a black sky means a room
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
    o['haze'] = True


INFO = {}
SHOT = ['eye']


def reframe(loc, look, lens, shot):
    """The sets were all built for one eye-level camera. A shot moves
    that camera: 'low' crouches in the grass and looks up, 'high' climbs
    and looks down at three-quarters, 'left'/'right' swing round the
    subject, 'wide' steps back and drops the horizon so the sky takes
    the frame, 'dutch' tilts it, 'close' pushes in."""
    L, T = Vector(loc), Vector(look)
    roll = 0.0
    d = T - L
    flat = Vector((d.x, d.y, 0)).normalized()
    side = Vector((flat.y, -flat.x, 0))
    if shot == 'low':
        L = L + flat * 3.0 + side * 1.2
        L.z = max(0.75, L.z * 0.3) if L.z < 6 else L.z * 0.55
        T = T + Vector((0, 0, 2.2))
        lens, roll = 20, -2.5
    elif shot == 'high':
        L = L - flat * 3 + side * 5 + Vector((0, 0, 7))
        T = T - Vector((0, 0, 1.4))
        lens = 24
    elif shot in ('left', 'right'):
        k = 1 if shot == 'right' else -1
        L = L + flat * 3.5 + side * (7.5 * k) + Vector((0, 0, 0.6))
        T = T - side * (1.5 * k)
        lens = 24
    elif shot == 'wide':
        L = L - flat * 3 + Vector((0, 0, -0.6 if L.z > 2 else 0))
        T = T + Vector((0, 0, 3.4))
        lens = 18
    elif shot == 'dutch':
        L = L + side * 2 + flat * 1.5
        T = T + Vector((0, 0, 0.8))
        lens, roll = 22, 7.0
    elif shot == 'close':
        L = L + flat * 4 + Vector((0, 0, -0.4))
        lens = 34
    return L, T, lens, roll


def camera(scene, loc, look, lens=32):
    L, T, lens, roll = reframe(loc, look, lens, SHOT[0])
    bpy.ops.object.camera_add(location=L)
    cam = bpy.context.object
    cam.data.lens = lens
    d = T - L
    q = d.to_track_quat('-Z', 'Y')
    cam.rotation_euler = q.to_euler()
    if roll:
        cam.rotation_mode = 'QUATERNION'
        from mathutils import Quaternion
        cam.rotation_quaternion = q @ Quaternion((0, 0, 1), math.radians(roll))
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
    if y < FAR:
        b = Bits('roots', x, y)
        c = paint_of(bark[0])
        for k in range(5):
            b.block((x + (k - 2) * h * 0.028, y - h * 0.03, h * 0.05), (h * 0.02, h * 0.05, h * 0.12), tone(c, 1.3), rot=(0.4, (k - 2) * -0.35, 0))
        for k in range(9):
            b.block((x + b.r.uniform(-0.03, 0.03) * h, y - h * 0.042, h * (0.12 + k * 0.05)), (h * 0.007, h * 0.01, h * 0.05), tone(c, b.r.choice((0.5, 1.6))))
        b.done()


def pine(x, y, h, bark, leaf):
    trunk(x, y, h * 0.3, bark, r=h * 0.03)
    for i in range(5):
        bpy.ops.mesh.primitive_cone_add(
            vertices=9, radius1=h * (0.24 - i * 0.04), radius2=0, depth=h * 0.3,
            location=(x, y, h * (0.3 + i * 0.15)), rotation=(0, 0, random.uniform(0, 3)))
        bpy.context.object.data.materials.append(random.choice(leaf))
    if y < FAR:
        b = Bits('needles', x, y)
        c = paint_of(leaf[0])
        for i in range(5):
            w, low = h * (0.25 - i * 0.04), h * (0.15 + i * 0.15)
            for k in range(3):  # three skirts to a tier
                q = w * (1 - k * 0.3)
                for j in range(11):
                    a = (j / 10 - 0.5) * 3.0
                    px, py = x + math.sin(a) * q, y - math.cos(a) * q
                    s = h * 0.026
                    b.slip([(px - s, py, low + k * h * 0.085 + s), (px + s, py, low + k * h * 0.085 + s),
                            (px * 1.0 + math.sin(a) * s, py - s * 0.6, low + k * h * 0.085 - s * 1.5)],
                           tone(c, b.r.choice((0.6, 0.85, 1.4, 1.9))))
        b.done()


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
    if y <= 80:  # a wood along the nearer ridge
        b = Bits('ridge', y, seed)
        c = tone(paint_of(material), 0.72)
        for _ in range(170):
            i = b.r.randrange(n)
            x, _, z = verts[i * 2 + 1]
            s = height * b.r.uniform(0.05, 0.13)
            z -= b.r.uniform(0, height * 0.12)
            b.slip([(x - s * 0.4, y - 0.3, z - s * 0.4), (x + s * 0.4, y - 0.3, z - s * 0.4), (x, y - 0.3, z + s)], tone(c, b.r.uniform(0.85, 1.15)))
        b.done()
    return mesh(verts, faces, material)


def water(y0, y1, color, level=0.0, width=200):
    m = mat(color, rough=0.12, grain=0.35, scale=1.4)
    ripples(y0, y1, color, level)
    return mesh([(-width / 2, y0, level), (width / 2, y0, level),
                 (width / 2, y1, level), (-width / 2, y1, level)], [(0, 1, 2, 3)], m)


def disk(loc, r, color, emit):
    """Sun or moon. Here it only lights; tool/paint.py paints it, unless it
    hangs near enough to be a thing in the set."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc)
    o = bpy.context.object
    o.data.materials.append(mat(color, emit=emit))
    far = Vector(loc).length > 90
    o.visible_camera = KEEP_SKY and not far
    if far or not KEEP_SKY:
        INFO['lights'].append([*loc, r, *color])


def stars(n, emit=6):
    m = mat((1, 0.97, 0.85), emit=emit)
    verts, faces = [], []
    for _ in range(n):
        x, z, s = random.uniform(-260, 260), random.uniform(10, 200), random.uniform(0.25, 0.6)
        k = len(verts)
        verts += [(x - s, 300, z - s), (x + s, 300, z - s), (x + s, 300, z + s), (x - s, 300, z + s)]
        faces.append((k, k + 1, k + 2, k + 3))
    mesh(verts, faces, m).visible_camera = KEEP_SKY  # else painted instead
    INFO['stars'] = True


def cloud(x, y, z, size, color, emit=0.0):
    m = [mat(color, emit=emit)]
    for _ in range(9):
        o = blob((x + random.gauss(0, size * 1.6), y, z + random.gauss(0, size * 0.2)),
                 size * random.uniform(0.6, 1.2), m, squash=0.45)
        o.scale.x = 2.2
        o.visible_shadow = False  # or the whole land sits in cloud shadow
        o.visible_camera = False  # painted afterwards
    INFO['clouds'] = INFO.get('clouds', 0) + 1


def window(x, y, z, w=0.35, h=0.5, glow=10, color=(1.0, 0.7, 0.3)):
    box((x, y, z), (w, 0.08, h), [mat(color, emit=1.7)], bevel=0)
    panes(x, y - 0.04, z, w, h)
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
    facade(x, y, 0, w, d, h, w * 0.42, e, paint_of(walls[0]), paint_of(roof[0]))
    if chimney:
        box((x + w * 0.28, y, h + w * 0.3), (0.5, 0.5, 1.4), walls)
        b = Bits('chimney', x, y)
        b.block((x + w * 0.28, y, h + w * 0.3 + 0.7), (0.66, 0.66, 0.12), (0.3, 0.27, 0.27))
        for k in range(8):
            b.block((x + w * 0.28 + (-0.12 if k % 2 else 0.12), y - 0.26, h + w * 0.3 - 0.55 + k * 0.16), (0.2, 0.03, 0.1),
                    tone((0.42, 0.3, 0.27), b.r.uniform(0.7, 1.3)))
        b.done()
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


def cone(loc, r1, r2, depth, m, rot=(0, 0, 0), verts=8):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth,
                                    location=loc, rotation=rot)
    o = bpy.context.object
    o.data.materials.append(m)
    return o


def ball(loc, r, m, scale=(1, 1, 1), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=r, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = scale
    o.data.materials.append(m)
    for f in o.data.polygons:
        f.use_smooth = True
    return o


SKINS = [(0.78, 0.58, 0.42), (0.6, 0.42, 0.3), (0.85, 0.68, 0.55), (0.45, 0.3, 0.2)]
HAIRS = [(0.12, 0.08, 0.05), (0.3, 0.16, 0.07), (0.5, 0.48, 0.45), (0.05, 0.04, 0.04), (0.55, 0.4, 0.15)]


def tube(b, rings, color, n=14, folds=0, deep=0.0):
    """A soft shape through [rings] of (x, y, z, rx, ry), low to high.
    [folds] pleats it, [deep] is how far the pleats cut in at the hem."""
    for i in range(len(rings) - 1):
        for k in range(n):
            quad = []
            for q, w in ((0, k), (0, k + 1), (1, k + 1), (1, k)):
                x, y, z, rx, ry = rings[i + q]
                a = w / n * math.tau
                cut = 1 - deep * (1 - (i + q) / (len(rings) - 1)) * (0.5 + 0.5 * math.cos(folds * a)) if folds else 1
                quad.append((x + math.cos(a) * rx * cut, y + math.sin(a) * ry * cut, z))
            mid = (k + 0.5) / n * math.tau
            b.slip(quad, tone(color, 1.12 - 0.42 * (0.5 + 0.5 * math.cos(folds * mid)) if folds else 1.0))


def limb(b, points, color, n=7):
    """An arm or a leg: (x, y, z, r) from one end to the other."""
    tube(b, [(x, y, z, r, r) for x, y, z, r in points], color, n)


def body(x, y, h, cloth, back=False, hair=None, skirt=False, hood=False, cloak=False, z=0.0, skin=None):
    """A person: legs, a waisted tunic, bent arms with hands, a neck, a head
    with hair or a hood. [back] turns them away from the camera."""
    skin = skin or random.choice(SKINS)
    for _ in range(6):
        random.choice((0,))  # the old block bodies drew six more dice: keep every set where it was
    locks = hair or (cloth if hood else random.choice(HAIRS))
    b = Bits('body', x, y, h)
    r = b.r
    f = 1 if back else -1
    low = tone(cloth, 0.5)
    at = lambda dx, dy, dz: (x + dx * h, y + dy * h, z + dz * h)
    step = r.uniform(0.01, 0.045)
    if skirt:
        tube(b, [(*at(0, 0, 0.03), h * 0.2, h * 0.17), (*at(0, 0, 0.25), h * 0.155, h * 0.13),
                 (*at(0, 0, 0.5), h * 0.095, h * 0.07)], low, 18, 9, 0.16)
    else:
        for s in (-1, 1):
            limb(b, [(*at(s * 0.07, s * step, 0.02), h * 0.042), (*at(s * 0.066, s * step * 0.6, 0.24), h * 0.047),
                     (*at(s * 0.055, 0, 0.45), h * 0.062)], low)
        tube(b, [(*at(0, 0, 0.32), h * 0.15, h * 0.112), (*at(0, 0, 0.5), h * 0.103, h * 0.075)], tone(cloth, 0.86), 16, 8, 0.12)
    tube(b, [(*at(0, 0, 0.46), h * 0.107, h * 0.08), (*at(0, 0, 0.52), h * 0.104, h * 0.074),
             (*at(0, 0, 0.66), h * 0.136, h * 0.088), (*at(0, 0, 0.735), h * 0.142, h * 0.076),
             (*at(0, 0, 0.775), h * 0.06, h * 0.05)], cloth, 14)
    tube(b, [(*at(0, 0, 0.485), h * 0.112, h * 0.084), (*at(0, 0, 0.52), h * 0.11, h * 0.082)], (0.12, 0.08, 0.05), 14)
    if not cloak:
        lift = r.choice((0.0, 0.0, 0.05, 0.11))  # one hand resting on something, or not
        for s in (-1, 1):
            up = lift if s > 0 else 0
            limb(b, [(*at(s * (0.2 - up * 0.7), f * (0.035 + up), 0.435 + up * 0.7), h * 0.027), (*at(s * 0.188, -f * 0.015, 0.585), h * 0.036),
                     (*at(s * 0.142, 0, 0.745), h * 0.046)], tone(cloth, 0.93))
            limb(b, [(*at(s * (0.2 - up * 0.7), f * (0.04 + up), 0.39 + up * 0.7), h * 0.02), (*at(s * (0.2 - up * 0.7), f * (0.037 + up), 0.42 + up * 0.7), h * 0.032),
                     (*at(s * (0.2 - up * 0.7), f * (0.035 + up), 0.45 + up * 0.7), h * 0.022)], skin)
    limb(b, [(*at(0, 0, 0.75), h * 0.04), (*at(0, 0, 0.83), h * 0.034)], skin, 8)
    if hood:
        tube(b, [(*at(0, 0, 0.7), h * 0.165, h * 0.115), (*at(0, 0, 0.775), h * 0.1, h * 0.09),
                 (*at(0, 0, 0.83), h * 0.1, h * 0.1), (*at(0, 0, 0.9), h * 0.108, h * 0.112),
                 (*at(0, 0, 0.965), h * 0.078, h * 0.085), (*at(0, -0.02 * f, 1.01), h * 0.03, h * 0.036),
                 (*at(0, -0.05 * f, 1.02), h * 0.004, h * 0.004)], tone(cloth, 1.06), 12)
        if not back:
            tube(b, [(*at(0, -0.055, 0.8), h * 0.05, h * 0.05), (*at(0, -0.062, 0.86), h * 0.07, h * 0.06),
                     (*at(0, -0.055, 0.93), h * 0.045, h * 0.045)], (0.05, 0.035, 0.04), 10)  # a face in shadow
    if cloak:
        sway = r.uniform(-0.03, 0.03)
        tube(b, [(*at(sway, f * -0.02, 0.09), h * 0.225, h * 0.16), (*at(sway * 0.5, f * -0.015, 0.4), h * 0.19, h * 0.135),
                 (*at(0, 0, 0.66), h * 0.168, h * 0.112), (*at(0, 0, 0.77), h * 0.07, h * 0.065)], cloth, 26, 13, 0.14)
    b.done()
    ball(at(0, 0, 0.872), h * 0.1, mat(skin), scale=(0.9, 0.95, 1.1))
    if not hood:
        ball(at(0, -f * 0.026, 0.898), h * 0.104, mat(locks), scale=(1, 1, 0.98))
        if skirt or r.random() < 0.25:  # long hair, down the back
            b = Bits('hair', x, y, h)
            tube(b, [(*at(0, -f * 0.075, 0.66), h * 0.05, h * 0.02), (*at(0, -f * 0.065, 0.76), h * 0.088, h * 0.04),
                     (*at(0, -f * 0.03, 0.89), h * 0.102, h * 0.085)], tone(locks, 0.85), 12, 6, 0.2)
            b.done()
    dress(x, y, h, cloth, locks, skirt, hood, cloak, back, z)


def figure(x, y, cloak, h=1.7, pack=True, staff=True, hood=None, z=0.0):
    """Someone seen from behind. With a pack they are a traveller:
    hooded and cloaked, usually with a staff."""
    hood = pack if hood is None else hood
    body(x, y, h, cloak, back=True, hood=hood, cloak=hood, z=z)
    if pack:
        box((x, y - h * 0.15, z + h * 0.62), (h * 0.2, h * 0.1, h * 0.24), [mat((0.3, 0.2, 0.1))])
        b = Bits('pack', x, y)
        b.block((x, y - h * 0.16, z + h * 0.765), (h * 0.24, h * 0.09, h * 0.07), (0.55, 0.42, 0.28))  # bedroll
        for k in (-0.055, 0.055):
            b.block((x + k * h, y - h * 0.205, z + h * 0.63), (h * 0.018, h * 0.012, h * 0.26), (0.14, 0.09, 0.05))
        b.block((x, y - h * 0.204, z + h * 0.67), (h * 0.19, h * 0.012, h * 0.02), (0.45, 0.32, 0.17))
        b.block((x + h * 0.12, y - h * 0.17, z + h * 0.54), (h * 0.04, h * 0.04, h * 0.05), (0.75, 0.7, 0.6))  # a cup
        b.done()
    if staff:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.03, depth=h * 1.1,
                                            location=(x + h * 0.27, y, z + h * 0.55))
        bpy.context.object.data.materials.append(mat((0.2, 0.13, 0.07)))


def person(x, y, cloth, h=1.65, hair=None, tool=None, skirt=False, z=0.0, skin=None):
    """Someone facing us."""
    body(x, y, h, cloth, hair=hair, skirt=skirt, z=z, **({'skin': skin} if skin else {}))
    if tool:
        box((x + h * 0.24, y, z + tool / 2), (0.05, 0.05, tool), [mat((0.2, 0.13, 0.07))], bevel=0)


def sheep(x, y, wool, s=1.0, face=(0.08, 0.07, 0.07)):
    d = random.choice((-1, 1))
    fm = mat(face)
    blob((x, y, 0.55 * s), 0.42 * s, wool, squash=0.8).scale.x = 1.35
    ball((x + d * 0.6 * s, y - 0.05, 0.72 * s), 0.16 * s, fm, scale=(1.3, 0.9, 0.9))
    for dx in (-0.3, 0.3):
        box((x + dx * s, y, 0.15 * s), (0.08 * s, 0.08 * s, 0.3 * s), [fm], bevel=0)
    b = Bits('sheep', x, y)
    for k in (-1, 1):
        b.block((x + d * 0.52 * s, y - 0.05 + k * 0.17 * s, 0.8 * s), (0.08 * s, 0.14 * s, 0.05 * s), tone(face, 1.6))
    b.block((x + d * 0.68 * s, y - 0.2 * s, 0.76 * s), (0.04 * s, 0.03, 0.04 * s), (0.9, 0.85, 0.6))
    for _ in range(16):
        b.block((x + b.r.uniform(-0.45, 0.45) * s, y - 0.4 * s, (0.55 + b.r.uniform(-0.2, 0.25)) * s), (0.1 * s, 0.05, 0.07 * s), tone(paint_of(wool[0]), b.r.choice((0.7, 0.85, 1.15))))
    b.done()


def horse(x, y, color, d=-1, s=1.0):
    m = mat(color)
    for _ in range(4):  # the four throws the old legs took: see Bits
        random.choice([m])
    dark = tone(color, 0.38)
    tail = mat(tuple(c * 0.5 for c in color))
    dice = random.getstate()
    at = lambda u, z, v=0.0: (x + d * u * s, y + v * s, z * s)
    ball(at(0, 1.2), 0.42 * s, m, scale=(1.75, 0.86, 0.95))  # barrel
    ball(at(-0.58, 1.27), 0.43 * s, m, scale=(1.0, 0.92, 1.05))  # haunch
    ball(at(0.56, 1.2), 0.4 * s, m, scale=(0.95, 0.9, 1.1))  # chest
    cone(at(0.84, 1.6), 0.33 * s, 0.17 * s, 0.85 * s, m, rot=(0, d * 0.72, 0))
    ball(at(1.14, 1.96), 0.2 * s, m, scale=(1.15, 0.8, 1.0))  # cheek
    cone(at(1.33, 1.82), 0.17 * s, 0.1 * s, 0.42 * s, m, rot=(0, d * 2.05, 0))  # muzzle
    for u, lean in ((0.6, 0.06), (-0.66, -0.16)):
        for v in (-0.17, 0.17):
            step = 0.1 if v > 0 else -0.04
            cone(at(u + step, 0.83, v), 0.09 * s, 0.17 * s, 0.6 * s, m, rot=(0, d * lean, 0))
            cone(at(u + step * 1.2, 0.33, v), 0.055 * s, 0.085 * s, 0.6 * s, m, rot=(0, -d * lean * 0.6, 0))
    cone(at(-1.05, 0.98), 0.03 * s, 0.13 * s, 0.85 * s, tail, rot=(0, -d * 0.22 + math.pi, 0))
    random.setstate(dice)
    b = Bits('horse', x, y)
    for i in range(7):  # mane
        b.block(at(0.56 + i * 0.085, 1.68 + i * 0.075, -0.06), (0.17 * s, 0.16 * s, 0.24 * s), tone(dark, b.r.uniform(0.7, 1.4)), rot=(0, d * 0.72, 0))
    b.block(at(1.24, 2.1), (0.12 * s, 0.1 * s, 0.14 * s), dark)  # forelock
    for v in (-0.08, 0.08):
        b.block(at(1.08, 2.2, v), (0.07 * s, 0.05 * s, 0.17 * s), color)
    b.block(at(1.22, 1.99, -0.16), (0.06 * s, 0.04 * s, 0.07 * s), (0.03, 0.02, 0.02))
    b.block(at(1.49, 1.74, -0.06), (0.08 * s, 0.14 * s, 0.13 * s), tone(color, 0.5))
    b.block(at(1.34, 1.83, -0.12), (0.05 * s, 0.12 * s, 0.32 * s), (0.2, 0.1, 0.06))  # bridle and rein
    b.block(at(0.92, 1.62, -0.24), (0.86 * s, 0.03 * s, 0.035 * s), (0.2, 0.1, 0.06), rot=(0, -d * 0.35, 0))
    for u in (0.6, -0.66):
        for v in (-0.17, 0.17):
            step = 0.12 if v > 0 else -0.05
            b.block(at(u + step, 0.17, v), (0.13 * s, 0.13 * s, 0.12 * s), tone(color, 1.5))
            b.block(at(u + step + 0.02, 0.05, v), (0.16 * s, 0.15 * s, 0.11 * s), (0.07, 0.05, 0.05))
    b.block(at(0, 1.5), (0.66 * s, 0.8 * s, 0.26 * s), (0.42, 0.14, 0.12))
    b.block(at(0, 1.36, -0.37), (0.6 * s, 0.05 * s, 0.3 * s), (0.42, 0.14, 0.12))
    b.block(at(0, 1.23, -0.39), (0.62 * s, 0.05 * s, 0.05 * s), (0.75, 0.6, 0.3))
    b.block(at(0, 1.67), (0.44 * s, 0.46 * s, 0.13 * s), (0.22, 0.13, 0.08))
    b.done()


def fire(x, y, size=0.4, watts=400, z=0.0):
    for i in range(5):
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=size * random.uniform(0.3, 0.6), radius2=0,
                                        depth=size * random.uniform(1, 2.2),
                                        location=(x + random.uniform(-size, size) * 0.4, y, z + size * 0.8))
        bpy.context.object.data.materials.append(mat((1.0, 0.3 + i * 0.1, 0.05 + i * 0.03), emit=1.9))
    b = Bits('fire', x, y)
    for k in range(3):  # its heart
        cone((x + b.r.uniform(-0.2, 0.2) * size, y - size * 0.3, z + size * 0.45), size * 0.18, 0, size * b.r.uniform(0.6, 1.1),
             mat((1.0, 0.86, 0.45), emit=2.2), verts=5)
    if z <= 0.5 and size >= 0.2:  # logs, and a ring of stones
        for k in (-1, 1):
            b.block((x, y - size * 0.35, z + size * 0.12), (size * 2.3, size * 0.3, size * 0.26), (0.16, 0.09, 0.05), rot=(0, k * 0.2, k * 0.5))
        for k in range(9):
            a = k * 0.7
            b.block((x + math.cos(a) * size * 1.5, y + math.sin(a) * size * 1.2, z + size * 0.05), (size * 0.5, size * 0.4, size * 0.4),
                    tone((0.3, 0.28, 0.28), b.r.uniform(0.7, 1.3)), rot=(0, 0, a))
    b.done()
    lamp((x, y - 0.3, z + size * 1.4), (1.0, 0.55, 0.2), watts, radius=0.5)


def torch(x, y, z, watts=150):
    box((x, y, z / 2), (0.06, 0.06, z), [mat((0.15, 0.1, 0.06))], bevel=0)
    fire(x, y, 0.14, watts, z=z)


def hut(x, y, z, w, d, h, walls, roof, lit=True):
    """A plain house that can stand at any height."""
    box((x, y, z + h / 2), (w, d, h), walls)
    e = 0.2
    v = [(x - w / 2 - e, y - d / 2 - e, z + h), (x + w / 2 + e, y - d / 2 - e, z + h),
         (x + w / 2 + e, y + d / 2 + e, z + h), (x - w / 2 - e, y + d / 2 + e, z + h),
         (x - w / 2 - e, y, z + h + w * 0.4), (x + w / 2 + e, y, z + h + w * 0.4)]
    mesh(v, [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], random.choice(roof))
    facade(x, y, z, w, d, h, w * 0.4, e, paint_of(walls[0]), paint_of(roof[0]))
    if lit:
        box((x + w * 0.15, y - d / 2 - 0.04, z + h * 0.55), (w * 0.16, 0.08, h * 0.3),
            [mat((1.0, 0.7, 0.3), emit=1.7)], bevel=0)
        panes(x + w * 0.15, y - d / 2 - 0.08, z + h * 0.55, w * 0.16, h * 0.3)


def crag(x, y, h, w, mats, snow=None):
    """A faceted rock that narrows to a peak."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1, location=(x, y, 0))
    o = bpy.context.object
    for v in o.data.vertices:
        v.co *= random.uniform(0.72, 1.25)
        if v.co.z > 0:
            v.co.x *= 1 - v.co.z * 0.55
            v.co.y *= 1 - v.co.z * 0.55
    o.scale = (w, w, h)
    o.data.materials.append(random.choice(mats))
    if snow:
        blob((x, y, h * 0.9), w * 0.33, [snow], squash=0.5)


def wheel(x, y, z, r, m):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=r * 0.1, major_segments=16,
                                     minor_segments=6, location=(x, y, z), rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(m)
    for i in range(4):
        box((x, y, z), (r * 2, 0.05, 0.06), [m], rot=(0, i * math.pi / 4, 0), bevel=0)


def bare_tree(x, y, h, bark):
    trunk(x, y, h, bark, r=h * 0.06)
    for _ in range(8):
        a = random.uniform(0, 6.3)
        cone((x + math.cos(a) * h * 0.18, y, h * 1.05 + random.uniform(-0.2, 0.2) * h), h * 0.018, 0.01,
             h * 0.6, bark[0], rot=(0, math.cos(a) * 0.9, 0), verts=5)


def jar(x, y, clay, h=1.7):
    m = random.choice(clay)
    ball((x, y, h * 0.45), h * 0.3, m, scale=(1, 1, 1.45))
    cone((x, y, h * 0.92), h * 0.2, h * 0.12, h * 0.2, m, verts=10)
    ball((x, y, h * 1.03), h * 0.13, mat((0.75, 0.65, 0.4)), scale=(1, 1, 0.4))
    ball((x, y - h * 0.29, h * 0.55), h * 0.07, mat((0.85, 0.6, 0.15)), scale=(1, 0.3, 1))


def tent(x, y, cloth, r=1.6, h=2.2):
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r, radius2=0.05, depth=h, location=(x, y, h / 2),
                                    rotation=(0, 0, random.uniform(0, 1)))
    bpy.context.object.data.materials.append(random.choice(cloth))
    mesh([(x - 0.35, y - r * 0.88, 0), (x + 0.35, y - r * 0.88, 0), (x, y - r * 0.6, h * 0.55)], [(0, 1, 2)],
         mat((0.03, 0.02, 0.02)))
    b = Bits('tent', x, y)
    c = paint_of(cloth[0])
    for a in (-1.25, -0.6, 0.6, 1.25):  # seams and a hem
        px, py = math.sin(a) * r, -math.cos(a) * r
        b.slip([(x + px - 0.03, y + py - 0.02, 0.05), (x + px + 0.03, y + py - 0.02, 0.05), (x + 0.02, y - 0.06, h * 0.97), (x - 0.02, y - 0.06, h * 0.97)], tone(c, 0.55))
        b.slip([(x + px * 1.02, y + py * 1.02, 0.1), (x + px * 1.5, y + py * 1.5, 0.02), (x + px * 1.5, y + py * 1.5, 0.05), (x + px * 1.02, y + py * 1.02, 0.5)], tone(c, 0.7))
    for k in (-1, 1):
        b.block((x + k * 0.09, y, h + 0.12), (0.05, 0.05, 0.5), (0.25, 0.16, 0.09), rot=(0, k * 0.35, 0))
    b.block((x + r * 0.42, y - r * 0.55, h * 0.36), (0.3, 0.03, 0.26), tone(c, 1.45), rot=(-0.55, 0.3, 0))
    b.done()


def wagon(x, y, wood, cover):
    box((x, y, 0.75), (2.6, 1.3, 0.35), wood)
    if cover is None:  # an open cart
        for k in (-1, 1):
            box((x, y + k * 0.62, 1.1), (2.6, 0.08, 0.4), wood)
            box((x + k * 1.27, y, 1.1), (0.08, 1.3, 0.4), wood)
    else:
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
    if y < 90:
        b = Bits('ship', x, y)
        c, k0 = paint_of(sail), paint_of(hull[0])
        for q in (-1.0, 0.0, 1.0):  # cloths of the sail
            b.block((x + q * s, y - 0.55 * s, 3.3 * s), (0.09 * s, 0.03, 3.2 * s), tone(c, 0.62))
        b.block((x, y - 0.1 * s, 5.0 * s), (3.4 * s, 0.12 * s, 0.14 * s), tone(k0, 1.4))
        b.block((x, y - 0.9 * s, 0.5 * s), (6.0 * s, 0.1 * s, 0.12 * s), tone(k0, 2.0))
        for q in range(8):  # shields along the side
            b.block((x + (q - 3.5) * 0.7 * s, y - 0.98 * s, 0.62 * s), (0.42 * s, 0.06, 0.42 * s), tone(c, 1.35) if q % 2 else (0.6, 0.55, 0.45))
        b.slip([(x, y, 5.6 * s), (x + 1.1 * s, y, 5.4 * s), (x, y, 5.2 * s)], tone(c, 1.3))
        for q in (-1, 1):
            b.slip([(x, y, 5.4 * s), (x + q * 3.0 * s, y, 0.8 * s), (x + q * 3.0 * s + 0.05 * s, y, 0.8 * s)], tone(k0, 0.8))
        b.done()


def dragon(x, y, z, s, color, yaw=0.0, tilt=0.6, flip=False, emit=0.0):
    """Seen from the side, facing +x: a long spine from tail to head,
    a ridge of spikes, four legs, and two raised wings with scalloped
    edges. [tilt] leans the wings out from upright."""
    m = mat(color, rough=0.55, emit=emit)
    cy, sy, f = math.cos(yaw), math.sin(yaw), (-1 if flip else 1)

    def T(p):
        px, py, pz = p[0] * f * s, p[1] * s, p[2] * s
        return (x + px * cy - py * sy, y + px * sy + py * cy, z + pz)

    spine = [(-7.2, -0.9, 0.06), (-6, -0.5, 0.14), (-5, -0.25, 0.24), (-4, -0.1, 0.36), (-3, 0, 0.52),
             (-2, 0.05, 0.78), (-1, 0.1, 1.0), (0, 0.15, 1.05), (1, 0.25, 0.9), (1.8, 0.6, 0.62),
             (2.4, 1.1, 0.48), (2.9, 1.7, 0.4), (3.3, 2.3, 0.36), (3.8, 2.8, 0.34)]
    verts, faces = [], []
    small, dark = Bits('dragon', x, y), tone(color, 0.4)

    def tri(a, b, c):
        k = len(verts)
        verts.extend([T(a), T(b), T(c)])
        faces.append((k, k + 1, k + 2))

    for (x0, z0, r0), (x1, z1, r1) in zip(spine, spine[1:]):
        for k in range(3):
            t = k / 3
            ball(T((x0 + (x1 - x0) * t, 0, z0 + (z1 - z0) * t)), (r0 + (r1 - r0) * t) * s, m)
        tri((x0 - 0.3, 0, z0 + r0 * 0.7), (x0 + 0.3, 0, z0 + r0 * 0.7), (x0 - 0.25, 0, z0 + r0 * 1.5 + 0.2))
    tri((-7.2, 0, -0.9), (-8.3, 0, -0.5), (-8.0, 0, -1.5))  # tail spade
    ball(T((4.5, 0, 2.85)), 0.42 * s, m, scale=(1.9, 0.8, 0.7), rot=(0, 0, yaw))  # skull
    ball(T((4.6, 0, 2.6)), 0.3 * s, m, scale=(1.9, 0.7, 0.5), rot=(0, f * 0.25, yaw))  # jaw
    for side in (-1, 1):
        tri((4.3, side * 0.2, 3.05), (3.9, side * 0.2, 2.95), (3.0, side * 0.3, 3.9))  # horn
        ball(T((4.8, side * 0.3, 2.98)), 0.09 * s, mat((1.0, 0.6, 0.1), emit=12))  # eye
        for lx in (1.0, -1.5):
            cone(T((lx, side * 0.6, -1.0)), 0.13 * s, 0.42 * s, 1.9 * s, m)
            ball(T((lx + 0.2, side * 0.6, -1.95)), 0.3 * s, m, scale=(1.5, 1, 0.5), rot=(0, 0, yaw))
        t = tilt if side < 0 else tilt * 0.45
        P = lambda u, v: (u, side * (v - 0.9) * math.sin(t), 0.9 + (v - 0.9) * math.cos(t))
        S, W, B = (0.6, 0.9), (1.4, 3.6), (-1.8, 0.6)
        tips = [(3.4, 5.6), (0.9, 6.4), (-1.9, 5.4), (-3.8, 3.5), B]
        for a, b in zip(tips, tips[1:]):
            mid = ((a[0] + b[0]) / 2 * 0.72 + W[0] * 0.28, (a[1] + b[1]) / 2 * 0.72 + W[1] * 0.28)
            tri(P(*W), P(*a), P(*mid))
            tri(P(*W), P(*mid), P(*b))
        tri(P(*S), P(*W), P(*B))
        tri(P(*S), P(*W), P(3.4, 5.6))
        for a in tips:  # the long bones of the wing
            p, q = P(*W), P(*a)
            for j in range(46):
                u = (j + 0.5) / 46
                small.block(T(tuple(p[i] + (q[i] - p[i]) * u + (0, -0.06 * side * side, 0)[i] for i in range(3))),
                            (0.12 * s * (1.1 - u * 0.6),) * 3, tone(color, 0.55))
    pale = tone(tuple(c * 0.6 + k for c, k in zip(color, (0.3, 0.22, 0.1))), 1.0)
    for (x0, z0, r0), (x1, z1, r1) in zip(spine[3:], spine[4:]):
        for k in range(2):
            u = k / 2
            cx, cz, rr = x0 + (x1 - x0) * u, z0 + (z1 - z0) * u, r0 + (r1 - r0) * u
            small.block(T((cx, -rr * 0.55, cz - rr * 0.72)), (0.34 * s, 0.3 * s * rr, 0.13 * s), pale)
            for j in range(4):  # scales down the flank
                a = small.r.uniform(-0.3, 1.1)
                small.block(T((cx + small.r.uniform(-0.2, 0.2), -rr * math.cos(a) * 1.0, cz + rr * math.sin(a) * 1.0)), (0.17 * s, 0.07 * s, 0.12 * s),
                            tone(color, small.r.choice((0.5, 0.65, 1.5, 1.9))))
    small.block(T((5.2, -0.16, 2.9)), (0.09 * s, 0.05, 0.06 * s), dark)
    small.block(T((4.95, -0.3, 2.72)), (0.8 * s, 0.05, 0.04 * s), dark)
    for k in range(4):
        small.block(T((4.7 + k * 0.17, -0.31, 2.67)), (0.06 * s, 0.05, 0.1 * s), (0.95, 0.92, 0.82))
    for lx in (1.0, -1.5):
        for k in range(3):
            small.block(T((lx + 0.62, -0.75 + k * 0.15, -2.02)), (0.22 * s, 0.07 * s, 0.09 * s), (0.9, 0.86, 0.74))
    small.done()
    mesh(verts, faces, m)


# --- small things ---------------------------------------------------------
# What makes a set look lived in: eyes, seams, tiles, floorboards, pebbles.
# They draw from their own dice, so adding one never moves the scenery, and
# they are laid down as a few meshes instead of thousands of objects.

class Bits:
    """Many small flat-coloured blocks and slips, one mesh a colour."""

    def __init__(self, *seed):
        self.r = random.Random(repr(seed))
        self.by = {}

    def _add(self, verts, faces, color, emit):
        v, f = self.by.setdefault((tuple(round(max(0, min(1, c)), 2) for c in color), emit), ([], []))
        k = len(v)
        v.extend(verts)
        f.extend(tuple(k + i for i in face) for face in faces)

    def block(self, at, size, color, rot=(0, 0, 0), emit=0.0):
        from mathutils import Euler
        q = Euler(rot)
        vs = []
        for i in (-0.5, 0.5):
            for j in (-0.5, 0.5):
                for k in (-0.5, 0.5):
                    p = Vector((i * size[0], j * size[1], k * size[2]))
                    p.rotate(q)
                    vs.append(tuple(p + Vector(at)))
        self._add(vs, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], color, emit)

    def slip(self, points, color, emit=0.0):
        self._add(points, [tuple(range(len(points)))], color, emit)

    def done(self):
        """One mesh with its colours painted on: a material for every shade
        took minutes to set up."""
        verts, faces, paint = [], [], []
        for (color, _), (v, f) in self.by.items():
            k = len(verts)
            verts.extend(v)
            for face in f:
                faces.append(tuple(k + i for i in face))
                paint.extend((*color, 1.0) * len(face))
        if not faces:
            return
        m = bpy.data.materials.get('painted')
        if m is None:
            m = bpy.data.materials.new('painted')
            m.use_nodes = True
            nt = m.node_tree
            b = nt.nodes['Principled BSDF']
            b.inputs['Roughness'].default_value = 0.9
            a = nt.nodes.new('ShaderNodeAttribute')
            a.attribute_name = 'Col'
            nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
        me = mesh(verts, faces, m).data
        me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', paint)


def tone(color, k):
    return tuple(max(0.0, min(1.0, c * k)) for c in color)


def paint_of(m):
    return tuple(m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value)[:3]


FAR = 30  # beyond this the small things are smaller than a pixel


def dress(x, y, h, cloth, hair, skirt, hood, cloak, back, z):
    """Boots, hem, cuffs, collar and belt; eyes and a beard in front, folds
    and a hem stripe behind."""
    if y > 14:
        return
    b = Bits('dress', x, y, h)
    r = b.r
    trim = r.choice([tone(cloth, 1.6), (0.72, 0.62, 0.42), (0.75, 0.72, 0.66), tone(cloth, 0.45)])
    boot = (0.16, 0.1, 0.06)
    for dx in (-0.075, 0.075):
        b.block((x + dx * h, y - 0.012 * h, z + h * 0.05), (h * 0.115, h * 0.14, h * 0.1), boot)
        b.block((x + dx * h, y - 0.012 * h, z + h * 0.105), (h * 0.125, h * 0.145, h * 0.02), tone(boot, 1.8))
    if not skirt:
        tube(b, [(x, y, z + h * 0.318, h * 0.153, h * 0.115), (x, y, z + h * 0.34, h * 0.15, h * 0.112)], trim, 16)
    face = y - h * 0.09
    if back:
        if cloak:
            pass  # the cloak has folds of its own
        else:
            b.block((x, face, z + h * 0.6), (h * 0.018, h * 0.012, h * 0.3), tone(cloth, 0.6))
            b.block((x, face, z + h * 0.745), (h * 0.2, h * 0.014, h * 0.025), trim)
        b.done()
        return
    b.block((x, face - 0.004 * h, z + h * 0.503), (h * 0.036, h * 0.02, h * 0.036), (0.85, 0.65, 0.25))
    tube(b, [(x, y, z + h * 0.755, h * 0.082, h * 0.068), (x, y, z + h * 0.785, h * 0.05, h * 0.05)], trim, 12)
    style = r.random()
    if skirt and style < 0.55:  # an apron
        b.block((x, face - 0.055 * h, z + h * 0.29), (h * 0.15, h * 0.02, h * 0.34), (0.8, 0.76, 0.68), rot=(-0.24, 0, 0))
        b.block((x, face - 0.004 * h, z + h * 0.6), (h * 0.15, h * 0.012, h * 0.2), (0.8, 0.76, 0.68))
    elif style < 0.4:  # a strap across
        b.block((x, face - 0.002 * h, z + h * 0.6), (h * 0.03, h * 0.014, h * 0.27), (0.25, 0.15, 0.08), rot=(0, 0.6, 0))
    elif style < 0.7:  # an open jerkin
        for dx in (-0.1, 0.1):
            b.block((x + dx * 0.8 * h, face, z + h * 0.62), (h * 0.07, h * 0.014, h * 0.2), tone(cloth, 0.6))
    else:  # laced
        for k in range(3):
            b.block((x, face, z + h * (0.55 + k * 0.06)), (h * 0.05, h * 0.012, h * 0.016), trim)
    if hood:
        b.done()
        return
    eye = y - h * 0.09
    for dx in (-0.038, 0.038):
        b.block((x + dx * h, eye, z + h * 0.862), (h * 0.026, h * 0.02, h * 0.036), (0.05, 0.03, 0.04))
        b.block((x + dx * h, eye, z + h * 0.898), (h * 0.045, h * 0.02, h * 0.014), tone(hair, 0.8))
    b.block((x, eye - 0.008 * h, z + h * 0.832), (h * 0.02, h * 0.024, h * 0.026), (0.72, 0.42, 0.3))
    if skirt:  # hair to the shoulder
        for dx in (-0.088, 0.088):
            b.block((x + dx * h, y - 0.012 * h, z + h * 0.82), (h * 0.034, h * 0.09, h * 0.2), hair)
    elif r.random() < 0.4 and h > 1.4:
        b.block((x, eye + 0.018 * h, z + h * 0.79), (h * 0.12, h * 0.05, h * 0.08), hair)
    else:
        b.block((x, eye, z + h * 0.797), (h * 0.05, h * 0.016, h * 0.013), (0.42, 0.16, 0.13))
    b.block((x + r.choice((-0.04, 0.04)) * h, eye + 0.02 * h, z + h * 0.945), (h * 0.13, h * 0.05, h * 0.036), hair)
    b.done()


def sit_dress(x, y, h, cloth, hair, back, z):
    if y > 16:
        return
    b = Bits('sit', x, y, h)
    f = 1 if back else -1
    trim = b.r.choice([tone(cloth, 1.6), (0.72, 0.62, 0.42), tone(cloth, 0.45)])
    for dx in (-0.09, 0.09):
        b.block((x + dx * h, y + f * h * 0.21, z + h * 0.045), (h * 0.115, h * 0.15, h * 0.09), (0.16, 0.1, 0.06))
    b.block((x, y, z + h * 0.07), (h * 0.32, h * 0.22, h * 0.035), (0.2, 0.12, 0.07))
    tube(b, [(x, y + f * h * 0.02, z + h * 0.385, h * 0.08, h * 0.066), (x, y + f * h * 0.02, z + h * 0.415, h * 0.05, h * 0.05)], trim, 12)
    for dx in (-0.15, 0.15):  # arms, hands on the knees
        b.block((x + dx * h, y + f * h * 0.08, z + h * 0.29), (h * 0.065, h * 0.2, h * 0.075), tone(cloth, 0.8), rot=(0.35 * -f, 0, 0))
        b.block((x + dx * h * 0.8, y + f * h * 0.2, z + h * 0.32), (h * 0.055, h * 0.055, h * 0.05), (0.72, 0.52, 0.38))
    if back:
        b.block((x, y - h * 0.103, z + h * 0.24), (h * 0.016, h * 0.012, h * 0.3), tone(cloth, 0.6))
    else:
        eye = y - h * 0.105
        for dx in (-0.038, 0.038):
            b.block((x + dx * h, eye, z + h * 0.502), (h * 0.026, h * 0.02, h * 0.036), (0.05, 0.03, 0.04))
        b.block((x, eye - 0.008 * h, z + h * 0.472), (h * 0.024, h * 0.03, h * 0.03), (0.72, 0.42, 0.3))
        b.block((x, eye + 0.02 * h, z + h * 0.585), (h * 0.13, h * 0.05, h * 0.036), hair)
        if b.r.random() < 0.35:
            b.block((x, eye + 0.018 * h, z + h * 0.43), (h * 0.12, h * 0.05, h * 0.075), hair)
    b.done()


def facade(x, y, z, w, d, h, rise, e, wall, roof, door=True):
    """Footing, timber frame, eaves and row on row of tiles."""
    if y > FAR + 10:
        return
    b = Bits('facade', x, y, w)
    r = b.r
    front = y - d / 2
    wood = tone(roof, 0.62) if sum(roof) > 0.25 else (0.09, 0.07, 0.07)
    wood = tuple(min(c, k) for c, k in zip(wood, (0.3, 0.2, 0.14)))
    n = max(4, int(w / 0.55))
    for i in range(n):  # footing
        b.block((x - w / 2 + (i + 0.5) * w / n, front - 0.03, z + 0.14), (w / n - 0.05, 0.1, r.uniform(0.24, 0.36)),
                tone((0.36, 0.34, 0.34), r.uniform(0.7, 1.15)))
    for k in (-1, 1):  # posts, rail, braces
        b.block((x + k * (w / 2 - 0.08), front - 0.02, z + h / 2), (0.16, 0.08, h), wood)
    b.block((x, front - 0.02, z + h - 0.08), (w, 0.08, 0.16), wood)
    if w > 3:
        b.block((x - w * 0.38, front - 0.02, z + h * 0.72), (w * 0.2, 0.07, 0.1), wood)
        b.block((x + w * 0.41, front - 0.02, z + h * 0.72), (w * 0.14, 0.07, 0.1), wood)
        for k in (-1, 1):
            b.block((x + k * w * 0.42, front - 0.02, z + h * 0.38), (0.1, 0.07, h * 0.66), wood, rot=(0, k * 0.32, 0))
    if door:
        dx = x - w * 0.18
        for k in (-0.36, 0.36):
            b.block((dx + k, front - 0.07, z + h * 0.4), (0.09, 0.1, h * 0.8), wood)
        b.block((dx, front - 0.07, z + h * 0.79), (0.84, 0.12, 0.1), wood)
        for k in (-0.1, 0.1):
            b.block((dx + k, front - 0.09, z + h * 0.38), (0.025, 0.02, h * 0.72), tone(roof, 0.4))
        b.block((dx + 0.2, front - 0.1, z + h * 0.38), (0.07, 0.05, 0.07), (0.85, 0.65, 0.3))
        b.block((dx, front - 0.3, z + 0.07), (1.0, 0.45, 0.14), (0.4, 0.38, 0.37))
    # Tiles on the slope that faces us.
    run = d / 2 + e
    slope = math.atan2(rise, run)
    long = math.hypot(run, rise)
    rows = max(4, int(long / 0.34))
    size = max(0.3, w / 26)
    for k in range(rows):
        t = (k + 0.5) / rows
        cy, cz = front - e + run * t - 0.03, z + h + rise * t + 0.03
        cx = x - w / 2 - e + (size / 2 if k % 2 else 0)
        while cx < x + w / 2 + e:
            if r.random() < 0.72:
                b.block((cx + size / 2, cy, cz), (size * 0.93, long / rows * 0.9, 0.035),
                        tone(roof, r.choice((0.62, 0.78, 0.9, 1.12, 1.35))), rot=(slope, 0, 0))
            cx += size
    b.block((x, y, z + h + rise + 0.03), (w + e * 2, 0.22, 0.14), tone(roof, 0.55))
    b.block((x, front - e, z + h - 0.02), (w + e * 2, 0.08, 0.12), wood)
    b.done()


def panes(x, y, z, w, h):
    """A frame and a cross of lead over a lit window, and a sill."""
    if y > FAR:
        return
    b = Bits('panes', x, y, z)
    wood = (0.13, 0.08, 0.06)
    t = max(0.045, min(w, h) * 0.1)
    for k in (-1, 1):
        b.block((x + k * w / 2, y - 0.06, z), (t * 1.4, 0.07, h + t), wood)
        b.block((x, y - 0.06, z + k * h / 2), (w + t, 0.07, t * 1.4), wood)
    b.block((x, y - 0.055, z), (t * 0.7, 0.04, h), wood)
    b.block((x, y - 0.055, z), (w, 0.04, t * 0.7), wood)
    b.block((x, y - 0.12, z - h / 2 - t), (w + t * 4, 0.2, t), (0.3, 0.2, 0.13))
    b.done()


def fittings(w, d, h, y0, wall, floor):
    """Boards or flags underfoot, courses or planks on the walls, skirting,
    and in a low room a shelf with what people keep on one."""
    b = Bits('room', w, d, h)
    r = b.r
    stone = max(wall) - min(wall) < 0.4 * max(wall)
    flags = max(floor) - min(floor) < 0.4 * max(floor)
    if flags:
        s, y, row = 1.25, y0, 0
        while y < d:
            x = -w / 2 - (s / 2 if row % 2 else 0)
            while x < w / 2:
                if r.random() < 0.5:
                    b.block((x + s / 2, y + s / 2, 0.004), (s * 0.95, s * 0.95, 0.012), tone(floor, r.uniform(0.78, 1.22)))
                b.block((x, y + s / 2, 0.006), (0.04, s, 0.014), tone(floor, 0.5))
                x += s
            b.block((0, y, 0.006), (w, 0.05, 0.014), tone(floor, 0.5))
            y += s
            row += 1
    else:
        x = -w / 2
        while x < w / 2:
            bw = r.uniform(0.42, 0.62)
            if r.random() < 0.6:
                b.block((x + bw / 2, (y0 + d) / 2, 0.003), (bw, d - y0, 0.01), tone(floor, r.uniform(0.76, 1.25)))
            b.block((x, (y0 + d) / 2, 0.006), (0.035, d - y0, 0.014), tone(floor, 0.42))
            for _ in range(2):
                b.block((x + bw / 2, r.uniform(-6, d), 0.006), (bw, 0.05, 0.014), tone(floor, 0.42))
            x += bw
    back = d - 0.21

    def face(u, v, du, dv, color, side, out=0.02):
        if side == 0:  # [out]: how far it stands off the wall
            b.block((u, back, v), (du, out, dv), color)
        else:
            b.block((side * (w / 2 - 0.21), u, v), (out, du, dv), color)

    for side, a, c in ((0, -w / 2, w / 2), (-1, -5, d), (1, -5, d)):
        if stone:
            z, row, bh = 0.0, 0, 0.5 if h < 5.5 else 0.8
            while z < h:
                u = a - (bh if row % 2 else 0)
                while u < c:
                    bw = bh * r.uniform(1.6, 2.3)
                    lo, hi = max(a, u), min(c, u + bw)
                    if hi - lo > 0.1:
                        if r.random() < 0.4:
                            face((lo + hi) / 2, z + bh / 2, hi - lo, bh, tone(wall, r.uniform(0.76, 1.24)), side)
                        face(lo, z + bh / 2, 0.035, bh, tone(wall, 0.55), side, 0.035)
                    u += bw
                face((a + c) / 2, z, c - a, 0.035, tone(wall, 0.55), side, 0.035)
                z += bh
                row += 1
        else:
            u = a
            while u < c:
                bw = r.uniform(0.5, 0.75)
                if r.random() < 0.5:
                    face(min(c, u + bw) - bw / 2, h / 2, bw, h, tone(wall, r.uniform(0.82, 1.18)), side)
                face(u, h / 2, 0.035, h, tone(wall, 0.52), side, 0.035)
                u += bw
            face((a + c) / 2, h * 0.46, c - a, 0.12, tone(wall, 0.62), side, 0.08)
        face((a + c) / 2, 0.12, c - a, 0.24, tone(wall, 0.48), side, 0.1)
        face((a + c) / 2, h - 0.08, c - a, 0.16, tone(wall, 0.5), side, 0.1)
    if h < 5 and w > 8:
        for side, y in ((-1, d * 0.45), (1, d * 0.4)):
            x = side * (w / 2 - 0.42)
            b.block((x, y, h * 0.52), (0.42, 2.0, 0.07), (0.3, 0.19, 0.1))
            for k in range(5):
                c = r.choice(((0.6, 0.3, 0.2), (0.3, 0.42, 0.42), (0.72, 0.62, 0.4), (0.4, 0.42, 0.25), (0.75, 0.72, 0.66)))
                t = r.uniform(0.16, 0.34)
                b.block((x, y - 0.8 + k * 0.4, h * 0.52 + 0.04 + t / 2), (0.22, 0.2, t), c)
                b.block((x, y - 0.8 + k * 0.4, h * 0.52 + 0.06 + t), (0.13, 0.12, 0.06), tone(c, 0.55))
            for k in range(4):  # herbs drying from the ceiling
                b.block((x - side * 0.3, y - 0.9 + k * 0.6, h - 0.42), (0.16, 0.16, 0.5), tone((0.32, 0.36, 0.16), r.uniform(0.7, 1.3)))
    b.done()


def litter(color, bumps, size):
    """Pebbles, tufts and worn patches on open ground."""
    b = Bits('litter', color, bumps, size)
    r = b.r
    at = lambda x, y: math.sin(x * 0.9) * math.cos(y * 0.7) * bumps
    reach = min(11, size / 2)
    for _ in range(230):
        x, y = r.uniform(-reach, reach), r.uniform(-7, min(14, size / 2))
        s = r.uniform(0.05, 0.17)
        b.block((x, y, at(x, y) + s * 0.25), (s * 1.5, s, s * 0.7), tone((0.44, 0.42, 0.41), r.choice((0.6, 0.85, 1.1, 1.35))),
                rot=(0, 0, r.uniform(0, 3)))
    for _ in range(130):
        x, y = r.uniform(-reach, reach), r.uniform(-7, min(14, size / 2))
        z = at(x, y)
        for k in range(3):
            q = x + (k - 1) * 0.06
            b.slip([(q - 0.03, y, z), (q + 0.03, y, z), (q + (k - 1) * 0.1, y, z + r.uniform(0.15, 0.34))],
                   tone((color[0] * 0.7 + 0.08, color[1] * 0.8 + 0.1, color[2] * 0.7 + 0.03), r.uniform(0.8, 1.3)))
    b.done()


def flowers(color, area):
    b = Bits('flowers', color, area)
    r = b.r
    x0, x1, y0, y1 = area
    for _ in range(26):
        cx, cy = r.uniform(max(-12, x0), min(12, x1)), r.uniform(max(-5, y0), min(12, y1))
        c = r.choice(((0.85, 0.3, 0.28), (0.95, 0.8, 0.35), (0.9, 0.88, 0.82), (0.6, 0.42, 0.78), (0.4, 0.5, 0.85)))
        for _ in range(r.randint(3, 8)):
            x, y = cx + r.gauss(0, 0.5), cy + r.gauss(0, 0.4)
            z = math.sin(x * 0.9) * math.cos(y * 0.7) * GROUND_BUMPS[0] + r.uniform(0.2, 0.42)
            b.block((x, y, z), (0.11, 0.06, 0.09), tone(c, r.uniform(0.7, 1.05)))
            b.block((x, y + 0.02, z - 0.14), (0.025, 0.02, 0.22), tone(color, 1.2))
    b.done()


def leaves(clumps, colors, size):
    """Single leaves standing on every clump, lighter towards the top."""
    if clumps[0][0].y > FAR:
        return
    b = Bits('leaves', tuple(clumps[0][0]), len(clumps))
    r = b.r
    low = min(p.z for p, _ in clumps)
    tall = max(0.5, max(p.z for p, _ in clumps) - low)
    for p, k in clumps:
        for _ in range(int(120 + 2600 / len(clumps))):
            a, u = r.uniform(0, 6.283), r.uniform(-0.75, 1)
            q = math.sqrt(1 - u * u) * k * r.uniform(0.85, 1.1)
            x, y, z = p.x + math.cos(a) * q, p.y - abs(math.sin(a)) * q, p.z + u * k * 0.75
            s = size * r.uniform(0.6, 1.3)
            up = max(0.0, min(1.0, 0.62 * (z - low) / tall + 0.3 * u + r.uniform(-0.12, 0.2)))
            c = r.choice(colors)
            c = tone((c[0] * (0.4 + 1.5 * up), c[1] * (0.55 + 0.75 * up), c[2] * (1.5 - 0.7 * up)), 0.42 + 1.15 * up)
            b.slip([(x - s, y, z), (x, y - 0.03, z - s * 0.7), (x + s, y, z), (x, y + 0.03, z + s * 0.7)], c)
    b.done()


def ripples(y0, y1, color, level):
    b = Bits('ripples', y0, color)
    r = b.r
    near = max(y0, -8)
    for _ in range(420):
        t = r.random() ** 2
        y = near + (y1 - near) * t
        x = r.uniform(-1, 1) * (9 + (y - near) * 0.75)
        w = r.uniform(0.25, 1.0) * (1 + (y - near) * 0.05)
        b.block((x, y, level + 0.012), (w, 0.04 + (y - near) * 0.006, 0.008), tone(color, r.choice((0.55, 0.7, 1.6, 2.2))))
    b.done()


# --- sets -----------------------------------------------------------------
# Everything is built looking down +Y from a camera near (0, -14, 2).

GRASS = (0.10, 0.24, 0.06)
BARK = (0.16, 0.11, 0.07)
STONE = (0.5, 0.48, 0.42)


def meadow(color=GRASS, n=9000, area=(-22, 22, -13, 14), h=0.3):
    ground(shades(tuple(c * 0.8 for c in color), n=1, grain=0.3))
    blades(area, n, h, shades(color, n=5, spread=0.35))
    if color[1] > color[0] * 1.2:  # nothing blooms on scorched land
        flowers(color, area)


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
        'rain_dusk': ((0.07, 0.08, 0.15), (0.32, 0.3, 0.36), 0.6, (0.6, 0.65, 0.9), 1.4, 15),
        'raid': ((0.01, 0.01, 0.05), (0.22, 0.06, 0.04), 0.6, (0.5, 0.55, 0.9), 1.0, 40),
        'predawn': ((0.25, 0.28, 0.42), (0.92, 0.62, 0.45), 1.0, (1.0, 0.8, 0.7), 2.6, 10),
        'last': ((0.1, 0.07, 0.18), (0.6, 0.2, 0.14), 0.6, (1.0, 0.4, 0.3), 1.0, 10),
    }
    top, low, strength, light, power, height = tones[hour]
    INFO['hour'] = hour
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


def burnt_temple(s, crowd=False):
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
    if crowd:  # the Ash-Speaker on what was the west step
        box((-3, 2.4, 0.3), (5, 1.6, 0.5), char)
        person(-3, 2.4, (0.5, 0.5, 0.5), h=1.7, hair=(0.6, 0.6, 0.6), z=0.5)
        for i in range(12):
            figure(-3 + (i - 5.5) * 0.85 + random.uniform(-0.2, 0.2), -0.6 + abs(i - 5.5) * 0.25 + random.uniform(-0.3, 0.3),
                   random.choice(DRAB), h=random.uniform(1.4, 1.8), pack=False, staff=False)
    figure(1.2, -1.5, (0.08, 0.08, 0.1) if not crowd else HERO)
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
    dragon(4, 60, 20, 2.4, (0.02, 0.012, 0.015))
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


def capital(s, mourning=False, storm=False):
    countryside(s, 'night' if mourning else 'rain_dusk' if storm else 'dusk')
    stone = shades((0.22, 0.18, 0.24), grain=0.3)
    roof = shades((0.2, 0.08, 0.14))
    meadow((0.08, 0.08, 0.1), area=(-30, 30, -30, 6), n=9000)
    wall(-24, 24, 16, 0, 5, stone, bw=1.6, bh=0.8, depth=1.5)
    for x in range(-22, 23, 4):
        window(x, 15.2, 2.6, w=0.5, h=0.9, glow=20)
    for x, r, h in ((-12, 2.2, 13), (-5, 2.6, 19), (1.5, 3.0, 25), (8, 2.5, 17), (15, 2.1, 12)):
        tower(x, 20, r, h, stone, roof=roof)
        if mourning:  # black cloth from every tower
            box((x - r * 0.62, 20 - r * 0.8, h * 0.62), (r * 0.36, 0.06, h * 0.5), [mat((0.004, 0.004, 0.006))], bevel=0)
    box((1.5, 15.3, 2.2), (3.2, 0.4, 4.4), [mat((0.02, 0.015, 0.02))])
    for x, y, w in ((-15, 8, 5), (-9, 6, 4), (10, 7, 5), (16, 9, 4), (-20, 10, 4), (21, 6, 4)):
        house(x, y, w, 4, 2.6, shades((0.12, 0.1, 0.13)), shades((0.08, 0.06, 0.09)), lit=random.random() < 0.7 or mourning or storm)
    mesh([(-1.6, -40, 0.37), (1.6, -40, 0.37), (2.8, 15, 0.37), (0.2, 15, 0.37)], [(0, 1, 2, 3)],
         mat((0.2, 0.17, 0.18), grain=0.3))
    figure(0.6, 2, (0.08, 0.08, 0.1))
    if mourning:  # the city in the road, each with a candle
        stars(240)
        disk((-60, 250, 95), 8, (0.9, 0.93, 1.0), 6)
        for i in range(18):
            x, y = random.uniform(-5, 7), random.uniform(4, 13)
            figure(x, y, (0.05, 0.05, 0.07), h=random.uniform(1.4, 1.8), pack=False, staff=False)
            ball((x + 0.3, y - 0.2, 1.2), 0.07, mat((1.0, 0.8, 0.4), emit=14))
            if i % 3 == 0:
                lamp((x + 0.3, y - 0.4, 1.3), (1.0, 0.7, 0.35), 40)
        haze(0.005, (0.5, 0.55, 0.9), size=260)
        camera(s, (0, -34, 3.2), (1, 16, 10), lens=30)
        return
    if storm:  # a spring storm over the palace
        bolt = [(-38, 150), (-30, 122), (-42, 104), (-26, 76), (-33, 56), (-27, 40)]
        v = [p for bx, bz in bolt for p in ((bx - 1.1, 240, bz), (bx + 1.1, 240, bz))]
        mesh(v, [(i, i + 1, i + 3, i + 2) for i in range(0, len(v) - 2, 2)], mat((0.9, 0.93, 1.0), emit=40))
        sun((math.radians(60), 0, math.radians(60)), (0.7, 0.8, 1.0), 2.5)
        for i in range(7):
            cloud(-90 + i * 30, 205, 78 + (i % 2) * 22, 14, (0.1, 0.1, 0.16))
        haze(0.008, (0.55, 0.6, 0.85), size=260)
        camera(s, (0, -34, 3.2), (1, 16, 10), lens=30)
        return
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
    page = [mat((0.9, 0.78, 0.54), emit=0.75)]
    box((-0.42, -0.1, 1.62), (0.75, 0.06, 0.85), page, rot=(-0.45, 0, 0.12), bevel=0)
    box((0.42, -0.1, 1.62), (0.75, 0.06, 0.85), page, rot=(-0.45, 0, -0.12), bevel=0)
    b = Bits('book')
    for k in (-1, 1):
        for i in range(6):  # lines of writing, up the tilted page
            u = 0.3 - i * 0.12
            w = 0.56 if i < 5 else 0.3
            b.block((k * 0.42 - (0.56 - w) / 2, -0.17 - u * 0.43, 1.63 + u * 0.9), (w, 0.02, 0.045), (0.12, 0.06, 0.05), rot=(-0.45, 0, -0.12 * k))
    b.block((0, -0.2, 1.62), (0.05, 0.05, 0.95), (0.55, 0.08, 0.1), rot=(-0.45, 0, 0))
    b.block((0.05, -0.12, 1.0), (0.07, 0.03, 0.4), (0.65, 0.1, 0.12))
    b.done()
    lamp((0, -1.2, 2.3), (1.0, 0.85, 0.55), 60, radius=0.4)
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


def arena_hall(s):
    """The King's bedchamber door: columns, banners, a strip of carpet."""
    stone = shades((0.40, 0.37, 0.36), n=4, grain=0.3)
    room(s, 40, 12, 11, stone, shades((0.30, 0.25, 0.22), n=2, grain=0.3), y0=-14)
    box((0, -2, 0.02), (40, 3.4, 0.03), [mat((0.42, 0.06, 0.09))], bevel=0)
    for y in (-3.6, -0.4):
        box((0, y, 0.03), (40, 0.18, 0.03), [mat((0.7, 0.5, 0.15))], bevel=0)
    for i, x in enumerate((-13.5, -6.5, 6.5, 13.5)):
        column(x, 6, 11, stone, r=0.8)
        box((x, 5.1, 0.35), (2.2, 2.2, 0.7), stone)
        fire(x, 4.6, 0.12, 420, z=4.4)
        box((x, 4.8, 4.1), (0.35, 0.5, 0.5), [mat((0.2, 0.14, 0.08))])
    for x in (-10, 10):  # his colours, either side
        box((x, 11.4, 6.6), (3.0, 0.08, 5.6), [mat((0.13, 0.2, 0.46))], bevel=0)
        box((x, 11.3, 6.9), (1.2, 0.08, 1.2), [mat((0.8, 0.6, 0.2))], rot=(0, 0.785, 0), bevel=0)
    wood = shades((0.26, 0.15, 0.08), n=4, grain=0.4)
    for sx in (-1, 1):  # the door, shut
        box((sx * 1.3, 11.4, 3.4), (2.4, 0.3, 6.8), wood)
        for z in (1.6, 3.4, 5.2):
            box((sx * 1.3, 11.2, z), (2.3, 0.12, 0.22), [mat((0.5, 0.36, 0.14))], bevel=0)
    box((0, 11.4, 7.2), (6.2, 0.6, 0.7), stone)
    for sx in (-1, 1):
        box((sx * 2.9, 11.4, 3.6), (0.6, 0.6, 7.2), stone)
    lamp((0, -4, 9), (1.0, 0.8, 0.55), 1500, radius=2.0)
    lamp((0, 4, 8), (0.6, 0.65, 1.0), 700, radius=2.0)
    camera(s, (0, -14, 2.4), (0, 4, 4.4), lens=30)


def arena_street(s):
    """A street two carts wide, shuttered, in the rain and somebody's lamp."""
    countryside(s, 'night')
    ground(shades((0.17, 0.16, 0.18), n=2, grain=0.4))
    b = Bits('cobbles', 5)
    for x in range(-34, 35):
        for y in range(-12, 7):
            c = 0.16 + 0.07 * b.r.random()
            b.block((x * 0.75 + (y % 2) * 0.37, y * 0.75, 0.38), (0.66, 0.62, 0.05), (c, c * 0.97, c * 1.1))
    b.done()
    walls = shades((0.30, 0.27, 0.27), n=3, grain=0.3)
    roof = shades((0.16, 0.13, 0.17), n=4, grain=0.4)
    for i, x in enumerate((-19, -11.5, -4, 4, 11.5, 19)):
        house(x, 11 + (i % 2) * 0.8, 6.6, 6, 5.0 + (i * 7 % 3) * 0.7, walls, roof, lit=i in (1, 4))
    for x in (-8, 8):
        box((x, 6.4, 2.2), (0.18, 0.18, 4.4), [mat((0.14, 0.1, 0.07))])
        lantern(x, 6.3, 4.6, watts=500, r=0.3)
    stars(160)
    disk((45, 250, 100), 9, (0.9, 0.93, 1.0), 6)
    haze(0.005, (0.6, 0.65, 0.8), size=260)
    camera(s, (0, -14, 2.4), (0, 4, 4.4), lens=30)


def engine(x, y, s=1.0):
    """The Lances' ballista, wound."""
    wood = shades((0.24, 0.16, 0.1), grain=0.4)
    iron = [mat((0.16, 0.16, 0.2), rough=0.4)]
    for sx in (-1, 1):
        box((x + sx * 0.8 * s, y, 0.75 * s), (0.2 * s, 2.0 * s, 1.0 * s), wood)
        cone((x + sx * 0.95 * s, y - 0.6 * s, 0.5 * s), 0.5 * s, 0.5 * s, 0.14 * s, wood[0], rot=(0, math.pi / 2, 0))
    box((x, y, 1.45 * s), (0.4 * s, 3.4 * s, 0.26 * s), wood, rot=(0.22, 0, 0))
    for sx in (-1, 1):
        box((x + sx * 1.0 * s, y + 1.0 * s, 1.75 * s), (2.0 * s, 0.18 * s, 0.2 * s), wood, rot=(0, 0, -sx * 0.4))
    box((x, y + 0.2 * s, 1.66 * s), (0.1 * s, 3.4 * s, 0.1 * s), iron, rot=(0.22, 0, 0))


def arena_lowfold(s):
    """The Tally yard: a tower with half a roof, a stable, and thatch alight."""
    countryside(s, 'red')
    ground(shades((0.2, 0.16, 0.15), n=2, grain=0.4))
    b = Bits('yard', 9)
    for x in range(-30, 31):
        for y in range(-12, 8):
            c = 0.17 + 0.08 * b.r.random()
            b.block((x * 0.85 + (y % 2) * 0.4, y * 0.8, 0.38), (0.78, 0.7, 0.05), (c * 1.1, c * 0.95, c * 0.92))
    b.done()
    stone = shades((0.34, 0.3, 0.29), grain=0.35)
    tower(-7.5, 12, 2.1, 10.5, stone, lit=True, roof=shades((0.2, 0.13, 0.13)))
    walls, roof = shades((0.36, 0.3, 0.26), n=3, grain=0.3), shades((0.34, 0.24, 0.12), n=4, grain=0.4)
    house(1.5, 13, 8, 5, 3.2, stone, roof)  # the stone stable
    house(12, 14, 7, 5, 3.6, walls, roof)
    house(-16, 13, 7, 5, 3.4, walls, roof)
    house(22, 17, 7, 5, 3.4, walls, roof)
    for x, y, z, k in ((11, 11.6, 4.6, 0.9), (13.4, 12, 4.2, 1.1), (-16.5, 11, 4.4, 1.0), (22, 14, 4.6, 1.2)):
        fire(x, y, k, 900, z=z)
    engine(-3.6, 7.2, 1.1)
    for x, y in ((-5.6, 6.6), (-1.7, 6.8), (-4.6, 5.4)):
        figure(x, y, (0.62, 0.48, 0.14), h=1.6, pack=False)
    rocks((-14, 14, 3, 8), 34, 0.32, stone)
    lamp((0, -5, 7), (1.0, 0.62, 0.36), 1300, radius=2.0)
    for i in range(5):
        cloud(-80 + i * 42, 215, 62 + (i % 2) * 24, 11, (0.8, 0.26, 0.14), emit=0.8)
    haze(0.009, (0.9, 0.42, 0.28), size=260)
    camera(s, (0, -14, 2.4), (0, 4, 4.4), lens=30)


def square(s):
    """The Capital square, the bowed backs, and the gap at the end of it."""
    countryside(s, 'last')
    sun((math.radians(74), 0, math.radians(16)), (1.0, 0.8, 0.55), 2.6)
    ground(shades((0.2, 0.18, 0.2), n=2, grain=0.4))
    b = Bits('square', 3)
    for x in range(-34, 35):
        for y in range(-10, 26):
            c = 0.2 + 0.07 * b.r.random()
            b.block((x * 1.0 + (y % 2) * 0.5, y * 1.0, 0.38), (0.94, 0.94, 0.05), (c, c * 0.95, c * 1.04))
    b.done()
    stone = shades((0.17, 0.15, 0.19), grain=0.4)
    for z in range(9):
        for sx in (-1, 1):
            box((sx * 2.3, 22, 0.5 + z * 1.2), (1.4, 1.4, 1.18), stone)
    box((0, 22, 11.4), (7.0, 1.6, 1.3), stone)
    box((0, 22.3, 5.4), (3.3, 0.3, 11), [mat((0.004, 0.003, 0.006))], bevel=0)
    box((-1.4, 21.9, 5.4), (0.12, 0.1, 10.8), [mat((0.8, 0.88, 1.0), emit=14)], bevel=0)
    lamp((0, 20, 5), (0.7, 0.8, 1.0), 1500, radius=0.5)
    for i in range(3):
        box((0, 20.4 - i * 1.0, 0.7 - i * 0.18), (8.4 + i, 1.0, 0.3), stone)
    for x, r, h in ((-22, 2.2, 13), (-13, 1.8, 9), (14, 1.9, 10), (24, 2.4, 15)):
        tower(x, 38, r, h, stone, lit=False, roof=stone)
    black = (0.09, 0.08, 0.12)
    for y in range(9, 20, 2):  # ten thousand of them, kneeling
        for x in range(-15, 16):
            if abs(x) < 3:
                continue
            blob((x * 1.15 + (y % 4) * 0.25, y, 0.75), 0.42, [mat(black, rough=0.4)])
            blob((x * 1.15 + (y % 4) * 0.25, y - 0.3, 1.15), 0.2, [mat((0.2, 0.18, 0.26), rough=0.3)])
    for i in range(5):
        cloud(-80 + i * 42, 215, 70 + (i % 2) * 24, 11, (0.6, 0.3, 0.3), emit=0.7)
    haze(0.007, (0.75, 0.55, 0.6), size=260)


def arena_door(s):
    square(s)
    camera(s, (0, -14, 2.4), (0, 4, 4.4), lens=30)


def own_shadow(s):
    """Halfway across the square, somebody in the same coat."""
    square(s)
    figure(-1.5, -6.6, HERO, h=1.9)
    body(1.0, 0.4, 1.9, (0.05, 0.07, 0.09), hood=True, cloak=True, skin=(0.5, 0.53, 0.62), hair=(0.03, 0.03, 0.05))
    box((1.0, 0.1, 1.12), (0.42, 0.1, 0.4), [mat((0.05, 0.04, 0.05))])
    lamp((1.0, 3.4, 2.2), (0.75, 0.85, 1.0), 260, radius=0.3)
    camera(s, (-0.2, -13, 2.1), (0.4, 6, 2.9), lens=36)


# --- the pages every road passes through --------------------------------------


def stroke(name, points, color):
    """One limb on its own: a neck, an arm held out, a length of hemp."""
    b = Bits(name, 1)
    limb(b, points, color)
    b.done()


def bell_shape(x, y, z, r, m, coat=None):
    """A bell hung mouth down, [z] at the lip."""
    for a, b, h, at in ((1.0, 0.86, 0.22, 0.11), (0.86, 0.68, 0.45, 0.445), (0.68, 0.56, 0.6, 0.97), (0.56, 0.3, 0.22, 1.38)):
        cone((x, y, z + at * r), a * r, b * r, h * r, m, verts=20)
    for k in (0.24, 1.2):
        cone((x, y, z + k * r), (0.9 if k < 1 else 0.64) * r, (0.9 if k < 1 else 0.64) * r, 0.06 * r, mat(tone(paint_of(m), 1.5), rough=0.35), verts=20)
    ball((x, y, z - 0.1 * r), 0.17 * r, mat(coat or (0.12, 0.1, 0.1)))
    box((x, y, z + 1.62 * r), (0.4 * r, 0.3 * r, 0.3 * r), [mat((0.14, 0.12, 0.13))])


def belfry(s, night, w=9, h=8):
    """The top room of a tower, open to the sky on the far side."""
    stone, wood = shades((0.3, 0.29, 0.34), grain=0.35), shades((0.28, 0.18, 0.11), grain=0.4)
    box((0, 0, -0.1), (w, 14, 0.2), shades((0.26, 0.18, 0.12), n=1, grain=0.4), bevel=0)
    for k in (-1, 1):
        box((k * w / 2, 0, h / 2), (0.5, 14, h), stone, bevel=0)
        box((k * w * 0.39, 6, h / 2), (w * 0.22, 0.6, h), stone, bevel=0)
    box((0, 6, 0.45), (w, 0.6, 0.9), stone, bevel=0)
    box((0, 6, h - 0.5), (w, 0.6, 1.4), stone, bevel=0)
    for y in (0.5, 3.0):
        box((0, y, h - 0.9), (w, 0.4, 0.5), wood)
    return stone, wood


def unfelting(s):
    """Sundown, and the bells come out of their coats."""
    countryside(s, 'dusk')
    belfry(s, False)
    bronze = mat((0.42, 0.27, 0.12), rough=0.4)
    bell_shape(0.2, 2.6, 3.0, 1.9, bronze, coat=(0.75, 0.5, 0.2))
    felt = mat((0.2, 0.19, 0.24))
    for a, b, h, at in ((0.92, 0.74, 0.4, 0.5), (0.74, 0.62, 0.6, 0.98), (0.62, 0.36, 0.24, 1.38)):  # still in its coat above
        cone((0.2, 2.6, 3.0 + at * 1.9), a * 1.98, b * 1.98, h * 1.9, felt, verts=20)
    for i in range(7):  # and cut away below, hanging in tongues
        a = -2.5 + i * 0.3
        box((0.2 + math.cos(a) * 1.72, 2.6 + math.sin(a) * 1.72, 3.35 - (i % 3) * 0.14), (0.42, 0.1, 0.9), [felt], rot=(0, 0, a + math.pi / 2), bevel=0.05)
    for i in range(7):
        blob((0.0 + (i % 4) * 0.42, 1.75 + (i // 4) * 0.4, 0.14 + (i % 2) * 0.14), 0.4, [felt], squash=0.4)
    person(-1.7, 1.9, (0.45, 0.2, 0.16), h=1.65, hair=(0.75, 0.74, 0.72), skirt=True)
    figure(2.0, -0.6, HERO, h=1.75, staff=False)
    lantern(2.55, -0.4, 1.5, watts=260)
    lamp((-0.5, -2.5, 4.5), (1.0, 0.7, 0.5), 320, radius=0.8)
    for i in range(9):  # the city below
        tower(-16 + i * 4, 60 + (i % 3) * 8, 1.6, 4 + (i % 4) * 2.4, shades((0.16, 0.12, 0.2)), lit=True, roof=shades((0.12, 0.08, 0.14)))
    disk((-8, 250, 34), 12, (1.0, 0.6, 0.3), 9)
    haze(0.005, (1.0, 0.6, 0.45), size=260)
    camera(s, (0, -7, 1.9), (0, 3, 3.1), lens=27)


def dumb_bell(s):
    """Sixty-one steps up: the parted rope, and somebody who cannot mend it."""
    countryside(s, 'night')
    stars(160)
    belfry(s, True)
    bell_shape(-0.3, 3.2, 4.3, 1.25, mat((0.36, 0.25, 0.14), rough=0.4))
    hemp, blue = mat((0.62, 0.48, 0.28), grain=0.3), mat((0.2, 0.34, 0.7))
    cone((-0.3, 3.2, 3.6), 0.05, 0.05, 1.3, hemp)
    for i, (x, y, r) in enumerate(((0.0, 1.5, 0.85), (0.1, 1.45, 0.7), (-0.05, 1.5, 0.55), (0.0, 1.5, 0.4))):
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.075, location=(x, y, 0.08 + i * 0.1))
        bpy.context.object.data.materials.append(hemp)
    box((0.35, 1.1, 0.5), (0.6, 0.14, 0.14), [blue], rot=(0, 0.3, 0.3))
    seated(-1.35, 1.7, (0.55, 0.24, 0.2), h=1.75, hair=(0.12, 0.08, 0.07))
    stroke('hemp', [(-1.7, 1.2, 0.55, 0.05), (-0.9, 1.15, 0.5, 0.05)], (0.8, 0.68, 0.45))
    lantern(-2.5, 1.3, 0.3, watts=300)
    figure(1.9, -0.5, HERO, h=1.75, staff=False)
    for i in range(14):  # lanterns on the road, both ways
        y = 24 + i * 9
        ball((-0.4 + math.sin(i * 0.7) * 1.4 + i * 0.12, y, -1.6 + i * 0.13), 0.13 + i * 0.012, mat((1.0, 0.6, 0.2), emit=2.2))
    lamp((0.5, -2.5, 4.0), (0.65, 0.7, 1.0), 260, radius=0.8)
    haze(0.006, (0.5, 0.55, 0.85), size=260)
    camera(s, (0, -6.6, 1.9), (-0.1, 3, 2.5), lens=27)


def shingle_market(s):
    """A line of peeled stakes across the shingle, and a market at it."""
    countryside(s, 'day')
    ground(shades((0.55, 0.52, 0.48), n=1, grain=0.35), size=30, bumps=0.12)
    rocks((-16, 16, -8, 9), 160, 0.16, shades((0.5, 0.5, 0.52), grain=0.3))
    water(13, 400, (0.2, 0.42, 0.55), level=0.15, width=400)
    peeled, wood = shades((0.86, 0.78, 0.6), grain=0.2), shades((0.4, 0.28, 0.17), grain=0.4)
    for i in range(9):
        box((0.7 + (i % 2) * 0.12, -1.5 + i * 1.5, 0.75), (0.13, 0.13, 1.4), peeled, rot=(0, random.uniform(-0.06, 0.06), 0))
    for x, y, c in ((-4.4, 4.4, (0.24, 0.42, 0.62)), (-8.6, 6.4, (0.72, 0.6, 0.35)), (4.9, 4.6, (0.72, 0.14, 0.14)), (9.0, 6.6, (0.55, 0.12, 0.16))):
        table(x, y, 2.6, 1.0, wood)
        for k in (-1, 1):
            box((x + k * 1.35, y + 0.6, 1.25), (0.09, 0.09, 2.5), wood, bevel=0)
        for k in range(6):
            box((x - 1.2 + k * 0.48, y + 0.2, 2.5), (0.47, 1.9, 0.06), [mat(c if k % 2 else (0.9, 0.86, 0.76))], rot=(0.25, 0, 0), bevel=0)
        for k in range(4):
            ball((x - 0.8 + k * 0.5, y - 0.1, 0.94), 0.13, mat((0.62, 0.68, 0.74) if x < 0 else (0.75, 0.15, 0.15), rough=0.4), scale=(1.5, 0.7, 0.5))
        person(x, y + 0.9, random.choice(DRAB), h=1.7)
    for x, y, h in ((-2.3, 3.3, 1.7), (-3.3, 2.6, 1.6), (2.7, 3.2, 1.75), (3.7, 2.4, 1.65), (-6.6, 4.5, 1.7), (7.0, 4.6, 1.7)):
        figure(x, y, (0.24, 0.24, 0.32) if x > 0 else random.choice(DRAB), h=h, pack=False, staff=False)
    person(-0.1, 2.0, (0.75, 0.5, 0.2), h=1.1)  # one child each side of the line
    person(1.7, 2.1, (0.4, 0.16, 0.2), h=1.1)
    for i in range(3):
        ship(6 + i * 11, 52 + i * 12, shades((0.2, 0.14, 0.13)), mat((0.7, 0.16, 0.15)), s=1.5)
        ball((-9 - i * 6, 26 + i * 7, 0.4), 1.2, wood[0], scale=(2.2, 0.8, 0.6))
    figure(-1.6, -1.6, HERO, h=1.75)
    disk((-55, 250, 95), 9, (1, 0.97, 0.86), 6)
    for i in range(4):
        cloud(-70 + i * 46, 210, 78 + (i % 2) * 22, 12, (1, 1, 1), emit=0.8)
    haze(0.004, (0.85, 0.94, 1.0), size=260)
    camera(s, (0, -8, 2.7), (0.2, 5, 2.2), lens=28)


def who_came(s):
    """The threshing floor, fire to fire. A cooper, four lamplighters, a goose."""
    barn(s)
    for i in range(4):  # the lamplighters brought their poles
        x = 4.2 + i * 0.75
        person(x, 0.6 + (i % 2) * 0.4, (0.2, 0.24, 0.42), h=1.75)
        box((x + 0.3, 0.45 + (i % 2) * 0.4, 1.7), (0.05, 0.05, 3.4), [mat((0.4, 0.28, 0.16))], bevel=0)
        ball((x + 0.3, 0.45 + (i % 2) * 0.4, 3.45), 0.13, mat((1.0, 0.7, 0.3), emit=6))
    person(-4.6, 0.2, (0.52, 0.38, 0.22), h=1.7)  # a man holding a goose
    ball((-4.6, -0.12, 1.02), 0.24, mat((0.95, 0.94, 0.9)), scale=(1.4, 0.8, 0.85))
    stroke('goose', [(-4.35, -0.16, 1.1, 0.06), (-4.22, -0.18, 1.5, 0.05)], (0.95, 0.94, 0.9))
    ball((-4.17, -0.2, 1.55), 0.08, mat((0.95, 0.94, 0.9)))
    cone((-4.03, -0.2, 1.54), 0.045, 0.01, 0.16, mat((0.95, 0.55, 0.1)), rot=(0, math.pi / 2, 0))
    person(-6.3, 1.4, (0.4, 0.3, 0.24), h=1.65)  # a cooper, and one tool
    lamp((-3.5, -3, 3.2), (1.0, 0.72, 0.42), 420, radius=0.8)
    lamp((4.5, -3, 3.2), (1.0, 0.72, 0.42), 420, radius=0.8)
    camera(s, (0, -9.5, 2.2), (0, 6, 2.3), lens=27)


def tidings(s):
    """The big pot, long past the hour for it, and thirty people nobody sent for."""
    wood = shades((0.34, 0.21, 0.12), grain=0.4)
    room(s, 14, 8, 4.2, shades((0.5, 0.38, 0.26), n=1, grain=0.3), shades((0.27, 0.19, 0.12), n=1, grain=0.4), y0=-9)
    beams(14, 4.2, wood, range(-6, 8, 3))
    hearth(0, 7.8, shades((0.4, 0.37, 0.36), grain=0.35), 900)
    table(0, 3.4, 4.4, 1.3, wood)
    ball((0.3, 3.4, 1.05), 0.32, mat((0.1, 0.1, 0.11), rough=0.4), scale=(1.2, 1.2, 0.8))
    candle(-1.6, 3.3, 0.84, 140)
    seated(-0.8, 4.4, (0.72, 0.28, 0.2), h=1.65, hair=(0.5, 0.24, 0.1), z=0.45)  # Jessa, talking
    seated(0.9, 4.4, (0.26, 0.34, 0.6), h=1.45, hair=(0.85, 0.7, 0.4), z=0.45)  # Tilde, eating
    for i in range(16):
        k = -1 if i % 2 else 1
        person(k * (2.9 + (i // 2 % 4) * 0.95), 3.4 + (i // 8) * 1.7 + random.uniform(-0.2, 0.2), random.choice(DRAB + [(0.5, 0.2, 0.15), (0.2, 0.34, 0.42)]),
               h=random.uniform(1.45, 1.8), skirt=random.random() < 0.4)
    for i in range(4):
        figure(-4.2 + i * 2.9, 0.7, random.choice(DRAB), h=1.35, pack=False, staff=False)
    figure(1.4, -0.9, HERO, h=1.7, staff=False)
    lamp((0, -3, 3.6), (1.0, 0.76, 0.5), 520, radius=1.0)
    haze(0.012, (1.0, 0.78, 0.52), size=50)
    camera(s, (0, -7.6, 2.4), (0, 4, 1.6), lens=27)


def word_moves(s):
    """A village in twos and threes, all of it talking about you."""
    bark, _ = land(s, 'gold', grass=(0.42, 0.34, 0.12), road=(0.5, 0.37, 0.22), leaf=(0.5, 0.26, 0.06), trees=((-9, 9, 6.5), (10, 12, 7)))
    cottages(((-5.8, 12, 1.0), (5.6, 13, 1.1), (13, 19, 1.0), (-14, 18, 1.0)))
    stone, wood = shades((0.5, 0.46, 0.4), grain=0.3), shades((0.36, 0.24, 0.14), grain=0.4)
    for i in range(3):
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.95, depth=0.32, location=(0, 5.6, 0.5 + i * 0.32))
        bpy.context.object.data.materials.append(random.choice(stone))
    for k in (-1, 1):
        box((k * 0.85, 5.6, 1.9), (0.13, 0.13, 2.0), wood)
    box((0, 5.6, 2.95), (2.5, 1.5, 0.12), shades((0.5, 0.36, 0.16)))
    for i, (x, y) in enumerate(((-3.5, 4.2), (-2.8, 4.5), (-3.2, 5.1), (3.0, 4.2), (3.7, 4.6), (-6.4, 6.6), (-5.8, 6.9), (6.2, 6.6), (6.8, 6.2), (1.5, 6.2), (-1.5, 6.3))):
        person(x, y, (DRAB + [(0.6, 0.24, 0.16), (0.24, 0.36, 0.5)])[i % 7], h=1.5 + (i % 3) * 0.12, skirt=i % 2 == 0)
    figure(0.3, -0.6, HERO, h=1.75)
    camera(s, (0, -7.4, 2.4), (0, 6, 2.2), lens=30)


def black_twist(s):
    """An inn door, a nail, and a twist of black cloth."""
    countryside(s, 'dusk')
    ground(shades((0.3, 0.26, 0.24), n=1, grain=0.4), size=20, bumps=0.06)
    plaster, wood, roof = shades((0.52, 0.42, 0.33), grain=0.3), shades((0.25, 0.16, 0.1), grain=0.4), shades((0.34, 0.24, 0.13), grain=0.4)
    box((0, 4.4, 1.9), (12, 0.6, 3.8), plaster, bevel=0)
    for x in (-5.8, -2.6, 2.6, 5.8):
        box((x, 4.05, 1.9), (0.24, 0.16, 3.8), wood)
    box((0, 4.05, 3.0), (12, 0.16, 0.22), wood)
    for i in range(18):
        box((-6.2 + i * 0.73, 3.8, 4.15), (0.74, 1.6, 0.35), roof, rot=(0.45, 0, 0))
    box((-0.9, 4.02, 1.2), (1.35, 0.16, 2.4), shades((0.36, 0.22, 0.12), n=2, grain=0.4))
    for x in (-1.68, -0.12):
        box((x, 3.98, 1.25), (0.16, 0.2, 2.6), wood)
    cloth = mat((0.015, 0.015, 0.025))  # the twist
    ball((0.06, 3.8, 1.72), 0.09, cloth)
    for k in (-1, 1):
        box((0.06 + k * 0.13, 3.78, 1.32 - k * 0.08), (0.1, 0.05, 0.8 + k * 0.12), [cloth], rot=(0, -k * 0.24, 0), bevel=0)
    for x in (-4.2, 4.2):
        window(x, 4.02, 1.7, 1.2, 1.1, glow=10)
        lamp((x, 2.8, 1.8), (1.0, 0.65, 0.3), 180)
    lantern(1.7, 3.3, 2.6, watts=120)
    person(0.62, 3.35, (0.62, 0.3, 0.2), h=1.6, hair=(0.5, 0.48, 0.46), skirt=True)
    table(-3.9, 2.4, 1.5, 0.8, wood)
    figure(2.6, -0.2, HERO, h=1.75)
    for x in (-12.5, 12.5):
        house(x, 9, 6, 5, 3, plaster, roof, lit=False)
    lamp((0, -3, 4), (0.95, 0.66, 0.6), 420, radius=1.0)
    haze(0.008, (0.95, 0.6, 0.55), size=260)
    camera(s, (0.4, -5.4, 1.9), (0.2, 4, 1.7), lens=30)


def wool_cellar(s):
    """Two hundred and six, among the bales, very quiet."""
    stone, wood = shades((0.34, 0.3, 0.29), grain=0.4), shades((0.3, 0.2, 0.12), grain=0.4)
    room(s, 14, 12, 4, stone[:1], shades((0.26, 0.21, 0.17), n=1, grain=0.4), y0=-9)
    for y in (1, 5, 9):  # the vault
        for k in (-1, 1):
            box((k * 4.4, y, 1.5), (0.7, 0.7, 3.0), stone)
            box((k * 3.0, y, 3.4), (3.4, 0.6, 0.4), stone, rot=(0, k * 0.4, 0))
    wool = shades((0.8, 0.76, 0.66), grain=0.25)
    for x, y, z in ((-5.9, 3, 0.5), (-5.9, 5, 0.5), (-5.8, 4, 1.5), (5.9, 3.4, 0.5), (5.9, 5.4, 0.5), (5.8, 4.4, 1.5), (-5.6, 8, 0.5), (5.6, 8, 0.5)):
        box((x, y, z), (1.6, 1.5, 0.98), wool, bevel=0.2)
    for i in range(26):
        x = -3.6 + (i % 7) * 1.18 + random.uniform(-0.15, 0.15)
        seated(x, 3.4 + (i // 7) * 1.7, random.choice(DRAB + [(0.5, 0.24, 0.18), (0.26, 0.34, 0.44)]), h=random.choice((1.0, 1.5, 1.6, 1.7)))
    for x, y in ((-2.7, 2.6), (0.6, 2.5), (3.2, 2.7), (-1.0, 6.2), (2.4, 7.8)):
        candle(x, y, 0.05, 80)
    box((1.9, 11.7, 1.4), (1.6, 0.14, 2.7), wood)  # the door, and what hangs by it
    box((-0.6, 11.6, 2.35), (0.1, 0.12, 1.9), [mat((0.05, 0.035, 0.03))], rot=(0, 1.35, 0))
    box((0.28, 11.55, 2.5), (0.14, 0.12, 0.9), [mat((0.4, 0.42, 0.46), rough=0.4)], rot=(0, 0.3, 0))
    lamp((0, 9.8, 2.9), (1.0, 0.72, 0.42), 260)
    person(-2.3, 1.1, (0.4, 0.4, 0.46), h=1.65, hair=(0.8, 0.8, 0.8), skirt=True)  # Dagna
    lantern(-2.9, 0.8, 0.85, watts=90)
    figure(1.6, -0.9, HERO, h=1.7)
    lamp((0, -3, 3.2), (1.0, 0.75, 0.5), 260, radius=1.0)
    haze(0.014, (1.0, 0.76, 0.5), size=50)
    camera(s, (0, -6.8, 2.2), (0, 5, 1.5), lens=27)


def guild_shut(s):
    """Dusk on Carriers' Row: the queue is a camp, and the guild has a notice on it."""
    countryside(s, 'dusk')
    ground(shades((0.34, 0.28, 0.24), n=1, grain=0.4), size=26, bumps=0.08)
    plaster, wood, roof = shades((0.5, 0.42, 0.36), grain=0.3), shades((0.28, 0.18, 0.11), grain=0.4), shades((0.24, 0.15, 0.13))
    house(-3.4, 7.5, 6.4, 5, 3.6, plaster, roof, lit=False)
    door = shades((0.24, 0.15, 0.09), n=2, grain=0.4)
    box((-3.0, 4.86, 1.25), (1.5, 0.16, 2.5), door)
    for z in (0.7, 1.9):
        box((-3.0, 4.74, z), (1.8, 0.1, 0.16), wood)
    box((-3.0, 4.66, 1.5), (0.8, 0.05, 1.0), [mat((0.95, 0.9, 0.76), emit=0.35)], bevel=0)
    for k in range(4):
        box((-3.0, 4.62, 1.8 - k * 0.2), (0.6, 0.03, 0.07), [mat((0.4, 0.06, 0.06) if k < 2 else (0.1, 0.07, 0.07))], bevel=0)
    person(-2.0, 4.2, (0.3, 0.36, 0.5), h=1.6, hair=(0.3, 0.17, 0.08), skirt=True)
    box((-2.35, 4.1, 1.42), (0.34, 0.07, 0.07), wood, bevel=0)
    box((-2.52, 4.1, 1.42), (0.1, 0.1, 0.24), [mat((0.4, 0.4, 0.45))])
    tower(9.5, 22, 2.2, 13, shades((0.4, 0.34, 0.34), grain=0.3), lit=True, flag=(0.2, 0.3, 0.6))
    wall(3, 30, 22, 0.3, 5, shades((0.38, 0.32, 0.32), grain=0.3))
    canvas = shades((0.72, 0.62, 0.46))
    for i in range(5):
        wagon(2.8 + i * 1.6, 5.4 + i * 4.0, wood, canvas)
    for x, y in ((2.2, 2.6), (6.4, 4.4), (8.6, 9.0)):
        fire(x, y, 0.32, 320)
        for k in range(3):
            seated(x + (k - 1) * 0.95, y + 0.9, DRAB[(k + int(x)) % 5], h=1.55)
    dog(0.6, 2.2, d=1)
    figure(0.35, -0.9, HERO, h=1.75)
    disk((36, 250, 30), 10, (1, 0.6, 0.35), 7)
    for i in range(4):
        cloud(-70 + i * 46, 210, 66 + (i % 2) * 22, 11, (1.0, 0.5, 0.35), emit=0.9)
    haze(0.006, (1.0, 0.62, 0.5), size=260)
    camera(s, (0, -7.2, 2.4), (0.4, 6, 2.3), lens=28)


def beam_held(s):
    """The barn alight from the roof down, and a man of sixty under the beam."""
    wood = shades((0.26, 0.14, 0.08), grain=0.4)
    room(s, 13, 10, 7, shades((0.3, 0.16, 0.1), n=1, grain=0.4), shades((0.34, 0.24, 0.13), n=1, grain=0.4), y0=-9)
    for y in (3, 7):
        for k in (-1, 1):
            box((k * 4.6, y, 2.8), (0.4, 0.4, 5.6), wood)
        box((0, y, 5.4), (13, 0.4, 0.45), wood)
    b = Bits('blaze', 5)
    for i in range(150):  # one ragged sheet of it, up the back wall and along the roof
        x = b.r.uniform(-6.2, 6.2)
        if i < 95:
            y, z, k = 9.6, 0.0, 1.2 + 2.6 * abs(math.sin(x * 1.3 + 0.6)) * b.r.random()
        else:
            y, z, k = b.r.choice((2.9, 6.9)), 5.6, 0.4 + 0.7 * b.r.random()
        for t in range(4):
            w = (1 - t / 4.4) * (0.5 if i < 95 else 0.26)
            b.block((x + 0.1 * t * math.sin(i), y - 0.02 * t, z + k * (t + 0.5) / 4), (w, 0.08, k / 3.6),
                    ((1.0, 0.3, 0.05), (1.0, 0.42, 0.07), (1.0, 0.6, 0.12), (1.0, 0.8, 0.3))[t if i % 3 else 3 - t], rot=(0, 0.1 * math.sin(i * 2.0), 0), emit=1.6)
    b.done()
    for x in (-4, 0, 4):
        lamp((x, 8.6, 3.0), (1.0, 0.5, 0.18), 520, radius=0.8)
        lamp((x, 4.4, 5.0), (1.0, 0.5, 0.2), 200, radius=0.6)
    burnt = shades((0.1, 0.06, 0.05), grain=0.4)
    box((1.5, 3.9, 2.35), (7.2, 0.5, 0.5), burnt, rot=(0, -0.3, 0))  # the main beam
    for i in range(26):  # alight along its underside
        t = random.random()
        box((-1.4 + t * 6.0, 3.62, 1.42 + t * 1.86 + random.uniform(-0.05, 0.1)), (random.uniform(0.06, 0.3), 0.06, 0.07), [mat((1.0, 0.36, 0.06), emit=2.5)], rot=(0, -0.3, 0), bevel=0)
    box((-1.9, 4.2, 1.9), (0.5, 0.5, 3.8), burnt)
    person(-1.0, 3.6, (0.42, 0.5, 0.66), h=1.72, hair=(0.78, 0.78, 0.78))  # Aldous
    ball((-0.62, 3.3, 0.9), 0.13, mat((0.05, 0.04, 0.04)))
    for i in range(6):  # those still on the straw
        blob((1.0 + (i % 3) * 1.25, 5.0 + (i // 3) * 1.2, 0.25), 0.55, shades((0.62, 0.46, 0.2)), squash=0.4)
        ball((0.75 + (i % 3) * 1.25, 4.7 + (i // 3) * 1.2, 0.5), 0.14, mat(random.choice(SKINS)))
        box((1.25 + (i % 3) * 1.25, 4.7 + (i // 3) * 1.2, 0.44), (0.8, 0.34, 0.22), [mat(random.choice(DRAB))], bevel=0.08)
    figure(-2.7, 0.4, HERO, h=1.75, staff=False)
    lamp((0, -2.5, 3.4), (1.0, 0.55, 0.28), 420, radius=1.0)
    haze(0.022, (1.0, 0.5, 0.25), size=50)
    camera(s, (0, -6.4, 2.2), (0.3, 4, 2.6), lens=28)


def small_king(s):
    """A small man in a nightcap, with a map of his kingdom on his knees."""
    stone, wood = shades((0.36, 0.28, 0.32), grain=0.3), shades((0.3, 0.17, 0.1), grain=0.4)
    red = (0.5, 0.1, 0.13)
    room(s, 12, 6.5, 5, stone[:1], shades((0.27, 0.18, 0.15), n=1, grain=0.35), y0=-9)
    hearth(-4.3, 6.3, stone, 700)
    box((0.7, 3.8, 0.55), (3.4, 2.6, 0.9), wood)
    box((0.7, 5.15, 1.9), (3.6, 0.2, 2.4), wood)
    box((0.7, 3.7, 1.08), (3.3, 2.4, 0.3), [mat((0.86, 0.82, 0.76))], bevel=0.1)
    box((0.7, 3.2, 1.22), (3.36, 1.6, 0.22), [mat(red)], bevel=0.1)
    for x in (-0.95, 2.35):
        box((x, 2.55, 2.1), (0.15, 0.15, 4.2), wood)
        box((x, 3.8, 3.0), (0.16, 2.4, 2.2), [mat(tone(red, 0.8))], bevel=0)
    box((0.7, 3.8, 4.2), (3.7, 2.8, 0.25), [mat(red)])
    box((0.7, 4.8, 1.6), (1.6, 0.4, 0.8), [mat((0.7, 0.66, 0.62))], bevel=0.15)
    seated(0.7, 3.9, (0.44, 0.52, 0.74), h=1.75, hair=(0.86, 0.86, 0.86), z=1.45)
    lamp((0.7, 2.7, 3.1), (1.0, 0.8, 0.6), 110, radius=0.4)
    cone((0.76, 3.9, 2.66), 0.2, 0.03, 0.5, mat((0.2, 0.36, 0.66)), rot=(0, 0.35, 0))
    ball((0.94, 3.85, 2.9), 0.06, mat((0.95, 0.92, 0.85)))
    box((0.7, 3.3, 1.5), (1.8, 0.8, 0.03), [mat((0.88, 0.78, 0.54), emit=0.15)], rot=(0.35, 0, 0), bevel=0)  # the map
    box((1.15, 3.2, 1.62), (0.34, 0.2, 0.18), [mat((0.16, 0.1, 0.07))])  # and a boot on it
    box((1.03, 3.2, 1.8), (0.14, 0.18, 0.3), [mat((0.16, 0.1, 0.07))])
    seated(3.7, 3.6, (0.2, 0.2, 0.26), h=1.7, hair=(0.6, 0.58, 0.55), z=0.45)  # the physician, asleep
    person(-1.9, 4.1, (0.26, 0.28, 0.4), h=1.75, hair=(0.3, 0.28, 0.28))  # the Regent-Marshal
    box((-1.7, 3.75, 1.15), (0.5, 0.35, 0.04), [mat((0.95, 0.92, 0.82))], rot=(0.4, 0, 0), bevel=0)
    person(-3.0, 1.9, (0.62, 0.48, 0.14), h=1.25)  # the page
    for k in range(3):
        ball((2.6 + k * 0.14, 2.2, 0.9 + (k % 2) * 0.1), 0.09, mat((1.0, 0.5, 0.1)))
    table(2.7, 2.2, 0.8, 0.7, wood)
    candle(2.95, 2.1, 0.84, 80)
    figure(-0.7, -0.6, HERO, h=1.7, staff=False)
    lamp((0.4, -2.6, 3.8), (1.0, 0.76, 0.56), 420, radius=1.0)
    haze(0.012, (1.0, 0.76, 0.6), size=40)
    camera(s, (0, -6.2, 2.3), (0.2, 4, 1.8), lens=28)


def long_net(s, tying=False):
    """Forty paces of net that has never been wet. Every mesh is somebody."""
    wood = shades((0.32, 0.21, 0.13), grain=0.4)
    room(s, 17, 7, 5, shades((0.2, 0.17, 0.18), n=1, grain=0.35), shades((0.32, 0.23, 0.15), n=1, grain=0.4), y0=-9)
    beams(17, 5, wood, range(-6, 7, 3))
    b = Bits('net', 1)
    twine = ((0.86, 0.74, 0.48), (0.74, 0.64, 0.46), (0.66, 0.6, 0.5), (0.8, 0.68, 0.4), (0.58, 0.52, 0.42))
    for k in (-1, 1):
        for i in range(-10, 46):
            x = -9 + i * 0.46
            for z in range(9):  # a strand changes colour as it goes
                xx, zz = x + k * (z - 4) * 0.48, 0.5 + z * 0.48
                if abs(xx) < 7.9:
                    c = twine[b.r.randrange(5)]
                    if tying and xx < -1.0 and z < 3:
                        c = (1.0, 0.9, 0.58)
                    b.block((xx, 6.5 - (0.05 if k > 0 else 0), zz + 0.1), (0.055, 0.04, 0.7), c, rot=(0, k * 0.785, 0))
    b.done()
    box((0, 6.5, 4.6), (16, 0.16, 0.16), wood)
    if tying:
        for i in range(9):
            seated(-5.4 + i * 1.35, 5.4, DRAB[i % 5] if i % 3 else (0.36, 0.42, 0.54), h=1.6, hair=((0.8, 0.8, 0.8), None, (0.3, 0.2, 0.12))[i % 3], z=0.4, back=i in (2, 3))
        for x in (-4.4, -1.4, 1.6, 4.6):
            candle(x, 4.2, 0.05, 90)
        figure(3.2, 0.2, HERO, h=1.7, staff=False)
    else:
        table(0, 3.0, 9, 1.1, wood)
        ball((0.4, 3.0, 1.1), 0.36, mat((0.1, 0.1, 0.11), rough=0.4), scale=(1.2, 1.2, 0.85))
        for i in range(9):
            person(-4.4 + i * 1.1, 4.1, random.choice(DRAB + [(0.24, 0.36, 0.5)]), h=random.uniform(1.4, 1.7), skirt=i % 2 == 0)
        for i in range(7):
            figure(-4.0 + i * 1.3, 1.9, random.choice(DRAB), h=1.35, pack=False, staff=False)
        figure(1.0, -0.8, HERO, h=1.7, staff=False)
        for x in (-4.6, 0, 4.6):
            lantern(x, 3.2, 3.6, watts=420, r=0.18)
    for x in (-5, 0, 5):
        lamp((x, 4.6, 4.2), (1.0, 0.8, 0.52), 260, radius=0.5)
    lamp((0, -2.6, 3.8), (1.0, 0.76, 0.5), 300, radius=1.0)
    haze(0.012, (1.0, 0.8, 0.58), size=50)
    camera(s, (0, -6.6, 2.2), (0, 5, 2.1), lens=27)


def second_wall(s):
    """Hard frost at the second wall, her father's coat, and the dog as well."""
    countryside(s, 'day')
    hills(170, 70, mat((0.8, 0.84, 0.92)), 9, bumps=8.0)
    meadow((0.62, 0.72, 0.72), area=(-30, 30, -13, 40), n=11000)
    strip(0, -14, 2, 50, 1.6, 0.8, mat((0.7, 0.72, 0.74), grain=0.3))
    stone = shades((0.52, 0.54, 0.58), grain=0.35)
    for i in range(46):
        x = -16 + i * 0.7
        if -1.2 < x < 1.6:
            continue
        for k in range(3):
            blob((x + random.uniform(-0.1, 0.1), 4 + random.uniform(-0.1, 0.1), 0.5 + k * 0.32), 0.38, stone, squash=0.7)
        blob((x, 4, 1.46), 0.34, [mat((0.95, 0.97, 1.0))], squash=0.35)
    person(-1.9, 3.1, (0.42, 0.32, 0.2), h=1.55, hair=(0.5, 0.28, 0.12))  # Wren
    for k in (-1, 1):  # patched at both elbows
        ball((-1.9 + k * 0.3, 2.9, 0.98), 0.09, mat((0.3, 0.42, 0.62) if k < 0 else (0.6, 0.26, 0.2)))
    dog(-3.0, 2.9, d=1, color=(0.1, 0.1, 0.12))
    tower(-8.5, 17, 1.7, 8, stone, lit=False, roof=shades((0.86, 0.9, 0.95)))
    for x, y, bare in ((-4, 15, False), (3.6, 16, True), (9.5, 17, True), (-14, 19, False)):
        house(x, y, 5.5, 4.5, 2.7, shades((0.5, 0.46, 0.42), grain=0.3), shades((0.75, 0.58, 0.26) if bare else (0.84, 0.88, 0.93)), lit=True)
    for x in (3.0, 4.4):  # already re-thatching
        person(x, 13.6, random.choice(DRAB), h=1.6, z=2.6)
    wool = shades((0.9, 0.88, 0.84))
    for i in range(11):
        sheep(5.5 + (i % 4) * 1.5 + random.uniform(-0.3, 0.3), 6 + (i // 4) * 1.8, wool, s=0.9)
    figure(1.0, 0.0, HERO, h=1.75)
    disk((48, 250, 60), 8, (1.0, 0.95, 0.85), 7)
    haze(0.006, (0.88, 0.94, 1.0), size=260)
    camera(s, (0, -6.6, 2.2), (0.2, 5, 2.4), lens=30)


def black_carriage(s):
    """Six matched greys, curtains tied, and a hand held out flat."""
    land(s, 'grey', grass=(0.22, 0.28, 0.16), lane=None, pines=((-16, 18, 9), (15, 20, 10), (-24, 26, 11), (24, 28, 11)))
    strip(-30, 4, 30, 4, 4.4, 4.4, mat((0.45, 0.43, 0.44), grain=0.4))
    b = Bits('sett', 4)
    for x in range(-26, 27):
        for y in range(5):
            c = 0.36 + 0.14 * b.r.random()
            b.block((x * 0.6 + (y % 2) * 0.3, 2.4 + y * 0.8, 0.42), (0.55, 0.72, 0.05), (c, c * 0.98, c * 1.03))
    b.done()
    black, gold = [mat((0.03, 0.028, 0.045), rough=0.3)], mat((0.8, 0.6, 0.22), rough=0.35)
    box((3.4, 4, 1.7), (2.9, 1.6, 1.5), black, bevel=0.12)
    box((3.4, 4, 2.55), (3.2, 1.8, 0.2), black, bevel=0.08)
    for x in (2.1, 4.7):
        box((x, 3.17, 1.7), (0.08, 0.05, 1.5), [gold], bevel=0)
    for x in (2.7, 4.1):
        box((x, 3.16, 1.95), (0.75, 0.05, 0.7), [mat((0.13, 0.12, 0.17))], bevel=0)  # curtained
        box((x, 3.12, 1.92), (0.07, 0.05, 0.7), [mat((0.02, 0.02, 0.03))], bevel=0)
    ball((3.4, 3.14, 1.45), 0.17, gold, scale=(1, 0.3, 1))
    for x in (2.2, 4.8):
        wheel(x, 3.0, 0.85, 0.75, black[0])
    person(1.5, 4, (0.12, 0.12, 0.2), h=1.5, z=1.5)
    for i in range(3):
        for k in (0, 1):
            horse(-0.7 - i * 2.3 - k * 0.25, 3.5 + k * 1.1, (0.62, 0.63, 0.68), s=0.95)
    horse(-9.0, 3.4, (0.5, 0.5, 0.55))
    person(-9.0, 3.4, (0.14, 0.18, 0.4), h=1.4, z=1.3)
    stroke('palm', [(-8.8, 3.1, 2.1, 0.07), (-8.6, 2.5, 1.9, 0.06)], (0.14, 0.18, 0.4))
    figure(0.4, -0.6, HERO, h=1.75)
    for i in range(6):
        cloud(-90 + i * 38, 205, 72 + (i % 2) * 18, 14, (0.5, 0.5, 0.55))
    haze(0.007, (0.8, 0.83, 0.9), size=260)
    camera(s, (0, -8.4, 2.2), (-0.8, 5, 2.3), lens=27)


def damp_square(s):
    """A late dawn: files in the market place, and people under awnings, resting."""
    countryside(s, 'grey')
    ground(shades((0.3, 0.3, 0.34), n=1, grain=0.4), size=40, bumps=0.06)
    plaster, roof, wood = shades((0.42, 0.42, 0.46), grain=0.3), shades((0.2, 0.2, 0.26)), shades((0.24, 0.2, 0.19), grain=0.4)
    for x, y in ((-13, 13), (-6.5, 15), (6.5, 15), (13, 13)):
        house(x, y, 6, 5, 3.8, plaster, roof, lit=False)
    box((0, 17, 3.5), (6, 4, 7), plaster, bevel=0)  # the Corn Hall
    box((0, 14.9, 1.7), (1.9, 0.2, 3.4), [mat((0.015, 0.015, 0.025))], bevel=0)
    tower(0, 18, 1.5, 12, plaster, lit=False, roof=roof)
    dark = (0.06, 0.06, 0.09)
    for r in range(4):
        for i in range(11):
            x = -4.4 + i * 0.88
            person(x, 6.4 + r * 1.7, dark, h=1.75, hair=(0.04, 0.04, 0.06), tool=2.7)
            for k in (-0.06, 0.06):
                ball((x + k, 6.2 + r * 1.7, 1.52), 0.03, mat((0.55, 0.75, 1.0), emit=5))
    for sx in (-1, 1):  # the Quiet Ones, out of a rain that is not falling
        for k in range(6):
            box((sx * 7.0 - 1.7 + k * 0.68, 4.6, 2.7), (0.66, 2.2, 0.07), [mat((0.45, 0.26, 0.26) if k % 2 else (0.62, 0.6, 0.58))], rot=(0.2, 0, 0), bevel=0)
        for k in (-1.7, 1.7):
            box((sx * 7.0 + k, 3.7, 1.3), (0.1, 0.1, 2.6), wood, bevel=0)
        for k in range(4):
            person(sx * 7.0 - 1.2 + k * 0.8, 4.5, ((0.4, 0.36, 0.36), (0.32, 0.36, 0.42), (0.42, 0.38, 0.3), (0.34, 0.3, 0.38))[k], h=(1.6, 1.7, 1.55, 1.92)[k], skirt=k % 2 == 0, skin=(0.66, 0.67, 0.72))
    figure(-0.9, -0.4, HERO, h=1.75)
    person(1.2, 1.6, (0.55, 0.36, 0.2), h=1.55, skirt=True)
    for i in range(6):
        cloud(-90 + i * 38, 205, 66 + (i % 2) * 18, 15, (0.42, 0.43, 0.5))
    haze(0.014, (0.72, 0.78, 0.9), size=260)
    camera(s, (0, -7.2, 2.5), (0, 7, 2.5), lens=27)


def the_reading(s):
    """Three clerks at the same table, the names, and a basket for the rest."""
    countryside(s, 'grey')
    stone, wood = shades((0.5, 0.48, 0.48), grain=0.3), shades((0.34, 0.22, 0.13), grain=0.4)
    ground(shades((0.4, 0.39, 0.42), n=1, grain=0.35), size=40, bumps=0.05)
    for x in (-6.6, -2.2, 2.2, 6.6):
        column(x, 7, 5, stone, r=0.5)
    box((0, 7.2, 5.6), (17, 1.4, 1.3), stone)
    box((0, 11, 3), (17, 0.5, 6), shades((0.34, 0.32, 0.35), grain=0.3), bevel=0)
    for x in (-4.4, 0, 4.4):  # windows that will not stay shut
        box((x, 10.7, 3.2), (1.3, 0.1, 1.8), [mat((0.75, 0.85, 1.0), emit=1.6)], bevel=0)
        box((x + 0.9, 10.2, 3.2), (0.1, 1.0, 1.8), wood, rot=(0, 0, -0.5), bevel=0)
    table(0, 5.2, 5.4, 1.1, wood)
    for i in range(3):
        seated(-1.7 + i * 1.7, 5.9, (0.2, 0.22, 0.3), h=1.7, hair=((0.75,) * 3, (0.2, 0.13, 0.08), (0.55, 0.5, 0.46))[i], z=0.45)
    for i in range(9):  # letters, off the pile
        box((-0.7 + (i % 2) * 0.05, 5.0, 0.87 + i * 0.05), (0.5, 0.32, 0.045), [mat((0.95, 0.92, 0.82))], rot=(0, 0, random.uniform(-0.3, 0.3)), bevel=0)
    cone((2.3, 4.3, 0.4), 0.4, 0.55, 0.75, mat((0.55, 0.4, 0.2), grain=0.4), verts=12)
    for i in range(14):
        box((2.3 + random.uniform(-0.35, 0.35), 4.3 + random.uniform(-0.3, 0.3), 0.8 + i * 0.02), (0.42, 0.28, 0.03), [mat((0.95, 0.92, 0.82))],
            rot=(random.uniform(-0.4, 0.4), random.uniform(-0.4, 0.4), random.uniform(0, 3)), bevel=0)
    for i in range(14):
        k = -1 if i % 2 else 1
        figure(k * (3.0 + (i // 2 % 4) * 1.1), 2.4 - (i // 8) * 1.2, random.choice(DRAB), h=random.uniform(1.5, 1.8), pack=False, staff=False)
    figure(1.5, 3.4, (0.42, 0.24, 0.24), h=1.6, pack=False, staff=False)  # one who steps forward
    figure(-1.2, -0.9, HERO, h=1.75)
    haze(0.008, (0.85, 0.88, 0.95), size=260)
    camera(s, (0, -7.4, 3.3), (0, 5, 2.4), lens=28)


def four_spans(s):
    """Brother Quill, a knotted string, and a very patient ram."""
    wood = shades((0.38, 0.26, 0.16), grain=0.4)
    room(s, 9, 6, 4, shades((0.42, 0.3, 0.19), n=1, grain=0.4), shades((0.4, 0.31, 0.18), n=1, grain=0.4), y0=-8)
    beams(9, 4, wood, range(-6, 6, 2))
    box((2.7, 5.75, 1.9), (1.5, 0.1, 1.5), [mat((0.8, 0.88, 1.0), emit=2.4)], bevel=0)
    lamp((2.5, 4.4, 2.2), (0.85, 0.92, 1.0), 260)
    table(-0.2, 3.0, 3.6, 1.3, wood)
    wool = shades((0.86, 0.82, 0.74))
    for k in range(7):  # on its side
        blob((-1.1 + k * 0.3, 3.0, 1.15), 0.42, wool, squash=0.75)
    ball((1.15, 2.9, 1.1), 0.22, mat((0.1, 0.09, 0.09)), scale=(1.4, 0.9, 0.9))
    for k in (0.0, 0.16):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.06, location=(1.1 + k, 2.68, 1.28), rotation=(1.4, 0.2, 0))
        bpy.context.object.data.materials.append(mat((0.66, 0.54, 0.36)))
    for k in range(4):  # what she left on it
        box((-0.75 + k * 0.3, 2.64, 1.3), (0.07, 0.05, 0.55), [mat((0.5, 0.05, 0.05))], rot=(0, 0.35, 0), bevel=0)
    for k in range(9):  # the string, with its knots
        ball((-1.2 + k * 0.3, 2.5, 1.62 - 0.12 * math.sin(k / 8 * math.pi)), 0.05 if k % 2 else 0.085, mat((0.98, 0.9, 0.6)))
    person(-1.0, 4.0, (0.46, 0.24, 0.16), h=2.15, hair=(0.55, 0.34, 0.14))
    for k in (-1, 1):  # scorched to the elbow
        ball((-1.0 + k * 0.38, 3.75, 1.3), 0.13, mat((0.03, 0.025, 0.025)))
    for i in range(5):
        box((-3.4 + (i % 2) * 0.1, 4.6, 0.2 + i * 0.17), (0.9, 0.65, 0.16), [mat(((0.5, 0.14, 0.12), (0.2, 0.3, 0.5), (0.5, 0.38, 0.16))[i % 3])], rot=(0, 0, random.uniform(-0.3, 0.3)))
    for i in range(6):
        box((-2.6 + i * 0.9, 1.6 + (i % 3) * 0.4, 0.03), (0.42, 0.3, 0.02), [mat((0.95, 0.9, 0.78))], rot=(0, 0, i), bevel=0)
    candle(-1.75, 2.7, 0.84, 160)
    figure(2.0, 0.0, HERO, h=1.7, staff=False)
    lamp((-1, -2.6, 3.2), (1.0, 0.8, 0.58), 300, radius=0.8)
    haze(0.012, (1.0, 0.86, 0.66), size=40)
    camera(s, (0, -5.0, 2.0), (-0.1, 4, 1.5), lens=29)


def three_maps(s):
    """Three evenings, one square, and a wheel nobody wanted to see."""
    wood = shades((0.26, 0.17, 0.11), grain=0.4)
    room(s, 10, 6, 3.6, shades((0.3, 0.27, 0.28), n=1, grain=0.4), shades((0.2, 0.17, 0.15), n=1, grain=0.4), y0=-8)
    beams(10, 3.6, wood, range(-6, 6, 2))
    table(0, 2.7, 4.6, 1.7, wood)
    paper = mat((0.95, 0.88, 0.68), emit=0.3)
    ink, hub = mat((0.12, 0.09, 0.14)), mat((0.7, 0.08, 0.08))
    b = Bits('maps', 2)
    for i in range(3):
        x = -1.45 + i * 1.45
        box((x, 5.7, 2.0), (1.35, 0.05, 1.5), [paper], bevel=0)
        for k in range(12):  # the spokes
            a = k / 12 * math.tau
            for d in range(1, 5):
                b.block((x + math.cos(a) * d * 0.15, 5.65, 2.0 + math.sin(a) * d * 0.15), (0.06, 0.03, 0.06), (0.12, 0.09, 0.14))
        ball((x, 5.62, 2.0), 0.09, hub, scale=(1, 0.4, 1))
        lamp((x, 4.6, 2.9), (1.0, 0.78, 0.48), 60)
    b.done()
    box((-0.6, 2.6, 0.86), (1.7, 1.1, 0.02), [paper], rot=(0, 0, 0.1), bevel=0)
    for x in (-1.7, 1.2):
        candle(x, 2.4, 0.84, 80)
    person(1.0, 3.9, (0.3, 0.24, 0.42), h=1.65, hair=(0.08, 0.06, 0.07), skirt=True)  # Iska
    for x, c in ((-2.0, (0.5, 0.36, 0.2)), (-2.9, (0.36, 0.36, 0.42)), (2.6, (0.44, 0.24, 0.2)), (3.4, (0.3, 0.36, 0.3))):
        person(x, 3.7, c, h=random.uniform(1.55, 1.75))
    figure(-0.8, 0.0, HERO, h=1.7, staff=False)
    lamp((0, -2.6, 3.0), (1.0, 0.74, 0.5), 220, radius=0.8)
    haze(0.014, (1.0, 0.78, 0.54), size=40)
    camera(s, (0, -5.0, 1.9), (0, 4, 1.7), lens=28)


# --- the next pages, by how many roads lead to them ---------------------------


def well_hour(s, after=False):
    """The Dun Well at dusk: two queues, no iron, and nobody looking."""
    countryside(s, 'dusk')
    ground(shades((0.3, 0.28, 0.2), n=1, grain=0.4), size=40, bumps=0.1)
    meadow((0.34, 0.32, 0.18), area=(-26, 26, 2, 40), n=6000)
    stone, wood = shades((0.46, 0.43, 0.44), grain=0.35), shades((0.34, 0.23, 0.14), grain=0.4)
    for r in range(2):
        for i in range(14):
            a = i / 14 * math.tau
            box((math.cos(a) * 1.05, 4.6 + math.sin(a) * 1.05, 0.2 + r * 0.36), (0.5, 0.34, 0.35), stone, rot=(0, 0, a + math.pi / 2), bevel=0.06)
    for k in (-1, 1):
        box((k * 1.2, 4.6, 1.3), (0.16, 0.16, 2.6), wood)
    cone((0, 4.6, 2.3), 0.14, 0.14, 2.4, wood[0], rot=(0, math.pi / 2, 0))
    box((0, 4.6, 1.8), (0.05, 0.05, 1.0), [mat((0.7, 0.58, 0.36))], bevel=0)
    blue, grey = (0.2, 0.3, 0.56), (0.5, 0.42, 0.34)
    for k, c in ((-1, blue), (1, grey)):
        for i in range(0 if after and k > 0 else 5):
            x = k * (2.0 + i * 0.95)
            person(x, 4.4 + (i % 2) * 0.25, c, h=1.7)
            cone((x - k * 0.42, 4.2 + (i % 2) * 0.25, 0.55), 0.13, 0.18, 0.32, wood[0], verts=10)
        for i in range(0 if after and k > 0 else 7):  # the picket fires, far off
            ball((k * (9 + i * 3.2), 34 + (i % 3) * 3, 0.9), 0.32, mat((1.0, 0.55, 0.2), emit=6))
    if after:
        for i in range(6):  # a guard set on it
            person(-1.6 + i * 0.66 + (0.4 if i > 2 else 0), 6.9, blue, h=1.75, tool=2.6)
        box((-3.4, 7.4, 3.0), (0.09, 0.09, 6), wood, bevel=0)
        box((-2.5, 7.4, 5.2), (1.8, 0.05, 1.1), [mat((0.2, 0.32, 0.66))], bevel=0)
        for i in range(4):
            box((3.6 + i * 1.1, 4.0 + (i % 2), 0.2), (0.9, 0.12, 0.1), wood, rot=(0, 0.3 * (i % 3), i))
    figure(-0.6, -0.8, HERO, h=1.75)
    disk((14, 250, 26), 11, (1.0, 0.55, 0.3), 8)
    for i in range(5):
        cloud(-80 + i * 40, 210, 58 + (i % 2) * 20, 11, (1.0, 0.5, 0.36), emit=0.9)
    lamp((0, -3, 4), (1.0, 0.74, 0.66), 300, radius=1.0)
    haze(0.006, (1.0, 0.62, 0.5), size=260)
    camera(s, (0, -7.4, 2.3), (0, 6, 2.0), lens=30)


def crown_well(s):
    well_hour(s, after=True)


def door_street(s, night=False):
    """Every door in the lane hung the wrong way, and children drilling the cat."""
    countryside(s, 'night' if night else 'gold')
    ground(shades((0.36, 0.33, 0.36) if night else (0.5, 0.42, 0.33), n=1, grain=0.4), size=40, bumps=0.06)
    plaster, wood = shades((0.4, 0.38, 0.46) if night else (0.7, 0.58, 0.42), grain=0.3), shades((0.3, 0.2, 0.12), grain=0.4)
    roof = shades((0.2, 0.18, 0.28) if night else (0.42, 0.26, 0.18))
    doors = [(0.55, 0.2, 0.14), (0.2, 0.36, 0.48), (0.5, 0.36, 0.14), (0.28, 0.4, 0.22)]
    for k in (-1, 1):
        for i in range(5):
            y, x = 3.0 + i * 4.6, k * (5.4 - i * 0.25)
            z = i * 0.55
            box((k * 7.6, y, 2.0 + z), (4.4, 4.4, 4.0 + z), plaster, bevel=0)
            for t in (-1, 1):
                box((k * 7.6 + t * 1.25, y, 4.9 + z * 1.5), (3.2, 4.8, 0.25), roof, rot=(0, t * 0.75, 0))
            top = 4.0 + z * 1.5
            mesh([(k * 7.6 - 2.2, y - 2.2, top - 0.1), (k * 7.6 + 2.2, y - 2.2, top - 0.1), (k * 7.6, y - 2.2, top + 1.95)], [(0, 1, 2)], plaster[0])
            box((x, y - 0.5, 1.1 + z), (0.12, 1.1, 2.2), [mat(doors[(i + (k > 0) * 2) % 4], grain=0.3)], rot=(0, 0, k * 0.6))  # a little proud
            box((x + k * 0.06, y - 0.3, 1.15 + z), (0.1, 1.2, 2.3), [mat((1.0, 0.7, 0.32), emit=3.0 if night else 0.4)], bevel=0)
            box((x, y + 1.15, 2.1 + z), (0.1, 0.75, 0.8), [mat((1.0, 0.72, 0.34), emit=6 if night else 0.8)], bevel=0)
            if night:
                ball((x - k * 0.18, y + 1.15, 1.66 + z), 0.13, mat((1.0, 0.8, 0.45), emit=12))
                lamp((x - k * 0.9, y + 0.8, 1.8 + z), (1.0, 0.66, 0.3), 55, radius=0.3)
    b = Bits('hill', 3)
    if night:  # and on up the hill, as fire runs up a fuse
        for i in range(120):
            y = 27 + b.r.random() * 60
            x = b.r.uniform(-1, 1) * (9 + (y - 27) * 0.55)
            b.block((x, y, 2.5 + (y - 27) * 0.24 + b.r.random()), (0.34, 0.2, 0.42), (1.0, 0.72, 0.34), emit=6)
        hill = mat((0.1, 0.1, 0.18))
        ball((0, 78, -22), 42, hill, scale=(1.7, 1.2, 1.0))
    b.done()
    tower(0, 30, 1.7, 13, plaster, lit=night, roof=roof)
    if night:
        stars(140)
        for x, y in ((-2.2, 5), (2.0, 7), (-1.4, 10), (1.2, 13)):
            person(x, y, random.choice(DRAB), h=1.6)
    else:
        for x, y, h in ((1.0, 3.4, 1.0), (1.9, 3.6, 1.15), (0.6, 4.2, 0.9)):
            person(x, y, random.choice([(0.7, 0.3, 0.2), (0.24, 0.42, 0.56), (0.7, 0.54, 0.2)]), h=h)
        ball((1.3, 2.7, 0.16), 0.13, mat((0.12, 0.1, 0.1)), scale=(1.7, 0.8, 1.0))  # the cat, being questioned
        ball((1.52, 2.66, 0.32), 0.09, mat((0.12, 0.1, 0.1)))
        person(-3.3, 3.0, (0.42, 0.3, 0.2), h=1.75)
        box((-2.3, 2.6, 0.75), (1.9, 0.75, 0.1), [mat((0.5, 0.36, 0.14), grain=0.3)])
        for x in (-3.0, -1.6):
            box((x, 2.6, 0.36), (0.12, 0.6, 0.7), wood)
        for i in range(9):
            box((-2.8 + i * 0.22, 2.2 + (i % 3) * 0.3, 0.03), (0.16, 0.05, 0.03), [mat((0.85, 0.68, 0.42))], rot=(0, 0, i), bevel=0)
        disk((-6, 250, 40), 10, (1, 0.84, 0.5), 8)
    figure(-0.5, -1.0, HERO, h=1.75)
    haze(0.006, (0.5, 0.52, 0.85) if night else (1.0, 0.8, 0.55), size=260)
    camera(s, (0, -7.6, 2.6), (0, 8, 2.9), lens=27)


def ram_through(s):
    """The ram through the wagons, the gatepost down, and the road deep in seed."""
    countryside(s, 'grey')
    ground(shades((0.36, 0.31, 0.27), n=1, grain=0.4), size=40, bumps=0.12)
    stone, wood = shades((0.42, 0.4, 0.42), grain=0.35), shades((0.36, 0.24, 0.14), grain=0.4)
    for k in (-1, 1):
        tower(k * 7.2, 13, 1.8, 7.5, stone, lit=False, flag=(0.2, 0.3, 0.6))
        wall(k * 9, k * 26, 14, 0.4, 5, stone)
    box((2.6, 10.5, 0.5), (4.6, 0.8, 0.8), stone, rot=(0, 0.1, 0.4))
    ram = mat((0.3, 0.2, 0.12), grain=0.4)
    cone((-0.6, 7.2, 1.75), 0.42, 0.42, 6.0, ram, rot=(math.pi / 2, 0, 0.2), verts=12)
    cone((-0.05, 4.4, 1.75), 0.5, 0.42, 0.8, mat((0.25, 0.25, 0.3), rough=0.35), rot=(math.pi / 2, 0, 0.2), verts=12)
    for y in (5.6, 8.8):
        for k in (-1, 1):
            wheel(-0.6 + k * 1.1 - (y - 7) * 0.2, y, 0.7, 0.65, wood[0])
            box((-0.6 + k * 0.6 - (y - 7) * 0.2, y, 1.6), (0.14, 0.14, 2.2), wood, rot=(0, -k * 0.35, 0))
    box((3.4, 4.2, 0.95), (2.6, 1.6, 0.9), wood, rot=(0, 1.05, 0.3))  # a seed wagon, over
    wheel(4.5, 3.4, 1.4, 0.75, wood[0])
    wheel(2.6, 3.2, 0.4, 0.7, wood[0])
    grain = [mat((0.95, 0.6, 0.2), grain=0.5)]
    for i in range(16):
        blob((0.6 + (i % 6) * 0.75 + random.uniform(-0.3, 0.3), 1.9 + (i // 6) * 0.9, 0.05), 0.85, grain, squash=0.22)
    for i in range(6):
        box((1.0 + i * 0.7, 2.6 + (i % 3) * 0.5, 0.35), (0.6, 0.4, 0.5), shades((0.74, 0.64, 0.46)), rot=(0.4 * (i % 3), 0.3, i), bevel=0.14)
    blue = (0.2, 0.28, 0.5)
    for x, y in ((-4.6, 5.0), (-5.4, 6.2), (-3.6, 6.8), (-6.4, 4.6), (2.0, 9)):
        person(x, y, blue, h=1.7, tool=2.4)
    for x, y in ((2.2, 5.6), (3.4, 5.9), (4.6, 5.6), (6.0, 4.6), (6.8, 5.4)):
        person(x, y, random.choice(DRAB), h=1.65)
    horse(-2.6, 9.6, (0.3, 0.2, 0.14))  # Vell, who never drew
    person(-2.6, 9.6, (0.24, 0.34, 0.62), h=1.5, z=1.35)
    figure(-1.8, -0.7, HERO, h=1.75)
    for i in range(6):
        cloud(-90 + i * 38, 205, 70 + (i % 2) * 18, 14, (0.5, 0.5, 0.55))
    haze(0.009, (0.85, 0.82, 0.8), size=260)
    camera(s, (0, -7.8, 2.8), (0.2, 6, 1.9), lens=28)


def chestnuts(s):
    """Inside the gate: a brazier, a handcart, and her third war."""
    countryside(s, 'dusk')
    ground(shades((0.34, 0.31, 0.34), n=1, grain=0.4), size=30, bumps=0.06)
    stone, wood = shades((0.4, 0.36, 0.4), grain=0.35), shades((0.38, 0.25, 0.14), grain=0.4)
    box((-5.4, 8, 3.2), (7, 1.6, 6.4), stone, bevel=0)
    box((5.8, 8, 3.2), (7, 1.6, 6.4), stone, bevel=0)
    box((0.2, 8, 5.6), (5, 1.6, 1.6), stone, bevel=0)
    for k in range(5):  # the portcullis, up
        box((-1.4 + k * 0.8, 7.6, 4.5), (0.1, 0.1, 0.9), [mat((0.12, 0.11, 0.14))], bevel=0)
    box((0.4, 3.4, 0.85), (2.4, 1.1, 0.16), wood)
    box((0.4, 2.9, 0.62), (2.4, 0.1, 0.4), wood)
    wheel(0.4, 2.8, 0.5, 0.5, wood[0])
    for x in (-0.6, 1.4):
        box((x, 3.7, 0.4), (0.1, 0.1, 0.8), wood, bevel=0)
    cone((0.1, 3.3, 1.18), 0.5, 0.62, 0.45, mat((0.14, 0.13, 0.15), rough=0.4), verts=14)
    b = Bits('nuts', 2)
    for i in range(46):
        a, d = b.r.random() * math.tau, 0.52 * b.r.random() ** 0.5
        hot = i % 3 == 0
        b.block((0.1 + math.cos(a) * d, 3.3 + math.sin(a) * d, 1.43 + 0.04 * (i % 2)), (0.1, 0.1, 0.08), (1.0, 0.42, 0.1) if hot else (0.42, 0.2, 0.1), rot=(0, 0, a), emit=3.5 if hot else 0)
    b.done()
    lamp((0.1, 2.9, 1.9), (1.0, 0.5, 0.2), 170, radius=0.3)
    for i in range(5):
        cone((1.0 + (i % 3) * 0.24, 3.2 + (i // 3) * 0.3, 1.04), 0.03, 0.12, 0.26, mat((0.92, 0.88, 0.76)), verts=8)
    person(2.1, 3.3, (0.5, 0.2, 0.18), h=1.55, hair=(0.86, 0.86, 0.86), skirt=True)
    figure(-1.9, 1.0, HERO, h=1.75)
    for x, y in ((-4.6, 5.6), (4.2, 5.4), (5.2, 6.0), (0.3, 11), (-0.8, 14)):
        person(x, y, random.choice(DRAB), h=1.7, tool=2.5 if y > 10 else 0)
    torch(-2.6, 7.0, 2.6)
    torch(3.0, 7.0, 2.6)
    for i in range(4):
        cloud(-60 + i * 40, 210, 60 + (i % 2) * 22, 11, (1.0, 0.5, 0.4), emit=0.8)
    lamp((-2, -3, 3.6), (0.95, 0.68, 0.7), 300, radius=1.0)
    haze(0.009, (0.95, 0.62, 0.58), size=260)
    camera(s, (-0.3, -5.6, 2.0), (0, 4, 1.8), lens=29)


def thin_mutton(s):
    """A table for six on a darned cloth, and the good cup at the empty place."""
    stone, wood = shades((0.36, 0.33, 0.34), grain=0.35), shades((0.3, 0.19, 0.11), grain=0.4)
    room(s, 11, 6.5, 4.2, stone[:1], shades((0.3, 0.21, 0.14), n=1, grain=0.4), y0=-9)
    hearth(0, 6.3, stone, 520)
    box((-0.6, 5.62, 2.36), (0.42, 0.04, 0.32), [mat((0.98, 0.95, 0.84), emit=0.5)], bevel=0)  # his daughter's letter
    table(0, 3.2, 5.2, 1.4, wood)
    box((0, 3.2, 0.87), (5.3, 1.5, 0.05), [mat((0.84, 0.81, 0.74))], bevel=0)
    for i in range(6):
        box((-2.2 + i * 0.85, 2.44, 0.7), (0.24, 0.02, 0.16), [mat((0.66, 0.64, 0.66) if i % 2 else (0.74, 0.7, 0.58))], bevel=0)  # darned
    for x in (-1.9, -0.5, 0.9):
        cone((x, 2.85, 0.92), 0.2, 0.2, 0.03, mat((0.6, 0.58, 0.56), rough=0.35), verts=14)
    ball((0.1, 3.4, 1.02), 0.24, mat((0.5, 0.24, 0.14)), scale=(1.5, 0.9, 0.7))
    cone((2.3, 3.1, 1.06), 0.07, 0.15, 0.3, mat((0.9, 0.72, 0.28), rough=0.25), verts=12)
    box((3.1, 3.2, 1.0), (0.12, 0.8, 1.9), wood)  # and nobody in the chair
    person(0.1, 4.4, (0.22, 0.26, 0.36), h=1.75, hair=(0.5, 0.48, 0.46))
    box((0.36, 3.95, 1.2), (0.5, 0.05, 0.06), [mat((0.86, 0.88, 0.92), rough=0.3)], rot=(0, 0.3, 0), bevel=0)
    seated(-1.5, 4.2, (0.36, 0.32, 0.26), h=1.6, z=0.45)
    seated(1.4, 4.2, (0.4, 0.34, 0.24), h=1.6, z=0.45)
    seated(-3.1, 3.3, (0.06, 0.06, 0.08), h=1.75, hair=(0.24, 0.2, 0.18), z=0.45)  # Reyes, in black
    candle(-0.9, 3.4, 0.9, 110)
    candle(1.5, 3.3, 0.9, 110)
    figure(-0.9, -0.3, HERO, h=1.7, staff=False)
    lamp((0, -2.6, 3.6), (1.0, 0.78, 0.56), 300, radius=1.0)
    haze(0.012, (1.0, 0.78, 0.56), size=40)
    camera(s, (0, -5.4, 2.4), (0.1, 4, 1.4), lens=28)


def folded_table(s):
    """The Inquisitor's table, one leg on a folded paper."""
    land(s, 'predawn', grass=(0.24, 0.26, 0.3), road=(0.42, 0.4, 0.44), trees=())
    stone, wood = shades((0.5, 0.48, 0.52), grain=0.35), shades((0.3, 0.2, 0.13), grain=0.4)
    for k in (-1, 1):
        box((k * 2.7, 8, 2.2), (1.1, 1.1, 4.4), stone)
        wall(k * 3.2, k * 22, 8, 0.3, 2.6, stone)
    box((0, 8, 4.7), (7, 1.2, 0.7), stone)
    ball((0, 7.5, 4.75), 0.42, mat((0.95, 0.74, 0.3), rough=0.35), scale=(1, 0.3, 1))
    for i in range(5):  # what is left of the temple
        column(-8 + i * 4, 22, 3 + (i * 7 % 4) * 1.4, stone, r=0.6)
    table(1.0, 3.4, 2.4, 1.0, wood)
    box((-0.05, 3.05, 0.03), (0.3, 0.3, 0.07), [mat((0.96, 0.93, 0.82))], bevel=0)
    box((0.9, 3.3, 0.88), (0.7, 0.5, 0.06), [mat((0.95, 0.92, 0.82))], rot=(0, 0, 0.1), bevel=0)
    cone((1.7, 3.3, 0.95), 0.09, 0.06, 0.2, mat((0.06, 0.05, 0.07)), verts=10)
    seated(1.0, 4.3, (0.42, 0.43, 0.48), h=1.8, hair=(0.62, 0.62, 0.64), z=0.45)
    ball((0.68, 3.85, 1.08), 0.09, mat((0.08, 0.06, 0.07)))  # one glove, on the left
    person(3.2, 4.4, (0.3, 0.18, 0.18), h=1.8, tool=2.3)
    box((-0.9, 1.9, 0.5), (1.3, 0.45, 0.1), wood)
    for x in (-1.4, -0.4):
        box((x, 1.9, 0.24), (0.1, 0.4, 0.48), wood)
    figure(-0.9, 0.6, HERO, h=1.75)
    lantern(1.95, 3.6, 0.95, watts=160)
    haze(0.012, (0.7, 0.74, 0.95), size=260)
    camera(s, (0.2, -5.6, 1.9), (0.3, 4, 1.8), lens=30)


def sea_road(s):
    """A mile of fitted stone across the sea floor, to a rock with forty houses."""
    countryside(s, 'day')
    water(-20, 400, (0.24, 0.46, 0.56), level=0.02, width=400)
    ground(shades((0.52, 0.46, 0.38), n=1, grain=0.35), size=26, bumps=0.1)
    b = Bits('causeway', 1)
    for y in range(46):
        w = 3.6 - y * 0.02
        for i in range(4):
            c = 0.46 + 0.14 * b.r.random()
            b.block((-w / 2 + (i + 0.5) * w / 4 + math.sin(y * 0.12) * 0.7, -4 + y * 1.0, 0.3), (w / 4 - 0.05, 0.94, 0.36), (c, c * 0.97, c * 0.94))
        for k in (-1, 1):
            b.block((k * (w / 2 + 0.3) + math.sin(y * 0.12) * 0.7, -4 + y, 0.2), (0.7, 0.8, 0.25), (0.22, 0.32 + 0.1 * b.r.random(), 0.14))
    b.done()
    wood = shades((0.4, 0.3, 0.2), grain=0.4)
    for i in range(9):
        box((-2.4 + math.sin(i * 0.5) * 0.7, 1 + i * 4.4, 1.2), (0.1, 0.1, 2.3), wood, rot=(0, 0.08, 0), bevel=0)
    rock = shades((0.36, 0.35, 0.37), grain=0.4)
    for x, y, r in ((0, 50, 10), (-8, 52, 7), (9, 53, 8), (2, 56, 11)):
        ball((x, y, -1), r, rock[0], scale=(1.1, 0.8, 0.62))
    pal = [(0.86, 0.82, 0.74), (0.66, 0.74, 0.78), (0.82, 0.68, 0.5)]
    for i in range(19):  # built close, the way sheep stand in rain
        x = -11 + (i % 7) * 3.5
        hut(x, 42 + (i // 7) * 4, 2.2 + (i // 7) * 2.1 - abs(x) * 0.12, 3, 3, 2.2, shades(pal[i % 3], n=1), shades((0.3, 0.24, 0.26)), lit=i % 4 == 0)
    tower(3.5, 48, 1.8, 13, shades((0.7, 0.68, 0.66), grain=0.3), lit=True)
    person(1.0, 9, random.choice(DRAB), h=1.1)
    for x, y in ((-7, 10), (7.5, 14), (-9, 20)):
        ball((x, y, 0.5), 1.1, wood[0], scale=(2.2, 0.8, 0.6))
    figure(0.3, -0.7, HERO, h=1.75)
    disk((50, 250, 80), 8, (1, 0.98, 0.9), 7)
    for i in range(5):
        cloud(-80 + i * 42, 210, 76 + (i % 2) * 20, 13, (1, 1, 1), emit=0.8)
    haze(0.004, (0.85, 0.94, 1.0), size=260)
    camera(s, (0, -8, 2.9), (0.2, 8, 2.9), lens=30)


def roll_room(s):
    """Nine hundred years of paper, a stick of beeswax, and a mended glove."""
    stone, wood = shades((0.32, 0.29, 0.32), grain=0.35), shades((0.3, 0.19, 0.11), grain=0.4)
    room(s, 10, 9, 4.6, stone[:1], shades((0.26, 0.2, 0.17), n=1, grain=0.4), y0=-9)
    b = Bits('rolls', 6)
    for k in (-1, 1):
        for y in range(6):
            for z in range(6):
                for t in range(4):
                    if b.r.random() < 0.88:
                        c = b.r.choice(((0.82, 0.74, 0.56), (0.7, 0.6, 0.42), (0.88, 0.82, 0.68), (0.5, 0.18, 0.14)))
                        b.block((k * 4.3, 1.0 + y * 1.35 + t * 0.29, 0.45 + z * 0.68), (0.9, 0.24, 0.26), c)
    for x in range(12):
        for z in range(6):
            for t in range(2):
                if b.r.random() < 0.9:
                    c = b.r.choice(((0.82, 0.74, 0.56), (0.7, 0.6, 0.42), (0.88, 0.82, 0.68)))
                    b.block((-3.6 + x * 0.62 + t * 0.28, 8.5, 0.45 + z * 0.68), (0.25, 0.8, 0.26), c)
    b.done()
    for z in range(7):
        box((0, 8.6, 0.14 + z * 0.68), (8, 0.9, 0.07), wood, bevel=0)
        for k in (-1, 1):
            box((k * 4.3, 4.7, 0.14 + z * 0.68), (0.95, 8.4, 0.07), wood, bevel=0)
    table(0.4, 3.6, 2.8, 1.1, wood)
    for k in (-1, 1):  # white kid, darned at every finger
        box((0.95 + k * 0.17, 3.35, 0.88), (0.2, 0.32, 0.06), [mat((0.97, 0.96, 0.92), emit=0.2)], rot=(0, 0, k * 0.15))
        for f in range(4):
            box((0.88 + k * 0.17 + f * 0.05, 3.12, 0.88), (0.035, 0.16, 0.05), [mat((0.97, 0.96, 0.92), emit=0.2)], bevel=0)
    seated(-0.5, 4.5, (0.5, 0.12, 0.16), h=1.75, hair=(0.86, 0.86, 0.86), z=0.45)
    box((-0.5, 4.0, 1.15), (3.4, 0.09, 0.09), [mat((0.72, 0.5, 0.2), rough=0.35)], rot=(0, 0.06, 0), bevel=0)  # the staff
    ball((1.25, 4.0, 1.05), 0.14, mat((0.95, 0.76, 0.3), rough=0.3))
    candle(1.7, 3.6, 0.84, 170)
    candle(-0.8, 3.4, 0.84, 120)
    lantern(-2.6, 6.4, 2.6, watts=200)
    box((2.9, 5.6, 1.6), (0.1, 0.1, 3.4), wood, rot=(0.25, 0, 0), bevel=0)
    figure(-1.5, 0.0, HERO, h=1.7, staff=False)
    lamp((0, -2.6, 3.4), (1.0, 0.78, 0.52), 220, radius=0.8)
    haze(0.016, (1.0, 0.8, 0.56), size=40)
    camera(s, (0, -5.6, 2.1), (0, 4, 1.7), lens=28)


def under_gallery(s):
    """A foot of oak across Lady Marrow, and her daughter's hands under it."""
    stone, wood = shades((0.44, 0.4, 0.46), grain=0.35), shades((0.32, 0.2, 0.12), grain=0.4)
    room(s, 14, 9, 7, stone[:1], shades((0.36, 0.33, 0.36), n=1, grain=0.35), y0=-9)
    for x in (-5.4, 5.4):
        for y in (3.5, 7.5):
            column(x, y, 6.6, stone, r=0.45)
    for x in (-3.4, 3.4):  # tall windows, one broken
        box((x, 8.9, 4.2), (1.4, 0.1, 3.2), [mat((0.7, 0.8, 1.0), emit=1.5)], bevel=0)
    box((0.2, 3.5, 1.65), (7.6, 0.5, 0.5), wood, rot=(0, 0.4, 0))  # the main beam
    box((-3.3, 3.5, 4.2), (0.1, 0.12, 2.6), [mat((0.1, 0.1, 0.12))], bevel=0)  # one iron strap
    for i in range(8):  # the rest of it, sagging
        box((-4.6 + i * 0.85, 5.6 + (i % 2) * 0.3, 4.3 - i * 0.36 + random.uniform(-0.2, 0.2)), (0.75, 2.4, 0.14), wood, rot=(random.uniform(-0.2, 0.2), 0.45, random.uniform(-0.2, 0.2)))
    for i in range(20):
        box((random.uniform(-3, 5), random.uniform(1.8, 6), 0.1), (random.uniform(0.3, 1.2), 0.14, 0.12), wood, rot=(0, 0, random.uniform(0, 3)))
    red = mat((0.46, 0.08, 0.14))
    box((2.5, 3.3, 0.3), (2.1, 0.75, 0.42), [red], bevel=0.16)  # Lady Marrow
    ball((3.75, 3.2, 0.4), 0.17, mat(SKINS[2]))
    ball((3.88, 3.3, 0.45), 0.18, mat((0.6, 0.6, 0.62)))
    person(0.9, 3.0, (0.42, 0.12, 0.26), h=1.65, hair=(0.2, 0.08, 0.06), skirt=True)
    stroke('lift', [(1.05, 2.75, 1.2, 0.07), (1.5, 2.95, 1.15, 0.06)], SKINS[2])
    figure(-1.6, 0.3, HERO, h=1.75, staff=False)
    for x, y in ((-3.9, 7.4), (-2.9, 7.8), (4.4, 7.2)):  # the fight goes on behind
        person(x, y, random.choice([(0.2, 0.3, 0.56), (0.5, 0.12, 0.16)]), h=1.7, tool=1.9)
    lamp((1.6, 0.6, 4.4), (1.0, 0.86, 0.7), 420, radius=0.8)
    lamp((-3, -2.6, 4.4), (0.75, 0.8, 1.0), 260, radius=1.0)
    haze(0.022, (0.9, 0.86, 0.88), size=50)
    camera(s, (0, -6.6, 2.3), (0.3, 4, 1.9), lens=28)


def doors_yard(s):
    """The dead on the Hall's own doors, and a strip of felt on each."""
    countryside(s, 'grey')
    ground(shades((0.38, 0.37, 0.41), n=1, grain=0.4), size=40, bumps=0.05)
    stone, wood = shades((0.44, 0.42, 0.47), grain=0.35), shades((0.3, 0.2, 0.13), grain=0.4)
    box((0, 17, 4), (19, 3, 8), stone, bevel=0)
    for x in (-6, -2.6, 2.6, 6):
        box((x, 15.4, 4.6), (1.2, 0.2, 2.6), [mat((0.14, 0.15, 0.22))], bevel=0)
    box((0, 15.4, 1.9), (2.8, 0.2, 3.8), [mat((0.02, 0.02, 0.03))], bevel=0)  # and no doors in it
    for x in (-9.5, 9.5):
        tower(x, 16, 1.7, 11, stone, lit=False, roof=shades((0.2, 0.2, 0.27)))
    for r in range(3):
        for i in range(7):
            x, y = -5.1 + i * 1.7, 3.6 + r * 2.5
            box((x, y, 0.22), (1.1, 2.0, 0.14), wood, bevel=0.03)
            for k in (-0.6, 0.6):
                box((x, y + k, 0.31), (1.1, 0.1, 0.05), [mat((0.14, 0.13, 0.15))], bevel=0)
            box((x, y, 0.44), (0.62, 1.7, 0.26), [mat((0.74, 0.73, 0.76))], bevel=0.12)
            box((x, y + 0.3, 0.6), (0.5, 0.18, 0.05), [mat((0.05, 0.05, 0.07))], bevel=0)
    person(-1.7, 5.0, (0.45, 0.2, 0.16), h=1.55, hair=(0.75, 0.74, 0.72), skirt=True)  # Nan Pellow
    person(2.6, 7.4, (0.26, 0.28, 0.38), h=1.7)
    box((2.45, 7.05, 1.15), (0.4, 0.05, 0.5), [mat((0.2, 0.22, 0.26))], bevel=0)
    box((6.6, 2.8, 0.7), (0.24, 0.24, 1.4), wood)  # the pump
    box((6.35, 2.6, 1.2), (0.6, 0.08, 0.08), wood, rot=(0, 0.4, 0), bevel=0)
    box((6.4, 2.3, 0.2), (1.0, 0.6, 0.4), stone)
    figure(3.0, -0.4, HERO, h=1.75)
    for i in range(6):
        cloud(-90 + i * 38, 205, 74 + (i % 2) * 18, 14, (0.52, 0.52, 0.58))
    haze(0.009, (0.8, 0.83, 0.92), size=260)
    camera(s, (0, -7.2, 3.4), (0, 6, 1.9), lens=28)


def first_bread(s):
    """The Capital goes back to work, by a bell that rings."""
    countryside(s, 'gold')
    ground(shades((0.5, 0.44, 0.4), n=1, grain=0.4), size=40, bumps=0.05)
    wood = shades((0.36, 0.23, 0.13), grain=0.4)
    tint = [(0.74, 0.62, 0.46), (0.66, 0.5, 0.42), (0.6, 0.62, 0.62), (0.76, 0.68, 0.54)]
    for k in (-1, 1):
        for i in range(5):
            house(k * (7.4 + (i % 2) * 0.5), 5 + i * 5.4, 4.6, 5, 4.2 + (i * 5 % 3), shades(tint[(i + (k > 0)) % 4], grain=0.3), shades((0.44, 0.22, 0.16)), lit=i % 2 == 0)
    tower(0, 34, 2.4, 17, shades((0.66, 0.6, 0.58), grain=0.3), lit=False, roof=shades((0.24, 0.3, 0.42)))
    bell_shape(0, 31.2, 12.2, 1.1, mat((0.8, 0.56, 0.2), rough=0.35))
    table(-3.4, 3.8, 2.8, 1.0, wood)
    for k in range(6):
        box((-4.7 + k * 0.52, 4.1, 2.45), (0.5, 1.9, 0.06), [mat((0.72, 0.2, 0.16) if k % 2 else (0.94, 0.9, 0.8))], rot=(0.25, 0, 0), bevel=0)
    for k in (-1, 1):
        box((-3.4 + k * 1.4, 4.5, 1.2), (0.09, 0.09, 2.4), wood, bevel=0)
    for i in range(12):
        ball((-4.5 + (i % 6) * 0.44, 3.55 + (i // 6) * 0.4, 0.95), 0.17, mat((0.84, 0.54, 0.22), grain=0.2), scale=(1.3, 1.0, 0.7))
    person(-3.4, 4.7, (0.94, 0.92, 0.86), h=1.7)
    for x, y, h in ((-1.4, 3.6, 1.65), (-0.6, 5.4, 1.1), (2.4, 5.0, 1.7), (3.1, 5.3, 1.6), (0.9, 9, 1.7), (-1.6, 11, 1.65), (1.8, 14, 1.7)):
        person(x, y, random.choice(DRAB + [(0.6, 0.24, 0.18), (0.22, 0.38, 0.52)]), h=h, skirt=random.random() < 0.4)
    wagon(3.0, 9.4, wood, None)
    dog(0.4, 2.6, d=-1)
    figure(1.6, -0.7, HERO, h=1.75)
    disk((-10, 250, 44), 10, (1, 0.86, 0.55), 8)
    haze(0.006, (1.0, 0.82, 0.6), size=260)
    camera(s, (0, -7.6, 2.5), (0, 8, 3.1), lens=28)


def tool_row(s):
    """An old man's tools along the blanket, in the order he was given them."""
    wood = shades((0.34, 0.23, 0.14), grain=0.4)
    room(s, 9, 6, 3.8, shades((0.36, 0.28, 0.21), n=1, grain=0.4), shades((0.3, 0.22, 0.14), n=1, grain=0.4), y0=-8)
    beams(9, 3.8, wood, range(-6, 6, 2))
    window(-2.4, 5.8, 2.0, 1.2, 1.1, glow=0.3)
    straw = shades((0.66, 0.52, 0.26))
    box((0.3, 3.4, 0.3), (4.4, 1.7, 0.5), straw, bevel=0.14)
    box((0.5, 3.2, 0.62), (4.0, 1.5, 0.2), [mat((0.4, 0.26, 0.24), grain=0.3)], bevel=0.08)
    seated(-1.3, 3.9, (0.72, 0.68, 0.6), h=1.75, hair=(0.86, 0.86, 0.86), z=0.75)
    box((-2.5, 3.3, 0.85), (0.8, 0.5, 0.5), wood)  # the chest, no bigger than a crock
    box((-2.5, 3.3, 1.18), (0.5, 0.07, 0.12), [mat((0.06, 0.05, 0.05))])
    iron, ash = mat((0.66, 0.68, 0.74), rough=0.3), mat((0.72, 0.5, 0.28), grain=0.3)
    box((-0.35, 2.75, 0.78), (0.44, 0.07, 0.06), [iron], bevel=0)  # spokeshave
    for k in (-1, 1):
        box((-0.35 + k * 0.3, 2.75, 0.78), (0.2, 0.08, 0.08), [ash])
    box((0.55, 2.78, 0.78), (0.6, 0.1, 0.05), [iron], bevel=0)  # draw-knife
    for k in (-1, 1):
        box((0.55 + k * 0.32, 2.62, 0.79), (0.08, 0.36, 0.08), [ash])
    box((1.25, 2.72, 0.79), (0.42, 0.2, 0.1), [mat((0.5, 0.52, 0.54))])  # whetstone
    cone((1.85, 2.72, 0.85), 0.15, 0.17, 0.34, ash, rot=(math.pi / 2, 0, 0.3), verts=10)  # mallet
    box((1.95, 2.45, 0.8), (0.07, 0.6, 0.07), [ash], rot=(0, 0, 0.3), bevel=0)
    wheel(3.3, 4.9, 0.95, 0.9, wood[0])
    lantern(2.6, 3.4, 0.95, watts=110)
    candle(-3.0, 2.3, 0.05, 60)
    figure(2.9, 0.4, HERO, h=1.6, staff=False)
    lamp((0.4, 1.4, 2.7), (1.0, 0.8, 0.58), 260, radius=0.5)
    haze(0.014, (1.0, 0.76, 0.52), size=40)
    camera(s, (0, -4.6, 2.2), (0, 4, 1.05), lens=30)


def carts_in(s):
    """The north gate, and a queue of carts coming the wrong way."""
    land(s, 'grey', grass=(0.3, 0.3, 0.2), road=(0.42, 0.37, 0.32), leaf=(0.4, 0.26, 0.12), trees=((-14, 16, 7), (15, 22, 7.5)))
    stone, wood = shades((0.52, 0.48, 0.46), grain=0.35), shades((0.34, 0.24, 0.15), grain=0.4)
    for k in (-1, 1):
        tower(k * 4.0, 26, 1.8, 8, stone, lit=True, flag=(0.92, 0.72, 0.25))
        wall(k * 5.5, k * 40, 27, 0.4, 5, stone)
    box((0, 26, 6.4), (7, 1.4, 1.4), stone)
    for i in range(3):
        y, x = 5.0 + i * 6.2, 1.5 - i * 0.4
        wagon(x, y, wood, None)
        for k in range(4):  # lying down
            box((x - 0.6 + k * 0.4, y + 0.1, 1.42), (0.34, 1.5, 0.26), [mat((0.24, 0.32, 0.5) if k % 2 else (0.5, 0.47, 0.42))], bevel=0.1)
            ball((x - 0.6 + k * 0.4, y - 0.75, 1.5), 0.13, mat(random.choice(SKINS)))
        horse(x - 3.0, y + 0.4, random.choice([(0.4, 0.26, 0.17), (0.3, 0.2, 0.14), (0.55, 0.5, 0.46)]), d=-1, s=0.95)
        person(x + 2.0, y - 0.4, (0.26, 0.32, 0.46), h=1.65)
    person(-3.6, 5.2, (0.86, 0.76, 0.5), h=1.6, skirt=True)  # somebody will have to
    person(-4.4, 5.8, (0.86, 0.76, 0.5), h=1.15)
    for i in range(3):
        box((-4.0 + i * 0.3, 4.7, 0.2 + i * 0.12), (0.6, 0.4, 0.12), [mat((0.95, 0.94, 0.9))])
    figure(-1.2, -0.8, HERO, h=1.75)
    for i in range(6):
        cloud(-90 + i * 38, 205, 72 + (i % 2) * 18, 14, (0.56, 0.55, 0.57))
    haze(0.009, (0.85, 0.85, 0.88), size=260)
    camera(s, (0, -8, 2.7), (0, 8, 2.4), lens=29)


def new_timber(s):
    """The gate with new wood in it, pale as a loaf, and wagons going through."""
    land(s, 'gold', grass=(0.36, 0.38, 0.16), road=(0.54, 0.43, 0.3), trees=((-15, 14, 7.5), (17, 18, 7)))
    stone, wood, pale = shades((0.56, 0.5, 0.44), grain=0.35), shades((0.36, 0.24, 0.14), grain=0.4), shades((0.92, 0.76, 0.5), grain=0.2)
    for k in (-1, 1):
        tower(k * 4.2, 17, 1.8, 8.5, stone, lit=True, flag=(0.2, 0.32, 0.64))
        wall(k * 5.8, k * 34, 18, 0.4, 5.4, stone)
        box((k * 2.4, 15.6, 2.0), (0.3, 2.0, 4.0), pale, rot=(0, 0, k * 0.5))
    box((0, 17, 6.6), (7, 1.5, 1.3), stone)
    box((-2.55, 15.2, 2.2), (0.5, 0.5, 4.4), pale)  # the post they had to replace
    for i in range(3):
        wagon(1.5 - i * 0.2, 7.0 + i * 5.2, wood, shades((0.8, 0.72, 0.56)))
    horse(-2.6, 5.6, (0.24, 0.15, 0.1), d=-1)  # the crown messenger
    person(-2.6, 5.6, (0.22, 0.34, 0.66), h=1.5, z=1.35)
    hut(9.5, 10, 0, 4.6, 4, 2.8, shades((0.66, 0.54, 0.38), grain=0.3), shades(THATCH), lit=True)
    for i in range(5):  # smoke: somebody has kept it in
        blob((9.8 + i * 0.35, 10.4, 5.0 + i * 0.8), 0.4 + i * 0.14, [mat((0.86, 0.84, 0.84))])
    for x, y in ((3.6, 6.4), (4.3, 8.0), (-1.2, 13.4)):
        person(x, y, random.choice(DRAB), h=1.65)
    figure(0.2, -0.9, HERO, h=1.75)
    disk((-34, 250, 42), 10, (1, 0.86, 0.55), 8)
    haze(0.005, (1.0, 0.86, 0.65), size=260)
    camera(s, (0, -8.4, 2.7), (0, 8, 2.8), lens=29)


def wheels_at_dawn(s):
    """Wheels, curses, bread, and the road being itself again."""
    land(s, 'red', grass=(0.3, 0.28, 0.2), road=(0.5, 0.38, 0.32), trees=((-13, 12, 7), (13, 20, 6.5)))
    wood, canvas = shades((0.34, 0.23, 0.14), grain=0.4), shades((0.86, 0.72, 0.52))
    for i in range(6):
        y = 6 + i * 6.4
        wagon(1.0 + math.sin(i * 0.8) * 1.2, y, wood, canvas)
        person(-1.1 + math.sin(i * 0.8) * 1.2, y - 0.6, random.choice(DRAB), h=1.65)
    fire(-4.6, 4.6, 0.26, 200)
    person(-5.4, 5.0, (0.6, 0.28, 0.2), h=1.55, skirt=True)
    ball((-4.6, 4.5, 0.75), 0.24, mat((0.1, 0.1, 0.11), rough=0.4))
    dog(-3.4, 3.8, d=-1)
    figure(-0.7, -0.8, HERO, h=1.75)
    disk((4, 250, 22), 13, (1.0, 0.62, 0.34), 9)
    for i in range(5):
        cloud(-80 + i * 40, 210, 52 + (i % 2) * 20, 11, (1.0, 0.6, 0.46), emit=1.0)
    haze(0.006, (1.0, 0.68, 0.52), size=260)
    camera(s, (0, -8, 2.5), (0, 8, 2.4), lens=30)


def courier_hedge(s):
    """The first hedge in days, and a courier who looks at your boots."""
    land(s, 'day', grass=(0.34, 0.48, 0.2), road=(0.56, 0.46, 0.33), trees=((-12, 12, 6.5), (14, 16, 7.5), (-20, 26, 7)))
    b = Bits('hedge', 2)
    for k in (-1, 1):
        for i in range(620):
            y = b.r.uniform(2, 44)
            g = 0.7 + 0.5 * b.r.random()
            c = (0.2 * g, 0.38 * g, 0.12 * g) if b.r.random() > 0.05 else (0.8, 0.16, 0.12)
            b.block((k * (4.6 + b.r.uniform(-0.5, 0.5) + y * 0.02), y, b.r.uniform(0.15, 1.5)), (0.42, 0.42, 0.34), c, rot=(0, 0, b.r.random() * 3))
    b.done()
    horse(1.3, 5.2, (0.46, 0.28, 0.16), d=-1)
    person(1.3, 5.2, (0.62, 0.2, 0.18), h=1.5, z=1.35)
    box((1.8, 4.8, 1.2), (0.6, 0.24, 0.5), [mat((0.42, 0.27, 0.15))], bevel=0.08)
    box((1.8, 4.66, 1.34), (0.34, 0.04, 0.22), [mat((0.97, 0.94, 0.84))], bevel=0)
    for i in range(6):
        sheep(-9 - (i % 3) * 1.6, 10 + (i // 3) * 2.2, shades((0.92, 0.9, 0.86)), s=0.9)
    figure(-0.9, -0.5, HERO, h=1.75)
    disk((-46, 250, 86), 8, (1, 0.98, 0.9), 7)
    for i in range(5):
        cloud(-80 + i * 42, 210, 74 + (i % 2) * 20, 13, (1, 1, 1), emit=0.8)
    haze(0.004, (0.88, 0.94, 1.0), size=260)
    camera(s, (0, -7.2, 2.3), (0, 6, 2.1), lens=30)


def twists_off(s):
    """Morning, and every door on the causeway being knocked at and opened."""
    countryside(s, 'gold')
    ground(shades((0.48, 0.42, 0.34), n=1, grain=0.4), size=30, bumps=0.06)
    water(26, 400, (0.4, 0.5, 0.5), level=0.05, width=400)
    wood = shades((0.34, 0.22, 0.13), grain=0.4)
    cols = [(0.78, 0.68, 0.5), (0.66, 0.56, 0.42), (0.74, 0.7, 0.6)]
    dc = [(0.5, 0.2, 0.14), (0.24, 0.4, 0.46), (0.46, 0.36, 0.16), (0.3, 0.4, 0.22)]
    for i in range(4):
        x = -8.1 + i * 5.4
        box((x, 8, 1.7), (4.6, 4, 3.4), shades(cols[i % 3], grain=0.3), bevel=0)
        for t in (-1, 1):
            box((x, 8 + t * 1.2, 4.1), (5.0, 3.0, 0.3), shades(THATCH, grain=0.4), rot=(-t * 0.7, 0, 0))
        box((x, 5.94, 1.1), (1.1, 0.14, 2.2), [mat((0.05, 0.04, 0.05))], bevel=0)
        box((x - 0.5, 5.5, 1.1), (0.12, 1.0, 2.1), [mat(dc[i], grain=0.3)], rot=(0, 0, -0.3))
        box((x + 1.4, 5.95, 1.8), (0.8, 0.12, 0.7), [mat((1.0, 0.86, 0.6), emit=0.7)], bevel=0)
        person(x + 0.15, 5.4, DRAB[(i * 2) % 5], h=1.6, skirt=i % 2 == 0)
        person(x + 0.9, 4.4, [(0.62, 0.3, 0.2), (0.26, 0.4, 0.5)][i % 2], h=(1.3, 1.65)[i % 2])
        if i % 2:  # the last of the black, in a hand
            box((x + 0.62, 4.15, 0.75), (0.09, 0.05, 0.5), [mat((0.02, 0.02, 0.03))], rot=(0, 0.2, 0), bevel=0)
    b = Bits('off', 1)
    for i in range(11):
        b.block((b.r.uniform(-6, 6), b.r.uniform(1.6, 3.6), 0.05), (0.34, 0.08, 0.04), (0.03, 0.03, 0.04), rot=(0, 0, b.r.random() * 3))
    b.done()
    person(4.6, 2.4, (0.5, 0.46, 0.54), h=1.7, hair=(0.42, 0.4, 0.4), skirt=True)  # the Warden, and her rope
    bpy.ops.mesh.primitive_torus_add(major_radius=0.26, minor_radius=0.06, location=(4.3, 2.1, 0.95), rotation=(1.4, 0, 0))
    bpy.context.object.data.materials.append(mat((0.78, 0.62, 0.36)))
    figure(-0.4, -0.8, HERO, h=1.75)
    disk((-30, 250, 50), 10, (1, 0.88, 0.6), 8)
    for i in range(4):
        cloud(-70 + i * 44, 210, 66 + (i % 2) * 20, 12, (1.0, 0.86, 0.72), emit=0.9)
    haze(0.005, (1.0, 0.88, 0.68), size=260)
    camera(s, (0, -7.4, 2.4), (0, 6, 2.2), lens=28)


def ring_of_things(s, night=False):
    """A box, a ring of small things, and each giver come to lift their own."""
    countryside(s, 'night' if night else 'grey')
    ground(shades((0.34, 0.33, 0.36), n=1, grain=0.4), size=40, bumps=0.05)
    stone, wood = shades((0.5, 0.48, 0.5), grain=0.35), shades((0.4, 0.27, 0.16), grain=0.4)
    for i, (x, y, h) in enumerate(((-9, 14, 5), (-4.5, 17, 7), (4, 17, 3), (8.5, 14, 6), (0, 21, 6))):
        column(x, y, h, stone, r=0.6)
    if night:
        for k in (-1, 1):
            table(k * 3.6, 5.4, 3.4, 1.0, wood)
            for i in range(4):
                seated(k * 3.6 - 1.3 + i * 0.85, 6.2, DRAB[(i + k) % 5], h=1.6, z=0.45)
            candle(k * 3.6 - 0.7, 5.0, 0.84, 50)
            candle(k * 3.6 + 0.9, 5.0, 0.84, 50)
        stars(120)
    box((0, 4.2, 0.62), (0.9, 2.1, 0.55), wood)
    for k in (-0.7, 0.7):
        box((0, 4.2 + k, 0.2), (1.3, 0.14, 0.4), wood)
    box((0.95, 4.6, 0.45), (0.12, 2.2, 0.9), wood, rot=(0, 0.35, 0))  # the lid, not down yet
    b = Bits('gifts', 3)
    pal = ((0.8, 0.2, 0.16), (0.2, 0.4, 0.7), (0.9, 0.75, 0.3), (0.85, 0.84, 0.8), (0.3, 0.55, 0.3), (0.5, 0.3, 0.16))
    for i in range(26):
        a = i / 26 * math.tau
        b.block((math.cos(a) * 2.5, 4.2 + math.sin(a) * 1.9, 0.09), (0.12 + 0.1 * b.r.random(), 0.12, 0.12), pal[i % 6], rot=(0, 0, a))
    b.done()
    ball((-0.15, 3.0, 1.14), 0.1, mat((0.95, 0.95, 0.92)), scale=(1.8, 1.4, 0.5))  # the salt dish
    person(-0.5, 2.95, (0.3, 0.3, 0.36), h=1.6, hair=(0.6, 0.58, 0.56), skirt=True)  # Ansa Pell
    if not night:
        for i in range(11):
            a = math.pi * (0.04 + i * 0.092)
            person(math.cos(a) * 4.3, 4.6 + math.sin(a) * 2.6, DRAB[i % 5] if i % 4 else (0.6, 0.24, 0.2), h=1.5 + (i % 3) * 0.12, skirt=i % 2 == 0)
        person(2.5, 2.7, (0.24, 0.42, 0.6), h=1.15, skirt=True)  # the dyer's girl
    else:
        lantern(0.75, 2.7, 1.0, watts=90)
    person(-4.4, 3.2, (0.42, 0.32, 0.22), h=1.8)  # Bellik, and his broom
    box((-4.0, 3.0, 0.9), (0.06, 0.06, 1.9), wood, rot=(0, 0.1, 0), bevel=0)
    cone((-3.92, 3.0, 0.14), 0.24, 0.08, 0.34, mat((0.6, 0.46, 0.24), grain=0.4), verts=9)
    figure(1.9, -0.6, HERO, h=1.75)
    haze(0.009, (0.55, 0.6, 0.9) if night else (0.8, 0.82, 0.9), size=260)
    camera(s, (0, -7.0, 2.7), (0, 5, 1.6), lens=29)


def only_wood_and_iron(s):
    """The door is only wood and iron. They sit down where they are."""
    countryside(s, 'gold')
    ground(shades((0.56, 0.52, 0.5), n=1, grain=0.35), size=50, bumps=0.03)
    stone, wood = shades((0.6, 0.5, 0.52), n=1, grain=0.25), shades((0.36, 0.23, 0.13), grain=0.4)
    box((0, 19, 5), (24, 4, 10), stone, bevel=0)
    for x in (-9, -5.6, 5.6, 9):
        box((x, 16.9, 5.6), (1.3, 0.2, 3.2), [mat((0.95, 0.86, 0.66), emit=0.6)], bevel=0)
    for x in (-12.5, 12.5):
        tower(x, 18, 2.0, 14, stone, lit=False, roof=shades((0.3, 0.34, 0.46)), flag=(0.92, 0.72, 0.25))
    for i in range(5):
        box((0, 15.6 - i * 0.7, 1.5 - i * 0.3), (9 + i * 0.9, 0.8, 0.32), stone, bevel=0)
    for k in (-1, 1):
        box((k * 1.25, 16.8, 4.0), (2.4, 0.3, 4.8), wood)
        for z in (2.6, 5.4):
            box((k * 1.25, 16.6, z), (2.3, 0.1, 0.22), [mat((0.14, 0.13, 0.15))], bevel=0)
    for k in (-1, 1):
        box((k * 2.8, 16.7, 4.2), (0.6, 0.6, 5.4), stone)
    box((0, 16.7, 6.8), (6.4, 0.7, 0.6), stone)
    dark = (0.1, 0.1, 0.14)
    for i in range(34):  # an hour ago they were the enemy
        k = -1 if i % 2 else 1
        x, y = k * (1.9 + (i // 2 % 5) * 1.35 + (i % 3) * 0.2), 4.4 + (i // 10) * 2.1
        seated(x, y, dark if i % 5 < 3 else DRAB[i % 5], h=1.6, z=0.0, hair=random.choice([(0.5, 0.36, 0.2), (0.2, 0.14, 0.1), (0.7, 0.55, 0.3)]))
    for x, y in ((-3.4, 3.4), (2.6, 3.2), (4.6, 5.6), (-5.2, 5.2)):  # helms, put down
        ball((x, y, 0.16), 0.2, mat((0.12, 0.12, 0.16), rough=0.35))
    for k in (-1, 1):  # lamps lit, though it is broad day
        box((k * 6.2, 8.5, 1.7), (0.12, 0.12, 3.4), [mat((0.1, 0.1, 0.12))], bevel=0)
        ball((k * 6.2, 8.5, 3.55), 0.24, mat((1.0, 0.75, 0.35), emit=7))
    person(-5.6, 8.2, (0.2, 0.24, 0.42), h=1.75, tool=3.2)
    person(0.2, 6.2, (0.6, 0.3, 0.2), h=1.65, skirt=True)  # somebody shares out bread
    ball((0.45, 5.9, 1.05), 0.2, mat((0.84, 0.56, 0.26)), scale=(1.5, 0.9, 0.7))
    figure(-0.8, -0.4, HERO, h=1.75)
    disk((-30, 250, 60), 10, (1, 0.9, 0.62), 8)
    for i in range(4):
        cloud(-70 + i * 46, 210, 74 + (i % 2) * 18, 12, (1.0, 0.9, 0.78), emit=0.9)
    haze(0.005, (1.0, 0.88, 0.7), size=260)
    camera(s, (0, -8, 2.9), (0, 8, 3.2), lens=28)


# --- moments inside the events ---------------------------------------------

HERO = (0.1, 0.3, 0.3)
DRAB = [(0.3, 0.22, 0.14), (0.22, 0.24, 0.2), (0.34, 0.3, 0.24), (0.2, 0.18, 0.24), (0.36, 0.2, 0.14)]


def strip(x0, y0, x1, y1, w0, w1, material, z=0.37):
    """A road: a flat ribbon from one point to another."""
    mesh([(x0 - w0, y0, z), (x0 + w0, y0, z), (x1 + w1, y1, z), (x1 - w1, y1, z)], [(0, 1, 2, 3)], material)
    b = Bits('road', x0, y0)
    c = paint_of(material)
    for i in range(46):  # ruts, and stones worked loose
        t = (i + 0.5) / 46
        cx, w, y = x0 + (x1 - x0) * t, w0 + (w1 - w0) * t, y0 + (y1 - y0) * t
        for k in (-0.42, 0.42):
            b.block((cx + k * w, y, z + 0.006), (w * 0.13, abs(y1 - y0) / 46 * 1.05, 0.01), tone(c, 0.66 + 0.1 * b.r.random()),
                    rot=(0, 0, math.atan2(x0 - x1, y1 - y0)))
    for _ in range(120):
        t = b.r.random() ** 1.6
        cx, w, y = x0 + (x1 - x0) * t, w0 + (w1 - w0) * t, y0 + (y1 - y0) * t
        s = b.r.uniform(0.05, 0.15)
        b.block((cx + b.r.uniform(-1, 1) * w, y, z + 0.02), (s * 1.6, s, s * 0.6), tone(c, b.r.choice((0.6, 0.8, 1.3, 1.5))))
    b.done()


def waystone(s):
    """The old marker where the Salt Road splits; the burnt shrine on its hill."""
    countryside(s, 'gold')
    bark, leaf = shades(BARK, grain=0.4), shades((0.08, 0.3, 0.07), n=8, spread=0.45)
    stone = shades(STONE, grain=0.4)
    meadow(area=(-30, 30, -13, 40), n=16000)
    dirt = mat((0.36, 0.27, 0.17), rough=0.5, grain=0.3)
    strip(0, -14, 0, 0, 1.3, 1.1, dirt)
    strip(0, 0, 26, 40, 1.1, 0.8, dirt)
    strip(0, 0, -11, 22, 0.6, 0.4, dirt)
    box((0.2, 1.2, 1.0), (0.8, 0.5, 2.0), stone, rot=(0.04, 0.05, 0.1), bevel=0.16)
    rocks((-2, 2, 0.5, 2), 6, 0.3, stone)
    hill = blob((-17, 34, 0), 15, shades((0.1, 0.2, 0.07), n=1, grain=0.3), squash=0.55)
    hill.scale.x = 1.5
    char = shades((0.03, 0.03, 0.035))
    for x, h in ((-21, 3.4), (-18.6, 4.4), (-16, 2.2), (-13.8, 3.8), (-12, 1.4)):
        box((x, 33, 8.2 + h / 2), (0.8, 0.8, h), char)
    for x, y, w in ((18, 30, 5), (24, 34, 4.4), (13, 36, 4)):
        house(x, y, w, 4, 2.4, shades((0.6, 0.52, 0.4), grain=0.2), shades((0.5, 0.38, 0.16), grain=0.3))
    for x, y, h in ((7, 8, 8), (-27, 9, 7), (12, 16, 8), (-30, 22, 8), (22, 10, 7)):
        tree(x, y, h, bark, leaf)
    figure(-1.2, -3.5, HERO)
    disk((55, 250, 50), 10, (1.0, 0.92, 0.7), 8)
    for i in range(4):
        cloud(-70 + i * 46, 220, 78 + (i % 2) * 20, 10, (1, 0.95, 0.88), emit=0.7)
    haze(0.008, (1.0, 0.93, 0.8), size=260)  # the road steaming after rain
    camera(s, (0, -14, 2.6), (-1, 6, 3.6), lens=30)


def smithy_camp(s):
    """Hendrik's fire under the awning of a shuttered smithy, in the rain."""
    countryside(s, 'rain_dusk')
    stone, wood = shades((0.2, 0.2, 0.23), grain=0.35), shades((0.17, 0.12, 0.08), grain=0.4)
    slate = shades((0.09, 0.09, 0.12))
    meadow((0.07, 0.11, 0.08), area=(-30, 30, -13, 30), n=9000)
    strip(-40, -3.5, 40, -3.5, 2.2, 2.2, mat((0.05, 0.045, 0.05), rough=0.15, grain=0.4))
    house(2, 6.5, 9, 5, 3.2, stone, slate, lit=False)
    mesh([(-3, 4, 2.9), (7, 4, 2.9), (7, 0.6, 2.3), (-3, 0.6, 2.3)], [(0, 1, 2, 3)], mat((0.3, 0.25, 0.18)))
    for x in (-2.8, 2, 6.8):
        box((x, 0.7, 1.15), (0.16, 0.16, 2.3), wood)
    fire(0.6, 2.2, 0.3, 160)
    person(-0.9, 2.5, (0.3, 0.2, 0.12), h=1.2, hair=(0.7, 0.7, 0.7))
    wagon(4.6, 1.9, wood, shades((0.5, 0.45, 0.34)))
    box((-5.2, 3.6, 0.6), (1.1, 0.7, 0.8), shades((0.08, 0.08, 0.09)))  # the cold anvil block
    for x, y in ((-12, 9), (-18, 14), (14, 12), (20, 8), (-7, 16), (9, 18)):
        pine(x, y, 9, shades((0.04, 0.03, 0.04)), shades((0.03, 0.07, 0.07), spread=0.3))
    figure(-3.6, -3.6, HERO)
    for i in range(5):
        cloud(-80 + i * 40, 200, 70 + (i % 2) * 18, 13, (0.16, 0.16, 0.22))
    haze(0.009, (0.55, 0.6, 0.8), size=260)
    camera(s, (0, -14, 2.2), (1, 4, 2.6), lens=30)


def granary(s):
    """The empty granary and the quiet line outside it."""
    countryside(s, 'grey')
    wood, thatch = shades((0.26, 0.18, 0.11), grain=0.4), shades((0.42, 0.34, 0.16), grain=0.3)
    bark = shades((0.1, 0.08, 0.07), grain=0.4)
    ground(shades((0.3, 0.26, 0.13), n=1, grain=0.4))
    blades((-30, 30, -13, 30), 8000, 0.3, shades((0.42, 0.36, 0.14), n=4, spread=0.3))
    house(3, 9, 11, 7, 4.6, wood, thatch, lit=False, chimney=False)
    box((3, 5.4, 1.9), (3.6, 0.3, 3.8), [mat((0.01, 0.008, 0.006))], bevel=0)
    for sx in (-1, 1):
        box((3 + sx * 2.6, 4.6, 1.9), (0.12, 1.7, 3.8), wood, rot=(0, 0, sx * 0.5))
    for i in range(11):  # the line
        t = i / 10
        person(-11 + t * 12.6 + random.uniform(-0.2, 0.2), -1.5 + t * 5.6 + math.sin(i * 1.3) * 0.5,
               random.choice(DRAB), h=random.uniform(1.25, 1.75),
               hair=random.choice(((0.12, 0.08, 0.05), (0.5, 0.48, 0.45), (0.3, 0.16, 0.07))))
    for x, y in ((6.3, 4.2), (7, 4.5), (-0.6, 4.4)):  # sacks, mostly empty
        blob((x, y, 0.4), 0.4, shades((0.55, 0.48, 0.34)), squash=0.5)
    for x, y in ((-12, 9), (16, 7), (-18, 16), (22, 16)):
        bare_tree(x, y, 5, bark)
    for x in range(-14, -4, 2):
        box((x, 5, 0.75), (0.14, 0.14, 1.3), bark, rot=(random.uniform(-0.1, 0.1), 0, 0))
    box((-9.5, 5, 0.95), (9.4, 0.08, 0.12), bark)
    figure(6.2, -3.4, HERO)
    for i in range(5):
        cloud(-80 + i * 40, 200, 75 + (i % 2) * 18, 13, (0.55, 0.55, 0.53))
    haze(0.007, (0.85, 0.83, 0.75), size=260)
    camera(s, (0, -14, 2.5), (1, 4, 3.0), lens=30)


def barricade(s):
    """Wagons chained across the Salt Road at night, and the ram coming."""
    countryside(s, 'night')
    stars(220)
    wood, cover = shades((0.2, 0.14, 0.09), grain=0.4), shades((0.45, 0.42, 0.34))
    stone = shades((0.2, 0.2, 0.25), grain=0.3)
    ground(shades((0.1, 0.1, 0.11), n=1, grain=0.4), bumps=0.1)
    strip(0, -14, 0, 60, 3.6, 3.2, mat((0.17, 0.15, 0.14), grain=0.4), z=0.12)
    for x, y, w in ((-11, 7, 6), (11.5, 9, 6), (-12, 19, 5), (12, 21, 5), (-12, 31, 5)):
        house(x, y, w, 4.5, 3, shades((0.22, 0.2, 0.22), grain=0.3), shades((0.08, 0.07, 0.1)),
              lit=random.random() < 0.6)
    for x in (-5.6, -2.8, 0, 2.8, 5.6):
        wagon(x, 2 + random.uniform(-0.3, 0.3), wood, cover)
    box((0, 1.1, 0.95), (12.6, 0.07, 0.07), [mat((0.3, 0.3, 0.32), rough=0.4)], bevel=0)  # the chain
    for x in (-6.2, -4.6, -2.4, -0.9, 3.1, 4.7, 6.4):
        figure(x, 0.1 + random.uniform(-0.4, 0.3), random.choice(DRAB), h=random.uniform(1.5, 1.8), pack=False)
    torch(-7.3, 0.5, 2.4, 500)
    torch(7.4, 0.8, 2.4, 500)
    torch(0.3, 3.2, 2.9, 300)
    box((0, 30, 1.2), (3, 6, 0.5), wood)  # the ram under its roof
    hut(0, 30, 1.6, 3.4, 6, 0.4, wood, cover, lit=False)
    cone((0, 26.4, 1.1), 0.35, 0.25, 2.6, mat((0.3, 0.3, 0.33), rough=0.4), rot=(math.pi / 2, 0, 0))
    steel = (0.12, 0.12, 0.15)
    for i in range(16):
        figure(random.uniform(-4.5, 4.5), random.uniform(27.5, 36), steel, pack=False)
    for x in (-3.8, 3.8, 0):
        torch(x, 29 + abs(x), 2.6, 700)
    tower(9, 44, 2.4, 11, stone, flag=(0.6, 0.1, 0.12))
    wall(-22, 6.4, 44, 0, 4.4, stone, bw=1.4, bh=0.7)
    wall(11.6, 24, 44, 0, 4.4, stone, bw=1.4, bh=0.7)
    figure(1.4, -3.2, HERO)
    haze(0.006, (0.6, 0.55, 0.85), size=260)
    camera(s, (0, -14, 3.8), (0, 12, 2.6), lens=30)


def march(s):
    """Nine days north with the wagons, under the peaks of the Reach."""
    countryside(s, 'grey')
    hills(150, 62, mat((0.62, 0.65, 0.72)), 5, bumps=9.0)
    wood, cover = shades((0.22, 0.16, 0.1), grain=0.4), shades((0.62, 0.58, 0.46))
    meadow((0.13, 0.17, 0.1), area=(-30, 30, -13, 30), n=10000)
    strip(-40, 2.2, 40, 2.2, 2.2, 2.2, mat((0.17, 0.13, 0.1), rough=0.25, grain=0.4))
    for i, x in enumerate((-13, -4, 5, 14)):
        wagon(x, 2.6, wood, cover)
        horse(x - 2.7, 2.6, ((0.2, 0.13, 0.08), (0.1, 0.09, 0.09), (0.4, 0.36, 0.3), (0.26, 0.15, 0.08))[i])
    for i in range(13):
        figure(random.uniform(-19, 19), 0.6 + random.uniform(-0.4, 0.4), (0.34, 0.08, 0.08),
               h=random.uniform(1.55, 1.8))
    box((-17.5, 0.9, 2.5), (0.1, 0.1, 5.0), wood)
    mesh([(-17.4, 0.9, 4.9), (-15.3, 0.9, 4.7), (-15.4, 0.9, 3.8), (-17.4, 0.9, 3.9)], [(0, 1, 2, 3)],
         mat((0.6, 0.1, 0.12)))
    person(3.4, 1.0, (0.3, 0.26, 0.18), h=1.7, hair=(0.4, 0.38, 0.35))
    for x, y in ((-18, 12), (17, 14), (-9, 20), (2, 24), (24, 22), (-26, 20)):
        pine(x, y, 8, shades(BARK), shades((0.07, 0.17, 0.1), spread=0.3))
    rocks((-20, 20, -9, -5), 12, 0.3, shades(STONE, grain=0.3))
    figure(-1, -3.2, HERO)
    for i in range(5):
        cloud(-80 + i * 40, 200, 85 + (i % 2) * 14, 13, (0.45, 0.47, 0.5))
    haze(0.007, (0.8, 0.85, 0.9), size=260)
    camera(s, (0, -14, 2.4), (0, 4, 4.4), lens=30)


def pines_burning(s):
    """The high pinewoods alight along the whole of the north."""
    countryside(s, 'red')
    ridge = hills(62, 40, mat((0.03, 0.02, 0.03)), 4, bumps=6.0)
    for i, v in enumerate(list(ridge.data.vertices)[1::2]):
        if abs(v.co.x) < 75:
            for _ in range(6):
                cone((v.co.x + random.uniform(-1, 1), 61.4, v.co.z - random.uniform(0.3, 14)),
                     random.uniform(0.2, 0.5), 0, random.uniform(0.9, 2.4),
                     mat((1.0, random.uniform(0.3, 0.6), 0.08), emit=12), verts=5)
    bark, leaf = shades((0.04, 0.03, 0.03)), shades((0.05, 0.04, 0.04), spread=0.3)
    meadow((0.09, 0.07, 0.06), area=(-30, 30, -13, 30), n=8000)
    water(32, 46, (0.5, 0.18, 0.08), level=0.42)
    for x in range(-30, 31, 4):
        pine(x + (x % 3), 22 + (x % 7), 9 + x % 3, bark, leaf)
    cloth = shades((0.5, 0.45, 0.38), grain=0.2)
    tent(-6, 4.5, cloth, r=2.8, h=3.4)
    for x, y in ((3, 7), (9.5, 3.5), (-13, 8), (14, 10)):
        tent(x, y, cloth)
    lamp((-5.6, 1.6, 1.4), (1.0, 0.7, 0.4), 250)
    ball((-5.6, 1.9, 1.5), 0.1, mat((1.0, 0.8, 0.4), emit=14))
    for x in (-1.0, -0.2):
        cone((x, -1.2, 0.2), 0.14, 0.18, 0.4, mat((0.2, 0.14, 0.08)), verts=10)  # buckets
    figure(0.8, -1.6, HERO)
    for i in range(6):
        cloud(-90 + i * 36, 205, 95 + (i % 2) * 18, 13, (0.5, 0.14, 0.08), emit=0.5)
    for i in range(5):
        cloud(-70 + i * 36, 210, 62 + (i % 2) * 8, 9, (1.0, 0.4, 0.12), emit=1.6)
    haze(0.004, (1.0, 0.45, 0.25), size=260)
    camera(s, (0, -15, 2.6), (0, 4, 5.0), lens=30)


def grave(s):
    """The burial trench at Aske farm; a wagon wheel for a headstone."""
    countryside(s, 'grey')
    bark = shades((0.12, 0.1, 0.08), grain=0.4)
    earth = shades((0.24, 0.16, 0.1), grain=0.4)
    meadow((0.14, 0.22, 0.1), area=(-30, 30, -13, 30), n=13000)
    strip(-40, -4.2, 40, -4.2, 1.2, 1.2, mat((0.3, 0.25, 0.2), rough=0.5, grain=0.3))
    for i in range(46):  # the long new seam in the turf
        blob((-14 + i * 0.62 + random.uniform(-0.2, 0.2), 2 + random.uniform(-0.4, 0.4), 0.4),
             random.uniform(0.5, 0.8), earth, squash=0.55)
    for x in (-12, -9.4, -6.6, -4.2, 4.6, 7.4, 10.2, 12.8):
        h = random.uniform(1.6, 2.6)
        box((x, 2.2, h / 2 + 0.3), (0.06, 0.06, h), bark, rot=(random.uniform(-0.1, 0.1), random.uniform(-0.1, 0.1), 0),
            bevel=0)
        if random.random() < 0.4:
            ball((x, 2.2, h + 0.35), 0.17, mat((0.35, 0.36, 0.4), rough=0.3), scale=(1, 1, 0.8))
    wheel(0.9, 1.3, 1.15, 0.8, mat((0.42, 0.34, 0.18)))
    figure(-1.0, -0.2, (0.3, 0.2, 0.14), h=1.6, pack=False, staff=False)  # Mara
    house(13, 14, 7, 5, 2.8, shades((0.4, 0.36, 0.3), grain=0.3), shades((0.3, 0.24, 0.14), grain=0.3))
    house(19, 17, 4, 4, 2.4, bark, shades((0.3, 0.24, 0.14), grain=0.3), lit=False, chimney=False)
    for x, y in ((-14, 10), (5, 14), (-22, 6)):
        bare_tree(x, y, 5.5, bark)
    tree(-7, 13, 8, bark, shades((0.2, 0.3, 0.1), n=6, spread=0.4))
    figure(-5, -3.2, HERO)
    disk((-30, 250, 45), 9, (1, 0.95, 0.85), 4)
    for i in range(5):
        cloud(-80 + i * 40, 200, 75 + (i % 2) * 16, 13, (0.5, 0.5, 0.52))
    haze(0.008, (0.82, 0.85, 0.82), size=260)
    camera(s, (0, -14, 2.4), (0, 4, 3.0), lens=30)


def vault(s):
    """The Temple's oil vault: forty sealed jars the fire never reached."""
    sky(s, (0.003, 0.003, 0.006))
    stone = shades((0.32, 0.3, 0.3), grain=0.35)
    clay = shades((0.5, 0.27, 0.14), n=4, spread=0.12, grain=0.25)
    box((0, 0, -0.1), (22, 30, 0.2), stone, bevel=0)
    box((0, 0, 5.6), (22, 30, 0.3), stone, bevel=0)
    wall(-10, 10, 7, 0, 5.5, stone, bw=1.1, bh=0.55)
    for sx in (-1, 1):
        box((sx * 9.6, 0, 2.75), (0.8, 30, 5.5), stone, bevel=0)
    for i in range(12):
        jar(-8.4 + i * 1.08, 6.0, clay)
    for i in range(7):
        jar(-8.1 + i * 1.15, 4.7, clay, h=1.55)
    for j in range(4):
        jar(-8.3, 3.3 - j * 1.25, clay)
    column(-3.4, 2.6, 4.9, stone)
    column(3.6, 2.6, 4.9, stone)
    for i in range(9):  # the stair up to the grate
        box((5.2 + i * 0.45, 5.4, (i + 1) * 0.16), (0.46, 2.4, (i + 1) * 0.32), stone, bevel=0)
    lamp((8.6, 5.0, 4.8), (0.55, 0.72, 1.0), 160, radius=0.4)
    person(-1.2, 2.2, (0.26, 0.17, 0.1), h=1.6, hair=(0.6, 0.6, 0.6))  # Sorne
    ball((-0.75, 2.0, 1.15), 0.08, mat((1.0, 0.8, 0.4), emit=8))
    lamp((0.2, 0.2, 2.6), (1.0, 0.7, 0.35), 260, radius=0.3)
    figure(1.5, -1.8, HERO)
    haze(0.02, (1.0, 0.88, 0.7), size=40)
    camera(s, (0.5, -9, 1.9), (0, 5, 2.1), lens=26)


def lowfold(s, hour, lit=True):
    """The sheep village under Skell Ridge: hip-high walls and a squat bell tower."""
    countryside(s, hour)
    dim = {'day': 1.0, 'dusk': 0.5, 'raid': 0.35}[hour]
    hills(95, 48, mat(tuple(c * dim for c in (0.36, 0.36, 0.4))), 7, bumps=7.0)
    stone = shades(tuple(c * dim for c in (0.5, 0.48, 0.44)), grain=0.3)
    slate = shades(tuple(c * dim for c in (0.2, 0.22, 0.27)), grain=0.2)
    meadow(tuple(c * dim for c in (0.16, 0.28, 0.1)), area=(-30, 30, -13, 40), n=14000, h=0.22)
    for x0, x1, y in ((-22, -2.5, 0.5), (2.5, 22, 0.5), (-22, -8, 6), (-4, 5, 6), (9, 22, 6)):
        wall(x0, x1, y, 0.2, 1.3, stone, bw=0.7, bh=0.36, depth=0.5, ruin=0.2)
    tower(0.5, 12, 2.7, 6.5, stone, lit=lit)
    for x, y, w in ((-10, 10, 5.5), (9, 10, 5), (16, 15, 4.5), (-17, 15, 4.5), (-5, 18, 4)):
        house(x, y, w, 4, 2.3, stone, slate, lit=lit)
    return shades(tuple(c * dim for c in (0.85, 0.82, 0.74)), n=3, spread=0.08)


def lowfold_day(s):
    wool = lowfold(s, 'day')
    for _ in range(16):
        sheep(random.uniform(-14, 14), random.uniform(-4, 5), wool)
    for _ in range(8):
        sheep(random.uniform(-18, 18), random.uniform(7, 16), wool)
    person(5.4, 1.4, (0.4, 0.3, 0.16), h=1.3, hair=(0.5, 0.25, 0.1), tool=1.5)  # Wren
    figure(-1.6, -3.2, HERO)
    for i in range(4):
        cloud(-70 + i * 50, 220, 96 + (i % 2) * 14, 10, (1, 1, 1), emit=0.8)
    haze(0.004, (0.9, 0.95, 1.0), size=260)
    camera(s, (0, -14, 2.6), (0, 6, 4.6), lens=30)


def night_raid(s):
    """She comes in low along the drove-way, and Lowfold burns."""
    wool = lowfold(s, 'raid')
    stars(160)
    fire(-10, 10, 1.0, 3000, z=3.4)
    fire(16, 15, 0.9, 2500, z=3.2)
    fire(-17, 15, 0.7, 1500, z=3.2)
    for x, y in ((-6, 6.4), (11, 6.5), (4, 2), (-13, 1.5)):
        fire(x, y, 0.5, 900)
    dragon(-1, 9, 8.8, 1.2, (0.75, 0.3, 0.08), yaw=0.2, emit=0.35)
    lamp((-1, 4, 3.0), (1.0, 0.5, 0.2), 1200, radius=1.0)
    for _ in range(9):
        sheep(random.uniform(-12, 12), random.uniform(-4, 4), wool)
    for x, y in ((-4.5, 2.4), (6.5, 3.0), (-8, 4)):
        figure(x, y, random.choice(DRAB), h=1.6, pack=False, staff=False)
    figure(1.8, -3.2, HERO)
    for i in range(5):
        cloud(-60 + i * 30, 70, 34 + (i % 2) * 6, 6, (0.16, 0.06, 0.05), emit=0.2)
    haze(0.006, (1.0, 0.5, 0.3), size=260)
    camera(s, (0, -15, 2.2), (0, 8, 6.6), lens=27)


def reckoning(s):
    """At dusk she lands on the Tally tower, in plain sight."""
    lowfold(s, 'dusk', lit=False)
    dragon(0.2, 12, 9.6, 1.1, (0.32, 0.12, 0.06))
    wood = shades((0.2, 0.14, 0.09), grain=0.4)
    box((-6, 2.6, 0.7), (2.2, 1.4, 0.5), wood)  # the engine
    box((-5.4, 2.9, 1.5), (0.18, 3.0, 0.18), wood, rot=(0.5, 0, -0.3))
    box((-5.2, 3.6, 2.0), (2.8, 0.12, 0.12), wood, rot=(0, 0, -0.3))
    for x, y in ((-7.6, 2.0), (-4.6, 1.6), (-6.2, 1.2)):
        figure(x, y, (0.7, 0.55, 0.14), h=1.75, pack=False)
    figure(3.4, -3.0, HERO)
    disk((-46, 250, 30), 11, (1.0, 0.6, 0.3), 9)
    for i in range(4):
        cloud(-60 + i * 48, 220, 80 + (i % 2) * 28, 10, (1.0, 0.45, 0.25), emit=1.3)
    haze(0.005, (1.0, 0.6, 0.45), size=260)
    camera(s, (0, -16, 2.2), (0.4, 10, 7.8), lens=26)


def climb(s):
    """The top folds of Skell Ridge, a day above Lowfold."""
    countryside(s, 'day')
    hills(170, 78, mat((0.82, 0.85, 0.92)), 9, bumps=8.0)
    rock = shades((0.3, 0.33, 0.33), grain=0.3)
    snow = mat((0.93, 0.95, 1.0))
    GROUND_BUMPS[0] = 0.6
    ground(rock[:1], bumps=0.6)
    blades((-20, 20, -13, 12), 3000, 0.25, shades((0.3, 0.34, 0.15), n=3))
    for x, y, h, w in ((-13, 9, 8, 4.5), (14, 12, 11, 5), (-22, 24, 18, 8), (24, 30, 20, 9), (6, 50, 20, 9),
                       (-9, 60, 30, 12)):
        crag(x, y, h, w, rock, snow)
    rocks((-12, 12, -9, 8), 40, 0.5, rock)
    for i in range(5):  # a cairn
        blob((3.6, 2, 0.5 + i * 0.34), 0.42 - i * 0.06, rock)
    figure(1.0, 5.5, (0.45, 0.3, 0.15), h=1.35)  # Wren
    sheep(2.2, 5.0, shades((0.1, 0.1, 0.1), n=1), s=0.6)  # her dog
    figure(-1.2, -2.2, HERO)
    for i in range(5):
        cloud(-80 + i * 40, 210, 50 + (i % 2) * 40, 11, (1, 1, 1), emit=0.8)
    haze(0.005, (0.85, 0.92, 1.0), size=260)
    camera(s, (0, -14, 3.0), (1, 6, 4.4), lens=30)


def nest(s):
    """The casting-floor under the ridge: two cold eggs and a space."""
    countryside(s, 'dusk')
    rock = shades((0.15, 0.11, 0.11), grain=0.5)
    stone = shades((0.24, 0.2, 0.2), grain=0.4)
    ground(rock[:1], bumps=0.2)
    for x, y, h, w in ((-12, 7, 14, 6.5), (12, 8, 15, 6.5), (-9, 15, 12, 5), (10, 16, 13, 5),
                       (-15, -3, 13, 6), (15, -4, 13, 6)):
        crag(x, y, h, w, rock)
    for i in range(11):  # the roof
        blob((-12.5 + i * 2.5, 7 + random.uniform(-3, 3), 11.5 + random.uniform(-1, 1)), 3.6, rock, squash=0.6)
    for i in range(14):
        a = i / 14 * 6.283
        blob((math.cos(a) * 2.4, 3.2 + math.sin(a) * 1.7, 0.45), random.uniform(0.45, 0.7), rock)
    egg = mat((0.42, 0.44, 0.5), rough=0.35, grain=0.25, scale=9)
    ball((-0.8, 3.1, 0.95), 0.6, egg, scale=(1, 1, 1.35))
    ball((0.5, 3.6, 0.9), 0.56, egg, scale=(1, 1, 1.35), rot=(0.3, 0.2, 0))
    ball((1.3, 2.6, 0.42), 0.5, mat((0.01, 0.01, 0.01)), scale=(1, 1, 0.15))  # where the third lay
    glow = [mat((1.0, 0.45, 0.1), emit=2.6)]
    for x in (-5.2, 4.8):
        box((x, 2, 0.3), (0.16, 9, 0.06), glow, bevel=0)  # old casting channels, still warm
    box((0, 6.6, 0.3), (10, 0.16, 0.06), glow, bevel=0)
    lamp((0, 2.2, 2.6), (1.0, 0.5, 0.2), 300, radius=0.6)
    column(-6.2, 5, 5.4, stone, r=0.8)
    column(6.0, 5, 3.6, stone, r=0.8, broken=True)
    figure(-2.8, 0.2, (0.45, 0.3, 0.15), h=1.35, pack=False, staff=False)  # Wren
    sheep(-3.9, 0.0, shades((0.1, 0.1, 0.1), n=1), s=0.6)
    figure(2.4, -1.8, HERO)
    haze(0.009, (1.0, 0.6, 0.4), size=120)
    camera(s, (0, -12, 2.0), (0, 4, 3.4), lens=30)


def pit(s):
    """The trench Fen cut in the field behind the churchyard."""
    countryside(s, 'grey')
    wood = shades((0.2, 0.15, 0.1), grain=0.4)
    stone, slate = shades((0.36, 0.36, 0.38), grain=0.35), shades((0.14, 0.15, 0.18))
    earth = shades((0.22, 0.15, 0.09), grain=0.4)
    meadow((0.13, 0.2, 0.1), area=(-30, 30, -13, 30), n=12000)
    water(22, 80, (0.3, 0.34, 0.36), level=0.42)
    box((1, 0.5, 0.4), (8, 2.2, 0.12), [mat((0.008, 0.008, 0.008))], bevel=0)
    for _ in range(30):
        blob((random.uniform(-3, 5), 2.6 + random.uniform(-0.5, 0.5), 0.5), random.uniform(0.4, 0.85), earth, squash=0.6)
    for i in range(5):
        box((-4.4, 0.4, 0.5 + i * 0.2), (1.3, 0.9, 0.2), shades((0.12, 0.25, 0.08)))
    box((5.6, 2.4, 1.3), (0.06, 0.06, 1.7), wood, rot=(0.1, 0.12, 0), bevel=0)
    box((-1.6, -1.3, 0.85), (1.9, 1.0, 0.25), wood)  # the handcart
    wheel(-1.6, -1.85, 0.5, 0.5, wood[0])
    box((-3.0, -1.3, 0.75), (1.2, 0.07, 0.07), wood, rot=(0, 0.25, 0), bevel=0)
    ball((-1.6, -1.3, 1.12), 0.26, mat((0.75, 0.72, 0.64)), scale=(3.0, 1.2, 0.8))
    house(-9, 15, 6, 9, 4, stone, slate, lit=False, chimney=False)
    box((-9, 9.6, 5), (3, 3, 10), stone)
    cone((-9, 9.6, 12), 2.3, 0, 4, slate[0], verts=4, rot=(0, 0, math.pi / 4))
    for _ in range(14):
        box((random.uniform(-17, -2), random.uniform(5.4, 8.6), 0.7), (0.5, 0.15, 0.8), stone,
            rot=(random.uniform(-0.12, 0.12), 0, 0))
    for x, y, w in ((10, 13, 5), (16, 10, 4.4), (21, 14, 4)):
        house(x, y, w, 4, 2.4, shades((0.3, 0.28, 0.26), grain=0.3), slate, lit=False)
    tree(7, 7.5, 7, shades((0.1, 0.09, 0.08)), shades((0.26, 0.34, 0.16), n=6, spread=0.3))
    bare_tree(-18, 4, 5, shades((0.1, 0.09, 0.08)))
    figure(3.6, -3.6, HERO)
    for i in range(5):
        cloud(-80 + i * 40, 200, 72 + (i % 2) * 16, 13, (0.38, 0.4, 0.4))
    haze(0.01, (0.75, 0.82, 0.8), size=260)
    camera(s, (0, -14, 2.8), (0, 3, 3.0), lens=30)


def stable_yard(s):
    """Hendrik on his pallet by the stable wall, and one lantern."""
    countryside(s, 'night')
    stars(240)
    wood = shades((0.32, 0.23, 0.15), grain=0.4)
    roof = shades((0.1, 0.1, 0.15))
    ground(shades((0.16, 0.15, 0.17), n=1, grain=0.4), bumps=0.08)
    sun((math.radians(50), 0, math.radians(30)), (0.55, 0.65, 1.0), 1.6)
    house(-1.5, 6.5, 13, 4, 3.0, wood, roof, lit=False, chimney=False)
    house(11, 7.5, 6, 5, 4.8, shades((0.16, 0.15, 0.2), grain=0.3), roof, lit=False)
    window(11.2, 4.96, 3.7, glow=20)
    for dx in (-0.3, 0.3):  # the loft ladder
        box((9.2 + dx, 4.2, 1.9), (0.08, 0.08, 4.0), wood, rot=(0.2, 0, 0), bevel=0)
    for i in range(7):
        box((9.2, 4.55 - i * 0.11, 0.5 + i * 0.5), (0.6, 0.06, 0.06), wood, bevel=0)
    box((-0.5, 3.0, 0.2), (2.6, 1.1, 0.34), shades((0.75, 0.62, 0.3)))  # straw pallet
    ball((-0.3, 3.0, 0.52), 0.32, mat((0.55, 0.14, 0.12)), scale=(3.0, 1.3, 0.8))
    ball((-1.5, 3.0, 0.6), 0.16, mat(SKINS[0]))
    ball((-1.62, 3.05, 0.62), 0.16, mat((0.7, 0.7, 0.7)), scale=(0.8, 1, 1))
    box((1.2, 2.4, 0.25), (0.2, 0.2, 0.32), [mat((1.0, 0.75, 0.35), emit=14)], bevel=0)
    lamp((0.8, 0.6, 2.2), (1.0, 0.7, 0.35), 420, radius=0.2)
    figure(1.9, 1.5, HERO, h=1.15, pack=False, staff=False)
    wagon(-7.5, 2.8, wood, shades((0.4, 0.37, 0.3)))
    bare_tree(-13, 8, 5, wood)
    for x in range(-28, 30, 6):
        pine(x + (x % 3), 20 + (x % 6), 9, shades((0.04, 0.04, 0.07)), shades((0.03, 0.07, 0.11), spread=0.3))
    disk((40, 250, 100), 9, (0.9, 0.93, 1.0), 6)
    haze(0.005, (0.5, 0.55, 0.9), size=260)
    camera(s, (0.5, -13, 3.2), (0.6, 3, 1.9), lens=34)


def bay(s, hour):
    """The harbour and its two horns: the night they land, the grey after."""
    night = hour == 'night'
    countryside(s, hour)
    dim = 0.35 if night else 0.9
    water(3, 400, (0.03, 0.07, 0.15) if night else (0.42, 0.42, 0.5), level=0.1)
    stone = shades(tuple(c * dim for c in (0.42, 0.42, 0.45)), grain=0.4)
    rock = shades(tuple(c * dim for c in (0.26, 0.25, 0.27)), grain=0.4)
    walls = shades(tuple(c * dim for c in (0.55, 0.5, 0.42)))
    roof = shades(tuple(c * dim for c in (0.22, 0.14, 0.14)))
    quay = ground(stone[:1], bumps=0.06)
    quay.scale.y = 0.25
    quay.location = (0, -8.5, 0.3)
    wall(-26, 26, 2.2, 0.3, 1.3, stone, bw=1.2, bh=0.5, depth=0.7)
    for sx, yy in ((-1, 36), (1, 50)):
        for i in range(7):
            blob((sx * (40 - i * 4.5), yy + i * 0.8, 0.3), 6.5 - i * 0.6, rock, squash=0.55)
        for i in range(5):
            hut(sx * (36 - i * 4.2) + random.uniform(-1, 1), yy + i * 0.8 - 1, 2.7 - i * 0.25, 2.6, 2.6, 1.8,
                walls, roof, lit=night)
        if night:
            fire(sx * 13.5, yy + 4.5, 0.7, 2500, z=1.5)  # the beacons
        elif sx > 0:
            for i in range(5):
                fire(sx * (36 - i * 4.2), yy + i * 0.8 - 2.5, 1.3, 1500, z=3.4 - i * 0.25)
    hull, sail = shades((0.06, 0.045, 0.045)), mat((0.62, 0.1, 0.12), grain=0.2, scale=2)
    if night:
        stars(220)
        disk((-50, 250, 95), 8, (0.9, 0.93, 1.0), 6)
        for x, y, k in ((-6, 16, 1.2), (5, 23, 1.3), (-15, 30, 1.4), (13, 34, 1.5), (0, 42, 1.5), (-5, 58, 1.6),
                        (9, 64, 1.6), (21, 27, 1.3)):
            ship(x, y, hull, sail, k)
            ball((x + 2.6 * k, y - 0.6, 1.5 * k), 0.12 * k, mat((1.0, 0.75, 0.35), emit=16))
            lamp((x + 2.6 * k, y - 1.2, 1.6 * k), (1.0, 0.6, 0.3), 260)
        figure(-1.4, 0.6, (0.14, 0.16, 0.24), h=1.65, pack=False, staff=False)  # the harbour-mistress
        for x in (-7, -5.6, 5.2, 6.6, 8.2):
            figure(x, 0.8 + random.uniform(-0.3, 0.3), random.choice(DRAB), pack=False)
        torch(3.2, 1.2, 2.2, 300)
        haze(0.004, (0.5, 0.55, 0.9), size=260)
    else:
        for x, y, k in ((-20, 80, 1.6), (4, 100, 1.6), (26, 120, 1.6)):
            ship(x, y, hull, sail, k)
        for x, y, r in ((-7, 9, 0.5), (8, 12, -0.4)):  # what did not get away
            ball((x, y, 0.1), 1, hull[0], scale=(3.6, 1.0, 1.0), rot=(r, 0, 0.3))
        for i in range(14):  # smoke off the burning horn, laid flat by the wind
            cloud(34 - i * 5.5, 50 + i, 7 + i * 0.5 + random.uniform(-1, 1), 2.6 + i * 0.25, (0.13, 0.12, 0.14))
        for x in (-6.5, -4.8, 4.6):
            person(x, 1.2, random.choice(DRAB), h=1.0)
        box((-5.6, 0.9, 0.75), (3.4, 0.07, 0.07), shades((0.3, 0.22, 0.14)), rot=(0, 0.06, 0), bevel=0)  # an oar
        disk((-30, 250, 24), 10, (1.0, 0.9, 0.7), 8)
        haze(0.004, (1.0, 0.85, 0.75), size=260)
    figure(1.2, -1.6, HERO)
    camera(s, (0, -14, 3.4), (0, 10, 3.6), lens=30)


def first_knock(s):
    """From the inn window: a rushlight on a sill, and a small wet figure at the door."""
    countryside(s, 'night')
    stars(200)
    stone = shades((0.13, 0.13, 0.17), n=1, grain=0.5, scale=14)
    plaster, roof = shades((0.2, 0.19, 0.24), grain=0.3), shades((0.07, 0.07, 0.11))
    ground(stone, bumps=0.05)
    rocks((-10, 10, -6, 3.4), 160, 0.22, shades((0.15, 0.15, 0.2), grain=0.3))  # cobbles
    house(0, 6.5, 9, 5, 3.2, plaster, roof, lit=False)
    window(1.8, 3.96, 1.75, glow=45)
    box((1.8, 3.8, 1.42), (0.7, 0.3, 0.08), plaster)
    house(-10.5, 7, 7, 5, 3.4, plaster, roof, lit=False)
    house(10.5, 7.5, 7, 5, 3.0, plaster, roof, lit=False)
    ball((-1.62, 2.9, 0.1), 1.0, mat((0.02, 0.02, 0.035), rough=0.05), scale=(1.1, 0.8, 0.04))  # the wet ring
    figure(-1.62, 3.0, (0.2, 0.26, 0.34), h=1.25, pack=False, staff=False)
    lamp((-1.0, 1.6, 2.4), (0.6, 0.7, 1.0), 60, radius=0.5)  # moonlight finds him
    frame = shades((0.05, 0.035, 0.03))
    box((0, -8.2, 2.9), (7, 0.3, 0.3), frame)  # the inn's window, round the view
    for sx in (-1, 1):
        box((sx * 2.9, -8.2, 5), (0.3, 0.3, 5), frame)
    disk((60, 250, 150), 9, (0.9, 0.93, 1.0), 6)
    haze(0.008, (0.5, 0.55, 0.9), size=260)
    camera(s, (0, -11, 4.6), (-0.2, 3, 1.6), lens=38)


def shade(x, y, m, eye, h=1.8):
    cone((x, y, h * 0.42 + 0.05), h * 0.2, h * 0.1, h * 0.84, m)
    ball((x, y, h * 0.92 + 0.05), h * 0.12, m)
    for dx in (-0.05, 0.05):
        ball((x + dx, y - h * 0.11, h * 0.94 + 0.05), 0.035, eye)


def bridge(s):
    """The Tithe Bridge: the front rank comes on at a walk, twelve abreast."""
    countryside(s, 'dusk')
    stone = shades((0.22, 0.19, 0.22), grain=0.35)
    water(-40, 400, (0.06, 0.05, 0.1), level=-3.3)
    box((0, 23, -0.3), (9.8, 80, 0.7), stone, bevel=0)
    for y in range(-14, 62, 2):
        for sx in (-1, 1):
            box((sx * 4.6, y, 0.55), (0.6, 1.75, 1.0), stone)
    for y in range(-5, 60, 12):
        for sx in (-1, 1):
            box((sx * 4.6, y, 1.4), (0.85, 0.85, 1.1), stone)
    box((0, 100, -0.6), (300, 70, 1.4), [mat((0.03, 0.025, 0.035))], bevel=0)  # the far bank
    for x in range(-44, 45, 4):
        pine(x + (x % 3), 68 + (x % 7), 10, shades((0.03, 0.02, 0.03)), shades((0.035, 0.03, 0.04), spread=0.3))
    dark, eye = mat((0.012, 0.01, 0.016)), mat((0.7, 0.85, 1.0), emit=9)
    spears = []
    for row in range(8):
        for i in range(12):
            x, y = -3.6 + i * 0.655, 13 + row * 2.3
            shade(x, y, dark, eye)
            spears += [(x + 0.24, y, 0.1), (x + 0.3, y, 0.1), (x + 0.27, y, 3.0)]
    mesh(spears, [(i, i + 1, i + 2) for i in range(0, len(spears), 3)], dark)
    for x in (-3.4, -2.3, -1.2, 1.1, 2.2, 3.3):
        figure(x, -0.6 + random.uniform(-0.5, 0.5), random.choice(DRAB), h=random.uniform(1.5, 1.8), pack=False)
    torch(-3.95, -0.2, 2.3, 400)
    torch(3.95, 0.3, 2.3, 400)
    figure(0, -2.8, HERO)
    for i in range(4):
        cloud(-60 + i * 48, 220, 70 + (i % 2) * 28, 10, (0.7, 0.25, 0.2), emit=0.9)
    haze(0.009, (0.85, 0.42, 0.4), size=260)
    camera(s, (0, -13, 3.2), (0, 12, 2.2), lens=30)


def barn(s):
    """The tithe barn at Sallow Ford: a dozen small fires, and names said over and over."""
    sky(s, (0.003, 0.003, 0.006))
    wood = shades((0.22, 0.14, 0.08), grain=0.4)
    box((0, 6, -0.1), (24, 50, 0.2), shades((0.24, 0.19, 0.11), n=1, grain=0.4), bevel=0)
    box((0, 25, 5.5), (24, 0.4, 11), wood, bevel=0)
    box((0, 24.7, 2.2), (1.4, 0.1, 4.4), [mat((0.35, 0.45, 0.8), emit=1.6)], bevel=0)  # the door, a crack open
    lamp((0, 23, 2.5), (0.5, 0.6, 1.0), 800, radius=0.5)
    for sx in (-1, 1):
        box((sx * 11.5, 6, 3), (0.4, 50, 6), wood, bevel=0)
    for y in range(-8, 24, 5):
        box((0, y, 7), (12.6, 0.35, 0.4), wood)
        for sx in (-1, 1):
            box((sx * 6, y, 3.5), (0.4, 0.4, 7), wood)
            box((sx * 4.9, y, 6.1), (0.25, 0.25, 3.0), wood, rot=(0, sx * 0.8, 0))
            box((sx * 3.1, y, 8.7), (7.2, 0.3, 0.3), wood, rot=(0, sx * 0.5, 0))
            box((sx * 8.8, y, 6.4), (6.2, 0.3, 0.3), wood, rot=(0, sx * 0.24, 0))
    for x, y in ((-3, 0), (3.5, 2), (-8, 4), (8.5, 6), (-2, 7.5), (2.8, 10.5), (-8.5, 11.5), (8, 13.5), (-3, 15.5),
                 (3, 18.5), (-7.5, 19.5), (8, 20.5)):
        fire(x, y, 0.22, 240)
        for k in range(3):
            a = 0.6 + k * 1.0 + random.uniform(-0.2, 0.2)
            person(x + math.cos(a) * 1.3, y + math.sin(a) * 0.9 + 0.2, random.choice(DRAB), h=random.uniform(0.8, 1.15))
    figure(0.9, -3.8, HERO)
    haze(0.012, (1.0, 0.72, 0.5), size=70)
    camera(s, (0, -13, 2.3), (0, 8, 2.9), lens=28)


def last_walk(s):
    """First light behind them: the last of the realm walks west with the Chronicle on a cart."""
    countryside(s, 'last')
    sun((math.radians(78), 0, math.radians(12)), (1.0, 0.8, 0.5), 3.2)
    bark = shades((0.06, 0.05, 0.05), grain=0.4)
    wood = shades((0.22, 0.15, 0.09), grain=0.4)
    meadow((0.1, 0.1, 0.07), area=(-30, 30, -13, 40), n=9000)
    strip(0, -14, 0.6, 70, 2.2, 1.6, mat((0.26, 0.21, 0.17), grain=0.3))
    stone = shades((0.05, 0.04, 0.05))
    for sx in (-1, 1):
        box((0.6 + sx * 3.2, 86, 8), (2.2, 2.2, 16), stone, bevel=0)
    box((0.6, 86, 17), (10, 2.4, 2.2), stone, bevel=0)
    box((0.6, 86.5, 8), (4.4, 0.3, 16), [mat((0.005, 0.004, 0.006))], bevel=0)
    box((0.9, 85.6, 8), (0.3, 0.2, 15.6), [mat((1.0, 0.75, 0.4), emit=20)], bevel=0)
    for x, r, h in ((-34, 2.2, 13), (-20, 1.8, 9), (22, 1.9, 10), (36, 2.4, 15)):
        tower(x, 92, r, h, stone, lit=False, roof=stone)
    for x, y in ((-9, 8), (8, 14), (-14, 22), (13, 28), (-7, 34), (18, 6)):
        bare_tree(x, y, 5.5, bark)
    for _ in range(44):
        y = random.uniform(-1, 46)
        figure(0.3 + random.gauss(0, 1.4), y, random.choice(DRAB), h=random.uniform(1.15, 1.8),
               pack=random.random() < 0.4, staff=random.random() < 0.3)
    box((0.3, 3, 0.75), (1.7, 2.4, 0.3), wood)  # the cart
    for sx in (-1, 1):
        box((0.3 + sx * 0.95, 3, 0.5), (0.12, 1.0, 1.0), wood)
    box((0.3, 2.6, 1.1), (0.8, 0.6, 0.26), [mat((1.0, 0.92, 0.7), emit=1.0)], bevel=0)  # the Chronicle
    lamp((0.3, 2.2, 1.7), (1.0, 0.85, 0.55), 160, radius=0.3)
    horse(0.3, 5.4, (0.16, 0.11, 0.08), s=0.9)
    figure(-1.6, 1.4, HERO)
    for i in range(5):
        cloud(-80 + i * 42, 215, 70 + (i % 2) * 24, 11, (0.6, 0.14, 0.1), emit=0.7)
    haze(0.005, (0.9, 0.42, 0.35), size=260)
    camera(s, (0, -12, 3.6), (0.3, 14, 2.8), lens=30)



# --- the other routes ---------------------------------------------------------


def room(s, w, d, h, walls, floor, y0=-12):
    """An interior: floor, three walls and a ceiling under a black sky."""
    sky(s, (0.003, 0.003, 0.006))
    INFO['interior'] = True
    box((0, (y0 + d) / 2, -0.1), (w, d - y0, 0.2), floor, bevel=0)
    box((0, d, h / 2), (w, 0.4, h), walls, bevel=0)
    for sx in (-1, 1):
        box((sx * w / 2, (y0 + d) / 2, h / 2), (0.4, d - y0, h), walls, bevel=0)
    box((0, (y0 + d) / 2, h + 0.1), (w, d - y0, 0.2), walls, bevel=0)
    fittings(w, d, h, y0, paint_of(walls[0]), paint_of(floor[0]))


def table(x, y, l, w, wood, h=0.8):
    box((x, y, h), (l, w, 0.08), wood)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((x + sx * (l / 2 - 0.1), y + sy * (w / 2 - 0.1), h / 2), (0.09, 0.09, h), wood, bevel=0)
    b = Bits('table', x, y)
    c = paint_of(wood[0])
    for k in (-0.25, 0.0, 0.25):
        b.block((x, y + k * w, h + 0.043), (l, 0.025, 0.006), tone(c, 0.45))
    b.block((x, y - w / 2 + 0.03, h - 0.1), (l - 0.2, 0.05, 0.12), tone(c, 0.7))
    b.block((x - l * 0.42, y - w * 0.3, h + 0.11), (0.1, 0.1, 0.14), (0.72, 0.66, 0.55))
    b.block((x + l * 0.4, y - w * 0.32, h + 0.06), (0.26, 0.2, 0.03), (0.78, 0.74, 0.66))
    b.block((x + l * 0.4, y - w * 0.32, h + 0.1), (0.13, 0.1, 0.07), (0.62, 0.4, 0.2))
    b.done()


def candle(x, y, z, watts=40):
    box((x, y, z + 0.08), (0.05, 0.05, 0.16), [mat((0.9, 0.85, 0.7))], bevel=0)
    ball((x, y, z + 0.21), 0.045, mat((1.0, 0.8, 0.4), emit=16))
    lamp((x, y - 0.15, z + 0.3), (1.0, 0.7, 0.35), watts, radius=0.1)


def hearth(x, y, stone, watts=500):
    box((x, y - 0.4, 1.2), (2.6, 0.8, 2.4), stone)
    box((x, y - 0.82, 0.75), (1.6, 0.06, 1.3), [mat((0.01, 0.008, 0.006))], bevel=0)
    fire(x, y - 1.0, 0.3, watts)
    b = Bits('hearth', x, y)
    c = paint_of(stone[0])
    for k in (-1, 1):
        for i in range(6):
            b.block((x + k * 1.05, y - 0.81, 0.2 + i * 0.4), (0.46, 0.04, 0.34), tone(c, b.r.uniform(0.7, 1.35)))
    for i in range(6):
        b.block((x - 1.05 + i * 0.42, y - 0.81, 1.68), (0.36, 0.05, 0.4), tone(c, b.r.uniform(0.7, 1.35)))
    b.block((x, y - 0.95, 2.02), (2.9, 0.5, 0.12), (0.26, 0.16, 0.09))
    for dx, s, col in ((-1.0, 0.3, (0.6, 0.32, 0.2)), (-0.6, 0.2, (0.78, 0.74, 0.62)), (0.5, 0.24, (0.35, 0.42, 0.45)), (0.95, 0.34, (0.7, 0.55, 0.25))):
        b.block((x + dx, y - 0.95, 2.08 + s / 2), (0.2, 0.18, s), col)
    b.block((x, y - 0.95, 1.05), (0.34, 0.3, 0.26), (0.06, 0.06, 0.07))  # the pot
    b.block((x, y - 0.95, 1.3), (0.03, 0.03, 0.3), (0.06, 0.06, 0.07))
    b.done()


def beams(w, h, wood, ys):
    for y in ys:
        box((0, y, h - 0.15), (w, 0.25, 0.3), wood)


def wayhouse(s):
    """The Kirren way-house: one table for twenty, with thirty at it."""
    wood = shades((0.24, 0.15, 0.09), grain=0.4)
    room(s, 20, 9, 4.4, shades((0.42, 0.36, 0.28), n=1, grain=0.3), shades((0.2, 0.15, 0.1), n=1, grain=0.4))
    beams(20, 4.4, wood, range(-6, 9, 3))
    table(-0.5, 3, 13, 1.3, wood)
    for i in range(13):
        person(-6.4 + i * 1.0 + random.uniform(-0.15, 0.15), 4.1, random.choice(DRAB), h=random.uniform(1.15, 1.35))
        figure(-6.2 + i * 1.0 + random.uniform(-0.15, 0.15), 1.9, random.choice(DRAB), h=random.uniform(1.15, 1.3),
               pack=False, staff=False)
    for x in (-4.5, -0.5, 3.5):
        candle(x, 3, 0.84, 220)
    for x in (-3, 1.5, 5):
        ball((x, 3.1, 0.9), 0.13, mat((0.5, 0.3, 0.15)), scale=(1, 1, 0.6))  # bowls
    hearth(-6.5, 8.8, shades((0.3, 0.29, 0.3), grain=0.35), 600)
    person(-3.6, 6.2, (0.3, 0.3, 0.36), h=1.55, hair=(0.75, 0.75, 0.75), skirt=True)  # Marit, serving
    for i in range(10):  # the tower stair, coming down into the kitchen
        box((9.2 - i * 0.42, 7.6, (i + 1) * 0.2), (0.44, 1.8, (i + 1) * 0.4), shades((0.3, 0.29, 0.3), grain=0.35),
            bevel=0)
    blob((8.2, 2.2, 0.35), 0.5, shades((0.5, 0.44, 0.32)), squash=0.6)  # the sack
    ball((8.2, 2.1, 0.75), 0.2, mat((0.36, 0.2, 0.14)), scale=(1.6, 1, 0.7))  # the turnip child, asleep
    figure(1.2, -1.6, HERO)
    lamp((0, -5, 3.4), (1.0, 0.8, 0.6), 500, radius=1.0)
    haze(0.012, (1.0, 0.8, 0.6), size=50)
    camera(s, (0, -9.5, 2.3), (0, 4, 1.7), lens=26)


def bell_road(s):
    """First light on the Salt Road: three and two, tower after tower."""
    countryside(s, 'grey')
    stone, wood = shades((0.36, 0.36, 0.38), grain=0.35), shades((0.25, 0.17, 0.1), grain=0.4)
    meadow((0.14, 0.2, 0.1), area=(-30, 30, -13, 40), n=12000)
    strip(-1, -14, -3, 120, 2.6, 2.0, mat((0.3, 0.25, 0.2), rough=0.4, grain=0.3))
    tower(5.5, 7, 2.0, 11, stone, flag=(0.2, 0.3, 0.6))
    house(9.6, 6, 6, 4.5, 2.8, shades((0.45, 0.4, 0.32), grain=0.3), shades((0.2, 0.16, 0.14)))
    tower(-9, 44, 1.9, 10, stone, lit=False)
    tower(5, 86, 1.9, 10, stone, lit=False)
    for i in range(7):  # the queue
        wagon(-1.6 - i * 0.12, 12 + i * 5.2, wood, shades((0.7, 0.64, 0.48)))
    for i in range(16):
        figure(random.uniform(-5, 4), random.uniform(-1, 6), random.choice(DRAB), h=random.uniform(1.4, 1.8),
               pack=False, staff=random.random() < 0.4)
    for x, y in ((-16, 14), (17, 18), (-22, 30), (14, 40)):
        pine(x, y, 8, shades(BARK), shades((0.07, 0.17, 0.1), spread=0.3))
    figure(-3.4, -3.2, HERO)
    disk((-24, 250, 30), 9, (1, 0.93, 0.8), 5)
    for i in range(5):
        cloud(-80 + i * 40, 200, 80 + (i % 2) * 18, 13, (0.5, 0.5, 0.54))
    haze(0.008, (0.82, 0.85, 0.9), size=260)
    camera(s, (0, -15, 2.6), (1.5, 6, 5.2), lens=30)


def lodge(s):
    """Bellik's lean-to against the last of the vestry wall."""
    countryside(s, 'grey')
    char = shades((0.1, 0.09, 0.09), grain=0.5)
    stone = shades((0.3, 0.28, 0.26), grain=0.4)
    wood = shades((0.26, 0.18, 0.11), grain=0.4)
    ground(shades((0.36, 0.34, 0.31), n=1, grain=0.5))
    blades((-25, 25, -13, 25), 2500, 0.25, shades((0.2, 0.19, 0.17), n=3))
    wall(-5, 4.5, 5, 0, 4.2, stone, ruin=0.9, top=lambda x: 4.0 - abs(x + 0.5) * 0.25)
    mesh([(-3.6, 5, 3.0), (3.2, 5, 3.0), (3.2, 1.4, 2.2), (-3.6, 1.4, 2.2)], [(0, 1, 2, 3)],
         mat((0.36, 0.3, 0.2), grain=0.3))
    for x in (-3.5, 3.1):
        box((x, 1.5, 1.1), (0.14, 0.14, 2.2), wood)
    box((1.4, 4.2, 0.5), (2.6, 0.9, 0.14), wood)  # bed-shelf
    ball((1.4, 4.2, 0.68), 0.2, mat((0.4, 0.36, 0.3)), scale=(4, 1.6, 0.6))
    box((-0.4, 3.2, 0.3), (0.4, 0.4, 0.5), wood)  # stool
    cone((-1.4, 3.6, 0.25), 0.2, 0.25, 0.45, mat((0.3, 0.3, 0.32)), verts=10)  # pail
    candle(1.6, 4.55, 1.6, 120)
    box((1.6, 4.6, 1.55), (1.2, 0.3, 0.06), wood)
    person(-2.2, 1.0, (0.3, 0.26, 0.2), h=1.6, hair=(0.7, 0.7, 0.7), tool=1.9)  # Bellik and his broom
    for x, y, h, b in ((-11, 11, 6.4, False), (-7, 14, 4, True), (8, 12, 6.8, False), (12, 9, 3, True)):
        column(x, y, h, char, r=0.5, broken=b)
    rocks((-14, 14, -5, 12), 40, 0.4, char)
    figure(2.6, -2.2, HERO)
    disk((26, 250, 60), 10, (1, 0.96, 0.85), 5)
    for i in range(4):
        cloud(-70 + i * 45, 210, 84 + (i % 2) * 14, 12, (0.6, 0.58, 0.55))
    haze(0.012, (0.85, 0.82, 0.76), size=260)
    camera(s, (0, -12, 2.2), (0, 4, 2.6), lens=30)


def winter_garden(s):
    """Lady Marrow's glass house: orange trees in painted tubs."""
    countryside(s, 'day')
    iron = shades((0.04, 0.1, 0.07), n=1)
    stone = shades((0.72, 0.68, 0.6), n=1, grain=0.25)
    box((0, 0, -0.1), (26, 30, 0.2), shades((0.6, 0.4, 0.28), n=1, grain=0.3, scale=2), bevel=0)
    box((0, 9.2, 0.5), (26, 0.4, 1.0), stone, bevel=0)
    for i in range(18):
        x = -12.75 + i * 1.5
        box((x, 9, 3.5), (0.12, 0.12, 7), iron, bevel=0)
        box((x, -2, 7), (0.12, 22, 0.12), iron, bevel=0)
    for z in (2.5, 4.5, 7):
        box((0, 9, z), (26, 0.12, 0.12), iron, bevel=0)
    for y in range(-12, 9, 2):
        box((0, y, 7), (26, 0.12, 0.12), iron, bevel=0)
        for sx in (-1, 1):
            box((sx * 12.8, y, 3.5), (0.12, 0.12, 7), iron, bevel=0)
    leaf, tub = shades((0.05, 0.22, 0.07), n=5, spread=0.35), shades((0.2, 0.36, 0.6), n=3, spread=0.2)
    orange = mat((1.0, 0.45, 0.05), emit=0.6)
    for x, y in ((-8, 6), (-4.5, 7), (4.5, 7), (8, 6), (-9.5, 1.5), (9.5, 1.5), (-6.4, -2.5)):
        cone((x, y, 0.4), 0.5, 0.6, 0.8, random.choice(tub), verts=12)
        trunk(x, y, 2.4, shades(BARK), r=0.12)
        foliage((x, y, 2.9), (0.5, 0.5, 0.4), 12, 0.7, leaf)
        for _ in range(9):
            ball((x + random.uniform(-0.9, 0.9), y - random.uniform(0.5, 1.0), 2.9 + random.uniform(-0.6, 0.6)), 0.17,
                 orange)
    cone((0, 3.4, 0.3), 1.5, 1.4, 0.6, stone[0], verts=16)  # the fountain
    ball((0, 3.4, 0.58), 1.25, mat((0.4, 0.65, 0.8), rough=0.1), scale=(1, 1, 0.05))
    cone((0, 3.4, 1.0), 0.18, 0.12, 1.2, stone[0])
    ball((0, 3.4, 1.65), 0.45, stone[0], scale=(1, 1, 0.35))
    person(2.6, 1.6, (0.1, 0.36, 0.2), h=1.6, hair=(0.6, 0.58, 0.55), skirt=True)  # Lady Marrow
    table(3.8, 1.5, 0.9, 0.9, shades((0.8, 0.8, 0.78)), h=0.75)
    ball((3.8, 1.5, 0.92), 0.14, mat((0.9, 0.9, 0.95), rough=0.2))
    figure(-1.6, -2.4, HERO)
    for i in range(4):
        cloud(-70 + i * 50, 220, 80 + (i % 2) * 22, 10, (1, 1, 1), emit=0.8)
    haze(0.006, (1.0, 0.97, 0.85), size=260)
    camera(s, (0, -11, 2.2), (0, 5, 2.9), lens=28)


def claims_hall(s):
    """The Hall of Claims: banners from the hammerbeams, the floor all lawyers."""
    sky(s, (0.003, 0.003, 0.006))
    wood = shades((0.22, 0.14, 0.08), grain=0.4)
    stone = shades((0.34, 0.32, 0.32), n=1, grain=0.3)
    box((0, 6, -0.1), (24, 50, 0.2), shades((0.3, 0.27, 0.24), n=1, grain=0.3), bevel=0)
    box((0, 25, 6), (24, 0.4, 12), stone, bevel=0)
    for sx in (-1, 1):
        box((sx * 11.5, 6, 6), (0.4, 50, 12), stone, bevel=0)
    for x in (-6, 0, 6):  # tall windows
        box((x, 24.7, 6), (1.6, 0.1, 7), [mat((0.6, 0.7, 0.9), emit=2.5)], bevel=0)
        lamp((x, 21, 6), (0.6, 0.7, 1.0), 500, radius=1.0)
    colours = [(0.6, 0.08, 0.1), (0.1, 0.2, 0.55), (0.75, 0.6, 0.12), (0.1, 0.36, 0.2), (0.4, 0.1, 0.45)]
    for i, y in enumerate(range(-6, 24, 5)):
        box((0, y, 9), (23, 0.35, 0.4), wood)
        for sx in (-1, 1):
            box((sx * 5.2, y, 10.6), (11.6, 0.3, 0.3), wood, rot=(0, sx * 0.32, 0))
            box((sx * 9.6, y, 7.6), (0.3, 0.3, 3.4), wood, rot=(0, sx * 0.7, 0))
            box((sx * (3.2 + (i % 2) * 2.4), y - 0.25, 7.0), (1.5, 0.05, 3.6), [mat(colours[(i + (sx > 0) * 2) % 5])],
                bevel=0)
    box((-9.4, 8, 3.4), (3.6, 30, 0.3), wood, bevel=0)  # the gallery along the west wall
    box((-7.7, 8, 4.1), (0.15, 30, 0.12), wood, bevel=0)
    for y in range(-6, 24, 3):
        box((-7.7, y, 1.7), (0.3, 0.3, 3.4), wood)
        box((-7.7, y, 3.8), (0.1, 0.1, 0.7), wood, bevel=0)
    for i in range(22):
        person(random.uniform(-10.6, -8.4), -5 + i * 1.3, random.choice(DRAB), h=random.uniform(1.4, 1.7), z=3.55)
    box((0, 21, 0.4), (9, 4, 0.8), wood)  # the dais
    person(0, 20.6, (0.55, 0.1, 0.12), h=1.8, hair=(0.75, 0.75, 0.75), z=0.8)
    for i in range(46):
        figure(random.uniform(-6, 10), random.uniform(1, 17), random.choice(((0.05, 0.05, 0.07), (0.1, 0.08, 0.12),
               (0.14, 0.1, 0.08))), h=random.uniform(1.5, 1.8), pack=False, staff=False)
    for x in (-5, 5):
        for y in (2, 12):
            lamp((x, y, 6.5), (1.0, 0.75, 0.45), 900, radius=0.6)
    figure(1.0, -3.6, HERO)
    haze(0.01, (0.9, 0.85, 0.8), size=70)
    camera(s, (1, -13, 2.6), (0, 8, 4.2), lens=26)


def square_fire(s):
    """A corner of the square, a small fire, and room made without asking."""
    countryside(s, 'night')
    stars(220)
    plaster, roof = shades((0.2, 0.19, 0.25), grain=0.3), shades((0.07, 0.07, 0.12))
    ground(shades((0.13, 0.13, 0.17), n=1, grain=0.5, scale=14), bumps=0.05)
    rocks((-12, 12, -8, 5), 150, 0.22, shades((0.15, 0.15, 0.2), grain=0.3))
    for x, w, h in ((-13, 6, 3.4), (-6.5, 5.5, 4.4), (-0.5, 5.5, 3.6), (5.5, 5.5, 4.6), (12, 6, 3.6)):
        house(x, 10, w, 5, h, plaster, roof, lit=random.random() < 0.5)
    for i in range(3):  # the well
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.9, depth=0.3, location=(6, 3.5, 0.2 + i * 0.3))
        bpy.context.object.data.materials.append(random.choice(plaster))
    fire(-3.2, 1.6, 0.3, 220)
    cone((-3.2, 1.5, 0.75), 0.2, 0.26, 0.3, mat((0.05, 0.05, 0.06)), verts=10)  # the pot
    for a, c in ((0.5, DRAB[0]), (1.5, DRAB[3]), (2.5, DRAB[4])):
        person(-3.2 + math.cos(a) * 1.5, 1.9 + math.sin(a) * 1.0, c, h=1.1)
    figure(-4.6, 0.6, DRAB[1], h=1.1, pack=False, staff=False)
    for x in (-5.6, -1.2):
        blob((x, 2.6, 0.3), 0.4, shades((0.3, 0.22, 0.14)), squash=0.6)  # packs
    figure(1.2, -2.2, HERO)
    disk((50, 250, 110), 9, (0.9, 0.93, 1.0), 6)
    haze(0.006, (0.5, 0.55, 0.9), size=260)
    camera(s, (0, -13, 2.4), (-0.6, 4, 2.8), lens=30)


def ford(s, kind):
    """A river crossing: Corwin wading in, or the guards at the border ford."""
    countryside(s, 'day')
    bark, leaf = shades(BARK, grain=0.4), shades((0.08, 0.3, 0.07), n=8, spread=0.45)
    stone = shades(STONE, grain=0.4)
    meadow(area=(-30, 30, -13, 40), n=15000)
    water(0.5, 11, (0.1, 0.3, 0.4), level=0.44)
    rocks((-18, 18, 0, 1.2), 30, 0.4, stone)
    rocks((-18, 18, 10.4, 11.6), 30, 0.4, stone)
    for _ in range(40):  # white water
        blob((random.uniform(-20, 20), random.uniform(2, 9.5), 0.46), random.uniform(0.2, 0.5),
             [mat((0.9, 0.95, 1.0))], squash=0.15).scale.x = 3
    for x, y, h in ((-12, 15, 9), (-19, 13, 8), (10, 16, 9), (17, 14, 8), (-5, 22, 9), (4, 24, 8), (23, 20, 9),
                    (-16, -3, 7)):
        tree(x, y, h, bark, leaf)
    strip(0, -14, 0, 0.5, 1.3, 1.6, mat((0.42, 0.32, 0.2), grain=0.3))
    strip(0, 11, 2, 40, 1.4, 1.0, mat((0.42, 0.32, 0.2), grain=0.3))
    if kind == 'corwin':
        rocks((-4, 4, 3, 8), 8, 0.6, stone)
        figure(0.6, 4.2, (0.34, 0.2, 0.12), h=1.75, pack=True, staff=False, hood=False, z=-0.55)
        figure(-1.0, -2.2, HERO)
    else:
        wood = shades((0.25, 0.17, 0.1), grain=0.4)
        wagon(-1.5, -1.2, wood, shades((0.7, 0.64, 0.48)))
        horse(-4.3, -1.2, (0.2, 0.13, 0.08))
        person(-0.6, -1.9, (0.3, 0.36, 0.2), h=1.5, hair=(0.7, 0.7, 0.7), skirt=True, z=0.5)  # the old woman
        for x, y in ((-6.6, -2.4), (-5.4, -3.0), (2.6, -2.6)):
            person(x, y, (0.22, 0.24, 0.3), h=1.75, hair=(0.3, 0.3, 0.34), tool=2.6)
        box((6, 12.4, 2.4), (0.12, 0.12, 4.8), wood)
        mesh([(6.1, 12.4, 4.7), (8, 12.4, 4.4), (6.1, 12.4, 3.9)], [(0, 1, 2)], mat((0.6, 0.1, 0.12)))
        figure(3.6, -4.4, (0.25, 0.3, 0.14), h=1.9, pack=False, hood=False)
    for i in range(4):
        cloud(-70 + i * 50, 220, 84 + (i % 2) * 20, 10, (1, 1, 1), emit=0.8)
    haze(0.004, (0.9, 0.95, 1.0), size=260)
    camera(s, (0, -14, 3.2), (0, 5, 2.6), lens=30)


def bakery(s):
    """A small, well-kept bakery, and a woman with flour to her elbows."""
    countryside(s, 'gold')
    plaster = shades((0.72, 0.64, 0.5), grain=0.2)
    roof, wood = shades((0.45, 0.2, 0.14), grain=0.3), shades((0.3, 0.2, 0.12), grain=0.4)
    ground(shades((0.4, 0.37, 0.33), n=1, grain=0.4, scale=14), bumps=0.05)
    rocks((-14, 14, -8, 3), 170, 0.22, shades((0.42, 0.4, 0.37), grain=0.3))
    for x, w, h in ((-11.5, 7, 4.2), (11.5, 7, 4.6)):
        house(x, 8, w, 5, h, shades((0.6, 0.56, 0.5), grain=0.2), shades((0.3, 0.24, 0.22)))
    house(0, 8, 9, 5, 3.6, plaster, roof)
    box((1.2, 5.4, 1.6), (4.2, 0.3, 1.6), [mat((0.05, 0.035, 0.03))], bevel=0)  # the open counter
    box((1.2, 5.1, 0.85), (4.6, 0.7, 0.12), wood)
    lamp((1.2, 4.6, 2.0), (1.0, 0.75, 0.45), 160)
    for i in range(7):  # the awning
        box((-0.9 + i * 0.7, 4.6, 2.75), (0.7, 1.4, 0.06), [mat((0.7, 0.14, 0.12) if i % 2 else (0.9, 0.86, 0.75))],
            rot=(-0.3, 0, 0), bevel=0)
    for i in range(8):
        ball((-0.5 + i * 0.5, 5.0, 1.0), 0.14, mat((0.7, 0.48, 0.2)), scale=(1.4, 1, 0.7))  # loaves
    person(1.8, 5.5, (0.85, 0.82, 0.76), h=1.6, hair=(0.3, 0.16, 0.07))  # Elsa
    figure(0.6, 3.8, DRAB[3], h=1.6, pack=False, staff=False)  # a customer
    figure(-3.6, -0.6, (0.34, 0.2, 0.12), h=1.75, staff=False, hood=False)  # Corwin, not moving
    figure(-5.4, -2.6, HERO)
    cloud(2.6, 8, 8.5, 0.7, (0.9, 0.88, 0.85))
    tree(-17, 14, 8, shades(BARK), shades((0.08, 0.3, 0.07), n=8, spread=0.45))
    for i in range(4):
        cloud(-70 + i * 50, 220, 80 + (i % 2) * 22, 10, (1, 0.9, 0.8), emit=0.7)
    haze(0.004, (1.0, 0.9, 0.75), size=260)
    camera(s, (0, -13, 2.4), (0, 5, 2.8), lens=30)


def treeline(s):
    """The toll at the treeline: a rope across the road, and people who cannot leave."""
    countryside(s, 'grey')
    bark = shades((0.1, 0.08, 0.06), grain=0.4)
    leaf = shades((0.05, 0.15, 0.07), n=8, spread=0.4)
    meadow((0.12, 0.2, 0.09), area=(-30, 30, -13, 30), n=13000)
    strip(0, -14, 1, 50, 1.4, 1.0, mat((0.32, 0.26, 0.2), grain=0.3))
    for x in range(-30, 31, 3):
        if abs(x) > 2:
            (pine if x % 2 else tree)(x + (x % 4) * 0.5, 8 + (x % 5) * 1.6, 9 + x % 3, bark, leaf)
    for x in range(-32, 33, 4):
        pine(x + 1.5, 20 + (x % 7), 11, bark, leaf)
    for x in (-2.6, 2.8):
        box((x, 4, 0.9), (0.16, 0.16, 1.6), bark)
    box((0.1, 4, 1.2), (5.4, 0.08, 0.08), [mat((0.85, 0.75, 0.5))], rot=(0, 0.02, 0), bevel=0)  # the rope
    person(-1.2, 3.4, (0.55, 0.1, 0.12), h=1.8, hair=(0.05, 0.04, 0.04))
    person(1.6, 3.5, (0.5, 0.4, 0.2), h=1.75, tool=2.3)
    fire(7.5, 7.2, 0.25, 300)
    for i in range(7):  # the huddle between the trees
        person(6.2 + (i % 4) * 0.9, 7.8 + (i // 4) * 0.8, random.choice(DRAB), h=random.uniform(0.85, 1.05))
    foliage((-3.4, -4.2, 0.5), (1.2, 0.5, 0.3), 16, 0.6, leaf)
    figure(-3.0, -5.2, HERO, h=1.3, staff=False)
    for i in range(5):
        cloud(-80 + i * 40, 200, 80 + (i % 2) * 16, 13, (0.45, 0.47, 0.48))
    haze(0.009, (0.78, 0.84, 0.8), size=260)
    camera(s, (0, -14, 2.2), (0.6, 4, 3.6), lens=30)


def aldenmoor(s, blight=False):
    """The road out of Aldenmoor; and the same road home, the fields gone yellow."""
    countryside(s, 'grey' if blight else 'gold')
    bark, leaf = shades(BARK, grain=0.4), shades((0.08, 0.3, 0.07), n=8, spread=0.45)
    wood, thatch = shades((0.36, 0.24, 0.14), grain=0.4), shades((0.55, 0.42, 0.18), grain=0.3)
    plaster = shades((0.7, 0.62, 0.48), grain=0.2)
    meadow((0.14, 0.2, 0.08) if blight else GRASS, area=(-30, 30, -13, 40), n=12000)
    crop = (0.5, 0.46, 0.2) if blight else (0.8, 0.62, 0.16)
    for x0, x1, y0, y1 in ((-22, -6, 4, 12), (6, 20, 2, 9), (-18, -4, 16, 26), (8, 24, 14, 24)):
        blades((x0, x1, y0, y1), 2500 if blight else 7000, 0.75, shades(crop, n=5, spread=0.3), w=0.04)
    strip(0, -14, -1.5, 14, 1.3, 1.0, mat((0.42, 0.32, 0.2), grain=0.3))
    strip(-1.5, 14, 4, 60, 1.0, 0.7, mat((0.42, 0.32, 0.2), grain=0.3))
    house(5.5, 11, 5.5, 4.5, 2.6, plaster, thatch)
    house(-9, 14, 5, 4, 2.5, wood, thatch, lit=not blight)
    house(12, 28, 5, 4, 2.5, plaster, thatch, lit=not blight)
    cone((-14, 30, 3.5), 2.0, 1.3, 7, random.choice(plaster), verts=10)  # the mill
    cone((-14, 30, 7.8), 1.6, 0, 1.8, thatch[0], verts=10)
    for a in (0.5, 0.5 + math.pi / 2):
        box((-14, 28.4, 6.4), (0.5, 0.08, 9), wood, rot=(0, a, 0), bevel=0)
    for x in range(-12, 13, 2):
        if abs(x) > 2:
            box((x, 0.4, 0.8), (0.14, 0.14, 1.3), wood, rot=(random.uniform(-0.1, 0.1), 0, 0))
    box((-7, 0.4, 1.0), (10.4, 0.08, 0.12), wood)
    box((7, 0.4, 1.0), (10.4, 0.08, 0.12), wood)
    for x, y, h in ((-4, 9, 7), (10, 16, 8), (20, 10, 8), (-22, 14, 8)):
        (bare_tree if blight and x > 0 else tree)(x, y, h if not (blight and x > 0) else 5, bark, *(() if blight and x > 0 else (leaf,)))
    figure(0.5, -2.6 if not blight else -4.0, HERO)
    if blight:
        for i in range(5):
            cloud(-80 + i * 40, 200, 75 + (i % 2) * 18, 13, (0.55, 0.55, 0.53))
        haze(0.008, (0.85, 0.83, 0.75), size=260)
    else:
        disk((50, 250, 44), 10, (1.0, 0.92, 0.7), 8)
        for i in range(4):
            cloud(-70 + i * 46, 220, 78 + (i % 2) * 20, 10, (1, 0.95, 0.88), emit=0.7)
        haze(0.005, (1.0, 0.92, 0.78), size=260)
    camera(s, (0, -14, 2.8), (0, 6, 3.2), lens=30)


def tavern(s):
    """The smallest tavern on the Salt Road, and a bar rubbed pale by elbows."""
    wood = shades((0.26, 0.16, 0.09), grain=0.4)
    room(s, 14, 6.5, 3.6, shades((0.4, 0.33, 0.25), n=1, grain=0.3), shades((0.2, 0.14, 0.09), n=1, grain=0.4), y0=-10)
    beams(14, 3.6, wood, range(-6, 7, 2))
    box((-1, 3.4, 0.6), (8.4, 0.8, 1.2), wood)  # the bar
    box((-1, 3.4, 1.23), (8.8, 1.0, 0.07), [mat((0.55, 0.42, 0.26), rough=0.3)])
    for z in (1.7, 2.4):
        box((-1, 6.1, z), (8, 0.4, 0.07), wood)
        for i in range(12):
            cone((-4.6 + i * 0.65, 6.0, z + 0.2), 0.08, 0.05, 0.36,
                 mat(random.choice(((0.1, 0.3, 0.14), (0.4, 0.2, 0.06), (0.2, 0.1, 0.3)))), verts=8)
    for x in (4.9, 5.9):  # kegs
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.5, depth=1.0, location=(x, 5.6, 0.5))
        bpy.context.object.data.materials.append(random.choice(wood))
    person(-2.2, 4.6, (0.5, 0.42, 0.3), h=1.65, hair=(0.3, 0.16, 0.07))  # the innkeeper
    figure(-3.6, 2.6, DRAB[0], h=1.35, pack=False, staff=False)  # the cooper
    figure(1.8, 2.6, (0.8, 0.78, 0.7), h=1.3, pack=False, staff=False)  # the miller
    figure(-0.6, 2.6, HERO, h=1.35, pack=False, staff=False, hood=True)
    for x in (-3.6, 1.8, -0.6):
        box((x, 2.6, 0.3), (0.4, 0.4, 0.6), wood)
    for x in (-4.4, 0.6):
        candle(x, 3.4, 1.27, 110)
    hearth(-5.6 + 11, 6.3, shades((0.3, 0.29, 0.3), grain=0.35), 350)
    table(3.8, 0.4, 1.4, 1.0, wood)
    candle(3.8, 0.4, 0.84, 60)
    lamp((0, -3, 3.0), (1.0, 0.8, 0.6), 450, radius=1.0)
    haze(0.012, (1.0, 0.8, 0.6), size=40)
    camera(s, (0, -8.5, 2.1), (-0.6, 3.4, 1.5), lens=33)


def chapel(s):
    """The palace chapel, the candles burned low; Aldous by the basin."""
    stone = shades((0.34, 0.33, 0.36), grain=0.35)
    room(s, 16, 14, 9, shades((0.3, 0.29, 0.32), n=1, grain=0.35), shades((0.24, 0.23, 0.25), n=1, grain=0.4))
    for y in (-2, 4, 10):
        for sx in (-1, 1):
            column(sx * 4.6, y, 7.6, stone, r=0.5)
    box((0, 13.7, 5.2), (1.6, 0.1, 6.4), [mat((0.45, 0.55, 0.9), emit=1.7)], bevel=0)  # the east window
    for z in (3.6, 5.2, 6.8):
        box((0, 13.6, z), (1.7, 0.12, 0.1), stone, bevel=0)
    box((0, 13.6, 5.2), (0.1, 0.12, 6.4), stone, bevel=0)
    bpy.ops.object.light_add(type='SPOT', location=(0, 13, 6), rotation=(math.radians(62), 0, math.pi))
    l = bpy.context.object.data
    l.color, l.energy, l.spot_size = (0.55, 0.65, 1.0), 9000, 0.5
    cone((0, 6, 0.55), 0.35, 0.5, 1.1, stone[0], verts=10)  # the memorial basin
    ball((0, 6, 1.15), 0.75, stone[0], scale=(1, 1, 0.35))
    ball((0, 6, 1.3), 0.6, mat((0.2, 0.3, 0.5), rough=0.05), scale=(1, 1, 0.05))
    for x, y in ((-2.4, 7), (2.4, 7), (-3.2, 3), (3.2, 3), (-1.2, 9.5), (1.2, 9.5), (-2.8, -1), (2.8, -1)):
        box((x, y, 0.5), (0.08, 0.08, 1.0), [mat((0.3, 0.25, 0.1))], bevel=0)
        candle(x, y, 1.0, 70)
    person(1.6, 5.6, (0.5, 0.1, 0.1), h=1.8, hair=(0.75, 0.75, 0.75))  # Aldous, in full uniform
    figure(-1.0, -1.8, HERO, pack=False, staff=False, hood=True)
    haze(0.02, (0.8, 0.85, 1.0), size=40)
    camera(s, (0, -10, 2.2), (0, 6, 3.4), lens=26)


def elf_grove(s):
    """The boundary grove: nine white stones, three of them lost to moss."""
    bark = shades((0.14, 0.12, 0.1), grain=0.4)
    leaf = shades((0.05, 0.24, 0.1), n=8, spread=0.5)
    moss = shades((0.12, 0.28, 0.08), spread=0.3)
    white = shades((0.9, 0.9, 0.86), n=3, spread=0.04, grain=0.1)
    ground(shades((0.14, 0.16, 0.07), n=1, grain=0.4))
    blades((-14, 14, -13, 8), 9000, 0.3, moss)
    blades((-10, 10, -8, 4), 300, 0.4, shades((0.9, 0.9, 1.0), n=2), w=0.06)  # white flowers
    for i in range(9):
        a = math.pi * (0.08 + i * 0.105)
        x, y = math.cos(a) * 7.5, 1 + math.sin(a) * 4.5
        h = 1.5 + (i % 3) * 0.3
        box((x, y, h / 2), (0.7, 0.5, h), moss if i > 5 else white, rot=(random.uniform(-0.06, 0.06), random.uniform(-0.06, 0.06), a),
            bevel=0.15)
        if i > 5:
            foliage((x, y - 0.2, h * 0.7), (0.3, 0.2, 0.4), 8, 0.3, moss)
    for x, y in ((-9, 7), (9, 8), (-12, -2), (12, -3), (-4, 12), (5, 13), (0, 16)):
        trunk(x, y, 14, bark, r=0.7)
    for x, y in ((-15, 9), (15, 10), (-8, 18), (9, 20)):
        tree(x, y, 12, bark, leaf)
    foliage((0, 4, 10.5), (9, 6, 1.0), 90, 1.8, leaf)
    person(7.2, 0.8, (0.6, 0.75, 0.6), h=1.8, hair=(0.85, 0.85, 0.8), skirt=True)  # Sael
    blob((6.4, 0.6, 0.3), 0.35, shades((0.5, 0.36, 0.16)), squash=0.7)  # the basket of pears
    for dx in (-0.12, 0.05, 0.15):
        ball((6.4 + dx, 0.55, 0.55), 0.09, mat((0.7, 0.75, 0.25)))
    figure(-1.2, -3.2, HERO)
    sun((math.radians(40), 0, math.radians(-30)), (0.9, 1.0, 0.75), 9)
    sky(s, (0.25, 0.5, 0.55), (0.55, 0.72, 0.6), 0.6)
    haze(0.007, (0.8, 1.0, 0.8))
    camera(s, (0, -13, 2.0), (0, 2, 2.8), lens=30)


def forge(s):
    """The liar's red: a hoop at heat in a dwarf's workshop."""
    stone = shades((0.26, 0.25, 0.27), grain=0.35)
    wood = shades((0.2, 0.13, 0.08), grain=0.4)
    iron = mat((0.07, 0.07, 0.08), rough=0.4)
    room(s, 14, 6, 4.2, shades((0.22, 0.21, 0.23), n=1, grain=0.4), shades((0.14, 0.13, 0.13), n=1, grain=0.5), y0=-10)
    box((-3.4, 4.6, 0.6), (3.2, 2.2, 1.2), stone)  # the hearth
    box((-3.4, 4.5, 1.24), (2.4, 1.5, 0.1), [mat((1.0, 0.35, 0.05), emit=2.6)], bevel=0)
    cone((-3.4, 4.8, 3.2), 1.9, 0.5, 2.0, stone[0], verts=4, rot=(0, 0, math.pi / 4))  # the hood
    lamp((-3.0, 2.6, 2.2), (1.0, 0.45, 0.15), 500, radius=0.5)
    box((0.6, 2.2, 0.35), (0.6, 0.5, 0.7), wood)  # anvil on its block
    box((0.6, 2.2, 0.82), (0.9, 0.34, 0.24), [iron])
    cone((1.25, 2.2, 0.84), 0.11, 0.02, 0.5, iron, rot=(0, math.pi / 2, 0))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.3, minor_radius=0.035, location=(0.55, 2.1, 1.0),
                                     rotation=(0.3, 0.2, 0))
    bpy.context.object.data.materials.append(mat((1.0, 0.3, 0.08), emit=14))  # the hoop
    lamp((0.55, 1.7, 1.3), (1.0, 0.4, 0.15), 60)
    for i in range(7):  # tools on the wall
        box((2.6 + i * 0.5, 5.7, 2.2 + (i % 3) * 0.12), (0.08, 0.06, 0.9 + (i % 2) * 0.3), [iron], bevel=0)
    box((4.2, 5.6, 2.9), (4, 0.3, 0.08), wood)
    box((4.6, 3.6, 0.35), (1.8, 0.8, 0.7), wood)  # the quench trough
    ball((4.6, 3.6, 0.68), 0.5, mat((0.1, 0.16, 0.22), rough=0.05), scale=(1.6, 0.7, 0.03))
    box((-6.2, 2.4, 0.5), (0.9, 1.6, 1.0), wood)  # bellows
    figure(-0.5, 1.5, (0.4, 0.22, 0.1), h=1.25, pack=False, staff=False, hood=False)  # at the anvil
    box((-5.6, -0.6, 0.02), (1.0, 0.3, 0.02), [mat((0.85, 0.8, 0.65))], bevel=0)  # the miller's note
    lamp((1.5, -2, 3.2), (1.0, 0.8, 0.6), 350, radius=1.0)
    haze(0.014, (1.0, 0.6, 0.35), size=40)
    camera(s, (0, -8.5, 2.0), (-0.8, 3.4, 1.6), lens=34)


def fountain_square(s):
    """A public fountain: crowds are safer than alleys."""
    countryside(s, 'dusk')
    plaster = shades((0.36, 0.3, 0.3), grain=0.3)
    roof = shades((0.2, 0.09, 0.12))
    stone = shades((0.4, 0.37, 0.38), grain=0.3)
    ground(shades((0.26, 0.22, 0.24), n=1, grain=0.4, scale=14), bumps=0.05)
    rocks((-14, 14, -8, 6), 170, 0.22, shades((0.28, 0.24, 0.26), grain=0.3))
    for x, w, h in ((-14, 6, 5.5), (-7.5, 6, 7), (-1, 6, 5), (5.5, 6, 7.5), (12.5, 7, 5.6)):
        house(x, 13, w, 5, h, plaster, roof)
        window(x - w * 0.2, 10.46, h * 0.75, glow=12)
    cone((0, 3, 0.35), 2.3, 2.2, 0.7, stone[0], verts=16)
    ball((0, 3, 0.68), 2.0, mat((0.3, 0.45, 0.6), rough=0.08), scale=(1, 1, 0.04))
    cone((0, 3, 1.4), 0.3, 0.2, 1.6, stone[1])
    ball((0, 3, 2.3), 0.8, stone[2], scale=(1, 1, 0.3))
    cone((0, 3, 2.9), 0.12, 0.08, 0.9, stone[1])
    for a in range(6):  # water falling
        box((math.cos(a) * 0.75, 3 + math.sin(a) * 0.75, 1.5), (0.05, 0.05, 1.6), [mat((0.7, 0.85, 1.0), emit=0.6)],
            bevel=0)
    for _ in range(14):
        a = random.uniform(0, 6.3)
        r = random.uniform(4.5, 9)
        person(math.cos(a) * r, 3.5 + abs(math.sin(a)) * r * 0.6, random.choice(DRAB), h=random.uniform(1.3, 1.8),
               skirt=random.random() < 0.4)
    person(-2.6, 1.2, DRAB[1], h=1.3)  # the apprentice
    figure(-1.2, 0.2, (0.16, 0.1, 0.14), pack=False, staff=False, hood=True)
    ball((-1.2, 0.02, 1.36), 0.05, mat((1.0, 0.4, 0.1), emit=20))  # ember-light under the collar
    disk((-55, 250, 36), 11, (1.0, 0.6, 0.3), 9)
    for i in range(4):
        cloud(-60 + i * 48, 220, 80 + (i % 2) * 24, 10, (1.0, 0.45, 0.28), emit=1.2)
    haze(0.006, (1.0, 0.6, 0.5), size=260)
    camera(s, (0, -13, 2.6), (0, 5, 3.6), lens=30)


def family_table(s):
    """The good bowl with the blue line: nobody says it is a farewell."""
    wood = shades((0.3, 0.2, 0.11), grain=0.4)
    room(s, 11, 5.5, 3.2, shades((0.5, 0.44, 0.34), n=1, grain=0.3), shades((0.24, 0.17, 0.1), n=1, grain=0.4), y0=-9)
    beams(11, 3.2, wood, range(-6, 6, 2))
    box((2.6, 5.25, 1.9), (1.3, 0.1, 1.1), [mat((0.95, 0.9, 0.7), emit=1.5)], bevel=0)  # morning in the window
    box((2.6, 5.2, 1.9), (0.08, 0.12, 1.1), wood, bevel=0)
    box((2.6, 5.2, 1.9), (1.3, 0.12, 0.08), wood, bevel=0)
    lamp((2.2, 3.2, 2.4), (1.0, 0.92, 0.75), 220, radius=0.5)
    hearth(-3, 5.3, shades((0.32, 0.3, 0.3), grain=0.35), 300)
    table(0, 1.6, 3.4, 1.3, wood)
    ball((0, 1.2, 0.92), 0.17, mat((0.92, 0.92, 0.9), rough=0.3), scale=(1, 1, 0.6))  # the good bowl
    bpy.ops.mesh.primitive_torus_add(major_radius=0.165, minor_radius=0.015, location=(0, 1.2, 0.97))
    bpy.context.object.data.materials.append(mat((0.1, 0.2, 0.7)))
    for x in (-1.1, 1.1):
        ball((x, 1.9, 0.9), 0.13, mat((0.5, 0.3, 0.15)), scale=(1, 1, 0.6))
    person(-1.4, 3.6, (0.4, 0.3, 0.45), h=1.6, hair=(0.3, 0.2, 0.12), skirt=True)  # mother, standing
    person(1.2, 2.7, (0.3, 0.36, 0.2), h=1.25, hair=(0.4, 0.38, 0.36))  # father
    person(-0.3, 2.7, (0.6, 0.4, 0.2), h=0.95)  # the younger one
    figure(0, 0.5, HERO, h=1.3, pack=False, staff=False, hood=False)
    box((0, 0.5, 0.3), (0.5, 0.5, 0.6), wood)
    box((-4.6, 2, 1.6), (0.4, 2.4, 0.07), wood)  # a shelf of crocks
    for i in range(4):
        cone((-4.6, 1.2 + i * 0.55, 1.8), 0.14, 0.1, 0.34, mat((0.5, 0.3, 0.16)), verts=10)
    haze(0.01, (1.0, 0.9, 0.7), size=40)
    camera(s, (0, -7.5, 2.0), (0, 3, 1.5), lens=26)


def talbot_farm(s):
    """Talbot farm: smoke from the chimney now, and laundry on a line."""
    countryside(s, 'gold')
    bark, leaf = shades(BARK, grain=0.4), shades((0.1, 0.32, 0.07), n=8, spread=0.45)
    wood, thatch = shades((0.36, 0.24, 0.14), grain=0.4), shades((0.55, 0.42, 0.18), grain=0.3)
    meadow(area=(-30, 30, -13, 40), n=16000)
    blades((-20, 20, -12, 10), 400, 0.5, shades((0.9, 0.8, 0.3), n=2), w=0.07)
    house(-6, 9, 7, 5, 2.9, shades((0.7, 0.62, 0.48), grain=0.2), thatch)
    for i in range(6):  # chimney smoke
        blob((-4 + i * 0.5, 9, 6.4 + i * 0.9), 0.4 + i * 0.12, [mat((0.85, 0.83, 0.8))]).visible_shadow = False
    for i in range(3):  # the well
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.9, depth=0.3, location=(5, 5, 0.5 + i * 0.3))
        bpy.context.object.data.materials.append(random.choice(shades(STONE, grain=0.3)))
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.35, radius2=0.2, depth=6, location=(7.2, 5.6, 2.8),
                                    rotation=(0, -0.35, 0))  # the pear tree, leaning over it
    bpy.context.object.data.materials.append(bark[0])
    foliage((5.6, 5.6, 6.2), (1.6, 1.4, 0.8), 22, 1.3, leaf)
    for _ in range(10):
        ball((5.6 + random.uniform(-2, 2), 5.0, 5.6 + random.uniform(-0.8, 0.8)), 0.14, mat((0.8, 0.8, 0.25)))
    for x in range(-14, 15, 2):  # the fence, still crooked
        box((x, -0.4, 0.8), (0.14, 0.14, 1.3), wood, rot=(random.uniform(-0.2, 0.2), random.uniform(-0.2, 0.2), 0))
    box((0, -0.4, 1.0), (28, 0.08, 0.12), wood, rot=(0, 0.02, 0))
    for x in (-1.5, 3.2):
        box((x, 3.4, 1.2), (0.1, 0.1, 2.4), wood)
    box((0.85, 3.4, 2.3), (4.7, 0.03, 0.03), wood, bevel=0)
    for i, c in enumerate(((0.92, 0.9, 0.85), (0.6, 0.2, 0.18), (0.9, 0.88, 0.8), (0.25, 0.35, 0.6), (0.92, 0.9, 0.85))):
        box((-0.9 + i * 0.85, 3.4, 1.8 - (i % 2) * 0.1), (0.6, 0.03, 0.9 + (i % 2) * 0.2), [mat(c)],
            rot=(0, random.uniform(-0.1, 0.1), 0), bevel=0)
    person(-10.5, 3.8, (0.5, 0.3, 0.2), h=1.65, hair=(0.3, 0.16, 0.07), tool=1.2)  # Mira, splitting kindling
    box((-9.6, 3.6, 0.3), (0.5, 0.5, 0.6), bark)
    person(8.6, 1.4, (0.3, 0.3, 0.5), h=1.0)  # the boy
    ball((9.8, 1.2, 0.22), 0.18, mat((0.9, 0.88, 0.82)), scale=(1.3, 1, 1))  # the one-winged hen
    for x, y in ((14, 12), (-16, 14), (20, 22), (-22, 24)):
        tree(x, y, 8, bark, leaf)
    figure(1.4, -3.4, HERO)
    disk((45, 250, 40), 11, (1.0, 0.88, 0.6), 9)
    for i in range(4):
        cloud(-70 + i * 50, 220, 80 + (i % 2) * 22, 10, (1, 0.9, 0.78), emit=0.8)
    haze(0.005, (1.0, 0.88, 0.7), size=260)
    camera(s, (0, -14, 2.6), (0, 4, 3.4), lens=30)


def rooftop(s):
    """Petra on the customs-house roof, the market still dark below."""
    countryside(s, 'predawn')
    slate = shades((0.2, 0.2, 0.26), grain=0.3)
    plaster, roof = shades((0.3, 0.27, 0.28), grain=0.3), shades((0.16, 0.12, 0.15))
    ground(shades((0.16, 0.15, 0.17), n=1, grain=0.4), bumps=0.05)
    box((0, -6, 9.2), (40, 12, 0.4), slate, rot=(-0.22, 0, 0), bevel=0)  # the roof we sit on
    for x in (-9, 8.5):
        box((x, -3, 11.2), (1.2, 1.2, 2.6), plaster)  # chimneys
    figure(1.6, -0.6, (0.4, 0.14, 0.2), h=1.25, pack=False, staff=False, hood=False, z=10.2)  # Petra
    ball((2.1, -0.7, 10.85), 0.07, mat((0.75, 0.8, 0.25)))  # the stolen pear
    figure(-1.8, -1.6, HERO, h=1.5, staff=False, z=10.0)
    for i in range(46):
        x, y = random.uniform(-45, 45), random.uniform(16, 80)
        w = random.uniform(4, 7)
        hut(x, y, 0, w, random.uniform(4, 6), random.uniform(3, 6.5), plaster, roof, lit=random.random() < 0.18)
    for i in range(10):  # market stalls, shut
        hut(-14 + i * 3.2, 10 + (i % 2) * 3, 0, 2.4, 2, 1.6, shades((0.3, 0.2, 0.12)), shades((0.5, 0.2, 0.16)),
            lit=False)
    tower(22, 60, 2.4, 14, shades((0.28, 0.27, 0.3), grain=0.3), lit=False, roof=roof)
    crows = []
    for _ in range(9):
        x, z, w = random.uniform(-30, 30), random.uniform(14, 24), random.uniform(0.5, 0.9)
        crows += [(x - w, 30, z + w * 0.4), (x, 30, z), (x, 30, z + w * 0.15), (x + w, 30, z + w * 0.4), (x, 30, z),
                  (x, 30, z + w * 0.15)]
    mesh(crows, [(i, i + 1, i + 2) for i in range(0, len(crows), 3)], mat((0.01, 0.01, 0.015)))
    disk((10, 250, 26), 10, (1.0, 0.85, 0.6), 8)
    for i in range(4):
        cloud(-70 + i * 46, 220, 60 + (i % 2) * 24, 10, (1.0, 0.7, 0.55), emit=0.8)
    haze(0.004, (1.0, 0.8, 0.7), size=260)
    camera(s, (0, -12, 12.6), (0.5, 14, 5.0), lens=26)



def sick_field(s):
    """Wanderer, the village past the rise: a field that should be waist
    high and is not, and a farmer looking at it like a wound."""
    countryside(s, 'grey')
    bark, leaf = shades(BARK, grain=0.4), shades((0.08, 0.28, 0.07), n=8, spread=0.45)
    plaster, thatch = shades((0.66, 0.6, 0.48), grain=0.2), shades((0.5, 0.4, 0.2), grain=0.3)
    meadow((0.13, 0.22, 0.08), area=(-30, 30, -13, 40), n=11000)
    # The field in rows: ankle-high and yellow at the tips, with gaps.
    for row in range(-9, 10):
        y0 = -2 + row * 0.0
        x = row * 1.4
        blades((x - 0.35, x + 0.35, -3, 12), 900, 0.32, shades((0.62, 0.55, 0.2), n=6, spread=0.35), w=0.035)
    for x0, x1, y0, y1 in ((-26, -15, 14, 22), (15, 26, 13, 21)):  # healthy neighbours, far off
        blades((x0, x1, y0, y1), 3000, 0.8, shades((0.45, 0.5, 0.15), n=5, spread=0.3), w=0.04)
    strip(-16, -14, -12, 40, 1.2, 0.8, mat((0.4, 0.31, 0.2), grain=0.3))
    for x in range(-12, 13, 2):  # the field's edge fence
        box((x, -4.2, 0.6), (0.12, 0.12, 1.0), shades((0.3, 0.2, 0.12), grain=0.4), rot=(random.uniform(-0.12, 0.12), 0, 0))
    box((0, -4.2, 0.85), (24.4, 0.07, 0.1), shades((0.3, 0.2, 0.12), grain=0.4))
    for x, y, w, h in ((-6, 22, 5, 2.6), (1, 24, 6, 3.0), (8, 21, 5, 2.5), (14, 26, 4.5, 2.4)):
        house(x, y, w, 4, h, plaster, thatch, lit=False)
    for x, y in ((-12, 20), (18, 22), (-2, 30)):
        tree(x, y, 7, bark, leaf)
    person(3.2, -4.9, (0.42, 0.34, 0.22), h=1.75, tool=1.9)  # the farmer, not working it
    figure(-5.5, -9.0, HERO, h=1.6)
    for i in range(5):
        cloud(-80 + i * 40, 200, 78 + (i % 2) * 18, 13, (0.6, 0.6, 0.58))
    haze(0.007, (0.85, 0.84, 0.76), size=260)
    camera(s, (-1, -12, 2.2), (2.0, 6, 1.6), lens=30)


def ferrick_cart(s):
    """Wanderer: Old Ferrick on the tailgate of a cart loaded past belief."""
    countryside(s, 'gold')
    plaster, roof = shades((0.68, 0.6, 0.46), grain=0.25), shades((0.4, 0.2, 0.14), grain=0.3)
    wood = shades((0.36, 0.22, 0.12), grain=0.4)
    ground(shades((0.45, 0.38, 0.28), n=1, grain=0.15, scale=40), bumps=0.05)
    rocks((-12, 12, -8, 6), 180, 0.2, shades((0.42, 0.38, 0.32), grain=0.3))
    for x, w, h in ((-13, 6, 3.6), (-6.5, 5.5, 4.6), (0, 6, 3.8), (6.5, 5.5, 4.8), (13, 6, 3.4)):
        house(x, 11, w, 5, h, plaster, roof, lit=False)
    for i in range(3):  # the well
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.8, depth=0.3, location=(-6, 5, 0.2 + i * 0.3))
        bpy.context.object.data.materials.append(random.choice(plaster))
    wagon(2.2, 2.0, wood, shades((0.7, 0.62, 0.45), grain=0.2))
    # More goods than should fit: crates, sacks, pots, a rolled rug, a chair.
    stack = shades((0.5, 0.34, 0.18), grain=0.4)
    for i, (dx, dz, w) in enumerate(((-0.9, 2.1, 0.8), (0.1, 2.2, 0.9), (1.0, 2.0, 0.7), (-0.4, 2.9, 0.7),
                                      (0.6, 2.85, 0.6), (0.1, 3.5, 0.55), (-1.1, 2.8, 0.5))):
        box((2.2 + dx, 2.0 + (i % 3 - 1) * 0.3, dz), (w, 0.7, w * 0.8), stack, rot=(0, 0, random.uniform(-0.2, 0.2)))
    for dx in (-1.4, 1.5):
        blob((2.2 + dx, 1.4, 1.6), 0.45, shades((0.62, 0.52, 0.32)), squash=0.8)  # sacks
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.22, depth=2.6, location=(2.2, 2.6, 3.95),
                                        rotation=(0, math.pi / 2, 0.2))
    bpy.context.object.data.materials.append(mat((0.55, 0.16, 0.12), grain=0.3))  # the rug
    for dx in (-0.6, 0.4, 1.1):
        jar(2.2 + dx, 1.2 + dx * 0.1, shades((0.6, 0.36, 0.22), grain=0.3), h=0.6)
    box((4.1, 1.7, 2.6), (0.5, 0.5, 0.05), wood, bevel=0)  # a chair, legs up
    for dx, dy in ((-0.2, -0.2), (0.2, -0.2), (-0.2, 0.2), (0.2, 0.2)):
        box((4.1 + dx, 1.7 + dy, 2.85), (0.05, 0.05, 0.5), wood, bevel=0)
    body(3.95, 0.95, 1.55, (0.3, 0.42, 0.3), hair=(0.92, 0.9, 0.86), z=0.55)  # Ferrick, sitting high
    box((1.0, 0.6, 0.4), (0.1, 0.9, 0.8), wood, rot=(0.5, 0, 0))  # the cart shafts down
    for a, c in ((0.0, DRAB[2]), (2.3, DRAB[4])):
        person(-9 + a, 6.5, c, h=1.6)
    figure(-3.4, -3.2, HERO)
    disk((-60, 250, 40), 10, (1.0, 0.92, 0.7), 8)
    for i in range(4):
        cloud(-70 + i * 46, 220, 80 + (i % 2) * 20, 10, (1, 0.95, 0.88), emit=0.7)
    haze(0.005, (1.0, 0.9, 0.75), size=260)
    camera(s, (2.0, -5.6, 2.0), (3.2, 2, 2.1), lens=30)


def tollkeeper_road(s):
    """Wanderer: where the trees pinch the road, a man dressed too well
    for a bandit steps out to name his price."""
    countryside(s, 'day')
    bark = shades((0.12, 0.09, 0.06), grain=0.4)
    leaf = shades((0.06, 0.2, 0.08), n=8, spread=0.4)
    meadow((0.14, 0.26, 0.09), area=(-30, 30, -13, 30), n=12000)
    strip(0, -14, 0.5, 50, 1.6, 0.9, mat((0.4, 0.32, 0.22), grain=0.3))
    for x in range(-30, 31, 3):  # the trees close in from both sides
        if abs(x) > 3:
            (pine if x % 2 else tree)(x + (x % 4) * 0.5, 3 + abs(x) * 0.18 + (x % 5) * 1.2, 9 + x % 3, bark, leaf)
    for x in range(-32, 33, 4):
        pine(x + 1.5, 18 + (x % 7), 11, bark, leaf)
    # The tollkeeper: good red coat, gold at the hem, a hat, a ledger.
    body(0.3, 4.2, 1.85, (0.5, 0.08, 0.1), hair=(0.06, 0.05, 0.05), cloak=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.3, depth=0.04, location=(0.3, 4.2, 1.85 * 1.0))
    bpy.context.object.data.materials.append(mat((0.06, 0.05, 0.06)))
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.17, depth=0.26, location=(0.3, 4.2, 1.85 * 1.07))
    bpy.context.object.data.materials.append(mat((0.06, 0.05, 0.06)))
    box((0.3, 4.2, 1.85 * 0.44), (1.85 * 0.32, 1.85 * 0.19, 0.04), [mat((0.8, 0.62, 0.2), rough=0.4)], bevel=0)
    box((0.62, 3.95, 1.85 * 0.5), (0.2, 0.06, 0.26), [mat((0.15, 0.1, 0.08))], bevel=0)  # the ledger
    box((-1.3, 5.0, 1.0), (0.12, 0.12, 1.9), bark)  # a post with a lantern, his toll booth
    box((-1.3, 5.0, 2.0), (0.3, 0.3, 0.35), [mat((0.2, 0.18, 0.12))])
    lamp((-1.3, 4.8, 2.0), (1.0, 0.7, 0.35), 40, 0.1)
    figure(-1.3, -0.6, HERO, h=1.6)
    for i in range(4):
        cloud(-70 + i * 46, 220, 80 + (i % 2) * 20, 11, (1, 1, 1), emit=0.7)
    haze(0.006, (0.85, 0.9, 0.95), size=260)
    camera(s, (0.2, -4.0, 1.9), (0.1, 5, 1.9), lens=32)


def civilian_morning(s):
    """Civilian: Aldenmoor before light, everyone awake and pretending not."""
    countryside(s, 'predawn')
    bark, leaf = shades(BARK, grain=0.4), shades((0.08, 0.26, 0.08), n=8, spread=0.45)
    plaster, thatch = shades((0.66, 0.58, 0.46), grain=0.2), shades((0.46, 0.36, 0.18), grain=0.3)
    wood = shades((0.32, 0.2, 0.11), grain=0.4)
    meadow((0.12, 0.2, 0.09), area=(-30, 30, -13, 40), n=11000)
    house(0, 6, 6.5, 4.5, 2.8, plaster, thatch, lit=True)
    window(-2.0, 3.7, 1.5)
    for x in range(-14, 15, 2):
        if abs(x) > 1:
            box((x, 0.6, 0.6), (0.12, 0.12, 1.0), wood, rot=(random.uniform(-0.1, 0.1), 0, 0))
    box((-8, 0.6, 0.85), (12.2, 0.07, 0.1), wood)
    box((8, 0.6, 0.85), (12.2, 0.07, 0.1), wood)
    box((-1.6, 3.3, 0.3), (0.55, 0.35, 0.6), [mat((0.36, 0.24, 0.12))])  # the pack, packed
    for x in range(-12, 13, 3):  # stooks from last season, far rows
        tent(x + 0.5, 16 + (x % 2) * 2, shades((0.6, 0.48, 0.2)), r=0.7, h=1.3)
    tree(-9, 8, 7, bark, leaf)
    tree(10, 10, 8, bark, leaf)
    for i in range(3):  # the well
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.7, depth=0.3, location=(6, 2.5, 0.2 + i * 0.3))
        bpy.context.object.data.materials.append(random.choice(plaster))
    strip(0, -14, -0.6, 3.6, 0.9, 0.7, mat((0.36, 0.3, 0.22), grain=0.3))
    figure(-0.5, -2.8, HERO, h=1.6, staff=False)
    disk((60, 250, 8), 10, (1.0, 0.8, 0.6), 6)
    for i in range(4):
        cloud(-70 + i * 46, 220, 60 + (i % 2) * 24, 10, (1.0, 0.72, 0.58), emit=0.7)
    haze(0.005, (1.0, 0.82, 0.72), size=260)
    camera(s, (0, -11, 2.2), (0, 6, 2.6), lens=30)


def rhosyn_roof(s):
    """Rhosyn on the ridge of the hedge-inn, losing an argument with a
    hornets' nest; the innkeeper below with his arms folded."""
    countryside(s, 'day')
    bark, leaf = shades(BARK, grain=0.4), shades((0.08, 0.3, 0.08), n=8, spread=0.45)
    plaster, thatch = shades((0.72, 0.66, 0.54), grain=0.2), shades((0.55, 0.43, 0.2), grain=0.3)
    ground(shades((0.4, 0.34, 0.24), n=1, grain=0.15, scale=40), bumps=0.05)
    house(0, 6, 7, 5, 3.0, plaster, thatch, lit=False)
    person(-0.8, 6.0, (0.42, 0.26, 0.14), h=1.6, hair=(0.75, 0.2, 0.08), z=5.85)  # Rhosyn on the ridge
    blob((1.7, 3.05, 2.45), 0.55, shades((0.62, 0.6, 0.56), grain=0.3), squash=1.35)  # the nest
    box((2.6, 3.0, 1.6), (0.05, 0.6, 0.45), [mat((0.6, 0.5, 0.3))], bevel=0)  # the inn sign
    person(3.4, 0.4, (0.5, 0.48, 0.44), h=1.8)  # the innkeeper, arms folded
    box((-4.2, 2.0, 1.5), (0.1, 0.1, 3.0), shades((0.3, 0.2, 0.1)), rot=(0, 0.35, 0), bevel=0)  # her ladder
    for x in range(-14, 15, 2):  # the hedge
        if abs(x) > 6:
            foliage((x, 4 + (x % 3), 0.8), (1.0, 0.7, 0.6), 10, 0.6, leaf)
    tree(-11, 12, 8, bark, leaf)
    tree(12, 13, 9, bark, leaf)
    figure(-2.8, -2.6, HERO, h=1.6)
    for i in range(4):
        cloud(-70 + i * 46, 220, 80 + (i % 2) * 20, 11, (1, 1, 1), emit=0.7)
    haze(0.004, (0.9, 0.92, 0.95), size=260)
    camera(s, (-1, -10, 2.4), (0.3, 6, 3.6), lens=30)


def orin_hospital(s):
    """Orin's hospital: a wagon tilt between two carts, a door on two
    barrels for a table, and a carter's thumb."""
    countryside(s, 'grey')
    wood = shades((0.34, 0.22, 0.12), grain=0.4)
    canvas = shades((0.72, 0.68, 0.58), grain=0.2)
    meadow((0.16, 0.24, 0.1), area=(-30, 30, -13, 40), n=9000)
    wagon(-3.4, 4.5, wood, canvas)
    wagon(3.4, 4.5, wood, canvas)
    box((0, 4.0, 2.5), (5.6, 3.2, 0.05), canvas, rot=(0.08, 0, 0), bevel=0)  # the tilt between them
    for x in (-2.6, 2.6):
        box((x, 2.5, 1.2), (0.08, 0.08, 2.4), wood, bevel=0)
    for x in (-0.8, 0.8):  # two barrels and a door
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.32, depth=0.8, location=(x, 1.6, 0.4))
        bpy.context.object.data.materials.append(random.choice(wood))
    box((0, 1.6, 0.84), (2.2, 0.95, 0.07), wood)
    person(0.1, 2.4, (0.8, 0.8, 0.82), h=1.75, hair=(0.05, 0.04, 0.04))  # Orin, in his white
    person(1.7, 1.2, DRAB[0], h=1.15)  # the carter on the cask
    for x in (-1.6, -0.4, 0.8):  # those lying under the tilt
        blob((x, 5.0, 0.35), 0.5, shades((0.5, 0.44, 0.36)), squash=0.5)
    for i in range(3):  # the well, uphill
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.7, depth=0.3, location=(9, 13, 1.2 + i * 0.3))
        bpy.context.object.data.materials.append(random.choice(shades((0.5, 0.48, 0.42))))
    figure(-3.4, -2.4, HERO, h=1.6)
    for i in range(5):
        cloud(-80 + i * 40, 200, 80 + (i % 2) * 16, 13, (0.7, 0.72, 0.72))
    haze(0.006, (0.86, 0.88, 0.86), size=260)
    camera(s, (-1.2, -8, 2.1), (0.2, 3, 1.5), lens=30)


def yeva_market(s):
    """The Salt Road market waking from the centre out, and road-bread on
    the shared stone by the gate."""
    countryside(s, 'gold')
    plaster, roof = shades((0.66, 0.56, 0.42), grain=0.25), shades((0.42, 0.2, 0.14), grain=0.3)
    wood = shades((0.36, 0.22, 0.12), grain=0.4)
    ground(shades((0.48, 0.42, 0.34), n=1, grain=0.15, scale=40), bumps=0.05)
    awnings = [shades(c, n=2) for c in ((0.6, 0.18, 0.14), (0.2, 0.36, 0.5), (0.7, 0.58, 0.2), (0.3, 0.45, 0.28))]
    for i, x in enumerate((-9, -5.5, -2, 2, 5.5, 9)):  # stalls
        y = 5 + (i % 2) * 1.2
        table(x, y, 2.6, 1.1, wood, h=0.9)
        box((x, y - 0.3, 2.2), (2.9, 1.6, 0.06), awnings[i % 4], rot=(0.3, 0, 0), bevel=0)
        for dx in (-1.2, 1.2):
            box((x + dx, y + 0.4, 1.1), (0.08, 0.08, 2.2), wood, bevel=0)
        for k in range(3):
            blob((x - 0.8 + k * 0.8, y, 1.05), 0.22, shades((0.75, 0.55, 0.28)), squash=0.7)
        person(x + 0.3, y + 1.0, random.choice(DRAB), h=1.6)
    for x in range(-14, 15, 5):
        hut(x, 14, 0, 4.6, 4, random.uniform(3.4, 5), plaster, roof, lit=random.random() < 0.5)
    for x in (-2.2, 2.2):  # the gate
        box((x, -0.8, 1.9), (0.8, 0.8, 3.8), shades((0.5, 0.46, 0.4), grain=0.3))
    box((0, -0.8, 4.0), (5.2, 0.9, 0.5), shades((0.5, 0.46, 0.4), grain=0.3))
    blob((3.6, -1.6, 0.35), 0.6, shades((0.55, 0.52, 0.46), grain=0.3), squash=0.6)  # the shared stone
    for k in range(5):  # road-bread
        ball((3.3 + (k % 3) * 0.25, -1.7 + (k // 3) * 0.2, 0.72), 0.08, mat((0.8, 0.6, 0.3)))
    person(-1.0, 1.0, (0.55, 0.36, 0.2), h=1.7, hair=(0.3, 0.16, 0.07), skirt=True)  # Yeva
    figure(1.4, -3.4, HERO, h=1.6)
    disk((-60, 250, 30), 10, (1.0, 0.9, 0.7), 8)
    for i in range(4):
        cloud(-70 + i * 46, 220, 80 + (i % 2) * 20, 10, (1, 0.92, 0.82), emit=0.7)
    haze(0.005, (1.0, 0.9, 0.78), size=260)
    camera(s, (0.3, -9, 2.2), (0, 6, 2.2), lens=30)


def wanted_notice(s):
    """A notice on good paper nailed to a post: your height, your coat,
    the shoulder you carry your pack on."""
    countryside(s, 'grey')
    bark, leaf = shades(BARK, grain=0.4), shades((0.08, 0.26, 0.08), n=8, spread=0.45)
    meadow((0.14, 0.22, 0.1), area=(-30, 30, -13, 40), n=9000)
    strip(-2, -14, 3, 50, 1.2, 0.8, mat((0.4, 0.33, 0.24), grain=0.3))
    box((0, 0, 1.3), (0.22, 0.22, 2.6), shades((0.3, 0.2, 0.11), grain=0.4))  # the post
    box((0, -0.13, 1.75), (0.62, 0.02, 0.82), [mat((0.92, 0.88, 0.76))], bevel=0)  # the paper
    ink = mat((0.12, 0.1, 0.1))
    box((0, -0.145, 2.07), (0.42, 0.01, 0.06), [ink], bevel=0)  # SOUGHT
    box((-0.1, -0.145, 1.82), (0.22, 0.01, 0.26), [mat((0.55, 0.5, 0.44))], bevel=0)  # a likeness, poor
    for k in range(6):
        box((0.12 if k < 3 else 0, -0.145, 1.86 - k * 0.07), (0.2 if k < 3 else 0.46, 0.01, 0.018), [ink], bevel=0)
    for z in (2.13, 1.37):
        ball((0, -0.15, z), 0.02, mat((0.3, 0.3, 0.32), rough=0.4))  # nails
    for x, y in ((-8, 10), (7, 14), (-14, 20), (14, 9)):
        tree(x, y, 7, bark, leaf)
    for x in (-5, 4, 9):
        house(x, 26, 5, 4, 2.6, shades((0.6, 0.55, 0.46)), shades((0.45, 0.34, 0.2)), lit=False)
    figure(0.9, -1.2, HERO, h=1.7)
    for i in range(5):
        cloud(-80 + i * 40, 200, 80 + (i % 2) * 16, 13, (0.7, 0.72, 0.72))
    haze(0.006, (0.86, 0.88, 0.86), size=260)
    camera(s, (-0.6, -3.4, 1.8), (0.4, 1, 1.6), lens=30)


# --- through their eyes, the road, and the ends of things ------------------

def seated(x, y, cloth, h=1.6, hair=None, z=0.0, back=False):
    """Someone sitting on the ground (or on [z]), knees up."""
    f = 1 if back else -1
    skin = random.choice(SKINS)
    for _ in range(5):
        random.choice((0,))  # as in body()
    locks = hair or random.choice(HAIRS)
    b = Bits('seated', x, y, h)
    low = tone(cloth, 0.5)
    at = lambda dx, dy, dz: (x + dx * h, y + dy * h, z + dz * h)
    tube(b, [(*at(0, 0, 0.0), h * 0.15, h * 0.13), (*at(0, 0, 0.14), h * 0.115, h * 0.09), (*at(0, f * 0.01, 0.3), h * 0.135, h * 0.088),
             (*at(0, f * 0.015, 0.375), h * 0.138, h * 0.075), (*at(0, f * 0.02, 0.41), h * 0.055, h * 0.05)], cloth, 14)
    for s in (-1, 1):
        limb(b, [(*at(s * 0.085, f * 0.24, 0.02), h * 0.04), (*at(s * 0.09, f * 0.2, 0.3), h * 0.05)], low)
        limb(b, [(*at(s * 0.08, f * 0.02, 0.09), h * 0.06), (*at(s * 0.09, f * 0.2, 0.31), h * 0.05)], tone(low, 1.2))
    limb(b, [(*at(0, f * 0.02, 0.38), h * 0.04), (*at(0, f * 0.02, 0.45), h * 0.034)], skin, 8)
    b.done()
    ball(at(0, f * 0.015, 0.5), h * 0.1, mat(skin), scale=(0.9, 0.95, 1.1))
    ball(at(0, -f * 0.012, 0.526), h * 0.104, mat(locks), scale=(1, 1, 0.98))
    sit_dress(x, y, h, cloth, locks, back, z)


def dog(x, y, color=(0.2, 0.12, 0.07), s=1.0, d=1, sit=True):
    """Side on. One ear up, always."""
    m = mat(color)
    pale = mat((0.8, 0.72, 0.6))
    if sit:
        ball((x - d * 0.2 * s, y, 0.3 * s), 0.27 * s, m, scale=(1.1, 0.9, 1.0))
        ball((x, y, 0.55 * s), 0.21 * s, m, scale=(0.9, 0.9, 1.7), rot=(0, d * 0.3, 0))
        ball((x + d * 0.13 * s, y - 0.05 * s, 0.6 * s), 0.13 * s, pale, scale=(0.8, 0.9, 1.5))
        for k in (-0.09, 0.09):
            box((x + d * 0.16 * s, y + k * s, 0.22 * s), (0.08 * s, 0.08 * s, 0.44 * s), [m], bevel=0)
        cone((x - d * 0.55 * s, y, 0.16 * s), 0.07 * s, 0.03 * s, 0.5 * s, m, rot=(0, -d * 1.2, 0))
        head = (x + d * 0.2 * s, y, 1.0 * s)
    else:
        ball((x, y, 0.2 * s), 0.3 * s, m, scale=(1.6, 1.0, 0.6))
        head = (x + d * 0.5 * s, y - 0.1, 0.25 * s)
    ball(head, 0.18 * s, m)
    ball((head[0] + d * 0.2 * s, head[1], head[2] - 0.05 * s), 0.09 * s, pale, scale=(1.6, 1, 0.8))
    cone((head[0] - d * 0.08 * s, head[1] - 0.08 * s, head[2] + 0.22 * s), 0.08 * s, 0.01, 0.26 * s, m)
    ball((head[0] - d * 0.15 * s, head[1] + 0.05 * s, head[2] + 0.05 * s), 0.08 * s, m, scale=(1, 1, 1.5))


def lantern(x, y, z, color=(1.0, 0.62, 0.25), watts=60, r=0.16):
    # Dim enough to keep its colour: any brighter and it clips to white.
    ball((x, y, z), r, mat(color, emit=1.3), scale=(1, 1, 1.25))
    b = Bits('lantern', x, y, z)
    for k in (-1, 1):
        b.block((x, y, z + k * r * 1.25), (r * 1.7, r * 1.7, r * 0.35), (0.09, 0.07, 0.07))
        b.block((x + k * r * 0.95, y - r * 0.3, z), (r * 0.16, r * 0.16, r * 2.4), (0.09, 0.07, 0.07))
    b.block((x, y - r, z), (r * 0.14, r * 0.1, r * 2.2), (0.09, 0.07, 0.07))
    b.block((x, y, z + r * 1.8), (r * 0.5, r * 0.12, r * 0.7), (0.09, 0.07, 0.07))
    b.done()
    lamp((x, y - r - 0.25, z - 0.2), color, watts, radius=0.2)


def bed(x, y, wood, cloth, l=2.0, w=1.3, z=0.5):
    box((x, y, z * 0.6), (l, w, z), wood)
    box((x, y - 0.02, z), (l - 0.1, w - 0.05, 0.25), [mat(cloth)], bevel=0.06)
    box((x - l * 0.38, y, z + 0.2), (0.4, w * 0.7, 0.2), [mat((0.85, 0.83, 0.78))], bevel=0.06)
    b = Bits('bed', x, y)
    for k in range(4):
        b.block((x - l * 0.1 + k * l * 0.16, y - 0.02, z + 0.13), (0.09, w - 0.03, 0.012), tone(cloth, 0.6 if k % 2 else 1.5))
    b.block((x - l * 0.2, y - 0.02, z + 0.135), (0.2, w - 0.03, 0.02), (0.82, 0.8, 0.74))
    b.block((x - l / 2, y, z + 0.25), (0.1, w, 0.8), tone(paint_of(wood[0]), 0.8))
    b.done()


def thin_feast(s):
    """One onion, one lamp lit, and the whole village at the table."""
    countryside(s, 'night')
    stars(140)
    wood = shades((0.34, 0.22, 0.12), grain=0.4)
    plaster, thatch = shades((0.5, 0.44, 0.36), grain=0.2), shades((0.36, 0.28, 0.15), grain=0.3)
    ground(shades((0.26, 0.21, 0.14), n=1, grain=0.2), bumps=0.05)
    for x, y in ((-9, 9), (-2.5, 11), (4.5, 11), (11, 9)):
        house(x, y, 5, 4, 2.7, plaster, thatch, lit=x == 4.5)
    table(0, 1.6, 9, 1.2, wood)
    for i in range(9):
        person(-4.2 + i * 1.05, 2.8, random.choice(DRAB), h=random.choice((1.2, 1.5, 1.6)))
    for i in (0, 1, 3, 5, 7, 8):
        figure(-4.1 + i * 1.02, 0.4, random.choice(DRAB), h=random.choice((0.95, 1.25, 1.35)), pack=False, staff=False)
    for x in (-3, 0.2, 3.2):
        candle(x, 1.6, 0.84, 160)
    ball((1.2, 1.4, 0.95), 0.12, mat((0.75, 0.5, 0.3)))  # the onion
    box((5.4, 1.4, 0.2), (0.45, 0.45, 0.4), [mat((0.4, 0.4, 0.42))])  # Mira's bucket
    person(5.4, 1.4, (0.55, 0.3, 0.2), h=1.6, hair=(0.5, 0.25, 0.1), skirt=True, z=0.4)
    for x in (-5.2, 5.2):
        box((x, 3.4, 1.7), (0.1, 0.1, 3.4), wood, bevel=0)
    for i in range(7):
        t = i / 6
        lantern(-5.2 + t * 10.4, 3.4, 3.3 - math.sin(t * math.pi) * 0.7, watts=70, r=0.13)
    disk((-60, 250, 95), 8, (0.9, 0.93, 1.0), 5)
    haze(0.006, (0.6, 0.6, 0.8), size=260)
    camera(s, (0, -8.5, 2.6), (0, 3, 1.9), lens=30)


def stove_morning(s):
    """Hob Dunning on the floor against the stove, with Cob in his shirt."""
    wood = shades((0.26, 0.17, 0.1), grain=0.4)
    room(s, 8, 4.5, 3, shades((0.34, 0.31, 0.3), n=1, grain=0.3), shades((0.2, 0.15, 0.1), n=1, grain=0.4), y0=-8)
    beams(8, 3, wood, range(-4, 5, 2))
    iron = mat((0.09, 0.09, 0.1), rough=0.5)
    box((0, 3.6, 0.75), (1.4, 1.0, 1.3), [iron])
    box((0, 3.08, 0.8), (0.7, 0.06, 0.5), [mat((1.0, 0.45, 0.12), emit=2.6)], bevel=0)
    lamp((0, 2.3, 0.9), (1.0, 0.5, 0.2), 170, radius=0.4)
    cone((0.3, 3.8, 2.2), 0.13, 0.13, 1.8, iron)
    seated(-0.75, 2.2, (0.36, 0.3, 0.24), h=2.0, hair=(0.2, 0.12, 0.07))
    ball((-0.75, 1.72, 0.62), 0.17, mat((0.86, 0.7, 0.58)))  # Cob
    seated(0.15, 2.2, (0.5, 0.32, 0.3), h=1.15, hair=(0.6, 0.42, 0.18))
    bed(-2.8, 3.3, wood, (0.3, 0.32, 0.42), l=1.6)
    box((2.4, 4.25, 1.8), (1.0, 0.1, 0.9), [mat((0.5, 0.62, 0.85), emit=2.5)], bevel=0)
    for d in ((0.06, 0.9), (1.0, 0.06)):
        box((2.4, 4.18, 1.8), (d[0], 0.1, d[1]), wood, bevel=0)
    lamp((2.2, 3.0, 1.9), (0.5, 0.65, 1.0), 60, radius=0.4)
    person(2.6, 1.7, (0.5, 0.3, 0.22), h=1.6, hair=(0.5, 0.25, 0.1), skirt=True)  # Mira, barefoot
    haze(0.012, (1.0, 0.8, 0.6), size=30)
    camera(s, (0.3, -5.6, 1.6), (0, 3, 1.2), lens=28)


def after_the_ram(s):
    """The ram left lying, and two people sitting in the road beside it."""
    countryside(s, 'gold')
    wood = shades((0.36, 0.24, 0.13), grain=0.4)
    stone = shades((0.52, 0.48, 0.42), grain=0.3)
    meadow((0.2, 0.26, 0.08), area=(-30, 30, -13, 40), n=9000)
    strip(-1, -14, 1, 40, 3.4, 2.4, mat((0.5, 0.42, 0.3), grain=0.3))
    for x in (-3.6, 3.6):
        tower(x, 14, 1.5, 6, stone, lit=False, flag=(0.6, 0.15, 0.12))
    box((0, 14, 5.0), (5.2, 1.2, 1.0), stone)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.42, depth=6.5, location=(1.6, 5, 0.75), rotation=(0, math.pi / 2, 0.25))
    bpy.context.object.data.materials.append(wood[0])
    for x in (-0.4, 1.4, 3.4):
        wheel(x, 4.5 + x * 0.24, 0.5, 0.5, wood[1])
    for x, y in ((-5, 7), (5.5, 8)):
        wagon(x, y, wood, shades((0.75, 0.7, 0.58)))
    seated(-1.0, 0.2, (0.5, 0.16, 0.14), h=1.75, hair=(0.6, 0.42, 0.18))  # Wat
    seated(0.05, 0.3, (0.4, 0.32, 0.2), h=1.8, hair=(0.5, 0.48, 0.45))  # Tull
    ball((-1.9, -0.5, 0.3), 0.24, mat((0.5, 0.5, 0.55), rough=0.3), scale=(1, 1, 0.8))  # the helmet, off
    disk((-50, 250, 22), 11, (1.0, 0.75, 0.4), 8)
    for i in range(4):
        cloud(-70 + i * 46, 220, 70 + (i % 2) * 24, 11, (1.0, 0.78, 0.55), emit=0.7)
    haze(0.006, (1.0, 0.82, 0.6), size=260)
    camera(s, (0, -8, 1.9), (0.3, 4, 1.8), lens=30)


def wet_boots(s):
    """A kitchen in the north: a letter on the table, boots by the fire."""
    wood = shades((0.3, 0.2, 0.12), grain=0.4)
    room(s, 10, 5, 3.2, shades((0.3, 0.32, 0.36), n=1, grain=0.35), shades((0.22, 0.17, 0.12), n=1, grain=0.4), y0=-8)
    beams(10, 3.2, wood, range(-6, 6, 2))
    hearth(-2.2, 4.8, shades((0.36, 0.36, 0.4), grain=0.35), 420)
    boot = mat((0.2, 0.12, 0.07), rough=0.5)
    for x in (-2.6, -2.15):
        box((x, 2.6, 0.3), (0.24, 0.26, 0.6), [boot], bevel=0.05)
        box((x, 2.38, 0.1), (0.24, 0.5, 0.2), [boot], bevel=0.05)
    table(1.4, 2.2, 2.6, 1.2, wood)
    person(1.4, 3.0, (0.28, 0.34, 0.46), h=1.3, hair=(0.6, 0.58, 0.55), skirt=True)
    box((1.4, 2.0, 0.86), (0.5, 0.34, 0.02), [mat((0.95, 0.92, 0.82))], bevel=0)
    for x in (0.6, 2.2):  # two places laid
        ball((x, 2.3, 0.9), 0.15, mat((0.6, 0.4, 0.22)), scale=(1, 1, 0.5))
    candle(1.95, 1.9, 0.84, 90)
    box((3.3, 4.75, 1.8), (1.1, 0.1, 1.0), [mat((0.55, 0.62, 0.8), emit=1.6)], bevel=0)
    for d in ((0.07, 1.0), (1.1, 0.07)):
        box((3.3, 4.68, 1.8), (d[0], 0.1, d[1]), wood, bevel=0)
    haze(0.011, (1.0, 0.85, 0.7), size=40)
    camera(s, (-0.4, -6.4, 1.8), (-0.2, 3, 1.3), lens=28)


def temple_kitchen(s):
    """The burned temple, a year on: tables between the stumps, one big
    pot, and an empty seat at every table."""
    countryside(s, 'gold')
    ash = shades((0.3, 0.28, 0.28), grain=0.35)
    wood = shades((0.44, 0.3, 0.16), grain=0.4)
    ground(shades((0.42, 0.38, 0.32), n=1, grain=0.2), bumps=0.05)
    blades((-20, 20, -8, 22), 3000, 0.25, shades((0.22, 0.34, 0.1), n=4, spread=0.4))
    for i in range(4):
        for sx in (-1, 1):
            column(sx * (3.6 + i * 1.6), 3 + i * 4, random.uniform(1.2, 3.6), ash, r=0.55, broken=True)
    for x, y in ((-2.6, 4.5), (2.8, 6), (0, 10)):
        table(x, y, 3.2, 1.1, wood)
        for k in range(3):
            person(x - 1.1 + k * 1.0, y + 0.9, random.choice(DRAB), h=1.3)
        for k in range(2):
            figure(x - 0.9 + k * 0.9, y - 0.9, random.choice(DRAB), h=1.25, pack=False, staff=False)
        box((x + 1.1, y - 0.9, 0.3), (0.4, 0.4, 0.6), wood)  # the empty seat
    ball((0.2, 1.8, 0.75), 0.6, mat((0.12, 0.12, 0.14), rough=0.4), scale=(1, 1, 0.8))
    fire(0.2, 1.7, 0.3, 200)
    person(1.4, 1.8, (0.62, 0.6, 0.58), h=1.7, hair=(0.2, 0.2, 0.2), tool=1.3)  # the Speaker, with a ladle
    box((-1.9, 0.2, 0.3), (0.6, 0.6, 0.6), wood)
    person(-1.9, 0.2, (0.8, 0.5, 0.16), h=1.25, hair=(0.6, 0.25, 0.08), z=0.6)  # Tansy, shouting
    disk((60, 250, 30), 11, (1.0, 0.8, 0.5), 8)
    for i in range(4):
        cloud(-70 + i * 46, 220, 80 + (i % 2) * 22, 11, (1.0, 0.84, 0.66), emit=0.7)
    haze(0.007, (1.0, 0.86, 0.66), size=260)
    camera(s, (0, -8.5, 2.4), (0, 5, 2.0), lens=30)


def small_one(s):
    """What the dragon saw: one small thing with open hands."""
    countryside(s, 'dusk')
    rock = shades((0.26, 0.22, 0.26), grain=0.4)
    ground(shades((0.2, 0.17, 0.18), n=1, grain=0.3), bumps=0.2)
    rocks((-14, 14, -4, 12), 60, 0.6, rock)
    crag(-14, 12, 11, 7, rock)
    crag(15, 14, 13, 8, rock)
    dragon(4.6, 7.5, 2.7, 1.1, (0.42, 0.42, 0.5), yaw=0.35, tilt=0.8, flip=True)
    ball((-2.0, 1.0, 0.45), 0.36, mat((1.0, 0.62, 0.3), emit=1.6), scale=(0.85, 0.85, 1.15))
    lamp((-2.0, 0.4, 0.8), (1.0, 0.6, 0.3), 90)
    figure(-3.2, 0.2, (0.42, 0.28, 0.16), h=1.45, pack=False, staff=False)
    disk((-70, 250, 24), 12, (1.0, 0.5, 0.3), 6)
    for i in range(4):
        cloud(-80 + i * 48, 210, 60 + (i % 2) * 24, 12, (0.9, 0.42, 0.36), emit=0.5)
    haze(0.007, (0.9, 0.6, 0.55), size=260)
    camera(s, (-1.0, -8.5, 1.9), (0.6, 5, 2.9), lens=28)


def barrow_boy(s):
    """Fen, thirteen, and the wheel he will not oil."""
    countryside(s, 'rain_dusk')
    wood = shades((0.26, 0.19, 0.13), grain=0.4)
    plaster, thatch = shades((0.4, 0.38, 0.36), grain=0.25), shades((0.26, 0.22, 0.15), grain=0.3)
    ground(shades((0.2, 0.17, 0.14), n=1, grain=0.3), bumps=0.06)
    strip(0, -14, 0, 40, 2.6, 2.0, mat((0.27, 0.23, 0.19), rough=0.4, grain=0.3), z=0.09)
    for x, y in ((-6, 4), (-6.4, 10.5), (6, 5), (6.4, 11.5), (-1, 24)):
        house(x, y, 4.6, 4.4, 2.8, plaster, thatch, lit=x == 6.4 or y == 24)
    for x, y in ((-5.4, 1.75), (5.4, 2.75)):  # a cloth on the shut doors
        box((x, y - 0.1, 1.5), (0.9, 0.04, 0.5), [mat((0.6, 0.12, 0.1))], bevel=0)
    figure(0.1, 0.6, (0.3, 0.27, 0.2), h=1.45, pack=False, staff=False)
    box((0.1, 2.2, 0.75), (1.0, 1.7, 0.35), wood)
    blob((0.1, 2.2, 1.0), 0.55, shades((0.62, 0.6, 0.55)), squash=0.5)
    wheel(0.1, 3.1, 0.42, 0.42, wood[0])
    for dx in (-0.35, 0.35):
        box((0.1 + dx, 1.2, 0.72), (0.06, 1.1, 0.06), wood, bevel=0)
    box((0.75, 1.5, 1.35), (0.05, 0.05, 1.1), wood, bevel=0)
    lantern(0.75, 1.5, 1.95, watts=130)
    for i in range(5):
        cloud(-80 + i * 40, 200, 70 + (i % 2) * 18, 13, (0.3, 0.3, 0.36))
    haze(0.012, (0.6, 0.62, 0.7), size=260)
    camera(s, (0, -6.5, 2.0), (0, 5, 1.9), lens=30)


def king_on_the_floor(s):
    """Behind the big bed, in the dark, with his crown-day coat on."""
    stone = shades((0.3, 0.3, 0.38), grain=0.3)
    wood = shades((0.24, 0.13, 0.08), grain=0.4)
    red = (0.45, 0.08, 0.1)
    room(s, 12, 5.5, 5, stone[:1], shades((0.2, 0.16, 0.18), n=1, grain=0.3), y0=-9)
    for x in (-3.2, 3.2):  # tall windows
        box((x, 5.25, 2.7), (1.3, 0.1, 3.4), [mat((0.45, 0.58, 0.95), emit=2.4)], bevel=0)
        for k in (-0.6, 0, 0.6):
            box((x + k, 5.18, 2.7), (0.06, 0.1, 3.4), stone, bevel=0)
        lamp((x, 3.2, 2.6), (0.5, 0.64, 1.0), 150, radius=0.5)
    box((0.0, 3.6, 0.6), (3.4, 2.4, 0.9), wood)
    box((0.0, 3.6, 1.1), (3.3, 2.3, 0.3), [mat(red)], bevel=0.08)
    for x in (-1.6, 1.6):
        for y in (2.5, 4.7):
            box((x, y, 2.0), (0.16, 0.16, 4.0), wood)
        box((x * 1.02, 3.6, 2.7), (0.12, 2.2, 2.4), [mat(red)], bevel=0)
    box((0, 3.6, 4.0), (3.6, 2.6, 0.25), [mat(red)])
    box((-0.3, 1.3, 0.02), (6.5, 3.4, 0.05), [mat((0.3, 0.12, 0.2))], bevel=0)
    seated(-0.5, 1.5, (0.62, 0.48, 0.14), h=1.9, hair=(0.4, 0.25, 0.12))  # Tobias
    ball((0.7, 0.9, 0.16), 0.17, mat((0.9, 0.7, 0.2), rough=0.25), scale=(1.2, 1.2, 0.7))  # the crown, put down
    figure(2.6, -0.4, (0.42, 0.4, 0.42), h=1.3, pack=False, staff=False)  # Mop
    box((2.98, -0.4, 0.8), (0.05, 0.05, 1.6), wood, bevel=0)
    ball((2.98, -0.4, 1.65), 0.2, mat((0.8, 0.78, 0.7)), scale=(1, 1, 0.8))
    candle(2.2, -0.7, 0.7, 60)
    haze(0.012, (0.65, 0.7, 1.0), size=40)
    camera(s, (0.4, -6.6, 1.8), (0, 3, 1.7), lens=27)


def the_sticks(s):
    """A line of sticks down a beach, and a child on each side of it."""
    countryside(s, 'predawn')
    wood = shades((0.3, 0.22, 0.15), grain=0.4)
    ground(shades((0.62, 0.52, 0.38), n=1, grain=0.15), bumps=0.08)
    water(6, 130, (0.22, 0.36, 0.5), level=0.16)
    for i in range(12):
        box((random.uniform(-0.12, 0.12), -4 + i * 0.95, 0.45), (0.07, 0.07, 0.95), wood,
            rot=(random.uniform(-0.12, 0.12), random.uniform(-0.12, 0.12), 0), bevel=0)
    person(-1.5, 1.2, (0.7, 0.2, 0.16), h=1.25, hair=(0.75, 0.6, 0.3), skirt=True)  # Sela
    person(1.6, 1.5, (0.24, 0.36, 0.5), h=1.2, hair=(0.2, 0.12, 0.07))
    for x, y in ((-10, 13), (-16, 18), (-7, 22)):
        ship(x, y, shades((0.22, 0.12, 0.08)), mat((0.7, 0.13, 0.1)), s=1.0)
    stone = shades((0.5, 0.48, 0.46), grain=0.3)
    tower(9, 14, 1.7, 7.5, stone, lit=True, roof=shades((0.25, 0.25, 0.32)))
    for x in (13, 17):
        house(x, 14, 3.6, 3.4, 2.4, stone, shades((0.3, 0.26, 0.24)))
    rocks((-9, 9, -6, 5), 26, 0.22, stone)
    disk((-14, 280, 12), 11, (1.0, 0.8, 0.6), 7)
    for i in range(4):
        cloud(-70 + i * 46, 220, 60 + (i % 2) * 24, 10, (1.0, 0.72, 0.6), emit=0.7)
    haze(0.005, (1.0, 0.84, 0.76), size=260)
    camera(s, (-3.4, -7.0, 3.0), (0.6, 5, 1.5), lens=28)


def end_of_the_lane(s):
    """The dog at the end of the lane, every evening, till dark."""
    countryside(s, 'dusk')
    bark, leaf = shades(BARK, grain=0.4), shades((0.08, 0.2, 0.08), n=8, spread=0.45)
    wood = shades((0.3, 0.2, 0.12), grain=0.4)
    plaster, thatch = shades((0.55, 0.42, 0.34), grain=0.2), shades((0.4, 0.28, 0.15), grain=0.3)
    meadow((0.16, 0.18, 0.08), area=(-30, 30, -13, 40), n=11000)
    strip(1.5, -14, -1.5, 50, 1.9, 0.9, mat((0.5, 0.36, 0.28), grain=0.3))
    dog(0.4, -1.2, s=1.45, d=-1)
    house(7.5, 5, 6, 5, 3.0, plaster, thatch, lit=True)
    window(5.6, 2.45, 1.7, glow=60)
    box((4.2, 1.8, 2.5), (0.06, 0.7, 0.5), [mat((0.6, 0.45, 0.2))], bevel=0)
    person(4.6, 1.5, (0.5, 0.36, 0.24), h=1.75, hair=(0.45, 0.42, 0.4))  # Bram, at the door
    for k in range(2):
        for sx in (-1, 1):
            for i in range(9):
                box((sx * (2.4 + i * 0.02) + (1.5 - i * 0.28), -4 + i * 3.4, 0.55), (0.12, 0.12, 1.0), wood, bevel=0)
    for x, y in ((-8, 6), (-12, 13), (12, 18)):
        tree(x, y, 7.5, bark, leaf)
    disk((-14, 250, 14), 12, (1.0, 0.5, 0.3), 7)
    for i in range(4):
        cloud(-80 + i * 48, 210, 52 + (i % 2) * 24, 12, (0.95, 0.45, 0.36), emit=0.6)
    haze(0.006, (0.95, 0.62, 0.5), size=260)
    camera(s, (0.8, -7.6, 1.5), (0.2, 5, 2.2), lens=30)


def night_fire(s, who='rafe'):
    """One fire beside the road at night, and who is at it."""
    countryside(s, 'night')
    stars(170)
    bark, leaf = shades((0.12, 0.1, 0.1), grain=0.4), shades((0.05, 0.12, 0.09), n=8, spread=0.45)
    meadow((0.07, 0.13, 0.08), area=(-30, 30, -13, 40), n=9000)
    strip(-9, -14, -5, 50, 1.6, 0.8, mat((0.24, 0.22, 0.24), grain=0.3))
    stone = shades((0.3, 0.29, 0.32), grain=0.3)
    for i in range(9):
        a = i / 9 * 6.283
        ball((math.cos(a) * 0.65, 1.2 + math.sin(a) * 0.65, 0.4), 0.16, random.choice(stone))
    fire(0, 1.2, 0.42, 420, z=0.3)
    for x, y, h in ((-9, 9, 9), (-4, 13, 10), (5, 10, 9), (9, 7, 8), (13, 13, 11)):
        pine(x, y, h, bark, leaf)
    if who == 'rafe':
        seated(1.7, 1.7, (0.42, 0.3, 0.2), h=1.75, hair=(0.55, 0.38, 0.16), z=0.2)
        figure(-2.2, -1.2, HERO, h=1.7)
    elif who == 'saoirse':
        box((1.9, 1.9, 0.5), (1.8, 0.45, 0.4), bark)
        seated(1.8, 1.8, (0.36, 0.13, 0.12), h=1.85, hair=(0.65, 0.16, 0.08), z=0.3)
        seated(-1.8, 1.4, HERO, h=1.85, z=0.2)
        ball((2.8, 1.2, 0.5), 0.3, mat((0.4, 0.28, 0.16)))
    else:  # the companions, round one fire
        for x, y, cl, hr in ((-2.3, 1.6, (0.55, 0.3, 0.2), (0.5, 0.25, 0.1)), (-1.3, 2.7, (0.3, 0.3, 0.36), (0.8, 0.7, 0.45)),
                             (0.2, 3.0, (0.5, 0.42, 0.14), (0.75, 0.2, 0.08)), (1.6, 2.5, (0.2, 0.2, 0.26), (0.08, 0.06, 0.06)),
                             (2.5, 1.4, (0.26, 0.2, 0.42), (0.3, 0.16, 0.07))):
            seated(x, y, cl, h=1.75, hair=hr, z=0.2)
        seated(-0.9, -0.5, HERO, h=1.75, z=0.2, back=True)
    disk((50, 250, 80), 8, (0.9, 0.93, 1.0), 6)
    haze(0.006, (0.5, 0.55, 0.8), size=260)
    camera(s, (0, -7.6, 2.0), (0, 4, 2.0), lens=30)


def lamb_and_latch(s):
    """The long table, thirty people nobody sent for, and a leaf of paper."""
    wood = shades((0.3, 0.19, 0.1), grain=0.4)
    room(s, 15, 7.5, 3.8, shades((0.46, 0.38, 0.28), n=1, grain=0.3), shades((0.24, 0.16, 0.1), n=1, grain=0.4), y0=-9)
    beams(15, 3.8, wood, range(-6, 8, 2))
    hearth(-4.6, 7.2, shades((0.34, 0.32, 0.32), grain=0.35), 520)
    table(0.6, 2.2, 6, 1.3, wood)
    box((0.6, 2.0, 0.87), (0.8, 0.5, 0.02), [mat((0.96, 0.93, 0.82))], bevel=0)
    for x in (-0.7, 1.9):
        candle(x, 2.1, 0.84, 220)
    person(0.6, 3.2, (0.24, 0.3, 0.5), h=1.35, hair=(0.6, 0.45, 0.2))  # Tilde
    for i in range(8):
        person(-3.2 + i * 1.1, 4.4 + (i % 2) * 0.6, random.choice(DRAB), h=random.uniform(1.4, 1.75))
    for x in (-3.4, -2.3, 3.6, 4.7):
        figure(x, 0.6 + random.uniform(0, 0.7), random.choice(DRAB), h=random.uniform(1.4, 1.7), pack=False, staff=False)
    figure(1.4, -0.4, HERO, h=1.6, staff=False)
    dog(-2.6, 5.9 - 3.5, s=1.0, d=1, sit=False)
    haze(0.012, (1.0, 0.82, 0.58), size=50)
    camera(s, (0, -7.4, 2.1), (0, 3, 1.6), lens=27)


def last_leaf(s):
    """First light, a carrier's cart, and the year buttoned inside a coat."""
    countryside(s, 'gold')
    bark, leaf = shades(BARK, grain=0.4), shades((0.14, 0.3, 0.08), n=8, spread=0.45)
    wood = shades((0.4, 0.27, 0.15), grain=0.4)
    meadow((0.24, 0.32, 0.1), area=(-30, 30, -13, 40), n=12000)
    strip(0, -14, 2.5, 60, 2.4, 0.8, mat((0.6, 0.48, 0.34), grain=0.3))
    x, y = 0.9, 4.6
    box((x, y, 0.85), (1.7, 2.5, 0.3), wood)
    for sx in (-1, 1):
        box((x + sx * 0.8, y, 1.15), (0.08, 2.5, 0.5), wood, bevel=0)
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.62, depth=0.12, location=(x + sx * 0.98, y, 0.62),
                                            rotation=(0, math.pi / 2, 0))
        bpy.context.object.data.materials.append(wood[0])
    horse(1.1, 7.4, (0.42, 0.28, 0.16), s=0.95)
    figure(0.6, 5.2, (0.4, 0.34, 0.26), h=1.4, pack=False, staff=False, z=0.7)
    seated(1.2, 3.9, (0.24, 0.3, 0.5), h=1.45, hair=(0.6, 0.45, 0.2), z=1.0)  # Tilde, looking back
    for k in range(9):
        for sx in (-1, 1):
            box((sx * (2.3 - k * 0.04) + k * 0.12, -3 + k * 3.4, 0.6), (0.12, 0.12, 1.1), wood, bevel=0)
    for xx, yy in ((-8, 8), (-13, 15), (9, 11), (14, 20)):
        tree(xx, yy, 8, bark, leaf)
    figure(-1.7, -1.4, HERO, h=1.7, pack=False, staff=False, hood=False)
    person_h = 1.6
    figure(-2.6, -1.0, (0.5, 0.36, 0.24), h=person_h, pack=False, staff=False)
    disk((12, 260, 18), 13, (1.0, 0.8, 0.45), 9)
    for i in range(4):
        cloud(-70 + i * 46, 220, 66 + (i % 2) * 22, 11, (1.0, 0.8, 0.58), emit=0.8)
    haze(0.006, (1.0, 0.86, 0.62), size=260)
    camera(s, (-0.4, -8, 2.1), (0.4, 5, 2.2), lens=30)


def tally_day(s):
    """The Tally: each house comes forward and speaks its number."""
    lowfold(s, 'day')
    wood = shades((0.4, 0.28, 0.16), grain=0.4)
    for i in range(3):
        box((0.5, 8.6 - i * 0.5, 0.75 - i * 0.22), (3.2 + i * 0.5, 0.6, 0.35), shades((0.5, 0.48, 0.44), grain=0.3))
    table(0.5, 8.0, 1.3, 0.7, wood, h=1.7)
    person(0.5, 8.8, (0.3, 0.3, 0.34), h=1.8, hair=(0.7, 0.7, 0.7), z=0.9)  # Dagna, with the great book
    box((0.5, 7.9, 1.85), (0.8, 0.5, 0.12), [mat((0.9, 0.86, 0.74))])
    for i in range(14):
        a = math.pi * (0.06 + 0.88 * i / 13)
        figure(0.5 + math.cos(a) * 6.4, 6.4 - math.sin(a) * 3.4, random.choice(DRAB), h=random.choice((1.1, 1.5, 1.7)),
               pack=False, staff=i % 4 == 0)
    figure(0.5, 5.6, (0.5, 0.34, 0.2), h=1.6, pack=False, staff=False)  # the one who is speaking
    wool = shades((0.9, 0.87, 0.8), n=3, spread=0.06)
    for x, y in ((-8, 3), (-9.5, 4), (9, 3.4), (10.6, 2.6), (-7, 1.6)):
        sheep(x, y, wool)
    disk((-60, 250, 90), 10, (1, 0.97, 0.88), 7)
    for i in range(4):
        cloud(-70 + i * 46, 220, 90 + (i % 2) * 20, 11, (1, 1, 1), emit=0.7)
    haze(0.004, (0.9, 0.94, 0.95), size=260)
    camera(s, (0.5, -8, 3.2), (0.5, 7, 2.6), lens=30)


def waymarker(s):
    """Saoirse against the waymarker, watching the road behind you."""
    countryside(s, 'dusk')
    bark, leaf = shades(BARK, grain=0.4), shades((0.1, 0.2, 0.08), n=8, spread=0.45)
    stone = shades((0.46, 0.42, 0.42), grain=0.35)
    meadow((0.18, 0.19, 0.09), area=(-30, 30, -13, 40), n=11000)
    strip(-2, -14, 3, 50, 1.9, 1.0, mat((0.48, 0.36, 0.3), grain=0.3))
    box((2.3, 2.4, 1.3), (0.75, 0.5, 2.6), stone, rot=(0, 0.06, 0.1), bevel=0.1)
    person(1.45, 2.1, (0.36, 0.13, 0.12), h=1.75, hair=(0.68, 0.15, 0.07))
    cone((1.45, 2.3, 0.95), 0.42, 0.22, 1.1, mat((0.24, 0.12, 0.13)), verts=10)
    box((1.85, 1.95, 0.9), (0.06, 0.1, 1.1), [mat((0.6, 0.62, 0.68), rough=0.3)], rot=(0, 0.2, 0), bevel=0)
    figure(-1.6, -2.2, HERO, h=1.7)
    for x, y in ((-9, 9), (-14, 14), (9, 12), (14, 9)):
        tree(x, y, 8, bark, leaf)
    figure(6.8, 13, (0.05, 0.05, 0.07), h=1.8, pack=False, staff=False)  # somebody too still, by the trees
    disk((-40, 250, 16), 12, (1.0, 0.5, 0.3), 7)
    for i in range(4):
        cloud(-80 + i * 48, 210, 56 + (i % 2) * 24, 12, (0.95, 0.45, 0.38), emit=0.6)
    haze(0.006, (0.95, 0.62, 0.52), size=260)
    camera(s, (0, -7.8, 2.0), (0.6, 5, 2.2), lens=30)


def fair_shares(s):
    """Aldenmoor, every household in the one field."""
    countryside(s, 'gold')
    bark, leaf = shades(BARK, grain=0.4), shades((0.12, 0.28, 0.08), n=8, spread=0.45)
    plaster, thatch = shades((0.66, 0.56, 0.42), grain=0.2), shades((0.5, 0.38, 0.18), grain=0.3)
    wood = shades((0.36, 0.24, 0.13), grain=0.4)
    ground(shades((0.36, 0.25, 0.15), n=1, grain=0.35), bumps=0.05)
    for i in range(9):
        blades((-16, 16, -3 + i * 1.7, -2.6 + i * 1.7), 520, 0.5, shades((0.6, 0.52, 0.16) if i % 3 else (0.3, 0.42, 0.12), n=3, spread=0.3))
    for i in range(15):
        x, y = random.uniform(-9, 9), random.choice((-0.9, 2.6, 4.3, 7.6, 9.4))
        h = random.choice((1.15, 1.55, 1.65))
        (person if i % 2 else figure)(x, y, random.choice(DRAB), h=h, **({'tool': 1.7} if i % 2 else {'pack': False, 'staff': i % 4 == 0}))
    for x in (-5, 0.5, 5):
        for k in range(3):
            blob((x + k * 0.6, 0.9, 0.35), 0.4, shades((0.62, 0.54, 0.36)), squash=0.8)
    for x, y in ((-11, 15), (-4, 17), (3, 16), (10, 15)):
        house(x, y, 5, 4, 2.7, plaster, thatch)
    tree(-15, 11, 8, bark, leaf)
    tree(16, 12, 8, bark, leaf)
    figure(-2.4, -3.4, HERO, h=1.65, pack=False, staff=False)
    figure(-1.4, -3.2, (0.6, 0.4, 0.2), h=1.15, pack=False, staff=False)  # Nessa
    disk((50, 250, 26), 11, (1.0, 0.78, 0.45), 8)
    for i in range(4):
        cloud(-70 + i * 46, 220, 76 + (i % 2) * 22, 11, (1.0, 0.82, 0.6), emit=0.7)
    haze(0.006, (1.0, 0.86, 0.64), size=260)
    camera(s, (0, -9, 2.8), (0, 6, 2.0), lens=30)


def lantern_night(s):
    """Lantern Night at the crossroads: a silver bit each."""
    countryside(s, 'night')
    stars(160)
    wood = shades((0.3, 0.2, 0.12), grain=0.4)
    plaster, thatch = shades((0.46, 0.4, 0.36), grain=0.2), shades((0.34, 0.26, 0.15), grain=0.3)
    ground(shades((0.22, 0.2, 0.17), n=1, grain=0.2), bumps=0.05)
    house(-7, 9, 7, 5, 3.4, plaster, thatch)
    house(8, 11, 6, 5, 3.0, plaster, thatch)
    wagon(-3.6, 5, wood, shades((0.6, 0.56, 0.5)))
    wagon(4.6, 5.6, wood, shades((0.6, 0.56, 0.5)))
    tones = ((1.0, 0.6, 0.22), (1.0, 0.4, 0.25), (1.0, 0.75, 0.35), (0.95, 0.45, 0.5))
    for i in range(16):
        x, y = random.uniform(-9, 9), random.uniform(3.5, 9)
        z = random.uniform(1.6, 3.6)
        box((x, y, z / 2), (0.05, 0.05, z), wood, bevel=0)
        lantern(x, y - 0.1, z, color=tones[i % 4], watts=70, r=0.2)
    for i in range(9):  # and some let go
        ball((random.uniform(-26, 26), 40, random.uniform(12, 30)), 0.5, mat(tones[i % 4], emit=1.6), scale=(1, 1, 1.3))
    for x in (-5.4, -1.8, 2.9, 6.2):
        person(x, 2.6 + random.uniform(0, 1), random.choice(DRAB), h=random.uniform(1.4, 1.7))
    figure(-0.35, -0.6, HERO, h=1.7, pack=False, staff=False)
    figure(0.55, -0.6, (0.6, 0.22, 0.2), h=1.62, pack=False, staff=False)
    lantern(0.1, -0.2, 1.75, watts=140, r=0.2)
    haze(0.006, (0.55, 0.55, 0.8), size=260)
    camera(s, (0, -7.4, 2.0), (0, 5, 2.5), lens=30)


def pedlar(s):
    """The pedlar's cart: everything hung up that can be hung up."""
    countryside(s, 'day')
    bark, leaf = shades(BARK, grain=0.4), shades((0.08, 0.3, 0.08), n=8, spread=0.45)
    wood = shades((0.44, 0.3, 0.17), grain=0.4)
    meadow((0.14, 0.28, 0.08), area=(-30, 30, -13, 40), n=10000)
    strip(-3, -14, 1, 50, 2.6, 1.2, mat((0.56, 0.47, 0.34), grain=0.3))
    box((1.2, 3.4, 0.95), (4.2, 1.8, 0.3), wood)
    for x in (-0.6, 3.0):
        wheel(x, 2.4, 0.65, 0.65, wood[0])
    for x in (-0.8, 3.2):
        for y in (2.7, 4.2):
            box((x, y, 2.0), (0.09, 0.09, 2.2), wood, bevel=0)
    box((1.2, 3.4, 3.15), (4.8, 2.3, 0.08), [mat((0.2, 0.42, 0.5))], rot=(0.18, 0, 0), bevel=0)
    colors = ((0.75, 0.2, 0.16), (0.85, 0.65, 0.2), (0.3, 0.5, 0.3), (0.75, 0.75, 0.8), (0.5, 0.3, 0.55), (0.75, 0.48, 0.2))
    for i in range(8):  # pots, cloth, blades
        c = mat(colors[i % 6], rough=0.45)
        x = -0.6 + i * 0.52
        (ball((x, 2.55, 2.45), 0.17, c) if i % 3 else box((x, 2.55, 2.35), (0.24, 0.05, 0.7), [c], bevel=0))
    for i in range(7):
        ball((-0.4 + i * 0.5, 2.7, 1.25), 0.19, mat(colors[(i * 2 + 1) % 6], rough=0.5), scale=(1, 1, 1.2))
    person(4.2, 2.3, (0.5, 0.26, 0.42), h=1.7, hair=(0.5, 0.48, 0.45))
    horse(-3.9, 4.0, (0.5, 0.46, 0.42), s=0.85)
    figure(-0.9, -1.8, HERO, h=1.65)
    for x, y in ((-10, 11), (10, 13), (15, 9)):
        tree(x, y, 8, bark, leaf)
    disk((-60, 250, 90), 10, (1, 0.97, 0.88), 7)
    for i in range(4):
        cloud(-70 + i * 46, 220, 84 + (i % 2) * 20, 11, (1, 1, 1), emit=0.7)
    haze(0.004, (0.9, 0.94, 0.95), size=260)
    camera(s, (0.4, -7.6, 2.1), (0.8, 5, 2.2), lens=30)


def reckoner_well(s):
    """Halla Wend at the well, with her ledger and her mule."""
    countryside(s, 'grey')
    stone = shades((0.48, 0.47, 0.46), grain=0.3)
    wood = shades((0.32, 0.22, 0.14), grain=0.4)
    bark = shades((0.12, 0.1, 0.08), grain=0.4)
    meadow((0.16, 0.22, 0.1), area=(-30, 30, -13, 40), n=9000)
    ground(shades((0.34, 0.3, 0.24), n=1, grain=0.2), size=14, bumps=0.36)
    for i in range(3):
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=1.05, depth=0.32, location=(0.2, 3, 0.36 + i * 0.3))
        bpy.context.object.data.materials.append(stone[i])
    for x in (-0.85, 1.25):
        box((x, 3, 1.6), (0.14, 0.14, 2.6), wood)
    box((0.2, 3, 2.75), (2.5, 0.16, 0.16), wood)
    box((0.2, 3, 3.1), (2.9, 1.7, 0.1), wood, rot=(0.5, 0, 0))
    seated(1.6, 1.9, (0.16, 0.16, 0.22), h=2.0, hair=(0.75, 0.75, 0.78), z=0.55)
    box((1.6, 1.4, 1.15), (0.6, 0.4, 0.09), [mat((0.92, 0.88, 0.76))])
    horse(4.6, 4.0, (0.4, 0.36, 0.33), s=0.85)
    box((4.6, 4.0, 1.5), (1.0, 1.0, 0.5), [mat((0.5, 0.24, 0.16))])
    house(-8, 10, 7, 5, 3.0, shades((0.5, 0.46, 0.4), grain=0.3), shades((0.32, 0.26, 0.16), grain=0.3))
    for x, y in ((9, 11), (13, 7), (-14, 8)):
        bare_tree(x, y, 6, bark)
    figure(-1.9, -1.4, HERO, h=1.65)
    for i in range(5):
        cloud(-80 + i * 40, 200, 78 + (i % 2) * 16, 13, (0.62, 0.64, 0.66))
    haze(0.008, (0.84, 0.86, 0.87), size=260)
    camera(s, (0, -7.8, 2.1), (0.6, 5, 2.1), lens=30)


def dawn_shrine(s):
    """The wayside shrine at dawn, one match, and an iron hand."""
    countryside(s, 'predawn')
    bark, leaf = shades(BARK, grain=0.4), shades((0.08, 0.22, 0.1), n=8, spread=0.45)
    stone = shades((0.56, 0.52, 0.48), grain=0.35)
    meadow((0.12, 0.2, 0.1), area=(-30, 30, -13, 40), n=11000)
    strip(-6, -14, -1, 50, 1.6, 0.9, mat((0.48, 0.4, 0.34), grain=0.3))
    for sx in (-1, 1):
        box((1.4 + sx * 0.75, 3.2, 1.2), (0.35, 0.8, 2.4), stone)
    box((1.4, 3.5, 1.2), (1.4, 0.3, 2.4), stone)
    box((1.4, 3.2, 0.5), (1.4, 0.8, 0.9), stone)
    mesh([(0.2, 2.6, 2.4), (2.6, 2.6, 2.4), (1.4, 2.6, 3.4), (0.2, 3.8, 2.4), (2.6, 3.8, 2.4), (1.4, 3.8, 3.4)],
         [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2)], stone[0])
    candle(1.4, 2.95, 0.97, 110)
    ball((1.4, 3.3, 1.8), 0.24, mat((0.95, 0.72, 0.2), rough=0.3, emit=0.4), scale=(1, 0.3, 1))
    figure(0.2, 1.5, (0.14, 0.14, 0.2), h=1.7, pack=False, staff=False, hood=True)  # Vesper
    figure(-1.0, 1.3, HERO, h=1.72, pack=False, staff=False, hood=False)
    for x, y in ((7, 9), (11, 6), (-10, 12), (14, 15)):
        tree(x, y, 8, bark, leaf)
    disk((-18, 260, 14), 12, (1.0, 0.8, 0.6), 8)
    for i in range(4):
        cloud(-70 + i * 46, 220, 60 + (i % 2) * 24, 10, (1.0, 0.72, 0.6), emit=0.7)
    haze(0.007, (1.0, 0.84, 0.76), size=260)
    camera(s, (0.2, -6.4, 1.9), (0.4, 5, 2.1), lens=30)


# ---- somebody from home: the same well, nine different people beside it

def wellside(s, hour, wx=-1.6, wy=3.4, inn=True):
    """The crossroads well, close to. Whoever has come stands beside it."""
    countryside(s, hour)
    stone = shades((0.5, 0.48, 0.44), grain=0.3)
    wood = shades((0.32, 0.21, 0.12), grain=0.4)
    thatch = shades((0.5, 0.38, 0.17), grain=0.3)
    bark, leaf = shades(BARK, grain=0.4), shades((0.1, 0.28, 0.08), n=8, spread=0.45)
    meadow((0.14, 0.27, 0.08), area=(-30, 30, -13, 40), n=9000)
    ground(shades((0.4, 0.32, 0.22), n=1, grain=0.25), size=15, bumps=0.36)
    for i in range(3):
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=1.05, depth=0.32, location=(wx, wy, 0.42 + i * 0.3))
        bpy.context.object.data.materials.append(stone[i])
    for dx in (-0.95, 0.95):
        box((wx + dx, wy, 1.8), (0.14, 0.14, 2.6), wood)
    box((wx, wy, 2.5), (2.1, 0.1, 0.1), wood)
    for k in (-1, 1):
        box((wx, wy + k * 0.42, 3.2), (2.7, 1.1, 0.1), thatch, rot=(-k * 0.6, 0, 0))
    if inn:
        house(8, 9, 7, 5, 3.0, shades((0.68, 0.6, 0.46), grain=0.2), thatch)
    for x, y, h in ((-9, 10, 8), (-14, 14, 9), (15, 14, 9), (2, 20, 8)):
        tree(x, y, h, bark, leaf)
    return wood, stone


def well_end(s, x=0.0, look=1.7, lens=32, tone=(0.95, 0.92, 0.85)):
    for i in range(4):
        cloud(-70 + i * 46, 220, 84 + (i % 2) * 20, 11, (1, 0.97, 0.92), emit=0.6)
    disk((-22, 250, 52), 9, (1, 0.95, 0.8), 7)
    haze(0.004, tone, size=260)
    camera(s, (x, -6.8, 2.0), (x, 5, look), lens=lens)


def home_civilian(s):
    """Nessa, asleep against the well, her boots on the wrong feet."""
    wellside(s, 'gold')
    seated(-0.1, 1.9, (0.66, 0.3, 0.2), h=1.5, hair=(0.32, 0.17, 0.08), z=0.3)
    boot = mat((0.22, 0.13, 0.07))
    for dx, turn in ((-0.16, -0.5), (0.16, 0.5)):
        box((-0.1 + dx, 1.45, 0.42), (0.17, 0.42, 0.22), [boot], rot=(0, 0, turn), bevel=0.04)
    blob((0.75, 1.9, 0.5), 0.3, shades((0.5, 0.42, 0.28)), squash=0.8)
    figure(1.9, 0.4, HERO, h=1.7)
    well_end(s, look=1.4, lens=42)


def home_elf(s):
    """Nine children, a skipping rope, and an eight-hundred-year-old song."""
    wellside(s, 'gold', wx=-3.6, wy=4.6)
    cloths = ((0.7, 0.25, 0.18), (0.25, 0.42, 0.6), (0.75, 0.6, 0.2), (0.3, 0.5, 0.25), (0.55, 0.3, 0.5),
              (0.7, 0.45, 0.25), (0.4, 0.4, 0.5))
    rope = mat((0.85, 0.75, 0.5))
    person(-1.9, 2.0, cloths[0], h=1.25, skirt=True)
    person(2.5, 2.0, cloths[1], h=1.3)
    pts = [(-1.6 + 3.8 * i / 14, 0.75 + 1.75 * math.sin(math.pi * i / 14) ** 0.7) for i in range(15)]
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        box(((xa + xb) / 2, 2.0, (za + zb) / 2), (math.hypot(xb - xa, zb - za) + 0.04, 0.05, 0.05), [rope],
            rot=(0, -math.atan2(zb - za, xb - xa), 0), bevel=0)
    person(-0.2, 2.1, cloths[2], h=1.1, skirt=True, z=0.42)
    person(0.8, 2.1, cloths[3], h=1.2, z=0.5)
    for i, x in enumerate((-3.0, -0.9, 0.4, 1.7, 3.3)):
        person(x, 3.7 + (i % 2) * 0.4, cloths[(i + 3) % 7], h=1.0 + (i % 3) * 0.12, skirt=i % 2 == 0)
    figure(-2.3, -0.8, HERO, h=1.75)
    well_end(s, look=1.6)


def home_dwarf(s):
    """Odrin on the inn step with his arm in a sling."""
    wood, _ = wellside(s, 'gold', wx=-4.4, wy=5.4, inn=False)
    plaster = shades((0.66, 0.58, 0.44), grain=0.2)
    box((3.2, 5.2, 1.9), (8.5, 0.4, 3.8), plaster)
    for x in (-0.9, 1.0, 3.4, 5.6):
        box((x, 4.96, 1.9), (0.2, 0.1, 3.8), wood, bevel=0)
    box((3.2, 4.96, 3.6), (8.5, 0.14, 0.24), wood, bevel=0)
    box((2.2, 4.9, 1.35), (1.2, 0.12, 2.1), shades((0.2, 0.12, 0.07), grain=0.4), bevel=0)
    window(4.6, 4.9, 1.9, 0.9, 0.9, glow=50)
    for i in range(2):
        box((2.2, 4.2 - i * 0.5, 0.52 - i * 0.12), (1.9, 0.7, 0.28), shades((0.46, 0.44, 0.42), grain=0.3))
    seated(2.2, 3.5, (0.42, 0.22, 0.14), h=1.65, hair=(0.6, 0.26, 0.08), z=0.6)
    ball((2.2, 3.3, 1.3), 0.17, mat((0.6, 0.26, 0.08)), scale=(1, 0.6, 1.2))  # beard
    box((2.05, 3.12, 1.02), (0.46, 0.12, 0.2), [mat((0.92, 0.9, 0.84))], rot=(0, 0.35, 0), bevel=0.04)
    figure(-0.4, 0.0, HERO, h=1.7)
    well_end(s, x=0.8)


def home_vampire(s):
    """Sella with the soup, and a boy with a brass button round his neck."""
    wellside(s, 'dusk', wx=-3.0, wy=4.4)
    person(0.2, 2.4, (0.5, 0.22, 0.2), h=1.65, hair=(0.3, 0.16, 0.07), skirt=True)
    ball((0.2, 2.0, 1.2), 0.3, mat((0.2, 0.19, 0.2), rough=0.4), scale=(1.1, 0.9, 0.8))
    ball((0.2, 2.0, 1.4), 0.27, mat((0.85, 0.8, 0.7)), scale=(1.1, 0.9, 0.35))
    person(1.5, 2.3, (0.3, 0.36, 0.5), h=1.25, hair=(0.5, 0.35, 0.15))
    ball((1.5, 2.1, 1.05), 0.06, mat((1.0, 0.75, 0.25), emit=2.5))
    lantern(-1.75, 3.0, 0.9, watts=110)
    figure(-2.0, -0.8, (0.2, 0.05, 0.1), h=1.75, staff=False)
    well_end(s, tone=(0.85, 0.6, 0.65))


def home_mercenary(s):
    """A crossbow laid down in the grass, and the baker watching."""
    wood, _ = wellside(s, 'gold', wx=-4.0, wy=5.0)
    wagon(3.6, 4.0, wood, shades((0.8, 0.74, 0.6)))
    horse(6.8, 4.2, (0.42, 0.26, 0.14), d=1, s=0.9)
    person(1.7, 2.6, (0.82, 0.78, 0.7), h=1.6, hair=(0.45, 0.25, 0.1), skirt=True)
    for i in range(4):
        ball((2.6 + i * 0.4, 3.1, 1.15), 0.18, mat((0.75, 0.48, 0.2)), scale=(1.3, 1, 0.7))
    person(-0.6, 2.3, (0.26, 0.32, 0.24), h=1.72, hair=(0.3, 0.18, 0.08))
    dark = mat((0.2, 0.12, 0.06))
    box((-0.6, 0.9, 0.52), (0.1, 1.1, 0.1), [dark], rot=(0, 0, 0.5), bevel=0)
    box((-0.8, 1.25, 0.56), (1.2, 0.09, 0.09), [mat((0.6, 0.6, 0.62), rough=0.4)], rot=(0, 0, 0.5), bevel=0)
    figure(-2.6, -0.9, HERO, h=1.75)
    well_end(s)


def home_orc(s):
    """Brakka on the box of a wagon with an open hand painted on its side."""
    wood, _ = wellside(s, 'day', wx=-4.4, wy=5.0)
    side = shades((0.5, 0.2, 0.14), grain=0.3)
    box((1.4, 3.4, 1.7), (4.0, 1.7, 1.5), side)
    box((1.4, 3.4, 2.55), (4.4, 2.0, 0.14), shades((0.72, 0.62, 0.42)))
    for x in (0.0, 2.8):
        wheel(x, 2.45, 0.85, 0.72, wood[0])
    hand = mat((0.95, 0.85, 0.55), emit=0.25)
    box((1.5, 2.5, 1.68), (0.5, 0.05, 0.42), [hand], bevel=0)
    for i, h in enumerate((0.36, 0.44, 0.4, 0.3)):
        box((1.31 + i * 0.13, 2.5, 1.9 + h / 2), (0.09, 0.05, h), [hand], bevel=0)
    box((1.12, 2.5, 1.8), (0.32, 0.05, 0.1), [hand], rot=(0, 0.6, 0), bevel=0)
    box((-1.1, 3.4, 1.25), (0.9, 1.4, 0.14), wood)
    seated(-1.1, 3.0, (0.34, 0.26, 0.4), h=1.65, hair=(0.8, 0.8, 0.78), z=1.3)
    ball((-1.1, 2.83, 2.12), 0.17, mat((0.32, 0.46, 0.24)))
    horse(-3.0, 3.2, (0.5, 0.44, 0.38), s=0.8)
    figure(-0.2, -1.0, HERO, h=1.8)
    well_end(s, x=0.3)


def home_demon(s):
    """A chalked circle that is only a sundial."""
    wellside(s, 'day', wx=-3.2, wy=5.0)
    slab = mat((0.4, 0.39, 0.4), grain=0.3)
    cone((0.6, 1.7, 0.45), 1.75, 1.7, 0.3, slab, verts=18)
    chalk = mat((0.95, 0.95, 0.9), emit=0.5)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.35, minor_radius=0.045, location=(0.6, 1.7, 0.61))
    bpy.context.object.data.materials.append(chalk)
    for i in range(12):
        a = i / 12 * 6.283
        box((0.6 + math.cos(a) * 1.1, 1.7 + math.sin(a) * 1.1, 0.61), (0.3, 0.07, 0.03), [chalk], rot=(0, 0, a), bevel=0)
    box((0.6, 1.7, 1.0), (0.09, 0.09, 0.8), [mat((0.3, 0.2, 0.1))], rot=(0.2, 0.2, 0), bevel=0)
    mesh([(0.55, 1.65, 0.62), (0.65, 1.75, 0.62), (1.7, 2.3, 0.62), (1.75, 2.15, 0.62)], [(0, 1, 2, 3)],
         mat((0.1, 0.1, 0.14)))
    person(2.9, 2.9, (0.26, 0.2, 0.42), h=1.35, hair=(0.7, 0.45, 0.2))
    figure(-1.6, -0.5, (0.28, 0.08, 0.1), h=1.7, staff=False)
    s_cam = (0.4, -5.4, 3.6)
    for i in range(4):
        cloud(-70 + i * 46, 220, 84 + (i % 2) * 20, 11, (1, 1, 1), emit=0.7)
    haze(0.004, (0.92, 0.95, 0.95), size=260)
    camera(s, s_cam, (0.5, 4.2, 1.0), lens=28)


def home_royal(s):
    """Bess losing at cards, on purpose, to three carters."""
    wood = shades((0.28, 0.17, 0.09), grain=0.4)
    room(s, 12, 6.5, 3.5, shades((0.46, 0.37, 0.26), n=1, grain=0.3), shades((0.22, 0.15, 0.09), n=1, grain=0.4), y0=-9)
    beams(12, 3.5, wood, range(-6, 7, 2))
    hearth(-4.0, 6.2, shades((0.36, 0.33, 0.32), grain=0.35), 420)
    table(0.8, 2.4, 3.0, 1.5, wood)
    person(0.8, 3.5, (0.24, 0.42, 0.34), h=1.45, hair=(0.65, 0.3, 0.1), skirt=True)
    person(-1.2, 2.9, DRAB[0], h=1.5)
    person(2.8, 2.9, DRAB[2], h=1.55)
    figure(1.9, 1.0, DRAB[1], h=1.4, pack=False, staff=False)
    card, red = mat((0.95, 0.93, 0.86), emit=0.2), mat((0.7, 0.12, 0.1))
    for i, (x, y, a) in enumerate(((0.3, 2.2, 0.3), (0.7, 2.5, -0.4), (1.0, 2.1, 0.7), (1.5, 2.6, 0.1), (-0.2, 2.7, -0.2))):
        box((x, y, 0.86), (0.24, 0.34, 0.02), [red if i == 1 else card], rot=(0, 0, a), bevel=0)
    for i in range(6):
        cone((1.9 + (i % 2) * 0.16, 2.2, 0.88 + (i // 2) * 0.05), 0.09, 0.09, 0.04, mat((1.0, 0.75, 0.25), emit=0.4))
    candle(-0.4, 2.2, 0.84, 170)
    figure(-1.9, -0.9, (0.3, 0.14, 0.4), h=1.7, staff=False)
    haze(0.012, (1.0, 0.82, 0.58), size=50)
    camera(s, (0.2, -6.2, 2.1), (0.4, 3, 1.4), lens=30)


def home_wanderer(s):
    """Ferrick's cart, which sounds like a kitchen falling downstairs."""
    wood, _ = wellside(s, 'gold', wx=-5.0, wy=6.0)
    box((1.8, 3.4, 1.1), (3.6, 1.6, 0.25), wood)
    for x in (0.6, 3.0):
        wheel(x, 2.5, 0.75, 0.7, wood[0])
    metal = [mat(c, rough=0.35) for c in ((0.75, 0.42, 0.2), (0.6, 0.6, 0.64), (0.35, 0.35, 0.38), (0.8, 0.6, 0.25))]
    for x in (0.2, 3.4):
        box((x, 2.8, 2.3), (0.09, 0.09, 2.4), wood, bevel=0)
    box((1.8, 2.8, 3.4), (3.6, 0.09, 0.09), wood, bevel=0)
    for i in range(8):
        z = 2.95 - (i % 3) * 0.22
        ball((0.45 + i * 0.4, 2.7, z), 0.2 + (i % 2) * 0.05, metal[i % 4], scale=(1, 0.8, 0.8))
        box((0.45 + i * 0.4, 2.7, z + 0.27), (0.03, 0.03, 0.3), wood, bevel=0)
    for i in range(9):
        ball((0.4 + i * 0.36, 3.2, 1.45 + (i % 3) * 0.2), 0.25, metal[(i * 2 + 1) % 4])
    horse(-1.6, 3.4, (0.36, 0.32, 0.3), s=0.75)
    for dx in (-0.12, 0.12):  # a mule, by the ears
        cone((-2.55 + dx, 3.4, 1.95), 0.05, 0.02, 0.42, mat((0.3, 0.26, 0.24)))
    person(-0.3, 2.0, (0.6, 0.36, 0.14), h=1.6, hair=(0.75, 0.75, 0.72))
    figure(-3.4, -0.6, HERO, h=1.7)
    well_end(s, x=0.2)


# ---- the road and the people on it

def skirmish(s):
    """Three hundred men and a turnip field, in the rain."""
    countryside(s, 'grey')
    ground(shades((0.26, 0.2, 0.15), n=1, grain=0.35), size=90)
    leaf = shades((0.14, 0.26, 0.1), n=5, spread=0.4)
    for r in range(9):
        for i in range(24):
            blob((-14 + i * 1.2, -3 + r * 1.7, 0.42), 0.24, leaf, squash=0.7)
    box((3, 9.5, 0.7), (26, 0.6, 1.0), shades((0.3, 0.3, 0.32), grain=0.35))
    red, blue = (0.5, 0.1, 0.1), (0.14, 0.2, 0.42)
    for i in range(12):
        x = -7.5 + i * 0.7 + random.uniform(-0.3, 0.3)
        y = 2.2 + random.uniform(0, 5)
        person(x, y, red, h=1.7, hair=(0.35, 0.35, 0.38), tool=2.7)
        x = 1.4 + i * 0.7 + random.uniform(-0.3, 0.3)
        person(x, 2.2 + random.uniform(0, 5), blue, h=1.7, hair=(0.35, 0.35, 0.38), tool=2.7)
    for x, y, c in ((-1.5, 0.8, red), (0.9, 1.6, blue), (3.6, -0.2, red)):  # down
        box((x, y, 0.5), (1.5, 0.4, 0.3), [mat(c)], rot=(0, 0, random.uniform(-0.5, 0.5)))
    for x, c in ((-5, red), (5.5, blue)):
        box((x, 6, 2.6), (0.08, 0.08, 4.4), shades((0.2, 0.14, 0.08)), bevel=0)
        mesh([(x, 5.9, 4.8), (x + 1.7, 5.9, 4.5), (x + 1.5, 5.9, 3.7), (x, 5.9, 3.6)], [(0, 1, 2, 3)], mat(c))
    figure(-2.4, -2.6, HERO, h=1.75)
    haze(0.008, (0.7, 0.73, 0.8), size=260)
    camera(s, (0, -9, 2.6), (0, 5, 1.8), lens=30)


def queue(s):
    """Withy End, and the first queue it has ever had for anything but a ferry."""
    countryside(s, 'grey')
    ground(shades((0.34, 0.31, 0.28), n=1, grain=0.35), size=60, bumps=0.1)
    plaster, wood = shades((0.55, 0.52, 0.45), grain=0.25), shades((0.22, 0.15, 0.1), grain=0.4)
    box((3.5, 5, 2.2), (6, 3, 4.4), plaster)
    mesh([(0, 3.1, 4.3), (7, 3.1, 4.3), (7, 5, 6.6), (0, 5, 6.6)], [(0, 1, 2, 3)], shades((0.26, 0.2, 0.18))[0])
    for x in (0.6, 2.3, 4.7, 6.4):
        box((x, 3.44, 2.2), (0.2, 0.1, 4.4), wood, bevel=0)
    box((3.5, 3.4, 1.6), (1.3, 0.12, 1.3), [mat((1.0, 0.7, 0.35), emit=1.6)], bevel=0)
    box((3.5, 3.3, 0.6), (1.4, 0.2, 1.1), wood)
    person(3.5, 3.38, (0.3, 0.45, 0.3), h=1.6, hair=(0.45, 0.42, 0.4), skirt=True)
    box((3.5, 3.3, 2.55), (1.7, 0.1, 0.4), [mat((0.12, 0.12, 0.13))], bevel=0)
    for i in range(5):  # prices, struck out
        box((2.95 + i * 0.27, 3.22, 2.55), (0.17, 0.04, 0.05), [mat((0.9, 0.9, 0.85), emit=0.5)], rot=(0, 0.6, 0), bevel=0)
    ball((5.6, 3.1, 3.4), 0.32, mat((0.3, 0.55, 0.4), emit=0.5), scale=(1, 0.5, 1.3))
    house(-8, 9, 6, 5, 3.4, plaster, shades((0.26, 0.2, 0.18)), lit=False)
    for i in range(11):
        x, y = 2.6 - i * 0.85, 2.2 - math.sin(i * 0.5) * 0.7
        (person if i % 3 else figure)(x, y, DRAB[i % 5], h=random.uniform(1.25, 1.75))
    figure(1.9, -1.8, HERO, h=1.7)
    haze(0.012, (0.8, 0.84, 0.85), size=260)
    camera(s, (-0.6, -8, 2.2), (-0.2, 4, 2.1), lens=30)


def evacuation(s):
    """A bench across a hay cart, and the children on it in a row."""
    countryside(s, 'predawn')
    meadow((0.16, 0.22, 0.1), area=(-30, 30, -13, 40), n=8000)
    ground(shades((0.4, 0.33, 0.24), n=1, grain=0.25), size=16, bumps=0.36)
    water(26, 110, (0.3, 0.32, 0.42), level=0.5)
    wood = shades((0.34, 0.23, 0.13), grain=0.4)
    box((0.6, 3, 1.05), (5.2, 1.7, 0.3), wood)
    for x in (-1.1, 2.3):
        wheel(x, 2.05, 0.85, 0.75, wood[0])
    blob((0.6, 3.5, 1.4), 1.2, shades((0.7, 0.55, 0.22)), squash=0.4).scale.x = 2.0
    box((0.6, 2.5, 1.5), (4.8, 0.4, 0.1), wood)
    cloths = ((0.65, 0.25, 0.2), (0.3, 0.4, 0.6), (0.7, 0.55, 0.25), (0.35, 0.5, 0.35), (0.5, 0.35, 0.5), (0.6, 0.4, 0.3))
    for i in range(6):
        x = -1.35 + i * 0.78
        seated(x, 2.45, cloths[i], h=1.15, z=1.5)
        ball((x, 2.12, 1.86), 0.07, mat((0.95, 0.75, 0.4), emit=0.6))
    horse(-3.9, 3, (0.36, 0.22, 0.13))
    person(3.9, 2.2, (0.3, 0.3, 0.42), h=1.5, hair=(0.85, 0.85, 0.84), skirt=True)
    figure(-0.6, -0.9, HERO, h=1.7, staff=False)
    for i in range(5):
        figure(6 + i * 1.3, 6 + i * 1.6, DRAB[i % 5], h=1.65)
    for x in (-11, -7.5):
        hut(x, 9, 0.3, 3.4, 3, 2.2, shades((0.4, 0.38, 0.38)), shades((0.3, 0.25, 0.2)))
    for i in range(3):
        ship(-12 + i * 11, 55 + i * 9, shades((0.12, 0.09, 0.1)), mat((0.35, 0.12, 0.12)), s=1.5)
    haze(0.006, (0.95, 0.8, 0.75), size=260)
    camera(s, (0, -7.2, 2.3), (0.3, 5, 1.9), lens=30)


def dark_farms(s):
    """Farm after farm upriver with its lights put out."""
    countryside(s, 'night')
    stars(170)
    meadow((0.06, 0.1, 0.09), area=(-30, 30, -13, 40), n=8000)
    strip(0, -14, 5, 60, 1.6, 0.8, mat((0.24, 0.23, 0.27), grain=0.3))
    dark, roof = shades((0.14, 0.14, 0.19), grain=0.3), shades((0.08, 0.08, 0.12), grain=0.3)
    for x, y, w in ((-8, 10, 6), (10, 13, 6.5), (-4, 25, 6), (15, 27, 7), (-17, 22, 6)):
        house(x, y, w, 5, 3, dark, roof, lit=False)
    bark = shades((0.06, 0.05, 0.07), grain=0.4)
    for x, y in ((-13, 7), (15, 7), (6, 21)):
        bare_tree(x, y, 6, bark)
    for x, y, c in ((-1.7, 1.6, (0.12, 0.09, 0.09)), (1.9, 3.0, (0.3, 0.28, 0.3))):
        horse(x, y, c)
        figure(x, y - 0.1, HERO if x < 0 else (0.4, 0.14, 0.12), h=1.6, staff=False, pack=False, z=0.95)
    lantern(-3.4, 1.3, 1.6, watts=130, r=0.13)
    disk((55, 250, 85), 9, (0.9, 0.93, 1.0), 6)
    haze(0.006, (0.45, 0.5, 0.8), size=260)
    camera(s, (0, -8, 2.2), (0.4, 5, 2.4), lens=30)


def dragon_door(s):
    """The great head in the gap of the barn, breathing out something that is
    not flame."""
    sky(s, (0.003, 0.003, 0.006))
    wood = shades((0.2, 0.13, 0.09), grain=0.4)
    box((0, 0, -0.1), (24, 26, 0.2), shades((0.22, 0.17, 0.11), n=1, grain=0.4), bevel=0)
    for k in (-1, 1):
        for i in range(8):
            box((k * (4.0 + i * 0.85), 7, 3.2), (0.8, 0.3, 6.4), wood, bevel=0)
    box((0, 7, 6.6), (9, 0.4, 1.2), wood)
    scale, belly = mat((0.36, 0.09, 0.1), rough=0.5, grain=0.3), mat((0.5, 0.26, 0.16), rough=0.6)
    ball((0.6, 8.4, 3.6), 1.9, scale, scale=(1.05, 1.2, 0.95))  # skull
    ball((-0.2, 6.4, 2.7), 1.15, scale, scale=(1.05, 1.5, 0.75))  # snout
    ball((-0.2, 6.3, 2.1), 1.0, belly, scale=(1.0, 1.4, 0.45))
    for dx in (-0.55, 0.35):
        ball((dx - 0.05, 4.95, 3.0), 0.15, mat((1.0, 0.5, 0.2), emit=3))
    for dx in (-0.75, 1.75):
        ball((dx, 6.85, 4.1), 0.3, mat((1.0, 0.72, 0.15), emit=5), scale=(1.2, 0.6, 0.8))
        box((dx, 6.6, 4.1), (0.09, 0.09, 0.42), [mat((0.02, 0.01, 0.01))], bevel=0)
        cone((dx + (0.5 if dx > 0 else -0.4), 8.6, 5.6), 0.35, 0.03, 2.2, mat((0.75, 0.66, 0.5)), rot=(-0.6, 0, 0))
    for i in range(6):
        cone((0.6, 7.6 + i * 0.5, 5.3 + i * 0.1), 0.22, 0.02, 0.7, scale)
    lamp((-2.6, 2.6, 4.6), (1.0, 0.75, 0.55), 900, radius=1.0)
    lamp((3.4, 3.4, 5.2), (1.0, 0.45, 0.25), 600, radius=0.8)
    lamp((-0.2, 3.6, 1.6), (0.6, 0.8, 1.0), 240, radius=0.8)
    straw = shades((0.55, 0.42, 0.18))
    for i in range(10):
        blob((random.uniform(-7, 7), random.uniform(1, 5), 0.15), 0.5, straw, squash=0.35)
    for x, y, c, h in ((-3.6, 2.6, DRAB[0], 1.6), (-4.6, 3.4, DRAB[3], 1.3), (4.4, 2.6, DRAB[4], 1.65), (5.4, 3.2, DRAB[2], 1.1)):
        figure(x, y, c, h=h, pack=False, staff=False)
    figure(-0.3, 0.6, HERO, h=1.75)
    lantern(3.2, 2.2, 0.35, watts=70)
    haze(0.008, (0.8, 0.82, 1.0), size=50)
    camera(s, (0, -6.4, 2.0), (0, 5, 2.9), lens=28)


def barn_roof(s):
    """Mira on the barn roof, hammer raised, and a pear tree in leaf."""
    countryside(s, 'day')
    bark, leaf = shades(BARK, grain=0.4), shades((0.16, 0.4, 0.1), n=8, spread=0.4)
    meadow((0.18, 0.34, 0.1), area=(-30, 30, -13, 40), n=12000)
    wood, roof = shades((0.5, 0.2, 0.13), grain=0.35), shades((0.42, 0.35, 0.26), grain=0.35)
    house(3.6, 6, 7, 6, 3.2, wood, roof, lit=False, chimney=False)
    box((3.6, 2.94, 1.5), (2.0, 0.1, 2.5), shades((0.3, 0.12, 0.08)), bevel=0)
    for a in (-0.65, 0.65):
        box((3.6, 2.86, 1.5), (0.14, 0.06, 3.0), [mat((0.85, 0.82, 0.74))], rot=(0, a, 0), bevel=0)
    seated(2.3, 5.4, (0.95, 0.55, 0.15), h=2.7, hair=(0.6, 0.2, 0.06), z=5.8)
    box((3.0, 5.3, 7.5), (0.12, 0.12, 1.0), [mat((0.3, 0.2, 0.1))], rot=(0, 0.5, 0), bevel=0)
    box((3.25, 5.3, 7.95), (0.6, 0.22, 0.26), [mat((0.5, 0.5, 0.54))], rot=(0, 0.5, 0), bevel=0)
    for i in range(7):  # the ladder
        box((-0.2 + i * 0.12, 2.8 + i * 0.1, 0.7 + i * 0.5), (0.6, 0.06, 0.07), shades((0.6, 0.45, 0.25)), bevel=0)
    tree(-5.6, 5.5, 6.5, bark, leaf)
    for i in range(14):
        ball((-5.6 + random.uniform(-1.9, 1.9), 4.0, 4.6 + random.uniform(-1.0, 1.3)), 0.15, mat((0.85, 0.8, 0.25)), scale=(1, 1, 1.3))
    white = shades((0.92, 0.92, 0.88), n=3)
    for i in range(9):
        box((-10 + i * 1.15, 1.4, 0.85), (0.14, 0.12, 1.1), white, bevel=0)
    for z in (0.75, 1.15):
        box((-5.4, 1.36, z), (9.4, 0.07, 0.12), white, bevel=0)
    figure(1.0, -2.2, HERO, h=1.65)
    disk((-60, 250, 90), 10, (1, 0.97, 0.88), 7)
    for i in range(4):
        cloud(-70 + i * 46, 220, 90 + (i % 2) * 20, 12, (1, 1, 1), emit=0.7)
    haze(0.004, (0.9, 0.94, 0.95), size=260)
    camera(s, (-0.6, -9.5, 2.0), (-0.2, 5, 3.6), lens=28)


def saddle_night(s):
    """Two of them against one saddle, and one blanket between."""
    countryside(s, 'night')
    stars(190)
    meadow((0.07, 0.12, 0.09), area=(-30, 30, -13, 40), n=9000)
    canvas = shades((0.42, 0.4, 0.42), grain=0.2)
    for x, y in ((-8, 9), (-3.4, 12), (3.4, 13), (8.5, 10)):
        tent(x, y, canvas, r=2.0, h=2.7)
    leather = mat((0.3, 0.15, 0.07), rough=0.5)
    ball((0.1, 2.7, 0.75), 0.6, leather, scale=(2.0, 0.7, 0.8))
    ball((0.1, 2.7, 1.15), 0.25, leather, scale=(3.4, 0.8, 0.7))
    seated(-0.5, 1.9, HERO, h=1.85, hair=(0.25, 0.14, 0.07), z=0.3)
    seated(0.5, 1.9, (0.5, 0.13, 0.12), h=1.85, hair=(0.08, 0.06, 0.07), z=0.3)
    rug = shades((0.34, 0.12, 0.13), n=2)
    ball((0, 1.45, 0.62), 0.5, rug[0], scale=(1.9, 0.9, 0.6))
    ball((0, 1.0, 0.42), 0.45, rug[1], scale=(2.2, 1.0, 0.5))
    cone((1.5, 1.3, 0.6), 0.12, 0.05, 0.5, mat((0.12, 0.3, 0.16), rough=0.2))
    lantern(-1.7, 1.3, 0.55, watts=150)
    fire(6.6, 6.4, 0.3, 160, z=0.3)
    seated(7.8, 6.6, DRAB[0], h=1.6, z=0.3)
    for i in range(3):
        horse(-9 + i * 2.6, 6.4, (0.14 + i * 0.05, 0.1, 0.09), s=0.9, d=1)
    disk((-50, 250, 72), 9, (0.9, 0.93, 1.0), 6)
    haze(0.006, (0.5, 0.55, 0.85), size=260)
    camera(s, (0, -4.4, 1.5), (0, 5, 1.8), lens=30)


def bay_mare(s):
    """Corenna, on a horse she bought herself, that will not be moved."""
    wellside(s, 'gold', wx=-3.0, wy=3.8)
    horse(0.4, 2.6, (0.42, 0.18, 0.08), s=1.15)
    box((0.4, 2.6, 1.95), (0.8, 0.9, 0.2), [mat((0.24, 0.12, 0.07))])
    body(0.4, 2.45, 1.6, (0.42, 0.16, 0.36), hair=(0.75, 0.55, 0.25), skirt=True, z=1.35)
    blob((1.4, 2.6, 1.9), 0.35, shades((0.4, 0.36, 0.3)))
    figure(3.0, -0.6, HERO, h=1.7)
    dog(-4.6, 1.2)
    well_end(s)


def vesper_well(s):
    """A battle-sister at the well, reading."""
    wood, stone = wellside(s, 'day', wx=-0.6, wy=3.8)
    grey, linen = (0.72, 0.71, 0.68), mat((0.96, 0.95, 0.92))
    person(1.3, 2.4, grey, h=1.6, hair=(0.05, 0.04, 0.05), skirt=True)
    box((1.3, 2.2, 1.55), (0.42, 0.05, 0.06), [linen], bevel=0)
    for dx in (-0.09, 0.09):  # spectacles
        ball((1.3 + dx, 2.18, 1.42), 0.055, mat((0.8, 0.9, 1.0), emit=1.0), scale=(1, 0.3, 1))
    box((1.3, 2.05, 1.05), (0.5, 0.3, 0.07), [mat((0.5, 0.14, 0.12))], rot=(0.5, 0, 0), bevel=0)
    box((1.3, 2.02, 1.09), (0.44, 0.26, 0.04), [linen], rot=(0.5, 0, 0), bevel=0)
    steel = mat((0.65, 0.66, 0.7), rough=0.35)
    box((0.35, 2.55, 1.05), (0.09, 0.09, 1.9), wood, rot=(0, 0.18, 0), bevel=0)  # her hammer, resting
    box((0.18, 2.55, 2.0), (0.6, 0.34, 0.36), [steel], rot=(0, 0.18, 0))
    cone((2.6, 2.6, 0.9), 0.55, 0.55, 0.1, mat((0.9, 0.7, 0.25), rough=0.4), rot=(1.3, 0, 0), verts=16)
    figure(-2.6, -0.7, HERO, h=1.7)
    well_end(s)


def lowfold_burial(s):
    """A gatepost for every grave, and the flock looking on."""
    countryside(s, 'grey')
    meadow((0.2, 0.3, 0.14), area=(-30, 30, -13, 40), n=11000)
    stone, wood = shades((0.46, 0.46, 0.46), grain=0.35), shades((0.4, 0.33, 0.25), grain=0.4)
    for i in range(44):
        blob((-15 + i * 0.7, 9 + random.uniform(-0.2, 0.2), 0.7 + (i % 3) * 0.3), 0.45, stone, squash=0.7)
    for r in range(3):
        for i in range(7):
            if (r, i) in ((0, 3), (0, 4), (1, 3)):
                continue
            box((-7.4 + i * 2.4 + r * 0.6, 2.6 + r * 2.1, 1.0), (0.24, 0.2, 1.5), wood, rot=(0, random.uniform(-0.09, 0.09), 0))
    box((0.6, 1.8, 0.42), (2.3, 1.0, 0.3), shades((0.24, 0.16, 0.1), n=1, grain=0.3))
    box((1.95, 2.0, 1.15), (0.26, 0.22, 1.8), shades((0.65, 0.5, 0.32), grain=0.3))
    for i, x in enumerate((-2.4, -1.3, 0.0, 1.0, 2.9, 3.9)):
        person(x, 3.6 + (i % 2) * 0.5, DRAB[i % 5], h=(1.7, 1.1, 1.6, 1.65, 1.2, 1.7)[i], skirt=i % 2 == 0)
    wool = shades((0.85, 0.83, 0.78))
    for i in range(9):
        sheep(-12 + i * 3 + random.uniform(-0.6, 0.6), 11.5 + random.uniform(0, 4), wool)
    figure(-2.0, -1.2, HERO, h=1.7, staff=False)
    for i in range(5):
        cloud(-80 + i * 40, 200, 80 + (i % 2) * 16, 13, (0.7, 0.72, 0.74))
    haze(0.008, (0.82, 0.85, 0.87), size=260)
    camera(s, (0.4, -7.4, 3.2), (0.5, 4, 1.3), lens=36)


def coffin_cart(s):
    """A square sandy man, out of breath, pushing six foot of elm uphill."""
    countryside(s, 'dusk')
    meadow((0.14, 0.18, 0.09), area=(-30, 30, -13, 40), n=9000)
    strip(-4, -14, 4, 50, 2.4, 1.0, mat((0.42, 0.33, 0.26), grain=0.3))
    wood, elm = shades((0.3, 0.2, 0.12), grain=0.4), shades((0.68, 0.45, 0.22), grain=0.25)
    box((0.8, 2.6, 1.0), (2.9, 1.0, 0.14), wood)
    wheel(0.8, 1.95, 0.8, 0.68, wood[0])
    box((-1.2, 2.3, 1.1), (1.4, 0.08, 0.08), wood, rot=(0, 0.1, 0), bevel=0)
    v = [(-0.6, 2.2, 1.12), (1.5, 2.05, 1.12), (2.3, 2.3, 1.12), (2.3, 2.9, 1.12), (1.5, 3.15, 1.12), (-0.6, 3.0, 1.12)]
    v += [(x, y, 1.72) for x, y, _ in v]
    mesh(v, [(6, 7, 8, 9, 10, 11), (0, 1, 7, 6), (1, 2, 8, 7), (2, 3, 9, 8), (3, 4, 10, 9), (4, 5, 11, 10), (5, 0, 6, 11)], elm[0])
    for x in (0.0, 1.5):
        ball((x, 2.02, 1.42), 0.08, mat((0.9, 0.7, 0.3), rough=0.3))
    person(-2.1, 2.3, (0.58, 0.46, 0.3), h=1.6, hair=(0.75, 0.55, 0.28))
    bark = shades((0.09, 0.06, 0.06), grain=0.4)
    for x, y in ((-10, 9), (10, 12), (7, 20)):
        bare_tree(x, y, 6.5, bark)
    for i in range(7):  # the temple on its hill
        box((13 + i * 1.0, 34, 5.5 - abs(i - 3) * 0.3), (0.45, 0.45, 5), shades((0.5, 0.4, 0.4)), bevel=0)
    figure(2.5, -0.6, HERO, h=1.7)
    disk((-40, 250, 45), 10, (1, 0.65, 0.4), 7)
    haze(0.006, (1.0, 0.65, 0.5), size=260)
    camera(s, (0, -7.2, 2.3), (0.2, 4, 1.6), lens=36)


def night_row(s):
    """A back window, a girl on one ankle, and a lantern turning the corner."""
    sky(s, (0.02, 0.03, 0.1), (0.1, 0.12, 0.28), 0.7)
    INFO['hour'] = 'night'
    stars(80)
    sun((math.radians(45), 0, math.radians(-30)), (0.5, 0.6, 1.0), 1.4)
    box((0, 8, -0.1), (30, 44, 0.2), shades((0.22, 0.22, 0.27), n=1, grain=0.4), bevel=0)
    wall, wood = shades((0.28, 0.27, 0.32), grain=0.3), shades((0.12, 0.09, 0.09), grain=0.4)
    for k in (-1, 1):
        for i in range(4):
            y, h = 2 + i * 4.6, 5.6 + ((i * 7 + k) % 3) * 0.8
            box((k * 5.6, y, h / 2), (4.6, 4.4, h), wall)
            box((k * 5.4, y, h - 1.4), (5.2, 4.5, 2.8), wall)
            for d in (-1.6, 0, 1.6):
                box((k * 2.78, y + d, h - 1.4), (0.1, 0.14, 2.8), wood, bevel=0)
            mesh([(k * 2.4, y - 2.3, h), (k * 2.4, y + 2.3, h), (k * 5.6, y + 2.3, h + 2.6), (k * 5.6, y - 2.3, h + 2.6)],
                 [(0, 1, 2, 3)], wood[0])
    box((-2.72, 2.2, 4.0), (0.1, 1.0, 1.1), [mat((1.0, 0.65, 0.28), emit=1.7)], bevel=0)  # the open window
    lamp((-2.2, 2.0, 4.0), (1.0, 0.65, 0.3), 90)
    box((-2.4, 1.5, 4.0), (0.6, 0.06, 1.1), wood, bevel=0)
    seated(-1.6, 1.8, (0.34, 0.24, 0.42), h=1.6, hair=(0.4, 0.2, 0.08), z=0.0)
    box((-1.15, 1.5, 0.6), (0.4, 0.2, 0.3), [mat((0.75, 0.65, 0.4))])
    for i in range(6):  # six pikes and a plain black coat
        person(-0.9 + (i % 3) * 0.95, 14.5 + (i // 3) * 1.3, (0.2, 0.22, 0.32), h=1.75, hair=(0.4, 0.4, 0.45), tool=3.0)
    person(0.1, 12.6, (0.03, 0.03, 0.04), h=1.8, hair=(0.1, 0.1, 0.1))
    lantern(0.75, 12.3, 1.2, watts=420, r=0.2)
    figure(1.6, -1.6, HERO, h=1.7)
    haze(0.02, (0.55, 0.6, 0.9), size=120)
    camera(s, (0.4, -6.6, 1.9), (-0.1, 6, 2.3), lens=28)


def lugger(s):
    """The bay, a broad tarred boat, and SORRY, ABEL on the bow."""
    countryside(s, 'day')
    water(-20, 118, (0.08, 0.26, 0.36), level=0.0, width=300)
    for _ in range(50):
        blob((random.uniform(-30, 30), random.uniform(-4, 40), 0.03), random.uniform(0.2, 0.5), [mat((0.85, 0.93, 1.0))],
             squash=0.12).scale.x = 3
    hull = shades((0.07, 0.06, 0.07), grain=0.3)
    ball((0.4, 5, 0.35), 1.0, hull[0], scale=(4.6, 1.4, 1.3))
    box((0.4, 5, 1.05), (7.6, 1.9, 0.16), shades((0.5, 0.35, 0.2), grain=0.3))
    for i in range(9):  # the name, in white
        if i != 5:
            box((-3.0 + i * 0.26, 3.75 + i * -0.02, 0.85), (0.16, 0.06, 0.24), [mat((0.95, 0.95, 0.9), emit=0.6)], bevel=0)
    box((0.7, 5, 4.0), (0.16, 0.16, 6.4), shades((0.3, 0.2, 0.12)), bevel=0)
    mesh([(-2.6, 5, 5.4), (3.4, 5, 7.0), (4.2, 5, 1.9), (0.8, 4.3, 3.4), (-1.9, 5, 2.2)], [(0, 1, 3, 4), (1, 2, 3)],
         mat((0.6, 0.24, 0.12), grain=0.2))
    person(3.2, 4.9, (0.24, 0.36, 0.5), h=1.65, hair=(0.75, 0.6, 0.35), z=1.1)
    figure(-1.6, 4.9, HERO, h=1.65, z=1.1, staff=False)
    rock = shades((0.36, 0.36, 0.38), grain=0.35)
    crag(-24, 60, 15, 13, rock)
    crag(-14, 66, 8, 9, rock)
    tower(-23, 58, 1.8, 24, shades((0.7, 0.68, 0.62), grain=0.3), lit=True)
    for i in range(6):  # gulls
        x, z = -6 + i * 2.7, 6.5 + (i * 5 % 4) * 0.8
        for k in (-1, 1):
            box((x + k * 0.2, 9, z), (0.45, 0.1, 0.05), [mat((0.95, 0.95, 0.95))], rot=(0, -k * 0.45, 0), bevel=0)
    disk((60, 250, 90), 10, (1, 0.97, 0.88), 7)
    for i in range(4):
        cloud(-70 + i * 46, 220, 70 + (i % 2) * 20, 12, (1, 1, 1), emit=0.7)
    haze(0.004, (0.88, 0.94, 0.98), size=260)
    camera(s, (0, -7.5, 2.4), (0, 6, 3.0), lens=26)


def old_forge(s):
    """Skell Ridge: stairs for shorter legs, and warm air out of every door."""
    countryside(s, 'dusk')
    stone = shades((0.32, 0.28, 0.3), grain=0.4)
    meadow((0.12, 0.13, 0.09), area=(-30, 30, -13, 8), n=5000)
    for i in range(5):
        w = 26 - i * 4
        box((0, 9 + i * 2.2, 1.1 + i * 2.2), (w, 3.4, 2.4), stone, bevel=0.15)
        n = 5 - i
        for k in range(n):
            x = (k - (n - 1) / 2) * 4.2
            if abs(x) < 1.2 and i < 4:
                continue
            box((x, 7.28 + i * 2.2, 1.0 + i * 2.2), (1.3, 0.12, 1.5), [mat((1.0, 0.36, 0.1), emit=3.2)], bevel=0)
            box((x, 7.22 + i * 2.2, 1.9 + i * 2.2), (1.8, 0.2, 0.3), stone, bevel=0)
            lamp((x, 6.6 + i * 2.2, 1.0 + i * 2.2), (1.0, 0.45, 0.18), 90)
    for i in range(26):
        box((0, 5.6 + i * 0.42, 0.3 + i * 0.42), (1.9, 0.5, 0.44), shades((0.42, 0.37, 0.37), n=2, grain=0.3), bevel=0)
    for k in (-1, 1):
        box((k * 1.7, 5.4, 1.4), (0.7, 0.7, 2.6), stone)
        ball((k * 1.7, 5.4, 2.9), 0.45, stone[0])
    rocks((-15, 15, -2, 6), 26, 0.7, stone)
    figure(-0.9, 0.4, HERO, h=1.7)
    figure(0.6, 1.2, DRAB[0], h=1.3)
    haze(0.008, (1.0, 0.6, 0.45), size=260)
    camera(s, (0, -8.5, 2.0), (0, 6, 4.0), lens=26)


def loft_steps(s):
    """Ilse on the loft steps with her husband's coat across her knees."""
    wood = shades((0.32, 0.21, 0.12), grain=0.4)
    room(s, 9, 5.5, 4.2, shades((0.3, 0.22, 0.14), n=1, grain=0.4), shades((0.24, 0.18, 0.11), n=1, grain=0.4), y0=-8)
    beams(9, 4.2, wood, range(-6, 6, 2))
    for i in range(8):
        box((0.6 + i * 0.42, 3.4, 0.2 + i * 0.38), (0.5, 1.7, 0.14), wood)
        box((0.6 + i * 0.42, 4.2, 0.1 + i * 0.19), (0.3, 0.1, 0.2 + i * 0.38), wood, bevel=0)
    seated(1.45, 3.1, (0.36, 0.26, 0.38), h=1.75, hair=(0.62, 0.58, 0.52), z=0.95)
    box((1.4, 2.62, 1.45), (1.15, 0.5, 0.12), [mat((0.26, 0.32, 0.26))], rot=(0.35, 0, 0), bevel=0.05)
    for dx, c in ((-0.2, (0.6, 0.4, 0.2)), (0.05, (0.5, 0.2, 0.16)), (0.28, (0.7, 0.6, 0.35))):  # three patches
        box((1.4 + dx, 2.5, 1.52), (0.18, 0.18, 0.05), [mat(c)], rot=(0.35, 0, 0), bevel=0)
    lantern(0.35, 2.9, 0.75, watts=120, r=0.12)
    lamp((0.4, -0.6, 2.4), (1.0, 0.72, 0.42), 260, radius=0.6)
    hay = shades((0.62, 0.48, 0.2), spread=0.3)
    for i in range(16):
        blob((-3.6 + random.uniform(-0.8, 1.6), 4.2 + random.uniform(-0.8, 0.8), random.uniform(0.2, 1.5)), 0.7, hay, squash=0.6)
    for x, y in ((-2.7, 2.7), (-3.6, 2.9)):  # children asleep
        ball((x, y, 0.5), 0.35, mat((0.5, 0.3, 0.26)), scale=(1.8, 0.8, 0.6))
        ball((x + 0.6, y - 0.05, 0.58), 0.18, mat((0.45, 0.28, 0.12)))
    box((-1.4, 5.25, 2.9), (0.9, 0.1, 0.8), [mat((0.3, 0.38, 0.7), emit=1.6)], bevel=0)
    figure(-1.0, 0.4, HERO, h=1.65, staff=False)
    haze(0.01, (1.0, 0.8, 0.55), size=40)
    camera(s, (0.5, -4.6, 1.9), (0.6, 3, 1.4), lens=32)


def fishing_village(s):
    """A place that measures time in tides."""
    countryside(s, 'predawn')
    ground(shades((0.55, 0.48, 0.38), n=1, grain=0.25), size=30, bumps=0.2)
    water(5.5, 118, (0.22, 0.32, 0.42), level=0.22, width=300)
    plank, roof = shades((0.4, 0.38, 0.38), grain=0.4), shades((0.24, 0.24, 0.28), grain=0.35)
    for x, y, w in ((-7.4, 3.2, 3.8), (-11.5, 6, 4), (8.4, 4.2, 4), (12.5, 7.5, 4)):
        for dx in (-1.2, 1.2):
            for dy in (-1, 1):
                box((x + dx, y + dy, 0.4), (0.2, 0.2, 1.4), plank, bevel=0)
        hut(x, y, 1.0, w, 3, 2.2, plank, roof)
    for i in range(12):  # the jetty
        box((0.4, 3.2 + i * 1.0, 0.75), (1.7, 0.85, 0.12), plank, bevel=0)
        if i % 3 == 0:
            for dx in (-0.8, 0.8):
                box((0.4 + dx, 3.2 + i, 0.6), (0.15, 0.15, 1.5), plank, bevel=0)
    hull = shades((0.3, 0.18, 0.12))
    ship(-5.5, 15, hull, mat((0.8, 0.66, 0.5)), s=0.8)
    ship(8, 26, hull, mat((0.72, 0.3, 0.2)), s=0.9)
    ship(-14, 44, hull, mat((0.75, 0.62, 0.5)), s=1.0)
    ball((3.6, 1.6, 0.45), 0.7, hull[0], scale=(2.0, 0.8, 0.6))
    for x in (-4.6, -2.4):  # nets on a line
        box((x, 2.4, 1.2), (0.1, 0.1, 1.9), plank, bevel=0)
    net = mat((0.25, 0.4, 0.4))
    for i in range(8):
        box((-4.5 + i * 0.29, 2.4, 1.5), (0.04, 0.04, 1.2), [net], bevel=0)
    for z in (1.0, 1.4, 1.8, 2.05):
        box((-3.5, 2.4, z), (2.2, 0.04, 0.04), [net], bevel=0)
    person(-2.0, 3.0, (0.3, 0.4, 0.5), h=1.6, skirt=True)
    figure(1.1, -1.6, (0.34, 0.2, 0.12), h=1.8, hood=False)
    figure(-0.3, -2.0, HERO, h=1.7)
    lantern(0.4 - 0.8, 3.0, 1.6, watts=60)
    disk((20, 250, 26), 10, (1, 0.8, 0.6), 7)
    haze(0.006, (1.0, 0.82, 0.75), size=260)
    camera(s, (0, -8, 2.3), (0.2, 6, 2.0), lens=28)


# ---- first pages, turning points, and where people end up

def rain_barrel(s):
    """A name spoken alone into a rain barrel, under a chapel bell."""
    countryside(s, 'night')
    stars(110)
    ground(shades((0.2, 0.2, 0.25), n=1, grain=0.35), size=60, bumps=0.1)
    wall, roof = shades((0.24, 0.23, 0.3), grain=0.3), shades((0.12, 0.1, 0.16), grain=0.3)
    for x, y, w, h in ((-7, 5, 6, 4.6), (7.5, 6, 6, 5), (-3, 15, 6, 5), (6, 17, 7, 5.5), (-13, 14, 6, 5)):
        house(x, y, w, 5, h, wall, roof, lit=y > 10)
    tower(1.4, 21, 1.7, 14, wall, lit=False, roof=roof)
    ball((1.4, 18.9, 12.2), 0.75, mat((0.95, 0.7, 0.3), emit=1.0), scale=(1, 0.6, 1.1))
    wood = shades((0.36, 0.22, 0.12), grain=0.4)
    cone((-1.6, 1.8, 0.75), 0.62, 0.62, 1.5, wood[0], verts=12)
    for z in (0.35, 1.15):
        cone((-1.6, 1.8, z), 0.66, 0.66, 0.1, mat((0.3, 0.3, 0.34)), verts=12)
    cone((-1.6, 1.8, 1.49), 0.54, 0.54, 0.05, mat((0.55, 0.7, 1.0), emit=0.7), verts=12)
    body(-0.4, 1.7, 1.7, (0.36, 0.08, 0.1), hair=(0.06, 0.04, 0.05), cloak=True)
    ball((-0.4, 1.5, 1.05), 0.07, mat((1.0, 0.3, 0.15), emit=5))
    lamp((-1.4, 0.8, 2.0), (0.6, 0.7, 1.0), 90)
    lantern(2.9, 3.0, 2.0, watts=160)
    disk((-45, 250, 80), 9, (0.9, 0.93, 1.0), 6)
    haze(0.006, (0.5, 0.55, 0.85), size=260)
    camera(s, (0, -6.4, 1.9), (0.2, 6, 2.9), lens=28)


def clan_dawn(s):
    """The Ashbound war-camp at first light. Everyone is answered for."""
    countryside(s, 'predawn')
    meadow((0.24, 0.22, 0.12), area=(-30, 30, -13, 40), n=9000)
    hide, bone = shades((0.5, 0.3, 0.18), grain=0.35), mat((0.85, 0.8, 0.66))
    for x, y, r in ((-8, 8, 2.6), (-3, 13, 2.8), (4, 14, 3.0), (9.5, 9, 2.7), (-14, 15, 3), (15, 16, 3)):
        tent(x, y, hide, r=r, h=r * 1.4)
    for x in (-4.6, 5.2):  # tusked standards
        box((x, 5, 2.4), (0.12, 0.12, 4.8), shades((0.25, 0.16, 0.1)), bevel=0)
        mesh([(x - 0.7, 4.9, 4.5), (x + 0.7, 4.9, 4.5), (x + 0.6, 4.9, 2.7), (x, 4.9, 2.3), (x - 0.6, 4.9, 2.7)],
             [(0, 1, 2, 3, 4)], mat((0.62, 0.14, 0.1)))
        for k in (-1, 1):
            cone((x + k * 0.4, 5, 4.9), 0.1, 0.01, 0.8, bone, rot=(0, k * 0.7, 0))
    fire(0.4, 4.2, 0.5, 420, z=0.3)
    green = ((0.32, 0.45, 0.22), (0.28, 0.4, 0.24))
    for i, (x, y) in enumerate(((-2.2, 4.0), (-1.4, 5.6), (1.8, 5.7), (2.8, 4.1), (3.9, 5.0))):
        person(x, y, DRAB[i % 5], h=1.95, hair=(0.08, 0.06, 0.05), tool=2.8 if i % 2 else None, skin=green[i % 2])
    figure(-0.5, 0.2, (0.42, 0.2, 0.12), h=1.95, hood=False)
    disk((36, 250, 34), 10, (1, 0.8, 0.55), 7)
    haze(0.006, (1.0, 0.8, 0.66), size=260)
    camera(s, (0, -7.4, 2.2), (0, 6, 2.4), lens=28)


def perfect_rows(s):
    """People kneel in perfect rows, and the court calls it peace."""
    wood = shades((0.4, 0.38, 0.42), grain=0.25)
    room(s, 15, 15, 8, shades((0.42, 0.36, 0.44), n=1, grain=0.25), shades((0.34, 0.31, 0.36), n=1, grain=0.2), y0=-9)
    for k in (-1, 1):
        for i in range(5):
            y = -2 + i * 3.6
            cone((k * 5.4, y, 4), 0.5, 0.42, 8, wood[i % 3], verts=10)
            box((k * 6.6, y + 1.8, 4.6), (0.2, 1.1, 3.4), [mat((1.0, 0.8, 0.5), emit=1.5)], bevel=0)
    mesh([(-1.1, -8, 0.03), (1.1, -8, 0.03), (1.1, 11, 0.03), (-1.1, 11, 0.03)], [(0, 1, 2, 3)], mat((0.5, 0.07, 0.1)))
    for i in range(3):
        box((0, 12.4 + i * 0.4, 0.2 + i * 0.3), (6 - i, 3, 0.4), wood)
    gold = mat((0.95, 0.7, 0.25), rough=0.35)
    box((0, 13.6, 2.6), (1.9, 0.4, 3.6), [gold])
    seated(0, 13.0, (0.5, 0.1, 0.14), h=2.4, hair=(0.7, 0.6, 0.4), z=1.2)
    cone((0, 12.9, 2.72), 0.3, 0.36, 0.25, gold)
    for k in (-1, 1):
        mesh([(k * 2.6 - 0.8, 14.6, 7.4), (k * 2.6 + 0.8, 14.6, 7.4), (k * 2.6 + 0.8, 14.6, 3.2), (k * 2.6, 14.6, 2.5),
              (k * 2.6 - 0.8, 14.6, 3.2)], [(0, 1, 2, 3, 4)], mat((0.16, 0.2, 0.46)))
    for r in range(4):
        for i in range(3):
            for k in (-1, 1):
                seated(k * (1.9 + i * 1.05), 2.2 + r * 2.1, DRAB[(r + i) % 5], h=1.5, back=True)
    figure(-0.1, -1.4, (0.36, 0.14, 0.42), h=1.55, pack=False, staff=False)
    lamp((0, 9, 6.8), (1.0, 0.85, 0.6), 1500, radius=1.0)
    lamp((0, -2, 6.4), (1.0, 0.85, 0.65), 700, radius=1.0)
    haze(0.01, (1.0, 0.86, 0.7), size=60)
    camera(s, (0, -7.6, 2.8), (0, 8, 2.9), lens=26)


def the_stray(s):
    """A shape like a dog, described to someone who had never seen one."""
    countryside(s, 'dusk')
    stone = shades((0.42, 0.38, 0.4), grain=0.35)
    meadow((0.12, 0.15, 0.09), area=(-30, 30, -13, 40), n=8000)
    for x, h in ((-7, 5.5), (-4.4, 3.4), (4.6, 6), (7.4, 4.2), (10, 5)):
        cone((x, 7, h / 2), 0.6, 0.55, h, stone[0], verts=10)
    box((6, 7, 6.3), (4.4, 1.2, 0.7), stone, rot=(0, 0.08, 0))
    rocks((-9, 9, 3.4, 6.5), 30, 0.7, stone)
    grey = mat((0.4, 0.4, 0.45))
    ball((0.9, 3.6, 1.5), 0.55, grey, scale=(2.1, 0.7, 0.8), rot=(0, 0.12, 0))
    ball((-0.1, 3.6, 1.75), 0.5, grey, scale=(1, 0.75, 1.0))
    for i in range(6):  # its spine shows
        cone((-0.2 + i * 0.42, 3.6, 2.12 - i * 0.07), 0.09, 0.01, 0.42, grey)
    for x, a in ((-0.4, 0.12), (0.0, -0.1), (1.6, 0.16), (2.0, -0.2)):
        box((x, 3.5, 0.75), (0.13, 0.13, 1.7), [grey], rot=(0, a, 0), bevel=0)
    cone((-0.65, 3.5, 2.15), 0.3, 0.2, 1.0, grey, rot=(0, -0.9, 0))
    ball((-1.15, 3.45, 2.4), 0.34, grey, scale=(1.4, 0.8, 0.8))
    ball((-1.55, 3.4, 2.28), 0.2, grey, scale=(1.8, 0.8, 0.7))
    for dx, h in ((-0.95, 0.5), (-1.12, 0.42)):
        cone((dx, 3.45, 2.8), 0.1, 0.01, h, grey)
    ball((-1.22, 3.14, 2.5), 0.1, mat((1.0, 0.75, 0.15), emit=9))
    ball((-1.5, 3.12, 2.46), 0.09, mat((0.95, 0.97, 1.0), emit=5))
    cone((2.35, 3.6, 1.6), 0.03, 0.1, 1.3, grey, rot=(0, -1.0, 0))
    lamp((-1.4, 1.8, 2.8), (1.0, 0.8, 0.6), 130)
    figure(-2.9, 0.2, HERO, h=1.75)
    disk((40, 250, 40), 10, (1, 0.6, 0.35), 7)
    haze(0.008, (0.95, 0.6, 0.55), size=260)
    camera(s, (-0.2, -6.4, 2.0), (0.1, 5, 2.3), lens=30)


def two_cups(s):
    """Old Hendrik, a cup in both hands, and the wheel that would not hold."""
    countryside(s, 'dusk')
    meadow((0.14, 0.18, 0.09), area=(-30, 30, -13, 40), n=9000)
    strip(8, -14, 3, 50, 1.6, 0.9, mat((0.42, 0.33, 0.25), grain=0.3))
    wood = shades((0.36, 0.23, 0.13), grain=0.4)
    box((4.2, 4.6, 1.15), (3.8, 1.7, 0.7), wood, rot=(0, 0.13, 0))
    wheel(5.6, 3.6, 0.8, 0.75, wood[0])
    wheel(2.0, 2.9, 0.95, 0.75, wood[1])
    bark, leaf = shades(BARK, grain=0.4), shades((0.12, 0.2, 0.08), n=8, spread=0.45)
    for x, y in ((-9, 9), (-5, 15), (11, 13)):
        tree(x, y, 8, bark, leaf)
    fire(-0.6, 2.0, 0.42, 380, z=0.3)
    box((0.9, 2.6, 0.55), (1.5, 0.45, 0.4), bark)
    seated(0.9, 2.5, (0.46, 0.3, 0.18), h=1.8, hair=(0.85, 0.84, 0.8), z=0.4)
    cone((0.9, 2.05, 1.05), 0.1, 0.12, 0.2, mat((0.8, 0.6, 0.35)))
    seated(-2.2, 2.4, HERO, h=1.8, z=0.25)
    disk((-30, 250, 30), 10, (1, 0.65, 0.35), 7)
    haze(0.005, (1.0, 0.65, 0.5), size=260)
    camera(s, (0.4, -5.6, 1.9), (0.5, 5, 1.9), lens=30)


def after_the_fire(s):
    """One traveller, one fire, and a place beside it nobody sits in."""
    countryside(s, 'night')
    stars(200)
    meadow((0.07, 0.12, 0.09), area=(-30, 30, -13, 40), n=9000)
    strip(5, -14, -3, 60, 1.6, 0.6, mat((0.27, 0.26, 0.31), grain=0.3))
    fire(-1.0, 2.0, 0.34, 300, z=0.3)
    seated(-2.4, 2.4, HERO, h=1.8, z=0.25)
    box((0.7, 2.5, 0.42), (1.5, 0.7, 0.14), [mat((0.5, 0.32, 0.2))], bevel=0.05)  # the other blanket
    ball((0.7, 2.1, 0.6), 0.1, mat((0.95, 0.75, 0.35), emit=1.5), scale=(1, 0.5, 1))
    bark = shades((0.08, 0.07, 0.09), grain=0.4)
    bare_tree(-6, 7, 8, bark)
    for x, y in ((9, 12), (13, 9)):
        pine(x, y, 9, bark, shades((0.05, 0.1, 0.1)))
    box((4.0, 5.5, 1.5), (0.15, 0.15, 3.0), bark)
    box((4.6, 5.5, 2.6), (1.5, 0.08, 0.35), bark, rot=(0, 0.08, 0))
    disk((35, 250, 80), 8, (0.9, 0.93, 1.0), 6)
    haze(0.005, (0.45, 0.5, 0.85), size=260)
    camera(s, (0, -6.6, 1.7), (0.2, 6, 2.7), lens=26)


def barn_folk(s, n=34, book=False):
    """A barn with more people in it than it holds."""
    wood = shades((0.32, 0.21, 0.13), grain=0.4)
    room(s, 17, 13, 7, shades((0.3, 0.21, 0.14), n=1, grain=0.4), shades((0.3, 0.23, 0.14), n=1, grain=0.4), y0=-9)
    for y in (2, 6, 10):
        box((0, y, 5.2), (17, 0.35, 0.4), wood)
        for k in (-1, 1):
            box((k * 5.6, y, 2.8), (0.35, 0.35, 5.6), wood)
            box((k * 4.6, y, 4.5), (0.25, 0.25, 2.4), wood, rot=(0, -k * 0.8, 0))
    for i in range(n):
        x, y = -5.0 + (i % 11) + random.uniform(-0.25, 0.25), 4.4 + (i // 11) * 1.4
        person(x, y, random.choice(DRAB + [(0.5, 0.2, 0.15), (0.2, 0.34, 0.42)]), h=random.uniform(1.4, 1.85),
               skirt=random.random() < 0.4)
    for x, y in ((-3.4, 5), (0, 4.6), (3.4, 5)):
        lantern(x, y, 4.3, watts=420, r=0.2)
    lamp((0, -1.5, 4.8), (1.0, 0.75, 0.45), 600, radius=0.8)


def the_roster(s):
    """Kirren's barn: every carrier on the road, by name, on one beam."""
    barn_folk(s)
    box((0, 1.9, 4.6), (4.6, 0.1, 1.5), [mat((0.92, 0.87, 0.72), emit=0.25)], bevel=0)
    ink = mat((0.1, 0.07, 0.07))
    for r in range(4):
        for i in range(5):
            box((-1.9 + i * 0.9, 1.82, 5.05 - r * 0.3), (0.6, 0.04, 0.08), [ink], bevel=0)
    table(2.6, 1.9, 2.0, 0.9, shades((0.35, 0.22, 0.12), grain=0.4))
    person(2.6, 2.7, (0.6, 0.24, 0.16), h=1.6, hair=(0.1, 0.07, 0.06), skirt=True)
    figure(-1.9, 0.2, HERO, h=1.75)
    haze(0.01, (1.0, 0.8, 0.55), size=60)
    camera(s, (0, -7.4, 2.2), (0, 5, 2.9), lens=27)


def the_names(s):
    """You read a name, and they shout it back."""
    barn_folk(s, 33)
    straw = shades((0.6, 0.46, 0.2))
    box((0, 1.8, 0.4), (2.2, 1.0, 0.8), shades((0.36, 0.23, 0.13), grain=0.4))
    for k in (-1, 1):
        box((k * 0.36, 1.7, 0.92), (0.7, 0.6, 0.06), [mat((1.0, 0.96, 0.84), emit=0.9)], rot=(0, -k * 0.18, 0), bevel=0)
    lamp((0, 1.4, 1.8), (1.0, 0.9, 0.65), 260)
    for x in (-3.6, 3.8, 5.2):
        blob((x, 2.2, 0.3), 0.8, straw, squash=0.4)
    for i, x in enumerate((-2.0, 2.0)):
        person(x, 2.9, ((0.7, 0.3, 0.2), (0.24, 0.3, 0.5))[i], h=1.2)
    figure(-2.3, 0.0, HERO, h=1.8)
    haze(0.012, (1.0, 0.82, 0.55), size=60)
    camera(s, (0, -6.6, 2.4), (0, 5, 2.3), lens=27)


def treaty_well(s):
    """A darned bedsheet over a well, and two armies looking at it."""
    countryside(s, 'gold')
    meadow((0.2, 0.27, 0.11), area=(-30, 30, -13, 40), n=9000)
    ground(shades((0.4, 0.33, 0.24), n=1, grain=0.25), size=16, bumps=0.36)
    stone = shades((0.52, 0.5, 0.46), grain=0.3)
    for i in range(3):
        cone((0, 4.4, 0.42 + i * 0.3), 1.15, 1.15, 0.32, stone[i], verts=14)
    sheet = mat((0.95, 0.94, 0.9), emit=0.12)
    for x in (-1.5, 1.5):
        box((x, 4.4, 1.9), (0.1, 0.1, 3.4), shades((0.3, 0.2, 0.12)), bevel=0)
    mesh([(-1.5, 4.3, 3.6), (0, 4.2, 3.4), (1.5, 4.3, 3.6), (1.45, 4.3, 2.0), (0, 4.15, 1.85), (-1.45, 4.3, 2.0)],
         [(0, 1, 4, 5), (1, 2, 3, 4)], sheet)
    box((0.6, 4.1, 2.7), (0.4, 0.03, 0.4), [mat((0.65, 0.6, 0.75))], bevel=0)
    red, blue = (0.55, 0.12, 0.1), (0.16, 0.22, 0.46)
    person(-1.9, 2.6, red, h=1.75, hair=(0.75, 0.72, 0.7))
    person(1.9, 2.6, blue, h=1.8, hair=(0.55, 0.53, 0.52))
    box((1.75, 2.44, 1.2), (0.4, 0.1, 0.16), [sheet], rot=(0, 0.4, 0), bevel=0)
    for i in range(24):
        for k, c in ((-1, red), (1, blue)):
            person(k * (5.2 + (i % 8) * 0.85), 8 + (i // 8) * 1.3, c, h=1.7, hair=(0.4, 0.4, 0.44), tool=3.0)
    for k, c in ((-1, red), (1, blue)):
        box((k * 6.5, 7.2, 2.9), (0.09, 0.09, 5.4), shades((0.2, 0.14, 0.08)), bevel=0)
        mesh([(k * 6.5, 7.1, 5.6), (k * 8.3, 7.1, 5.3), (k * 8.1, 7.1, 4.4), (k * 6.5, 7.1, 4.3)], [(0, 1, 2, 3)], mat(c))
    figure(-3.1, -1.4, HERO, h=1.7)
    disk((-14, 250, 46), 9, (1, 0.9, 0.65), 7)
    haze(0.005, (1.0, 0.88, 0.7), size=260)
    camera(s, (0, -7.6, 2.3), (0, 6, 2.5), lens=28)


def lamp_kitchen(s):
    """One pot the size of a font, and two tables nobody has ruled for."""
    wood = shades((0.36, 0.25, 0.15), grain=0.4)
    room(s, 15, 9, 4.6, shades((0.42, 0.36, 0.32), n=1, grain=0.35), shades((0.3, 0.26, 0.23), n=1, grain=0.35), y0=-9)
    beams(15, 4.6, wood, range(-6, 9, 3))
    ash, white = (0.3, 0.29, 0.32), (0.82, 0.76, 0.6)
    for k, c in ((-1, ash), (1, white)):
        table(k * 4.0, 3.8, 4.2, 1.2, wood)
        for i in range(4):
            person(k * 4.0 - 1.5 + i, 4.7, c, h=1.45)
            figure(k * 4.0 - 1.4 + i, 2.8, c, h=1.4, pack=False, staff=False)
        candle(k * 4.0, 3.8, 0.84, 160)
    ball((0, 5.4, 1.15), 0.95, mat((0.16, 0.15, 0.17), rough=0.4), scale=(1.1, 1, 0.85))
    cone((0, 5.4, 1.8), 0.85, 0.85, 0.08, mat((0.85, 0.65, 0.35), emit=0.3), verts=14)
    fire(0, 4.8, 0.35, 420)
    person(0, 6.6, (0.5, 0.3, 0.24), h=1.7, hair=(0.7, 0.7, 0.7), skirt=True)
    figure(-1.9, -0.6, HERO, h=1.7)
    lamp((0, -2, 3.6), (1.0, 0.82, 0.6), 420, radius=0.8)
    haze(0.012, (1.0, 0.82, 0.6), size=50)
    camera(s, (0, -6.8, 2.3), (0, 4, 1.7), lens=26)


def the_ward(s):
    """Rows of beds, one lamp carried between them."""
    wood = shades((0.28, 0.2, 0.14), grain=0.4)
    room(s, 13, 15, 4.6, shades((0.34, 0.36, 0.36), n=1, grain=0.35), shades((0.24, 0.21, 0.18), n=1, grain=0.4), y0=-9)
    beams(13, 4.6, wood, range(-6, 15, 3))
    for r in range(5):
        for k in (-1, 1):
            y = 0.8 + r * 2.7
            bed(k * 4.0, y, wood, ((0.5, 0.52, 0.5), (0.45, 0.4, 0.36), (0.4, 0.46, 0.52))[r % 3], l=2.6, w=1.3)
            ball((k * 4.0 - 0.95, y, 0.92), 0.2, mat(random.choice(SKINS)))
            ball((k * 4.0 + 0.1, y, 0.75), 0.42, mat((0.5, 0.5, 0.5)), scale=(1.9, 0.9, 0.5))
    person(0.7, 5.4, (0.3, 0.42, 0.42), h=1.65, hair=(0.12, 0.08, 0.06), skirt=True)
    lantern(1.3, 5.1, 1.25, watts=420, r=0.18)
    person(-2.2, 8.4, (0.75, 0.75, 0.72), h=1.6, skirt=True)
    box((0, 14.7, 3.0), (1.8, 0.1, 1.4), [mat((0.36, 0.46, 0.75), emit=1.6)], bevel=0)
    box((0, 14.6, 3.0), (0.1, 0.1, 1.4), wood, bevel=0)
    figure(-0.8, 0.2, HERO, h=1.7, staff=False)
    lamp((0, -3, 3.8), (0.7, 0.8, 1.0), 260, radius=0.8)
    haze(0.012, (0.8, 0.86, 0.9), size=60)
    camera(s, (0, -6.6, 2.7), (0, 7, 1.7), lens=26)


def rope_line(s):
    """A rope across Withy End, and people on both sides of it."""
    countryside(s, 'grey')
    ground(shades((0.33, 0.3, 0.24), n=1, grain=0.35), size=60, bumps=0.2)
    water(16, 110, (0.3, 0.36, 0.38), level=0.3)
    wood = shades((0.3, 0.22, 0.15), grain=0.4)
    rope = mat((0.88, 0.74, 0.42), emit=0.12)
    for x in (-7, 0, 7):
        box((x, 3, 0.8), (0.18, 0.18, 1.9), wood)
    for x0 in (-7, 0):
        for i in range(10):
            a, b = i / 10, (i + 1) / 10
            za, zb = (1.5 - 0.35 * math.sin(math.pi * t) for t in (a, b))
            box((x0 + 7 * (a + b) / 2, 3, (za + zb) / 2), (0.76, 0.08, 0.08), [rope],
                rot=(0, -math.atan2(zb - za, 0.7), 0), bevel=0)
    for i in range(5):
        x = -5.4 + i * 2.6
        box((x, 2.96, 1.05), (0.22, 0.03, 0.34), [mat((0.7, 0.14, 0.12))], bevel=0)
    for i, x in enumerate((-4.4, -3.4, -1.6, 1.3, 2.4, 4.4, 5.4)):
        person(x, 5.2 + (i % 3) * 0.7, DRAB[i % 5], h=(1.7, 1.15, 1.6, 1.7, 1.55, 1.05, 1.7)[i], skirt=i % 2 == 0)
    person(-0.6, 3.7, (0.55, 0.3, 0.2), h=1.1)  # one who has come right up to it
    for x in (-10, -4.5, 5.5, 11):
        hut(x, 10.5, 0.2, 3.6, 3, 2.3, shades((0.38, 0.36, 0.36)), shades((0.28, 0.24, 0.2)), lit=False)
    figure(0.2, -0.4, HERO, h=1.7)
    for i in range(5):
        cloud(-80 + i * 40, 200, 74 + (i % 2) * 16, 13, (0.68, 0.7, 0.72))
    haze(0.01, (0.8, 0.84, 0.85), size=260)
    camera(s, (0, -6.8, 2.1), (0, 5, 1.9), lens=28)


def dowager(s):
    """Past eighty, very close to the fire, at the top of the old keep."""
    wood = shades((0.26, 0.16, 0.1), grain=0.4)
    room(s, 11, 6.5, 4.4, shades((0.34, 0.31, 0.34), n=1, grain=0.35), shades((0.26, 0.17, 0.12), n=1, grain=0.4), y0=-8)
    hearth(-1.2, 6.2, shades((0.42, 0.4, 0.42), grain=0.35), 560)
    box((1.3, 3.6, 0.55), (1.3, 1.2, 0.3), [mat((0.42, 0.1, 0.12))])
    box((1.3, 4.2, 1.35), (1.4, 0.25, 1.9), [mat((0.42, 0.1, 0.12))])
    seated(1.3, 3.5, (0.24, 0.2, 0.36), h=1.75, hair=(0.95, 0.94, 0.92), z=0.65)
    box((1.3, 3.1, 1.0), (0.95, 0.6, 0.1), [mat((0.7, 0.62, 0.45))], bevel=0.04)
    seated(-2.6, 2.6, HERO, h=1.7, z=0.35)
    box((-2.6, 2.6, 0.25), (0.8, 0.7, 0.4), wood)
    mesh([(-4.6, 6.25, 3.8), (-3.0, 6.25, 3.8), (-3.0, 6.25, 1.4), (-4.6, 6.25, 1.4)], [(0, 1, 2, 3)], mat((0.18, 0.3, 0.42)))
    box((4.0, 6.25, 2.6), (1.2, 0.1, 1.7), [mat((0.24, 0.32, 0.68), emit=1.3)], bevel=0)
    for d in ((0.08, 1.7), (1.2, 0.08)):
        box((4.0, 6.15, 2.6), (d[0], 0.1, d[1]), wood, bevel=0)
    haze(0.012, (1.0, 0.78, 0.55), size=40)
    camera(s, (0, -5.6, 1.9), (0, 4, 1.6), lens=30)


def seven_chairs(s):
    """A ring of seven where the single chair used to stand."""
    stone = shades((0.44, 0.42, 0.5), grain=0.25)
    room(s, 16, 13, 7, shades((0.36, 0.33, 0.42), n=1, grain=0.25), shades((0.38, 0.35, 0.4), n=1, grain=0.2), y0=-9)
    cone((0, 5, 0.1), 4.8, 4.7, 0.2, stone[0], verts=28)
    cone((0, 5, 0.21), 1.1, 1.1, 0.05, mat((0.9, 0.68, 0.25), rough=0.4), verts=20)
    wood = shades((0.4, 0.24, 0.13), grain=0.35)
    cl = ((0.5, 0.12, 0.12), (0.16, 0.22, 0.48), (0.35, 0.42, 0.2), (0.6, 0.45, 0.2), (0.4, 0.2, 0.42), (0.25, 0.4, 0.42), (0.5, 0.48, 0.45))
    for i in range(7):
        a = math.pi * (-0.13 + i * 1.26 / 6)
        x, y = math.cos(a) * 3.7, 5 + math.sin(a) * 3.0
        box((x, y, 0.65), (0.9, 0.8, 0.2), wood)
        box((x, y + 0.36, 1.35), (0.9, 0.15, 1.6), wood)
        seated(x, y, cl[i], h=1.65, z=0.7)
    for k in (-1, 1):
        for y in (1, 6, 11):
            cone((k * 6.4, y, 3.5), 0.45, 0.4, 7, stone[1], verts=10)
            torch(k * 5.7, y, 2.6, 240)
    mesh([(-1.6, 12.7, 6.6), (1.6, 12.7, 6.6), (1.6, 12.7, 3.2), (0, 12.7, 2.4), (-1.6, 12.7, 3.2)], [(0, 1, 2, 3, 4)],
         mat((0.55, 0.12, 0.14)))
    figure(0, -0.8, HERO, h=1.7, staff=False)
    lamp((0, 4, 6.2), (1.0, 0.85, 0.62), 900, radius=1.0)
    haze(0.01, (1.0, 0.84, 0.66), size=60)
    camera(s, (0, -7.4, 3.6), (0, 5, 1.8), lens=27)


def tea_between_boats(s):
    """Two boats, a gap, and a cup without a handle passed across it."""
    countryside(s, 'predawn')
    water(-20, 118, (0.24, 0.34, 0.46), level=0.0, width=300)
    dark, pale = shades((0.12, 0.1, 0.13), grain=0.3), shades((0.45, 0.3, 0.18), grain=0.3)
    for x, m in ((-2.9, pale), (2.9, dark)):
        ball((x, 4, 0.3), 1.0, m[0], scale=(2.6, 1.0, 0.75))
        box((x, 4, 0.75), (4.0, 1.3, 0.1), shades((0.5, 0.36, 0.22), grain=0.3))
    seated(1.4, 3.9, (0.6, 0.6, 0.64), h=1.75, hair=(0.2, 0.18, 0.2), z=0.8)
    cone((0.75, 3.6, 1.0), 0.2, 0.24, 0.35, mat((0.12, 0.12, 0.13)))
    ball((0.75, 3.5, 1.18), 0.13, mat((1.0, 0.45, 0.15), emit=9))
    lamp((0.6, 3.0, 1.5), (1.0, 0.6, 0.3), 120)
    for x in (3.1, 4.2):
        seated(x, 4.2, (0.24, 0.24, 0.3), h=1.6, z=0.8)
        box((x + 0.2, 2.6, 0.6), (0.07, 3.0, 0.07), pale, rot=(0.2, 0, 0.3), bevel=0)
    seated(-1.4, 3.9, HERO, h=1.75, z=0.8)
    for x in (-0.55, 0.3):
        cone((x, 3.6, 1.45), 0.08, 0.11, 0.16, mat((0.92, 0.9, 0.84)))
    seated(-4.0, 4.2, (0.3, 0.4, 0.5), h=1.6, z=0.8)
    for i in range(7):  # the fleet, waiting
        ship(-24 + i * 8, 44 + (i % 3) * 8, dark, mat((0.4, 0.14, 0.14)), s=1.6)
    disk((10, 250, 26), 10, (1, 0.8, 0.6), 7)
    haze(0.006, (1.0, 0.82, 0.76), size=260)
    camera(s, (0, -5.8, 2.2), (0, 6, 1.8), lens=30)


def longboats(s):
    """Files of ten to a bone whistle, and the cordage store alight."""
    countryside(s, 'raid')
    ground(shades((0.3, 0.25, 0.22), n=1, grain=0.3), size=24, bumps=0.15)
    water(7, 118, (0.1, 0.12, 0.2), level=0.2, width=300)
    dark = shades((0.1, 0.08, 0.1), grain=0.3)
    for i in range(6):
        x = -10 + i * 4
        ball((x, 9.5 + (i % 2) * 1.6, 0.4), 0.8, dark[0], scale=(2.4, 0.9, 0.8))
        for k in (-1, 1):
            cone((x + k * 1.75, 9.5 + (i % 2) * 1.6, 1.2), 0.18, 0.04, 1.3, dark[1], rot=(0, k * 0.4, 0))
    plank, roof = shades((0.28, 0.24, 0.24), grain=0.4), shades((0.16, 0.14, 0.18))
    hut(-5.6, 4.6, 0.1, 4.2, 3, 2.8, plank, roof, lit=False)
    hut(6.0, 4.8, 0.1, 4.6, 3, 3.0, plank, roof, lit=False)
    for x in (-6.6, -5.6, -4.6):
        fire(x, 3.6, 0.9, 520, z=2.4)
    fire(5.6, 3.9, 0.8, 520, z=2.8)
    for i in range(10):
        person(-2.6 + i * 0.6, 3.4 + math.sin(i) * 0.12, (0.2, 0.2, 0.26), h=1.75, hair=(0.3, 0.3, 0.34), tool=2.4)
    figure(-2.4, -0.6, HERO, h=1.7)
    lamp((0, 1.4, 3.6), (1.0, 0.5, 0.25), 420, radius=0.8)
    haze(0.008, (0.9, 0.45, 0.35), size=260)
    camera(s, (0, -7.4, 4.3), (0, 7, 1.7), lens=28)


def opened_door(s):
    """The door opens inward. They do, here."""
    wood = shades((0.24, 0.17, 0.12), grain=0.4)
    room(s, 9, 6, 3.6, shades((0.3, 0.26, 0.23), n=1, grain=0.35), shades((0.22, 0.16, 0.11), n=1, grain=0.4), y0=-8)
    beams(9, 3.6, wood, range(-6, 6, 2))
    box((0.6, 5.75, 1.35), (1.7, 0.1, 2.7), [mat((0.35, 0.5, 0.95), emit=1.9)], bevel=0)
    for x in (-0.35, 1.55):
        box((x, 5.6, 1.4), (0.2, 0.2, 2.9), wood)
    box((0.6, 5.6, 2.85), (2.1, 0.2, 0.2), wood)
    box((-0.75, 4.9, 1.35), (0.12, 1.6, 2.6), wood, rot=(0, 0, -0.35), bevel=0)
    body(0.6, 5.2, 1.35, (0.03, 0.03, 0.05), hair=(0.02, 0.02, 0.03))
    lamp((0.6, 4.4, 1.8), (0.4, 0.55, 1.0), 170)
    for k in range(5):
        cone((0.6 + (k - 2) * 0.24, 4.2 - k % 2 * 0.3, 0.02), 0.13, 0.13, 0.03, mat((0.4, 0.5, 0.75), rough=0.1), verts=10)
    box((-2.9, 5.7, 1.7), (1.1, 0.16, 0.1), wood)
    candle(-2.9, 5.55, 1.75, 90)
    table(-2.7, 2.6, 2.0, 1.1, wood)
    ball((-2.5, 2.5, 0.9), 0.15, mat((0.6, 0.4, 0.22)), scale=(1, 1, 0.5))
    person(-1.6, 3.6, (0.45, 0.34, 0.36), h=1.6, hair=(0.75, 0.74, 0.72), skirt=True)
    figure(2.2, 0.2, HERO, h=1.7, staff=False)
    haze(0.02, (0.6, 0.7, 1.0), size=40)
    camera(s, (-0.2, -5.0, 1.8), (-0.1, 4, 1.5), lens=30)


def every_sill(s):
    """Five. And then every sill in Cawdle Cross, lane after lane."""
    countryside(s, 'night')
    stars(120)
    ground(shades((0.2, 0.2, 0.26), n=1, grain=0.35), size=70, bumps=0.08)
    wall, roof = shades((0.26, 0.24, 0.32), grain=0.3), shades((0.13, 0.12, 0.19), grain=0.3)
    for r in range(4):
        y = 9 + r * 6
        for i in range(5):
            x, w = -13 + i * 6.4 + (r % 2) * 2.4, 5.2
            h = 3.4 + r * 3.1
            house(x, y, w, 4, h, wall, roof, lit=False)
            for wx in (-1.4, 0.2, 1.6):
                if random.random() < 0.85:
                    window(x + wx, y - 2.04, h * 0.72, 0.62, 0.72, glow=0)
        lamp((0, y - 4, 3 + r * 2.8), (1.0, 0.65, 0.3), 700, radius=1.5)
    tower(0.6, 34, 2.2, 25, wall, lit=True, roof=roof)
    for i in range(16):  # the files in the square, turning their heads
        person(-5.8 + (i % 8) * 1.65, 4.4 + (i // 8) * 1.4, (0.05, 0.05, 0.08), h=1.75, hair=(0.03, 0.03, 0.05), tool=2.8)
        for k in (-0.06, 0.06):
            ball((-5.8 + (i % 8) * 1.65 + k, 4.18 + (i // 8) * 1.4, 1.52), 0.035, mat((0.5, 0.75, 1.0), emit=7))
    figure(-2.6, -0.8, HERO, h=1.75)
    torch(1.6, -0.2, 1.9, 220)
    haze(0.005, (0.6, 0.55, 0.85), size=260)
    camera(s, (0, -7.2, 2.4), (0, 8, 4.3), lens=25)


def morning_after(s):
    """Morning over Lowfold, like someone lifting a cloth off a body."""
    countryside(s, 'predawn')
    meadow((0.18, 0.19, 0.11), area=(-30, 30, -13, 40), n=7000)
    char, stone = shades((0.07, 0.06, 0.06), grain=0.4), shades((0.44, 0.42, 0.42), grain=0.35)
    for x, y, w in ((-7.5, 7, 5), (6.5, 8.5, 5.5)):  # roofless
        for k in (-1, 1):
            box((x + k * w / 2, y, 1.4), (0.35, 4, 2.8), stone)
            box((x + k * w * 0.24, y - 1, 3.2), (w * 0.62, 0.22, 0.22), char, rot=(0, k * 0.75, 0))
        box((x, y + 2, 1.6), (w, 0.35, 3.2), stone)
        fire(x + 0.8, y - 1.2, 0.25, 90)
    for i, x in enumerate((-1.9, 0.0, 1.9)):  # three, under three blankets
        box((x, 3.0, 0.5), (0.75, 2.0, 0.3), [mat(((0.75, 0.72, 0.66), (0.6, 0.62, 0.68), (0.7, 0.6, 0.5))[i])], bevel=0.1)
        ball((x, 2.3, 0.72), 0.09, mat((0.9, 0.4, 0.45)))
    for i, x in enumerate((-4.0, -2.8, 2.9, 3.9, 4.8)):
        person(x, 4.8 + (i % 2) * 0.6, DRAB[i], h=(1.6, 1.7, 1.65, 1.1, 1.6)[i], skirt=i % 2 == 0)
    wool = shades((0.8, 0.78, 0.74))
    for x, y in ((-11, 11), (-3, 13), (1.5, 14), (12, 12)):
        sheep(x, y, wool)
    for i in range(3):  # smoke, still going up
        cloud(-34 + i * 32, 90, 26 + i * 6, 5, (0.4, 0.38, 0.42))
    figure(-3.5, -0.8, HERO, h=1.7, staff=False)
    disk((-4, 250, 30), 10, (1, 0.85, 0.65), 7)
    haze(0.008, (1.0, 0.84, 0.76), size=260)
    camera(s, (0, -7, 2.4), (0, 5, 1.8), lens=28)


def court_tongue(s):
    """You step out where she can see you, and you say it."""
    countryside(s, 'dusk')
    stone = shades((0.38, 0.33, 0.35), grain=0.4)
    meadow((0.13, 0.13, 0.09), area=(-30, 30, -13, 40), n=6000)
    dragon(3.0, 9, 0.6, 1.9, (0.55, 0.12, 0.1), flip=True, tilt=0.5)
    lamp((-3, 3.4, 5), (1.0, 0.6, 0.35), 1100, radius=1.0)
    rocks((-14, 14, 4, 12), 34, 0.8, stone)
    for x, h in ((-9, 6), (-11.5, 4), (11, 5.5)):
        cone((x, 11, h / 2), 0.7, 0.6, h, stone[0], verts=8)
    figure(-3.2, 1.2, HERO, h=1.75)
    for x, y in ((-6.6, -0.2), (-7.6, 0.6)):
        figure(x, y, DRAB[0], h=1.5, pack=False, staff=False)
    disk((-28, 250, 36), 10, (1, 0.65, 0.35), 7)
    haze(0.005, (1.0, 0.62, 0.5), size=260)
    camera(s, (-0.6, -9, 1.7), (0.2, 6, 3.8), lens=26)


def argued_home(s):
    """A house argued over for eleven days."""
    countryside(s, 'gold')
    bark, leaf = shades(BARK, grain=0.4), shades((0.14, 0.36, 0.1), n=8, spread=0.45)
    meadow((0.2, 0.34, 0.11), area=(-30, 30, -13, 40), n=12000)
    strip(0, -14, 0.4, 5, 0.9, 0.8, mat((0.55, 0.44, 0.3), grain=0.3))
    plaster, thatch = shades((0.82, 0.74, 0.58), grain=0.2), shades((0.55, 0.4, 0.18), grain=0.3)
    house(1.4, 8, 9, 5, 3.4, plaster, thatch)
    house(-6.4, 9, 5, 4, 2.7, plaster, thatch)
    for x in (-1.6, 3.9):
        window(x, 5.44, 1.9, 0.9, 0.9, glow=60)
    people = ((-3.4, 3.6, (0.62, 0.3, 0.16), (0.6, 0.2, 0.07)), (-1.6, 4.4, (0.52, 0.13, 0.13), (0.08, 0.06, 0.07)),
              (2.2, 4.2, (0.42, 0.2, 0.4), (0.75, 0.55, 0.25)), (3.8, 3.5, (0.74, 0.73, 0.7), (0.05, 0.04, 0.05)))
    for x, y, c, hr in people:
        person(x, y, c, h=1.65, hair=hr, skirt=c[0] != 0.52)
    for x in (-4.6, 5.6):
        for i in range(7):
            ball((x + random.uniform(-0.8, 0.8), 3.0 + random.uniform(-0.4, 0.4), 0.7), 0.13,
                 mat(random.choice(((0.9, 0.3, 0.3), (0.95, 0.75, 0.25), (0.75, 0.4, 0.75)))))
    dog(1.0, 1.6)
    tree(-10, 7, 8, bark, leaf)
    tree(9, 6, 8.5, bark, leaf)
    figure(-0.4, -0.8, HERO, h=1.7)
    disk((-24, 250, 48), 9, (1, 0.9, 0.65), 7)
    for i in range(3):
        cloud(-50 + i * 50, 220, 80 + (i % 2) * 14, 11, (1, 0.93, 0.82), emit=0.6)
    haze(0.004, (1.0, 0.92, 0.78), size=260)
    camera(s, (0, -7.6, 2.2), (0, 6, 2.6), lens=28)


def smokeless_hill(s):
    """A small fire on the hill, and an ugly brown pot with a lid."""
    countryside(s, 'dusk')
    stars(60)
    meadow((0.12, 0.17, 0.09), area=(-14, 14, -8, 8), n=8000)
    fire(-0.8, 2.0, 0.28, 260, z=0.3)
    seated(0.8, 2.5, (0.58, 0.26, 0.12), h=1.85, hair=(0.7, 0.2, 0.06), z=0.25)
    clay = mat((0.42, 0.24, 0.14))
    ball((0.8, 1.95, 0.95), 0.25, clay)
    cone((0.8, 1.95, 1.2), 0.13, 0.06, 0.1, clay)
    seated(-2.5, 2.4, HERO, h=1.85, z=0.25)
    bark = shades((0.1, 0.07, 0.07), grain=0.4)
    bare_tree(6.4, 5, 7, bark)
    disk((-34, 250, 36), 10, (1, 0.62, 0.35), 7)
    haze(0.005, (0.95, 0.6, 0.6), size=260)
    camera(s, (0, -5.6, 1.9), (0.2, 6, 2.4), lens=30)


def fourth_bowl(s):
    """There is a fourth bowl on the table. Nobody mentions it."""
    wood = shades((0.4, 0.27, 0.15), grain=0.4)
    room(s, 10, 6, 3.4, shades((0.62, 0.5, 0.34), n=1, grain=0.3), shades((0.34, 0.24, 0.15), n=1, grain=0.4), y0=-8)
    beams(10, 3.4, wood, range(-6, 6, 2))
    hearth(-3.4, 5.7, shades((0.42, 0.38, 0.36), grain=0.35), 420)
    table(0.6, 2.8, 3.2, 1.5, wood)
    for x, y, c in ((-0.4, 3.2, (0.75, 0.6, 0.4)), (0.7, 3.3, (0.75, 0.6, 0.4)), (1.7, 3.1, (0.75, 0.6, 0.4)), (1.5, 2.3, (0.4, 0.2, 0.1))):
        ball((x, y, 0.92), 0.2, mat(c), scale=(1, 1, 0.5))
        ball((x, y, 0.97), 0.15, mat((0.95, 0.8, 0.45), emit=0.5), scale=(1, 1, 0.35))
    person(-0.4, 3.9, (0.62, 0.3, 0.16), h=1.45, hair=(0.45, 0.2, 0.08), skirt=True)
    person(0.8, 3.9, (0.35, 0.45, 0.3), h=1.1, hair=(0.5, 0.25, 0.1))
    person(1.9, 3.9, (0.42, 0.3, 0.2), h=1.4, hair=(0.88, 0.87, 0.84))
    box((3.2, 5.75, 1.9), (1.4, 0.1, 1.3), [mat((0.35, 0.42, 0.72), emit=1.5)], bevel=0)
    for d in ((0.08, 1.3), (1.4, 0.08)):
        box((3.2, 5.65, 1.9), (d[0], 0.1, d[1]), wood, bevel=0)
    candle(0.6, 2.8, 0.84, 190)
    figure(3.5, 1.2, HERO, h=1.6, staff=False)
    haze(0.01, (1.0, 0.84, 0.6), size=40)
    camera(s, (0.2, -5.2, 2.2), (0.2, 3.5, 1.3), lens=30)


def oldest_custom(s):
    """Halfway up the bell tower, with a lantern and no fear of falling."""
    countryside(s, 'dusk')
    stars(70)
    stone, wood = shades((0.44, 0.4, 0.42), grain=0.35), shades((0.32, 0.2, 0.12), grain=0.4)
    box((0, 4, 0.2), (8, 6, 0.4), wood)
    for x in (-3.8, 3.8):
        for y in (1.6, 6.6):
            box((x, y, 2.8), (0.7, 0.7, 5.4), stone)
    box((0, 1.6, 5.3), (8.6, 0.6, 0.6), stone)
    box((0, 4.2, 5.2), (8, 0.35, 0.35), wood)
    bronze = mat((0.8, 0.52, 0.22), rough=0.35)
    cone((0, 4.2, 3.7), 1.25, 0.6, 1.8, bronze, verts=16)
    ball((0, 4.2, 4.6), 0.62, bronze)
    cone((0, 4.2, 2.85), 1.36, 1.3, 0.2, bronze, verts=16)
    ball((0, 4.2, 2.6), 0.22, mat((0.3, 0.26, 0.24)))
    box((0.3, 4.1, 1.5), (0.06, 0.06, 2.2), [mat((0.8, 0.7, 0.45))], bevel=0)
    person(1.9, 3.2, (0.2, 0.4, 0.42), h=1.55, hair=(0.4, 0.18, 0.08), z=0.4)
    lantern(2.45, 3.0, 1.7, watts=260)
    figure(-2.0, 0.9, HERO, h=1.65, staff=False, z=0.4)
    for i in range(9):  # the road's lights, tower after tower
        window(-24 + i * 6, 60 + i * 3, 5 + (i % 2), 0.8, 0.8, glow=0)
    disk((-26, 250, 34), 10, (1, 0.62, 0.35), 7)
    haze(0.005, (0.95, 0.62, 0.6), size=260)
    camera(s, (0, -5.0, 2.3), (0, 5, 2.8), lens=25)


def her_own_terms(s):
    """She has a house by the water now, and she is well."""
    countryside(s, 'day')
    meadow((0.24, 0.36, 0.16), area=(-30, 30, -13, 12), n=10000)
    water(14, 118, (0.12, 0.34, 0.46), level=0.2, width=300)
    white, blue = shades((0.9, 0.88, 0.82), grain=0.15), shades((0.24, 0.34, 0.46), grain=0.3)
    house(4.2, 7, 5.6, 4.4, 2.8, white, blue, lit=False)
    wood = shades((0.5, 0.38, 0.24), grain=0.4)
    for x in (-5.6, -1.6):
        box((x, 4.4, 1.3), (0.1, 0.1, 2.2), wood, bevel=0)
    for i, c in enumerate(((0.85, 0.3, 0.25), (0.95, 0.93, 0.88), (0.3, 0.5, 0.7), (0.95, 0.8, 0.4))):  # washing
        box((-5.0 + i * 0.95, 4.4, 1.85), (0.75, 0.04, 0.95), [mat(c)], rot=(0.12, 0, 0), bevel=0)
    person(1.0, 3.8, (0.34, 0.48, 0.52), h=1.65, hair=(0.4, 0.22, 0.1), skirt=True)
    person(-0.4, 3.6, (0.4, 0.26, 0.16), h=1.8, hair=(0.38, 0.2, 0.1))
    figure(-2.7, -0.6, HERO, h=1.7)
    ship(-9, 40, shades((0.4, 0.25, 0.15)), mat((0.9, 0.85, 0.72)), s=1.1)
    ship(16, 60, shades((0.4, 0.25, 0.15)), mat((0.85, 0.5, 0.3)), s=1.2)
    disk((-24, 250, 56), 9, (1, 0.97, 0.88), 7)
    for i in range(4):
        cloud(-70 + i * 46, 220, 74 + (i % 2) * 18, 11, (1, 1, 1), emit=0.7)
    haze(0.004, (0.9, 0.95, 0.98), size=260)
    camera(s, (0, -7.2, 2.1), (0.2, 6, 2.1), lens=29)


def full_bowl(s):
    """A child who has only known the ship, letters painted on the inside."""
    countryside(s, 'day')
    water(-20, 118, (0.08, 0.28, 0.4), level=-2.0, width=300)
    deck, rail = shades((0.56, 0.42, 0.26), grain=0.35), shades((0.3, 0.18, 0.11), grain=0.35)
    box((0, 1, -0.1), (15, 9, 0.2), deck)
    for i in range(10):
        box((-6.7 + i * 1.5, 1, 0.01), (0.05, 9, 0.02), rail, bevel=0)
    box((0, 5.4, 0.5), (15, 0.3, 1.1), rail)
    box((0, 5.4, 1.12), (15, 0.45, 0.14), deck)
    for i in range(9):  # FULL BOWL
        if i != 4:
            box((-1.6 + i * 0.36, 5.2, 0.6), (0.24, 0.05, 0.4), [mat((0.98, 0.82, 0.35), emit=0.5)], bevel=0)
    box((4.6, 3.4, 3.6), (0.4, 0.4, 7.4), rail)
    mesh([(1.2, 3.6, 6.8), (8.6, 3.6, 6.8), (8.2, 3.0, 4.2), (8.6, 3.6, 2.6), (1.2, 3.6, 2.6), (1.7, 3.0, 4.2)],
         [(0, 1, 2, 5), (5, 2, 3, 4)], mat((0.62, 0.17, 0.14), grain=0.2))
    person(-1.4, 4.0, (0.85, 0.6, 0.25), h=1.15, hair=(0.08, 0.06, 0.05), skirt=True)
    person(-3.0, 4.2, (0.3, 0.32, 0.4), h=1.75, hair=(0.1, 0.08, 0.08))
    cone((1.8, 2.6, 0.4), 0.45, 0.45, 0.8, rail[0], verts=12)
    dark = shades((0.2, 0.14, 0.12))
    for x, y in ((-22, 50), (-8, 62), (14, 56)):
        ship(x, y, dark, mat((0.6, 0.18, 0.16)), s=1.6)
    disk((-14, 250, 54), 9, (1, 0.97, 0.88), 7)
    for i in range(4):
        cloud(-70 + i * 46, 220, 66 + (i % 2) * 18, 11, (1, 1, 1), emit=0.7)
    haze(0.004, (0.88, 0.94, 0.98), size=260)
    camera(s, (0, -5.4, 2.0), (0, 6, 1.9), lens=28)


# --- the openings, and the quiet pages after things ------------------------
# These fill the longest stretches a reader used to walk without a picture.

PLASTER, THATCH, TIMBER = (0.68, 0.6, 0.46), (0.52, 0.4, 0.18), (0.34, 0.22, 0.12)


def land(s, hour, grass=(0.13, 0.28, 0.08), road=(0.44, 0.34, 0.22), lane=(0, -14, 0, 50, 1.5, 0.8), leaf=(0.1, 0.3, 0.08),
         trees=(), pines=(), n=11000):
    """Open country at an hour, a lane through it, trees where asked."""
    countryside(s, hour)
    if hour == 'night':
        stars(170)
    bark, leaves_ = shades(BARK, grain=0.4), shades(leaf, n=8, spread=0.45)
    meadow(grass, area=(-30, 30, -13, 40), n=n)
    if lane:
        strip(*lane, mat(road, grain=0.3))
    for x, y, h in trees:
        tree(x, y, h, bark, leaves_)
    for x, y, h in pines:
        pine(x, y, h, bark, leaves_)
    place, colour = {'day': ((60, 250, 95), (1, 0.97, 0.86)), 'gold': ((-58, 250, 42), (1, 0.85, 0.55)), 'dusk': ((52, 250, 34), (1, 0.6, 0.35)),
                     'night': ((52, 250, 82), (0.88, 0.92, 1)), 'predawn': ((-50, 250, 30), (1, 0.8, 0.62))}.get(hour, (None, None))
    if place:
        disk(place, 9, colour, 6)
    haze(0.005, {'night': (0.5, 0.55, 0.8), 'grey': (0.8, 0.85, 0.95)}.get(hour, (1.0, 0.88, 0.75)), size=260)
    return bark, leaves_


def fence(x0, x1, y, wood, lean=0.08):
    n = int((x1 - x0) / 1.8)
    for i in range(n + 1):
        box((x0 + i * 1.8, y, 0.85), (0.14, 0.14, 1.3), wood, rot=(0, random.uniform(-lean, lean), 0))
    for z in (0.8, 1.25):
        box(((x0 + x1) / 2, y, z), (x1 - x0, 0.07, 0.11), wood, rot=(0, random.uniform(-0.01, 0.01), 0))


def cottages(at, roof=THATCH, wall=PLASTER, lit=True):
    w, r = shades(wall, grain=0.25), shades(roof, grain=0.3)
    for x, y, k in at:
        house(x, y, 5.5 * k, 4.5 * k, 2.8 * k, w, r, lit=lit)


def ox(x, y, color=(0.42, 0.3, 0.2), s=1.0):
    """An ox seen from the side, the near forefoot held off the ground."""
    b = Bits('ox', x, y)
    at = lambda dx, dz: (x + dx * s, y, dz * s)
    ball(at(0, 1.25), 0.62 * s, mat(color), scale=(1.65, 0.8, 0.85))
    ball(at(-0.75, 1.42), 0.45 * s, mat(tone(color, 1.1)), scale=(1, 0.9, 1))
    ball(at(-1.45, 1.35), 0.3 * s, mat(tone(color, 0.85)), scale=(1.35, 0.8, 0.9))
    ball(at(-1.8, 1.24), 0.17 * s, mat((0.6, 0.48, 0.42)))
    for dx, lift in ((-0.8, 0.28), (-0.6, 0), (0.6, 0), (0.85, 0)):
        b.block((x + dx * s, y + (0.2 if lift else -0.2), (0.4 + lift) * s), (0.18 * s, 0.18 * s, 0.8 * s), tone(color, 0.7), rot=(0, 0.35 if lift else 0, 0))
    for k in (-1, 1):
        b.block((x - 1.4 * s, y + k * 0.28 * s, 1.68 * s), (0.08, 0.3 * s, 0.08), (0.85, 0.8, 0.66), rot=(k * 0.5, 0, 0))
    b.block((x - 1.62 * s, y - 0.23 * s, 1.44 * s), (0.06, 0.04, 0.06), (0.03, 0.02, 0.02))
    b.done()


def denn_race(s):
    """Denn Halloway, ten strides ahead and not looking back."""
    land(s, 'day', trees=((-10, 8, 8), (-14, 16, 10), (11, 14, 8), (-7, 24, 9)), lane=(0.6, -14, -1.5, 40, 1.6, 0.9))
    cottages(((-3.5, 30, 1.0), (4, 33, 1.1), (9.5, 29, 0.9)))
    body(-0.7, 2.6, 1.75, (0.7, 0.3, 0.12), back=True, hair=(0.62, 0.36, 0.14))
    b = Bits('dust')
    for i in range(26):
        b.block((-0.6 + b.r.gauss(0, 0.4), 2.2 - i * 0.12, 0.42 + b.r.uniform(0, 0.25)), (0.13, 0.1, 0.09), (0.72, 0.62, 0.46))
    for i in range(16):
        b.block((b.r.uniform(-6, 6), b.r.uniform(0, 12), b.r.uniform(1, 3.4)), (0.12, 0.03, 0.06), (0.9, 0.75, 0.3))
    b.done()
    figure(1.9, -2.2, HERO, h=1.75)
    camera(s, (0.2, -9, 1.7), (0, 6, 2.2), lens=28)


def fool_on_post(s):
    """The Piebald Fool, cross-legged on a fence post, with a crow."""
    bark, _ = land(s, 'gold', trees=((-12, 12, 9), (13, 16, 9)), lane=(3.4, -14, 5, 40, 1.4, 0.8))
    wood = shades(TIMBER, grain=0.4)
    cottages(((-6, 18, 1.1), (9, 22, 1.2)))
    fence(-11, 0.2, 1.5, wood)
    box((0.4, 1.4, 0.95), (0.5, 0.5, 1.9), bark)
    seated(0.4, 1.3, (0.65, 0.2, 0.45), h=1.75, hair=(0.85, 0.78, 0.3), z=1.85)
    b = Bits('patches')
    for i in range(22):
        c = b.r.choice(((0.9, 0.75, 0.2), (0.2, 0.45, 0.65), (0.3, 0.6, 0.35), (0.85, 0.85, 0.8), (0.75, 0.2, 0.2)))
        b.block((0.4 + b.r.uniform(-0.24, 0.24), 1.12, 2.05 + b.r.uniform(0, 0.48)), (0.12, 0.03, 0.12), c, rot=(0, b.r.uniform(-0.4, 0.4), 0))
    for k, c in ((-1, (0.9, 0.75, 0.2)), (1, (0.2, 0.45, 0.65))):  # the cap
        b.block((0.4 + k * 0.16, 1.32, 2.98), (0.12, 0.12, 0.34), c, rot=(0, k * 0.7, 0))
        b.block((0.4 + k * 0.31, 1.32, 3.06), (0.09, 0.09, 0.09), (1.0, 0.85, 0.4))
    b.block((-3.2, 1.45, 1.62), (0.34, 0.14, 0.2), (0.05, 0.05, 0.08))  # the crow
    b.block((-3.02, 1.45, 1.78), (0.14, 0.12, 0.13), (0.05, 0.05, 0.08))
    b.block((-2.91, 1.45, 1.77), (0.1, 0.05, 0.04), (0.5, 0.45, 0.3))
    b.done()
    figure(3.4, -2.0, HERO)
    camera(s, (1.0, -6.6, 1.9), (1.0, 4, 2.3), lens=30)


def thin_market(s):
    """A market square with not enough on its stalls."""
    countryside(s, 'gold')
    wood = shades(TIMBER, grain=0.4)
    ground(shades((0.46, 0.4, 0.31), n=1, grain=0.15, scale=40), bumps=0.05)
    cottages(((-11, 13, 1.1), (-4.5, 15, 1.3), (3, 14, 1.15), (10, 13, 1.2)))
    for i, (x, c) in enumerate(((-6.5, (0.62, 0.2, 0.15)), (-2.4, (0.25, 0.4, 0.5)), (5.6, (0.7, 0.58, 0.24)))):
        table(x, 5.5, 2.8, 1.1, wood, h=0.9)
        slump = i == 2
        box((x, 5.2, 2.3 - 0.3 * slump), (3.1, 1.7, 0.06), [mat(c)], rot=(0.3, 0.3 * slump, 0), bevel=0)
        for dx in (-1.3, 1.3):
            box((x + dx, 5.9, 1.1), (0.08, 0.08, 2.2), wood, bevel=0)
        for k in range(2 - slump):
            blob((x - 0.6 + k * 0.9, 5.4, 1.05), 0.22, shades((0.75, 0.5, 0.25)), squash=0.7)
    person(6.9, 4.6, (0.4, 0.32, 0.5), h=1.65)  # wrestling the pole
    box((6.5, 4.5, 1.6), (0.09, 0.09, 2.4), wood, rot=(0, 0.45, 0), bevel=0)
    person(-6.4, 6.6, DRAB[1])
    person(-2.2, 6.6, DRAB[3], skirt=True)
    person(0.5, 2.6, (0.32, 0.26, 0.36), h=1.45, hair=(0.86, 0.85, 0.82), skirt=True)
    person(1.35, 2.7, (0.42, 0.28, 0.24), h=1.4, hair=(0.78, 0.78, 0.76), skirt=True)
    dog(3.4, 1.6)
    figure(-2.6, -2.6, HERO)
    disk((-60, 250, 36), 9, (1.0, 0.86, 0.6), 7)
    haze(0.005, (1.0, 0.9, 0.75), size=260)
    camera(s, (0, -8.6, 2.1), (0.4, 5, 2.2), lens=28)


def sheep_track(s):
    """A pale scratch through the gorse, west round the hill."""
    land(s, 'day', grass=(0.2, 0.3, 0.1), road=(0.66, 0.6, 0.46), lane=(1.5, -14, -5, 34, 0.55, 0.3), pines=((9, 9, 9), (12, 13, 10), (15, 9, 9), (11, 18, 11), (17, 16, 10)))
    gorse, gold = shades((0.12, 0.24, 0.08), n=5), Bits('gorse')
    for _ in range(26):
        x, y = random.uniform(-14, 6), random.uniform(0, 20)
        if abs(x - (1.5 - (y + 14) * 0.135)) > 1.3:
            r = random.uniform(0.5, 0.95)
            blob((x, y, r * 0.6), r, gorse)
            for _ in range(30):
                a, u = gold.r.uniform(3.2, 6.2), gold.r.uniform(0, 1)
                gold.block((x + math.cos(a) * r, y + math.sin(a) * r, r * 0.6 + u * r * 0.75), (0.11, 0.06, 0.1), (0.95, 0.78, 0.15))
    gold.done()
    wool = [mat((0.86, 0.83, 0.76), grain=0.2)]
    for x, y in ((-3.4, 8), (-4.6, 12), (-5.6, 9.5), (-2.0, 16)):
        sheep(x, y, wool, s=1.0)
    figure(0.4, -2.0, HERO)
    camera(s, (0.4, -8.4, 2.1), (-0.6, 6, 2.4), lens=28)


def bracken_road(s):
    """The light going, and something grey that keeps pace in the bracken."""
    land(s, 'dusk', grass=(0.24, 0.2, 0.08), lane=(0, -14, 1, 60, 1.6, 0.9), trees=((-13, 18, 8),), pines=((14, 22, 9), (18, 26, 10), (-20, 28, 10)))
    blades((-14, -2.6, -2, 16), 900, 0.9, shades((0.36, 0.2, 0.07), n=3), w=0.12)
    b = Bits('dog in the bracken')
    x, y, c = -4.6, 5.0, (0.36, 0.37, 0.4)
    b.block((x, y, 1.0), (1.15, 0.34, 0.42), c)
    b.block((x + 0.7, y, 1.3), (0.4, 0.28, 0.34), tone(c, 1.15))
    b.block((x + 0.98, y, 1.22), (0.26, 0.17, 0.16), tone(c, 0.8))
    for k in (-0.08, 0.08):
        b.block((x + 0.6, y + k, 1.54), (0.1, 0.07, 0.17), tone(c, 0.8))
    b.block((x - 0.72, y, 1.12), (0.5, 0.12, 0.13), c, rot=(0, 0.6, 0))
    for dx in (-0.45, 0.42):
        b.block((x + dx, y, 0.62), (0.12, 0.3, 0.6), tone(c, 0.7))
    b.block((x + 0.8, y - 0.15, 1.35), (0.06, 0.03, 0.05), (1.0, 0.8, 0.3))
    b.done()
    figure(0.6, -0.4, HERO)
    camera(s, (0.4, -7.6, 1.8), (-0.4, 6, 2.4), lens=28)


def at_the_marker(s, hour='dusk'):
    """Saoirse at the crossroads marker, waiting exactly as long as she meant."""
    land(s, hour, lane=(1.4, -14, 1.0, 50, 1.5, 0.8), trees=((-9, 8, 9), (13, 14, 9)))
    stone = shades((0.5, 0.48, 0.46), grain=0.35)
    mesh([(-40, 6.2, 0.38), (40, 6.2, 0.38), (40, 7.8, 0.38), (-40, 7.8, 0.38)], [(0, 1, 2, 3)], mat((0.42, 0.33, 0.22), grain=0.3))
    box((-1.6, 4.4, 1.5), (0.85, 0.5, 2.9), stone, rot=(0, 0.06, 0))
    box((-1.6, 4.4, 0.45), (1.8, 1.0, 0.5), stone)
    b = Bits('runes')
    for i in range(7):
        b.block((-1.7 + (i % 3) * 0.14, 4.12, 1.6 + i * 0.16), (0.14, 0.03, 0.05), (0.2, 0.2, 0.24), rot=(0, i * 0.8, 0))
    b.done()
    seated(-0.5, 4.0, (0.4, 0.13, 0.12), h=1.8, hair=(0.68, 0.17, 0.08), z=0.6)
    lantern(-2.6, 3.8, 0.7, watts=160)
    figure(2.3, -1.8, HERO)
    camera(s, (0.6, -7.2, 1.8), (-0.2, 5, 2.1), lens=30)


def cold_firepit(s):
    """Morning. Corwin, a map gone soft at the folds, a fire gone out."""
    land(s, 'predawn', trees=((-10, 9, 9), (12, 12, 9)), lane=(8, -14, 5, 50, 1.4, 0.8))
    cottages(((-4, 24, 1.1), (3, 26, 1.2)), lit=False)
    stone = shades((0.34, 0.33, 0.34), grain=0.3)
    for i in range(9):
        a = i / 9 * 6.283
        ball((-0.6 + math.cos(a) * 0.7, 1.6 + math.sin(a) * 0.7, 0.42), 0.18, random.choice(stone))
    for k in range(4):
        box((-0.6 + k * 0.12 - 0.2, 1.6, 0.42), (0.8, 0.12, 0.12), [mat((0.04, 0.035, 0.03))], rot=(0, 0, k * 0.8), bevel=0)
    box((1.9, 2.4, 0.5), (2.4, 0.5, 0.45), shades(BARK, grain=0.4))
    seated(1.6, 2.2, (0.24, 0.3, 0.42), h=1.85, hair=(0.3, 0.2, 0.12), z=0.35)
    b = Bits('map')
    b.block((1.6, 1.62, 0.92), (0.66, 0.05, 0.4), (0.86, 0.78, 0.58), rot=(-0.6, 0, 0))
    for k in (-0.2, 0.2):
        b.block((1.6 + k, 1.58, 0.92), (0.02, 0.05, 0.4), (0.55, 0.45, 0.3), rot=(-0.6, 0, 0))
    b.block((1.5, 1.57, 0.95), (0.3, 0.05, 0.03), (0.6, 0.2, 0.15), rot=(-0.6, 0, 0))
    b.done()
    figure(-2.6, -1.4, HERO)
    camera(s, (0, -6.8, 1.8), (0.2, 5, 2.1), lens=30)


def two_ways(s):
    """The road forks: one way with Corwin, one to the yellow field."""
    land(s, 'day', lane=(0, -14, -9, 40, 1.4, 0.7), trees=((-13, 8, 9), (0.4, 17, 8)), pines=((-15, 22, 9), (-18, 18, 10), (-5, 34, 10)))
    strip(-0.8, -8, 11, 40, 1.4, 0.7, mat((0.46, 0.36, 0.23), grain=0.3))
    blades((8, 26, 8, 26), 2600, 0.9, shades((0.72, 0.58, 0.16), n=4), w=0.09)
    cottages(((14, 30, 1.2), (19, 28, 1.0)))
    wood = shades(TIMBER, grain=0.4)
    box((0.6, 5, 1.5), (0.18, 0.18, 2.8), wood)
    box((-0.05, 4.9, 2.5), (1.5, 0.08, 0.32), wood, rot=(0, 0.1, 0))
    box((1.3, 4.9, 2.05), (1.5, 0.08, 0.32), wood, rot=(0, -0.08, 0))
    figure(-2.9, 4.6, (0.24, 0.3, 0.42), h=1.8, hood=False)
    figure(0.1, -2.6, HERO)
    camera(s, (0.2, -9, 2.6), (0.4, 7, 2.0), lens=27)


def nessa_at_the_door(s):
    """Nessa on the step, a week of being angry and none of it used."""
    land(s, 'predawn', lane=(3.5, -14, 6, 40, 1.2, 0.8), trees=((11, 9, 9),))
    cottages(((-3.4, 6.5, 1.4), (12, 22, 1.1)))
    wood = shades(TIMBER, grain=0.4)
    fence(3.6, 14, 6, wood)
    box((-2.2, 2.6, 0.45), (2.2, 1.0, 0.35), shades(STONE, grain=0.3))
    seated(-2.1, 2.4, (0.55, 0.42, 0.62), h=1.35, hair=(0.42, 0.24, 0.1), z=0.6)
    for k in range(3):
        jar(-4.4 + k * 0.5, 2.8, shades((0.6, 0.36, 0.22)), h=0.6)
    for k in range(4):
        box((-6.4, 3.2, 0.5 + k * 0.25), (1.8, 0.7, 0.22), wood)
    figure(1.2, -1.2, HERO, staff=False)
    camera(s, (0.2, -7, 1.8), (-0.6, 5, 2.0), lens=30)


def village_gate(s, joss=False):
    """Two posts and a crossbeam."""
    land(s, 'gold', lane=(0, -14, 0, 50, 1.5, 0.9), trees=((-9, 7, 9), (10, 9, 8), (-15, 20, 9)))
    wood = shades((0.4, 0.27, 0.16), grain=0.4)
    for x in (-2.1, 2.1):
        box((x, 4, 1.9), (0.36, 0.36, 3.8), wood)
    box((0, 4, 3.8), (5.2, 0.34, 0.36), wood)
    fence(-14, -2.4, 4, wood)
    fence(2.4, 14, 4, wood)
    if joss:
        body(-1.65, 3.4, 1.8, (0.28, 0.4, 0.26), hair=(0.55, 0.34, 0.14))
        cottages(((-7, 17, 1.0), (7, 19, 1.1)))
        figure(1.3, -1.6, HERO, staff=False)
    else:
        blades((-20, 20, 14, 34), 2600, 0.8, shades((0.75, 0.6, 0.2), n=4), w=0.1)
        figure(0, 0.6, HERO, h=1.75)
    camera(s, (0.2, -7.4, 1.6), (0, 6, 2.4), lens=29)


def goat_war(s):
    """A farmer losing an argument with a goat."""
    land(s, 'day', lane=(6, -14, 5, 40, 1.2, 0.8), trees=((-13, 13, 9), (13, 12, 8)))
    wood = shades(TIMBER, grain=0.4)
    cottages(((-6, 13, 1.3),))
    fence(-12, 3.4, 5.6, wood, lean=0.2)
    b = Bits('cabbages')
    for r in range(3):
        b.block((-3.5, 0.6 + r * 1.5, 0.36), (11, 0.7, 0.12), (0.3, 0.2, 0.12))
        for k in range(12):
            if b.r.random() < 0.75:
                x, y = -8.6 + k * 0.92, 0.6 + r * 1.5
                for q in range(4):
                    b.block((x + b.r.uniform(-0.1, 0.1), y - 0.05 * q, 0.5 + 0.05 * q), (0.4 - q * 0.06, 0.34, 0.12), tone((0.3, 0.6, 0.25), 0.75 + 0.18 * q), rot=(0, 0, q))
    x, y, c = -0.6, 1.4, (0.88, 0.85, 0.78)
    b.block((x, y, 1.1), (1.0, 0.42, 0.5), c)
    b.block((x + 0.62, y, 1.52), (0.36, 0.26, 0.32), c, rot=(0, 0.3, 0))
    b.block((x + 0.44, y, 1.32), (0.26, 0.24, 0.42), c, rot=(0, 0.5, 0))
    b.block((x + 0.72, y, 1.24), (0.08, 0.08, 0.2), (0.7, 0.66, 0.6))
    b.block((x + 0.68, y - 0.14, 1.57), (0.07, 0.03, 0.07), (0.05, 0.04, 0.04))
    for k in (-0.08, 0.08):
        b.block((x + 0.44, y + k, 1.82), (0.07, 0.06, 0.34), (0.45, 0.4, 0.33), rot=(0, -0.6, 0))
    for dx in (-0.36, 0.34):
        for k in (-0.13, 0.13):
            b.block((x + dx, y + k, 0.62), (0.11, 0.1, 0.55), tone(c, 0.8))
    b.block((x + 0.95, y - 0.02, 1.38), (0.26, 0.2, 0.2), (0.35, 0.65, 0.3))  # breakfast
    b.done()
    person(-3.0, 1.8, (0.5, 0.32, 0.18), h=1.7, hair=(0.5, 0.48, 0.45), tool=1.7)
    figure(3.0, -1.8, HERO)
    camera(s, (0, -6.8, 1.9), (-0.4, 5, 1.9), lens=30)


def thrown_wheel(s):
    """A family's cart with a wheel off, at the bend."""
    land(s, 'grey', lane=(-1.5, -14, 5, 40, 1.7, 0.8), trees=((-11, 10, 9), (12, 15, 9)), pines=((-16, 18, 10),))
    wood = shades((0.38, 0.24, 0.13), grain=0.4)
    box((0.6, 4, 1.15), (3.8, 1.8, 0.2), wood, rot=(0, 0.16, 0))
    for y in (3.1, 4.9):
        box((0.6, y, 1.5), (3.8, 0.1, 0.55), wood, rot=(0, 0.16, 0))
    wheel(-0.7, 3.0, 0.95, 0.72, wood[0])
    wheel(-0.7, 5.0, 0.95, 0.72, wood[0])
    wheel(4.2, 1.6, 0.75, 0.72, wood[1])  # the one that got away
    for i in range(9):
        x, y = random.uniform(1.6, 5), random.uniform(1.6, 4.5)
        if i % 3:
            blob((x, y, 0.55), 0.32, shades((0.66, 0.56, 0.38)), squash=0.7)
        else:
            box((x, y, 0.6), (0.6, 0.5, 0.5), wood, rot=(0, 0.2, i))
    person(1.9, 2.7, (0.34, 0.36, 0.4), h=1.75)
    person(-3.3, 3.4, (0.5, 0.26, 0.24), h=1.65, skirt=True)
    for x, h, c in ((-4.2, 1.15, (0.36, 0.44, 0.3)), (-4.7, 0.95, (0.6, 0.48, 0.24)), (-2.6, 0.8, (0.4, 0.3, 0.5))):
        person(x, 2.8, c, h=h)
    figure(-0.6, -2.2, HERO)
    camera(s, (0, -8, 2.0), (0, 5, 1.8), lens=30)


def burnt_mill(s):
    """The shell of a mill. Nobody mentions it."""
    land(s, 'dusk', grass=(0.17, 0.19, 0.1), lane=(4, -14, 5, 40, 1.4, 0.8), pines=((16, 18, 9), (-20, 24, 10)))
    char, stone = shades((0.05, 0.045, 0.045), grain=0.4), shades((0.24, 0.22, 0.22), grain=0.4)
    wall(-7.5, 0.5, 8, 0.2, 6.5, stone, ruin=2.8)
    for y in (4.5, 6.2):
        box((-7.4, y, 1.8), (0.7, 1.7, 3.6), stone)
        box((0.4, y, 1.1), (0.7, 1.7, 2.2), stone)
    for i in range(6):
        box((-6.4 + i * 1.15, 6.4, 5.2 - (i % 3) * 0.7), (0.2, 0.2, 5.4), char, rot=(0.55 * (1 if i % 2 else -1), 0.12, 0))
    bark = shades((0.06, 0.05, 0.05))
    for k in range(4):  # what is left of the sails
        a = 0.5 + k * 1.571
        box((-3.4 + math.sin(a) * 2.3, 3.7, 5.6 + math.cos(a) * 2.3), (0.22, 0.12, 4.6), char, rot=(0, a, 0))
        if k % 2:
            box((-3.4 + math.sin(a) * 3 + math.cos(a) * 0.4, 3.65, 5.6 + math.cos(a) * 3 - math.sin(a) * 0.4), (0.8, 0.05, 1.8), char, rot=(0, a, 0))
    bare_tree(8.5, 8, 6, bark)
    figure(4.6, -1.0, HERO)
    camera(s, (1.6, -9, 1.7), (-0.4, 6, 3.6), lens=26)


def first_town(s):
    """More people than you have ever seen outside a harvest festival."""
    countryside(s, 'day')
    ground(shades((0.5, 0.46, 0.4), n=1, grain=0.15, scale=40), bumps=0.05)
    walls, wood = shades((0.74, 0.66, 0.52), grain=0.2), shades(TIMBER, grain=0.4)
    for k, tiles in ((-1, (0.52, 0.2, 0.13)), (1, (0.28, 0.3, 0.4))):
        r = shades(tiles, grain=0.3)
        for i in range(4):
            house(k * (6.4 + (i % 2) * 0.6), 3 + i * 6.5, 5, 5, 4.6 + (i % 3) * 0.8, walls, r)
        for i in range(3):
            box((k * 3.5, 2.6 + i * 6, 3.6), (1.0, 0.07, 0.8), wood)
            box((k * 3.5, 2.55 + i * 6, 3.6), (0.5, 0.05, 0.4), [mat(((0.9, 0.7, 0.25), (0.7, 0.25, 0.2), (0.3, 0.55, 0.6))[i])], bevel=0)
    tower(0.5, 32, 2.2, 13, shades((0.6, 0.56, 0.5), grain=0.3), roof=[mat((0.3, 0.34, 0.5))], flag=(0.75, 0.2, 0.16))
    b = Bits('bunting')
    for row, y in enumerate((5, 11)):
        for i in range(17):
            t = i / 16
            b.slip([(-3.9 + t * 7.8 - 0.2, y, 6.2 - math.sin(t * math.pi) * 1.0), (-3.9 + t * 7.8 + 0.2, y, 6.2 - math.sin(t * math.pi) * 1.0), (-3.9 + t * 7.8, y, 5.75 - math.sin(t * math.pi) * 1.0)],
                   ((0.85, 0.3, 0.25), (0.95, 0.8, 0.3), (0.3, 0.55, 0.7))[(i + row) % 3])
    b.done()
    gay = DRAB + [(0.6, 0.25, 0.22), (0.25, 0.4, 0.55), (0.65, 0.55, 0.25), (0.35, 0.5, 0.35)]
    for i in range(24):
        x, y, c = random.uniform(-3.4, 3.4), 2.5 + i * 0.8, random.choice(gay)
        if i % 3:
            person(x, y, c, h=random.uniform(1.5, 1.8), skirt=i % 2 == 0)
        else:
            figure(x, y, c, h=random.uniform(1.5, 1.8), pack=False, staff=False)
    figure(-0.2, -2.6, HERO)
    haze(0.004, (1, 0.95, 0.85), size=260)
    disk((50, 250, 120), 9, (1, 0.97, 0.86), 6)
    camera(s, (0.2, -8, 1.9), (0, 6, 3.1), lens=25)


def rented_room(s):
    """One room at the inn, more coin than you are used to, and the moon."""
    wood = shades((0.3, 0.19, 0.1), grain=0.4)
    room(s, 9, 6, 3.6, shades((0.4, 0.33, 0.24), n=1, grain=0.3), shades((0.28, 0.18, 0.1), n=1, grain=0.4), y0=-8)
    beams(9, 3.6, wood, range(-4, 6, 3))
    box((0.8, 5.74, 2.0), (1.9, 0.08, 1.6), [mat((0.2, 0.3, 0.62), emit=1.3)], bevel=0)
    ball((1.2, 5.66, 2.35), 0.2, mat((0.95, 0.97, 1.0), emit=5))
    for x in (-0.18, 0.8, 1.78):
        box((x, 5.62, 2.0), (0.1, 0.1, 1.7), wood, bevel=0)
    for z in (1.2, 2.0, 2.8):
        box((0.8, 5.62, z), (2.0, 0.1, 0.08), wood, bevel=0)
    bed(-2.4, 3.6, wood, (0.42, 0.2, 0.2), l=2.8, w=1.5)
    seated(-1.6, 2.8, HERO, h=1.7, hair=(0.2, 0.12, 0.07), z=0.55)
    table(2.9, 3.6, 1.2, 0.9, wood)
    candle(2.9, 3.5, 0.84, 190)
    box((-3.7, 1.6, 0.4), (0.6, 0.5, 0.8), [mat((0.35, 0.24, 0.13))])  # the pack
    for k in (-1, 1):
        box((-0.5 + k * 0.16, 1.9, 0.14), (0.16, 0.4, 0.26), [mat((0.16, 0.1, 0.06))])  # boots
    lamp((0.8, 4.9, 2.6), (0.45, 0.6, 1.0), 320, radius=0.6)
    lamp((-0.5, -1.5, 2.9), (0.8, 0.75, 0.9), 150, radius=0.8)
    haze(0.014, (0.9, 0.85, 0.8), size=40)
    camera(s, (0.2, -4.4, 1.9), (0.1, 4, 1.4), lens=28)


def mira_fence(s):
    """Mira Talbot against a fence post."""
    land(s, 'gold', lane=(6, -14, 4, 40, 1.3, 0.8), trees=((-12, 14, 9), (12, 10, 8)))
    wood = shades((0.42, 0.29, 0.17), grain=0.4)
    cottages(((-5, 17, 1.3),))
    for x in (-10, -8.2, -6.4, -4.6, -2.8):
        box((x, 3.4, 0.9), (0.18, 0.18, 1.5), wood, rot=(0, random.uniform(-0.25, 0.25), 0))
    box((-6.4, 3.4, 1.05), (7.4, 0.08, 0.13), wood, rot=(0, 0.03, 0))
    box((-1.7, 3.2, 0.7), (2.4, 0.08, 0.13), wood, rot=(0, 0.32, 0))
    box((0.1, 3.0, 1.15), (0.24, 0.24, 2.0), wood, rot=(0, 0.42, 0))  # the post
    blob((-0.3, 2.8, 0.36), 0.5, shades((0.32, 0.22, 0.13)), squash=0.4)
    body(1.0, 2.8, 1.72, (0.62, 0.36, 0.16), hair=(0.34, 0.17, 0.07), skin=(0.7, 0.5, 0.36))
    box((2.7, 2.4, 0.7), (0.08, 0.08, 1.5), wood, rot=(0, 0.5, 0), bevel=0)
    box((3.1, 2.4, 1.3), (0.5, 0.22, 0.24), [mat((0.3, 0.3, 0.34))], rot=(0, 0.5, 0))
    for x, y in ((-5, 7), (-3.4, 8.5), (-7, 9)):
        sheep(x, y, [mat((0.85, 0.82, 0.74), grain=0.2)])
    figure(3.0, -2.0, HERO)
    camera(s, (0.6, -6.8, 1.8), (0.2, 5, 2.0), lens=30)


def counting_season(s):
    """First a few sick fields. Then every field. The swallows leave early."""
    land(s, 'grey', grass=(0.3, 0.27, 0.12), road=(0.42, 0.36, 0.27), lane=(1, -14, -2, 50, 1.4, 0.9))
    blades((-24, -1.6, 1, 26), 3400, 0.8, shades((0.42, 0.36, 0.16), n=4), w=0.09)
    blades((2.6, 24, 1, 26), 3400, 0.8, shades((0.36, 0.33, 0.2), n=4), w=0.09)
    cottages(((-8, 27, 1.2), (-1, 30, 1.2), (7, 28, 1.3)), lit=False)
    for x, y in ((-10, 9), (12, 13)):
        bare_tree(x, y, 6.5, [mat((0.12, 0.1, 0.09))])
    b = Bits('swallows')
    for i in range(34):
        x, y, z = b.r.uniform(-16, 14), 30, b.r.uniform(9, 17)
        for k in (-1, 1):
            b.slip([(x, y, z), (x + k * 0.8, y, z + 0.4), (x + k * 0.35, y, z + 0.02)], (0.05, 0.05, 0.08))
    b.done()
    person(-3.2, 4.2, (0.4, 0.33, 0.24), h=1.6, hair=(0.6, 0.58, 0.54))
    person(4.3, 6.2, (0.34, 0.26, 0.3), h=1.6, skirt=True)
    figure(0.8, -1.8, HERO)
    camera(s, (0.3, -8.4, 2.0), (0, 7, 2.8), lens=28)


def first_winter(s):
    """Snow on the thatch and one window that is loud."""
    land(s, 'night', grass=(0.7, 0.74, 0.84), road=(0.52, 0.55, 0.66), lane=(0.6, -14, 0, 50, 1.4, 0.9), n=500, pines=((-13, 16, 9), (14, 18, 10), (-17, 22, 11)), leaf=(0.35, 0.42, 0.46))
    snow = shades((0.82, 0.86, 0.95), n=3)
    cottages(((-6.5, 8, 1.25), (6.6, 9, 1.35), (-5, 20, 1.2), (5.5, 22, 1.2)), roof=(0.8, 0.84, 0.93))
    for x, y in ((-3, 3), (3.4, 3.6), (-9, 3), (9, 4)):
        blob((x, y, 0.3), 0.8, snow, squash=0.4)
    b = Bits('snowfall')
    for _ in range(240):
        k = b.r.uniform(0.05, 0.1)
        b.block((b.r.uniform(-9, 9), b.r.uniform(-3, 14), b.r.uniform(0.4, 8)), (k, k, k), (0.95, 0.97, 1.0))
    b.done()
    lamp((3.6, 5.2, 1.8), (1.0, 0.65, 0.3), 520, radius=0.4)
    person(2.6, 5.4, (0.55, 0.3, 0.24), h=1.6, skirt=True)
    ball((2.45, 5.0, 1.15), 0.15, mat((0.9, 0.88, 0.8)), scale=(1.4, 1, 1))  # the one shouting
    person(-2.6, 6.0, DRAB[0])
    person(-3.6, 6.6, DRAB[3], skirt=True)
    figure(-0.6, -1.0, HERO)
    camera(s, (0, -8, 1.9), (0, 6, 2.5), lens=28)


def toll_face(s, after=False):
    """The Tollkeeper with his cuffs undone; or the rope down and everyone out."""
    bark, _ = land(s, 'gold' if after else 'dusk', lane=(0, -14, 0, 50, 1.7, 1.0), pines=((-6, 8, 10), (-9, 12, 11), (6.4, 9, 10), (9.5, 13, 11), (-12, 7, 10), (13, 8, 10), (-5, 18, 11), (5.5, 19, 11)))
    wood = shades(TIMBER, grain=0.4)
    for x in (-3.2, 3.2):
        box((x, 5, 1.4), (0.3, 0.3, 2.8), bark)
    if after:
        box((-1.6, 4.6, 0.5), (3.4, 0.1, 0.1), [mat((0.6, 0.5, 0.32))], rot=(0, 0.02, 0.2), bevel=0)
        person(-0.4, 2.6, (0.3, 0.42, 0.3), h=1.55, hair=(0.92, 0.9, 0.86))  # Ferrick
        for x, y, c, sk in ((-2.6, 4.2, DRAB[0], False), (1.7, 4.4, (0.5, 0.3, 0.4), True), (3.0, 6.4, DRAB[1], False)):
            person(x, y, c, skirt=sk)
        horse(-6.2, 4.6, (0.3, 0.2, 0.12))
        figure(1.4, -1.6, HERO)
    else:
        box((0, 5, 1.7), (6.4, 0.09, 0.09), [mat((0.62, 0.52, 0.34))], bevel=0)
        body(0.2, 3.2, 1.82, (0.58, 0.1, 0.12), hair=(0.72, 0.7, 0.66))
        cone((0.2, 3.2, 1.86), 0.24, 0.17, 0.42, mat((0.07, 0.06, 0.08)), verts=12)
        for x, y in ((-3.9, 6.4), (4.1, 6.2)):
            person(x, y, (0.24, 0.2, 0.17), h=1.8, tool=2.3)
        for i in range(4):
            seated(-1.8 + i * 1.2, 8, DRAB[i], h=1.6, z=0.3)
        lantern(-3.2, 4.7, 2.6, watts=240)
        lantern(3.2, 4.7, 2.6, watts=240)
        figure(-1.5, -1.6, HERO)
    camera(s, (0, -6.8, 1.8), (0, 5, 2.1), lens=30)


def middle_fire(s):
    """The fire for talk: a long man with a pipe he never lights."""
    land(s, 'night', lane=(9, -14, 7, 50, 1.4, 0.8), trees=((-12, 12, 9), (14, 13, 9)))
    wood = shades(TIMBER, grain=0.4)
    wagon(-6.4, 6.4, wood, shades((0.74, 0.68, 0.52)))
    wagon(5.8, 8.4, wood, shades((0.6, 0.62, 0.6)))
    for i in range(9):
        a = i / 9 * 6.283
        ball((math.cos(a) * 0.75, 2.2 + math.sin(a) * 0.75, 0.42), 0.18, mat((0.32, 0.3, 0.32)))
    fire(0, 2.2, 0.5, 620, z=0.3)
    body(1.0, 4.6, 1.95, (0.42, 0.3, 0.2), hair=(0.3, 0.26, 0.22))  # the Drover, standing to tell it
    box((1.25, 4.35, 1.62), (0.3, 0.05, 0.05), wood, bevel=0)
    for x, y, c, h in ((-2.3, 2.4, DRAB[0], 1.6), (-1.6, 3.9, DRAB[4], 1.6), (2.7, 2.8, DRAB[1], 1.7), (-0.4, 4.8, (0.5, 0.28, 0.3), 1.55)):
        seated(x, y, c, h=h, z=0.25)
    seated(-1.3, -0.3, HERO, h=1.75, z=0.2, back=True)
    seated(1.5, -0.2, DRAB[2], h=1.7, z=0.2, back=True)
    camera(s, (0, -6.4, 2.0), (0, 5, 2.0), lens=30)


def barley_dispute(s):
    """Hobb Tarrant, Jessamy Crane, a wagon and an ox on three legs."""
    wellside(s, 'gold', wx=-7.5, wy=7)
    wood = shades(TIMBER, grain=0.4)
    wagon(-2.2, 4.6, wood, shades((0.7, 0.62, 0.42)))
    for k in range(4):
        blob((-3.2 + k * 0.7, 3.2, 0.6), 0.36, shades((0.72, 0.62, 0.4)), squash=0.8)
    person(-0.4, 2.2, (0.36, 0.26, 0.18), h=1.65, hair=(0.62, 0.6, 0.56))
    person(1.3, 2.2, (0.3, 0.44, 0.36), h=1.7, hair=(0.5, 0.2, 0.08), skirt=True)
    ox(4.6, 3.6, s=1.15)
    for x, y, c in ((7.6, 5.2, DRAB[1]), (8.6, 5.8, DRAB[4]), (-5.6, 5.6, DRAB[3])):
        person(x, y, c)
    figure(-2.4, -1.8, HERO)
    disk((-58, 250, 40), 9, (1, 0.85, 0.55), 6)
    haze(0.005, (1.0, 0.88, 0.75), size=260)
    camera(s, (0.8, -7, 1.9), (0.8, 5, 2.0), lens=29)


def merels(s, leaving=False):
    """Halla on the kerb: nine black pebbles and nine white beans. Or the
    mule loaded, which you have never seen."""
    wood, stone = wellside(s, 'dusk' if not leaving else 'predawn', wx=-0.6, wy=3.8)
    box((-0.6, 3.8, 1.3), (2.2, 1.7, 0.12), wood)
    b = Bits('merels')
    if not leaving:
        for r in (0.7, 0.45, 0.2):
            for k in (-1, 1):
                b.block((-0.6 + k * r, 3.5, 1.37), (0.03, r * 1.3, 0.02), (0.85, 0.75, 0.55))
                b.block((-0.6, 3.5 + k * r * 0.65, 1.37), (r * 2, 0.03, 0.02), (0.85, 0.75, 0.55))
        for i in range(12):
            b.block((-0.6 + (i % 4 - 1.5) * 0.42, 3.05 + (i // 4) * 0.38, 1.43), (0.13, 0.1, 0.1), (0.08, 0.07, 0.09) if i % 2 else (0.95, 0.92, 0.84))
    mx, my = (3.4, 3.4) if leaving else (4.4, 6)
    horse(mx, my, (0.3, 0.26, 0.23), s=0.85)
    if leaving:
        for k, c in ((-0.35, (0.4, 0.14, 0.12)), (0.35, (0.2, 0.24, 0.32))):
            b.block((mx + k, my - 0.5, 1.45), (0.55, 0.3, 0.6), c)
        b.block((mx, my - 0.1, 1.95), (1.3, 0.5, 0.3), (0.62, 0.54, 0.38))
    b.done()
    if leaving:
        body(1.1, 2.7, 1.65, (0.2, 0.22, 0.3), hair=(0.62, 0.62, 0.64))
        box((0.85, 2.4, 1.0), (0.28, 0.05, 0.2), [mat((0.92, 0.88, 0.76))], bevel=0)
    else:
        seated(1.05, 3.5, (0.2, 0.22, 0.3), h=1.7, hair=(0.62, 0.62, 0.64), z=0.7)
        lantern(-1.5, 3.3, 1.4, watts=200)
    figure(-2.6, -0.8, HERO)
    disk((52, 250, 30), 9, (1, 0.7, 0.5), 6)
    haze(0.006, (1.0, 0.85, 0.8), size=260)
    camera(s, (0.4, -6.2, 2.1), (0.6, 5, 1.9), lens=30)


def salt_gate_quiet(s):
    """The Salt Road gate, and wagons going through it."""
    land(s, 'day', grass=(0.24, 0.3, 0.13), road=(0.6, 0.56, 0.48), lane=(0, -14, 0, 60, 2.2, 1.3), trees=((-15, 16, 9), (16, 18, 8)))
    stone = shades((0.58, 0.54, 0.46), grain=0.3)
    wood = shades(TIMBER, grain=0.4)
    for x in (-4, 4):
        tower(x, 9, 1.5, 6.5, stone, roof=[mat((0.45, 0.2, 0.14))], flag=(0.8, 0.72, 0.4))
    wall(-16, -5, 9.5, 0.2, 3.6, stone, ruin=0.4)
    wall(5, 16, 9.5, 0.2, 3.6, stone, ruin=0.4)
    box((0, 9, 5.4), (6.5, 1.2, 0.9), stone)
    wagon(-0.4, 14, wood, shades((0.8, 0.74, 0.58)))
    wagon(2.4, 3.6, wood, shades((0.62, 0.3, 0.22)))
    person(-2.2, 5.4, (0.3, 0.36, 0.42), tool=2.2)
    person(-1.2, 4.6, DRAB[2])
    figure(-1.4, -2.2, HERO)
    camera(s, (0, -8.6, 2.0), (0, 7, 3.0), lens=27)


def pillar_stumps(s):
    """Forty-nine stumps in seven rows, black to the height of a man."""
    land(s, 'predawn', grass=(0.2, 0.26, 0.12), lane=None, trees=((-16, 22, 9), (17, 24, 9)))
    burnt, pale = shades((0.09, 0.08, 0.08), grain=0.4), shades((0.62, 0.58, 0.5), grain=0.3)
    for r in range(7):
        for c in range(7):
            x, y, h = (c - 3) * 2.6, 5 + r * 3.2, random.choice((3, 4, 4, 5, 6))
            for i in range(h):
                bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.5, depth=0.58, location=(x, y, 0.4 + i * 0.6))
                bpy.context.object.data.materials.append(random.choice(burnt if i < 3 else pale))
    wood = shades((0.2, 0.15, 0.12), grain=0.4)
    for x in (-4.6, 4.6):
        box((x, 1.6, 2.2), (0.9, 0.9, 4.4), pale)
    box((3.0, 1.5, 1.9), (2.3, 0.16, 3.4), wood, rot=(0, 0.24, 0.3))  # by its top hinge
    b = Bits('green again')
    for _ in range(160):
        x, y = b.r.uniform(-9, 9), b.r.uniform(2, 20)
        b.block((x, y, 0.55), (0.1, 0.06, 0.1), b.r.choice(((0.95, 0.9, 0.8), (0.95, 0.75, 0.35), (0.7, 0.45, 0.75))))
    b.done()
    figure(-0.8, -1.6, HERO)
    camera(s, (0, -8.4, 2.2), (0, 7, 2.5), lens=28)


def eel_and_lantern(s):
    """Withy End on its causeway, marsh on either hand."""
    land(s, 'dusk', grass=(0.17, 0.22, 0.12), lane=None, n=3000)
    water(-14, 60, (0.16, 0.2, 0.26), level=0.42)
    wood = shades((0.3, 0.22, 0.15), grain=0.4)
    box((1.0, 6, 0.6), (3.0, 42, 0.5), shades((0.42, 0.35, 0.26), n=2, grain=0.3), bevel=0)
    for x0, x1 in ((-20, -1.6), (3.6, 22)):
        blades((x0, x1, 2, 26), 700, 1.5, shades((0.34, 0.34, 0.14), n=3), w=0.09)
    cottages(((-3.6, 13, 1.5), (6.4, 15, 1.2), (-9, 21, 1.1), (9.5, 24, 1.1)), wall=(0.5, 0.44, 0.36))
    box((-0.2, 9.4, 3.6), (1.6, 0.08, 0.1), wood, bevel=0)
    box((0.2, 9.3, 3.0), (0.9, 0.08, 0.7), wood)
    b = Bits('eel')
    for i in range(7):
        b.block((-0.1 + i * 0.1, 9.22, 3.0 + math.sin(i * 1.1) * 0.12), (0.12, 0.04, 0.09), (0.95, 0.8, 0.4))
    b.done()
    lantern(-0.7, 9.2, 2.9, watts=420, r=0.2)
    for x, y, d in ((-5.5, 3.6, 0.2), (7.2, 6, -0.3)):
        ball((x, y, 0.5), 0.7, mat((0.24, 0.17, 0.11)), scale=(2.4, 0.75, 0.45), rot=(0, 0, d))
    person(2.0, 7.2, (0.4, 0.3, 0.24), h=1.6, skirt=True)
    figure(0.6, -1.4, HERO)
    camera(s, (0.8, -7.4, 2.2), (0.4, 7, 2.5), lens=28)


def end_of_the_road(s):
    """Brinehithe: a shingle bank, a stone mole and the Salt Sea."""
    countryside(s, 'day')
    ground(shades((0.56, 0.52, 0.46), n=1, grain=0.35, scale=30), size=22, bumps=0.2)
    water(5, 200, (0.13, 0.32, 0.42), level=0.06)
    rocks((-10, 10, -6, 5), 160, 0.24, shades((0.6, 0.56, 0.5), n=5, spread=0.3, grain=0.2))
    stone = shades((0.46, 0.45, 0.44), grain=0.3)
    for i in range(14):
        box((3.6 + i * 0.35, 6 + i * 2.2, 0.55), (2.4, 2.4, 1.2), stone, rot=(0, 0, 0.12))
    tower(9.2, 38, 1.4, 6.5, stone, roof=[mat((0.7, 0.22, 0.16))])
    ship(-14, 60, [mat((0.2, 0.14, 0.1))], mat((0.86, 0.8, 0.66)), s=1.0)
    wood = shades((0.42, 0.34, 0.26), grain=0.4)
    cottages(((-9.5, 4.5, 1.2),), wall=(0.75, 0.74, 0.7), roof=(0.4, 0.4, 0.44))
    ball((-3.4, 2.4, 0.5), 0.8, mat((0.24, 0.36, 0.42)), scale=(2.3, 0.8, 0.5), rot=(0, 0.1, 0.3))
    b = Bits('gulls')
    for i in range(12):
        x, y, z = b.r.uniform(-9, 11), b.r.uniform(8, 20), b.r.uniform(4, 9)
        for k in (-1, 1):
            b.slip([(x, y, z), (x + k * 0.55, y, z + 0.28), (x + k * 0.25, y, z + 0.04)], (0.97, 0.97, 0.98))
    b.done()
    figure(0.8, -0.8, HERO)
    disk((46, 250, 95), 9, (1, 0.97, 0.86), 6)
    haze(0.004, (0.9, 0.95, 1.0), size=260)
    camera(s, (0.4, -7.6, 2.3), (0.6, 7, 2.4), lens=28)


def shut_door(s):
    """In the Capital square there is a door. It is shut."""
    countryside(s, 'day')
    ground(shades((0.52, 0.49, 0.45), n=1, grain=0.15, scale=40), bumps=0.03)
    walls, roof = shades((0.7, 0.64, 0.54), grain=0.2), shades((0.3, 0.32, 0.44), grain=0.3)
    for x, h in ((-13, 5.4), (-7.4, 6.4), (7.6, 6.2), (13.2, 5.2)):
        house(x, 15, 5.4, 5, h, walls, roof)
    tower(-3.4, 24, 1.8, 13, shades(STONE, grain=0.3), roof=[mat((0.28, 0.3, 0.46))], flag=(0.75, 0.62, 0.2))
    tower(4.4, 26, 1.8, 11, shades(STONE, grain=0.3), roof=[mat((0.28, 0.3, 0.46))])
    dark, iron = shades((0.13, 0.12, 0.16), grain=0.4), [mat((0.3, 0.29, 0.33))]
    for x in (-1.9, 1.9):
        box((x, 6, 2.7), (0.75, 0.9, 5.4), dark)
    box((0, 6, 5.5), (4.8, 1.0, 0.8), dark)
    box((0, 6, 2.6), (3.1, 0.3, 5.0), shades((0.2, 0.13, 0.12), n=2, grain=0.4))
    for z in (1.2, 2.6, 4.0):
        box((0, 5.8, z), (3.1, 0.1, 0.2), iron, bevel=0)
    ball((1.0, 5.7, 2.5), 0.15, mat((0.8, 0.65, 0.3)))
    b = Bits('left for them')
    for _ in range(90):
        x, y = b.r.gauss(0, 1.3), 5.2 - abs(b.r.gauss(0, 0.5))
        b.block((x, y, 0.18), (0.13, 0.1, 0.13), b.r.choice(((0.95, 0.9, 0.85), (0.9, 0.4, 0.35), (0.95, 0.8, 0.35), (0.6, 0.45, 0.8))))
        b.block((x, y, 0.06), (0.03, 0.03, 0.12), (0.2, 0.4, 0.2))
    b.done()
    for x in (-1.4, 1.4):
        candle(x, 4.7, 0.02, 60)
    person(-4.4, 5.4, (0.36, 0.28, 0.32), h=1.6, skirt=True)
    person(-3.7, 5.2, (0.6, 0.45, 0.25), h=0.95)
    figure(0.4, -0.8, HERO)
    disk((56, 250, 110), 9, (1, 0.97, 0.86), 6)
    haze(0.004, (0.95, 0.95, 1.0), size=260)
    camera(s, (0, -8, 1.8), (0, 6, 3.2), lens=27)


def a_roof(s):
    """A roof, work under it, and people to share both with."""
    wood = shades((0.34, 0.22, 0.12), grain=0.4)
    room(s, 10, 7, 3.5, shades((0.46, 0.36, 0.25), n=1, grain=0.3), shades((0.3, 0.2, 0.11), n=1, grain=0.4), y0=-8)
    beams(10, 3.5, wood, range(-4, 7, 3))
    hearth(-2.8, 6.8, shades((0.36, 0.33, 0.32), grain=0.35), 560)
    table(1.4, 4.0, 3.4, 1.3, wood)
    candle(1.4, 4.0, 0.84, 150)
    for x, c, hr in ((0.3, (0.5, 0.28, 0.24), (0.34, 0.17, 0.07)), (1.5, (0.32, 0.4, 0.3), (0.12, 0.08, 0.05)), (2.6, (0.55, 0.48, 0.28), (0.55, 0.4, 0.15))):
        seated(x, 5.1, c, h=1.6, hair=hr, z=0.45)
    b = Bits('supper')
    for x in (0.4, 1.0, 2.0, 2.6):
        b.block((x, 3.8, 0.9), (0.3, 0.26, 0.09), (0.75, 0.7, 0.6))
        b.block((x, 3.8, 0.95), (0.22, 0.18, 0.05), (0.7, 0.4, 0.18))
    b.done()
    box((3.3, 6.74, 2.0), (1.3, 0.08, 1.2), [mat((0.2, 0.3, 0.6), emit=1.0)], bevel=0)
    for x in (2.64, 3.3, 3.96):
        box((x, 6.66, 2.0), (0.08, 0.08, 1.3), wood, bevel=0)
    dog(-1.2, 4.6, color=(0.45, 0.3, 0.16))
    figure(0.4, 0.8, HERO, pack=False, staff=False, hood=False)
    haze(0.014, (1.0, 0.85, 0.7), size=40)
    camera(s, (0, -4.6, 1.9), (0.1, 4, 1.5), lens=28)


def three_letters(s):
    """Three messages on one table, and a stub of candle."""
    wood = shades((0.36, 0.23, 0.12), grain=0.4)
    room(s, 9, 6, 3.5, shades((0.42, 0.33, 0.23), n=1, grain=0.3), shades((0.26, 0.17, 0.1), n=1, grain=0.4), y0=-6)
    beams(9, 3.5, wood, range(-3, 6, 3))
    table(0, 0.6, 4.4, 1.9, wood, h=1.0)
    b = Bits('letters')
    for x, c, a in ((-1.25, (0.93, 0.89, 0.76), 0.15), (0.05, (0.86, 0.8, 0.64), -0.12), (1.3, (0.96, 0.94, 0.86), 0.3)):
        b.block((x, 0.4, 1.06), (0.8, 0.95, 0.03), c, rot=(0, 0, a))
        for k in range(7):
            b.block((x + 0.02, 0.72 - k * 0.11, 1.08), (0.52 - (k == 6) * 0.25, 0.028, 0.012), (0.22, 0.16, 0.16), rot=(0, 0, a))
    b.block((-0.95, 0.02, 1.09), (0.16, 0.16, 0.04), (0.75, 0.14, 0.12))
    b.block((2.0, 0.9, 1.2), (0.26, 0.26, 0.3), (0.55, 0.36, 0.2))
    b.block((2.0, 0.9, 1.36), (0.2, 0.2, 0.03), (0.3, 0.16, 0.06))
    b.done()
    candle(-0.6, 1.15, 1.05, 130)
    candle(0.75, 1.2, 1.05, 90)
    hearth(-2.8, 5.8, shades((0.36, 0.33, 0.32), grain=0.35), 420)
    person(2.2, 4.4, (0.5, 0.3, 0.26), h=1.65, hair=(0.3, 0.14, 0.06), skirt=True)
    table(2.6, 3.6, 1.8, 0.8, wood)
    haze(0.012, (1.0, 0.85, 0.7), size=40)
    camera(s, (0, -2.7, 2.5), (0, 1.6, 1.15), lens=27)


def the_watcher(s, moving=False):
    """One of Marrow's, still as a post at the edge of the trees. Or three
    miles gone before full dark."""
    land(s, 'night', grass=(0.09, 0.16, 0.1), leaf=(0.06, 0.13, 0.1), lane=None,
         pines=((-8, 9, 10), (-4.4, 12, 11), (0.6, 14, 11), (4.6, 11, 10), (8.4, 9, 10), (-12, 7, 11), (12, 8, 11), (-1.6, 18, 12), (7, 17, 12)))
    if moving:
        b = Bits('rain')
        for _ in range(260):
            b.block((b.r.uniform(-9, 9), b.r.uniform(-3, 9), b.r.uniform(0.3, 8)), (0.02, 0.02, 0.5), (0.6, 0.68, 0.85), rot=(0, 0.22, 0))
        b.done()
        rocks((-8, 8, -1, 8), 26, 0.7, shades((0.24, 0.25, 0.3), grain=0.3))
        figure(-0.9, 3.2, (0.4, 0.13, 0.12), h=1.75, staff=False)
        figure(1.1, 0.2, HERO, h=1.75)
        lantern(-1.6, 3.0, 1.0, watts=110)
    else:
        body(2.6, 8.6, 1.85, (0.1, 0.1, 0.13), hood=True, cloak=True)
        b = Bits('eyes')
        for k in (-0.05, 0.05):
            b.block((2.6 + k, 8.36, 1.62), (0.05, 0.03, 0.05), (1.0, 0.9, 0.7))
        b.done()
        fire(-1.6, 1.8, 0.3, 200, z=0.25)
        seated(-3.0, 2.2, (0.4, 0.13, 0.12), h=1.8, hair=(0.68, 0.17, 0.08), z=0.2)
        seated(-0.6, 0.2, HERO, h=1.8, z=0.2, back=True)
    camera(s, (0, -6.6, 1.8), (0.2, 6, 2.3), lens=30)


def glasshouse(s):
    """Orange trees in tubs, four hundred panes, and an egg in a gilt cage."""
    countryside(s, 'day')
    ground(shades((0.62, 0.6, 0.56), n=1, grain=0.1), bumps=0.0)
    white = [mat((0.86, 0.9, 0.88))]
    for k in range(-5, 6):
        box((k * 1.6, 12, 3), (0.12, 0.12, 6), white, bevel=0)
        box((k * 1.6, 6, 6.6), (0.1, 13, 0.1), white, bevel=0)
    for z in (1.5, 3, 4.5, 6):
        box((0, 12, z), (16, 0.1, 0.1), white, bevel=0)
    for y in range(-1, 13, 2):
        box((0, y, 6.6), (16, 0.1, 0.1), white, bevel=0)
        for k in (-1, 1):
            box((k * 8, y, 3.2), (0.12, 0.12, 6.6), white, bevel=0)
    for k in (-1, 1):
        for z in (1.5, 3, 4.5):
            box((k * 8, 5, z), (0.1, 14, 0.1), white, bevel=0)
    leaf, fruit = shades((0.1, 0.34, 0.1), n=6, spread=0.4), mat((1.0, 0.5, 0.08))
    for i in range(4):
        for k in (-1, 1):
            x, y = k * (3.9 + (i % 2) * 0.5), 2 + i * 2.8
            box((x, y, 0.4), (0.95, 0.95, 0.8), [mat(((0.2, 0.4, 0.6), (0.75, 0.7, 0.6))[i % 2])])
            trunk(x, y, 2.4, shades(BARK), r=0.09)
            foliage((x, y, 2.7), (0.4, 0.35, 0.4), 9, 0.62, leaf)
            for _ in range(9):
                a = random.uniform(3.2, 6.2)
                ball((x + math.cos(a) * 0.75, y + math.sin(a) * 0.75, 2.7 + random.uniform(-0.6, 0.6)), 0.12, fruit)
    brass = mat((0.85, 0.62, 0.22), rough=0.3)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1.35, depth=0.5, location=(0, 5, 0.25))
    bpy.context.object.data.materials.append(brass)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1.2, depth=0.06, location=(0, 5, 0.52))
    bpy.context.object.data.materials.append(mat((0.09, 0.07, 0.07)))
    ball((0, 5, 1.1), 0.42, mat((0.5, 0.48, 0.47), grain=0.3), scale=(0.85, 0.85, 1.2))
    for i in range(12):
        a = i / 12 * 6.283
        box((math.cos(a) * 0.75, 5 + math.sin(a) * 0.75, 1.25), (0.045, 0.045, 1.5), [brass], bevel=0)
    cone((0, 5, 2.2), 0.8, 0.06, 0.5, brass, verts=12)
    lamp((0, 4.4, 0.9), (1.0, 0.45, 0.15), 60)
    person(1.9, 5.4, (0.3, 0.12, 0.34), h=1.7, hair=(0.74, 0.72, 0.7), skirt=True)
    figure(-1.5, -0.6, HERO, staff=False)
    haze(0.006, (0.95, 1.0, 0.92), size=60)
    camera(s, (0, -6.4, 1.9), (0, 5, 2.2), lens=27)


def shearing(s):
    """Shearing-time on the wool road: lambs, new thatch, green rings."""
    land(s, 'day', grass=(0.16, 0.36, 0.08), lane=(1.5, -14, 0, 50, 1.3, 0.8), trees=((13, 12, 8),))
    cottages(((-9, 20, 1.2), (-3, 24, 1.2), (4.5, 22, 1.3)), roof=(0.8, 0.62, 0.2))
    tower(10, 26, 1.7, 9, shades((0.52, 0.5, 0.46), grain=0.3), roof=[mat((0.8, 0.62, 0.2))])
    stone, wool = shades((0.5, 0.49, 0.46), grain=0.3), [mat((0.9, 0.87, 0.8), grain=0.15)]
    wall(-15, -2.5, 7, 0.2, 1.3, stone, bw=0.6, bh=0.3, depth=0.5, ruin=0.3)
    for x, y, k in ((-6, 9.5, 1.0), (-8, 11, 1.0), (-4.4, 10.5, 1.0), (5.4, 6.5, 1.0), (6.6, 8.4, 1.0)):
        sheep(x, y, wool, s=k)
    for x, y in ((3.8, 3.6), (4.6, 4.4), (3.2, 5.0), (5.2, 3.2), (-1.4, 6.0)):
        sheep(x, y, wool, s=0.55, face=(0.8, 0.75, 0.68))
    seated(-3.6, 3.4, (0.44, 0.34, 0.22), h=1.75, hair=(0.85, 0.84, 0.8), z=0.35)
    sheep(-2.7, 2.9, wool, s=0.8)
    for k in range(6):
        blob((-5.6 + (k % 3) * 0.55, 3.6 + (k // 3) * 0.4, 0.55), 0.38, wool, squash=0.6)
    person(-6.6, 4.4, (0.5, 0.26, 0.24), h=1.6, skirt=True)
    figure(1.4, -1.8, HERO)
    camera(s, (0.2, -7.6, 2.0), (0, 6, 2.2), lens=29)


def raised_in_a_day(s):
    """The Calloway house: beams that do not match, four chairs."""
    tones_ = [(0.36, 0.23, 0.12), (0.5, 0.36, 0.2), (0.24, 0.17, 0.12), (0.46, 0.42, 0.36), (0.4, 0.2, 0.12)]
    wood = shades((0.42, 0.28, 0.15), grain=0.4)
    room(s, 9, 6.5, 3.7, shades((0.56, 0.45, 0.31), n=1, grain=0.3), shades((0.4, 0.28, 0.16), n=1, grain=0.4), y0=-8)
    for i, y in enumerate((-3, -0.6, 1.8, 4.2)):
        box((0, y, 3.45), (9, 0.2 + (i % 2) * 0.16, 0.24 + (i % 3) * 0.08), [mat(tones_[i], grain=0.4)])
    box((-4.1, 5.9, 1.85), (0.34, 0.34, 3.7), [mat(tones_[3], grain=0.4)])
    box((4.1, 5.9, 1.85), (0.28, 0.28, 3.7), [mat(tones_[4], grain=0.4)])
    hearth(2.6, 6.3, shades((0.42, 0.4, 0.38), grain=0.35), 520)
    table(-0.6, 3.2, 2.8, 1.4, wood)
    candle(-0.6, 3.3, 0.84, 130)
    for x, y, a in ((-2.5, 3.2, 1), (1.3, 3.2, -1)):
        box((x, y, 0.5), (0.5, 0.5, 0.08), wood)
        box((x - a * 0.24, y, 0.9), (0.06, 0.5, 0.8), wood, bevel=0)
    seated(-1.3, 4.3, (0.4, 0.3, 0.2), h=1.7, hair=(0.5, 0.48, 0.45), z=0.45)
    seated(0.1, 4.3, (0.3, 0.42, 0.5), h=1.25, hair=(0.62, 0.42, 0.16), z=0.6)
    person(1.5, 4.9, (0.5, 0.3, 0.34), h=1.65, hair=(0.6, 0.42, 0.2), skirt=True)
    b = Bits('bowls')
    for x in (-1.3, -0.1, -1.0, 0.3):
        b.block((x, 3.5 if x in (-1.3, -0.1) else 2.8, 0.9), (0.3, 0.26, 0.1), (0.78, 0.72, 0.6))
    b.done()
    box((-2.6, 6.24, 2.0), (1.5, 0.08, 1.3), [mat((0.95, 0.62, 0.35), emit=1.4)], bevel=0)
    for x in (-3.35, -2.6, -1.85):
        box((x, 6.14, 2.0), (0.09, 0.09, 1.4), wood, bevel=0)
    figure(-0.2, 0.6, HERO, pack=False, staff=False, hood=False)
    haze(0.013, (1.0, 0.86, 0.7), size=40)
    camera(s, (0, -4.6, 1.9), (0, 4, 1.6), lens=28)


def third_wall(s):
    """Snow on Skell Ridge in June, and Dagna looking north."""
    land(s, 'gold', grass=(0.24, 0.3, 0.12), lane=None, n=6000)
    rock, snow = shades((0.34, 0.31, 0.33), n=4, grain=0.35), mat((0.92, 0.94, 1.0))
    for x, y, h, w in ((-16, 44, 20, 12), (-3, 50, 26, 15), (12, 46, 21, 13), (24, 48, 17, 12)):
        crag(x, y, h, w, rock, snow=snow)
    stone = shades((0.52, 0.5, 0.46), grain=0.3)
    wall(-16, 16, 6, 0.1, 1.5, stone, bw=0.6, bh=0.3, depth=0.55, ruin=0.45)
    figure(3.6, 4.6, (0.34, 0.24, 0.2), h=1.7, pack=False, staff=True)
    figure(-1.6, 1.2, (0.3, 0.4, 0.3), h=1.6, pack=False, staff=False, hood=False)
    figure(-0.2, 0.4, HERO, h=1.75)
    for x, y in ((-6, 4), (-7.4, 3), (7, 3.4)):
        sheep(x, y, [mat((0.88, 0.85, 0.78), grain=0.15)])
    camera(s, (0.2, -7.4, 1.9), (0.4, 8, 4.4), lens=26)


def clerk_in_the_lane(s):
    """One horse, shod for roads, and a man getting down with care."""
    land(s, 'grey', lane=(3.5, -14, 2, 50, 1.4, 0.8), trees=((-13, 12, 9), (12, 14, 9)))
    wood = shades(TIMBER, grain=0.4)
    canvas = [mat((0.78, 0.74, 0.62), grain=0.15)]
    for x in (-7.4, -1.6):
        for y in (3.6, 7.6):
            box((x, y, 1.5), (0.14, 0.14, 2.9), wood)
    box((-4.5, 5.6, 3.1), (6.6, 5.0, 0.08), canvas, rot=(0.1, 0, 0), bevel=0)
    box((-4.5, 7.8, 1.6), (6.4, 0.07, 2.8), canvas, bevel=0)
    box((-3.0, 6.6, 1.35), (2.8, 0.09, 2.2), [mat((0.42, 0.2, 0.15), grain=0.3)], bevel=0)  # the horse blanket
    bed(-6.0, 5.4, wood, (0.6, 0.6, 0.55), l=2.2, w=1.0)
    person(-2.6, 3.4, (0.72, 0.7, 0.62), h=1.75, hair=(0.24, 0.16, 0.1))  # Orin
    horse(4.6, 5.2, (0.2, 0.13, 0.09))
    body(2.7, 4.2, 1.7, (0.14, 0.15, 0.2), hair=(0.4, 0.38, 0.36))
    box((2.35, 3.95, 1.05), (0.34, 0.07, 0.42), [mat((0.45, 0.3, 0.16))], bevel=0)
    lantern(-4.6, 3.6, 2.3, watts=240)
    figure(-0.6, -1.8, HERO)
    camera(s, (0, -7.4, 1.9), (-0.2, 5, 2.0), lens=29)


def half_struck(s):
    """Orin's hospital coming down: one cart loaded, one with its shafts down."""
    land(s, 'predawn', lane=(5, -14, 3, 50, 1.4, 0.8), trees=((-12, 11, 9), (13, 13, 9)))
    wood = shades(TIMBER, grain=0.4)
    canvas = [mat((0.8, 0.76, 0.64), grain=0.15)]
    wagon(-5.2, 5.4, wood, canvas)
    for k in range(4):
        box((-6.6 + k * 0.9, 3.4, 0.6 + (k % 2) * 0.1), (0.7, 0.6, 0.7), wood, rot=(0, 0, k))
    box((5.2, 5.2, 1.05), (3.6, 1.7, 0.16), wood)
    for y in (4.4, 6.0):
        box((5.2, y, 1.4), (3.6, 0.08, 0.5), wood)
        wheel(5.2, y - 0.1 if y < 5 else y + 0.1, 0.9, 0.75, wood[0])
    for y in (4.7, 5.7):
        box((2.5, y, 0.7), (2.2, 0.09, 0.09), wood, rot=(0, -0.3, 0), bevel=0)
    for x, a in ((-1.6, 0.1), (1.5, -0.35)):
        box((x, 7.4, 1.5), (0.14, 0.14, 2.9), wood, rot=(0, a, 0))
    mesh([(-1.7, 7.4, 2.9), (0.4, 7.2, 1.7), (1.9, 6.6, 0.45), (-1.4, 6.4, 0.45)], [(0, 1, 2, 3)], canvas[0])
    person(0.2, 3.2, (0.72, 0.7, 0.62), h=1.75, hair=(0.24, 0.16, 0.1))
    box((0.5, 2.9, 1.0), (0.4, 0.05, 0.5), [mat((0.12, 0.13, 0.15))], bevel=0)  # the carter's slate
    figure(-1.6, -1.4, HERO)
    camera(s, (0.2, -7, 1.9), (0, 5, 2.0), lens=29)


def yellow_rows(s):
    """The east field, and Nessa kneeling in it."""
    land(s, 'grey', grass=(0.26, 0.26, 0.12), lane=None, n=5000, trees=((-15, 18, 9),))
    b = Bits('rows')
    for r in range(9):
        x = -10 + r * 2.5
        b.block((x, 9, 0.36), (0.9, 26, 0.2), (0.27, 0.19, 0.12))
    b.done()
    for r in range(9):
        x = -10 + r * 2.5
        blades((x - 0.35, x + 0.35, -4, 22), 190, 0.85, shades((0.6, 0.5, 0.15) if r % 3 else (0.42, 0.36, 0.16), n=3), w=0.1)
    cottages(((-6, 28, 1.2), (2, 30, 1.3), (10, 27, 1.2)))
    seated(1.25, 3.4, (0.55, 0.42, 0.62), h=1.4, hair=(0.42, 0.24, 0.1), z=0.25)
    box((2.0, 3.0, 0.6), (0.6, 0.5, 0.4), shades((0.5, 0.36, 0.18)))
    person(-4.2, 7.4, (0.4, 0.32, 0.24), h=1.75, tool=1.8)
    person(6.2, 8.6, (0.34, 0.3, 0.36), h=1.6, hair=(0.85, 0.84, 0.82), skirt=True)
    figure(-1.2, -1.6, HERO)
    camera(s, (0.2, -7, 2.1), (0.2, 6, 2.0), lens=29)


def two_promises(s):
    """A messenger, a tired horse and two roads out of town."""
    land(s, 'dusk', lane=(-1, -14, -10, 40, 1.4, 0.7), trees=((-14, 9, 9), (0.8, 20, 8), (15, 12, 9)))
    strip(0.2, -10, 10, 40, 1.4, 0.7, mat((0.46, 0.36, 0.23), grain=0.3))
    stone = shades(STONE, grain=0.3)
    box((0.4, 6.4, 1.0), (0.8, 0.5, 1.8), stone, rot=(0, 0.06, 0))
    horse(4.2, 4.6, (0.36, 0.22, 0.12))
    body(2.2, 3.6, 1.72, (0.5, 0.36, 0.16), hair=(0.16, 0.1, 0.06))
    box((1.95, 3.3, 1.05), (0.26, 0.05, 0.2), [mat((0.92, 0.88, 0.76))], bevel=0)
    cottages(((-13, 27, 1.2), (13, 29, 1.2), (18, 26, 1.0)))
    figure(-0.8, -1.4, HERO)
    camera(s, (0.2, -7.4, 2.1), (0.4, 6, 2.2), lens=28)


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
    'arena_hall': arena_hall,
    'arena_street': arena_street,
    'arena_lowfold': arena_lowfold,
    'arena_door': arena_door,
    'event8_shadow': own_shadow,
    'prologue_village': waystone,
    'prologue_roadside_camp': smithy_camp,
    'chapter1_harvest_event': granary,
    'event1_barricade': barricade,
    'event2_march': march,
    'event2_burning': pines_burning,
    'event2_mara_grave': grave,
    'event3_vault': vault,
    'dragon_lowfold': lowfold_day,
    'dragon_night_raid': night_raid,
    'dragon_climb': climb,
    'dragon_truth': nest,
    'dragon_reckoning': reckoning,
    'event4_pit': pit,
    'event4_hendrik_passing': stable_yard,
    'event5_mourning': lambda s: capital(s, mourning=True),
    'event6_beachhead': lambda s: bay(s, 'night'),
    'event6_tide_turns': lambda s: bay(s, 'predawn'),
    'event7_first_knock': first_knock,
    'event7_bridge': bridge,
    'event8_barn': barn,
    'event8_walk': last_walk,
    'event1_carrier_table': wayhouse,
    'event1_uprising': bell_road,
    'event3_preacher': lambda s: burnt_temple(s, crowd=True),
    'event3_lodge': lodge,
    'event5_winter_garden': winter_garden,
    'event5_claims': claims_hall,
    'wanderer_intro_07': square_fire,
    'corwin_river_crossing': lambda s: ford(s, 'corwin'),
    'corwin_bakery_found': bakery,
    'wanderer_tollkeeper_approach': treeline,
    'civilian_intro_07': aldenmoor,
    'civilian_return_home_01': lambda s: aldenmoor(s, blight=True),
    'royal_birthright': lambda s: capital(s, storm=True),
    'royal_salt_road_tavern': tavern,
    'royal_last_vigil': chapel,
    'origin_elf_boundary': elf_grove,
    'origin_dwarf_forge': forge,
    'origin_orc_border': lambda s: ford(s, 'border'),
    'origin_demon_name': fountain_square,
    'origin_civilian_table': family_table,
    'mira_return_home': talbot_farm,
    'salt_road_petra_roof': rooftop,
    'wanderer_intro_03': sick_field,
    'wanderer_intro_06': ferrick_cart,
    'wanderer_intro_09': tollkeeper_road,
    'civilian_intro_01': civilian_morning,
    'harem_rhosyn_meet': rhosyn_roof,
    'love_orin_1': orin_hospital,
    'salt_road_yeva_market': yeva_market,
    'rep_notice': wanted_notice,
    'eyes_harvest_feast': thin_feast,
    'eyes_harvest_morning': stove_morning,
    'eyes_road_after': after_the_ram,
    'eyes_war_letter': wet_boots,
    'eyes_temple_after': temple_kitchen,
    'eyes_dragon_after': small_one,
    'eyes_plague': barrow_boy,
    'eyes_crown_night': king_on_the_floor,
    'eyes_ships_after': the_sticks,
    'eyes_legion_after': end_of_the_lane,
    'fire_rafe': night_fire,
    'epilogue_names': lamb_and_latch,
    'epilogue_last_leaf': last_leaf,
    'dragon_tally_count': tally_day,
    'wanderer_saoirse_return': waymarker,
    'wanderer_saoirse_camp_night': lambda s: night_fire(s, 'saoirse'),
    'harem_watch': lambda s: night_fire(s, 'all'),
    'civilian_aldenmoor_organize': fair_shares,
    'harem_lanterns': lantern_night,
    'road_pedlar': pedlar,
    'halla_first': reckoner_well,
    'love_vesper_3': dawn_shrine,
    'home_civilian': home_civilian,
    'home_elf': home_elf,
    'home_dwarf': home_dwarf,
    'home_vampire': home_vampire,
    'home_mercenary': home_mercenary,
    'home_orc': home_orc,
    'home_demon': home_demon,
    'home_royal': home_royal,
    'home_wanderer': home_wanderer,
    'event2_skirmish': skirmish,
    'event4_market': queue,
    'event6_evacuation': evacuation,
    'event7_farms': dark_farms,
    'event8_dragon_door': dragon_door,
    'love_mira_1': barn_roof,
    'love_karr_2': saddle_night,
    'love_corenna_2': bay_mare,
    'harem_vesper_meet': vesper_well,
    'dragon_burial': lowfold_burial,
    'event3_coffin': coffin_cart,
    'event1_courier': night_row,
    'event6_northwatch': lugger,
    'dragon_old_forge': old_forge,
    'dragon_ilse_ask': loft_steps,
    'corwin_fishing_village': fishing_village,
    'prologue_demon_intro': rain_barrel,
    'prologue_orc_intro': clan_dawn,
    'prologue_royal_intro': perfect_rows,
    'prologue_ruin_encounter': the_stray,
    'prologue_hendrik_story': two_cups,
    'wanderer_intro_01': after_the_fire,
    'event1_organized': the_roster,
    'event2_treaty_ground': treaty_well,
    'event3_kitchen': lamp_kitchen,
    'event4_ward': the_ward,
    'event4_line': rope_line,
    'event5_elowen': dowager,
    'event5_council': seven_chairs,
    'event6_parley': tea_between_boats,
    'event6_raids': longboats,
    'event7_knock_opened': opened_door,
    'event7_door_held': every_sill,
    'event8_chorus': the_names,
    'dragon_morning': morning_after,
    'dragon_end_bound': court_tongue,
    'harem_end_home': argued_home,
    'love_rhosyn_3': smokeless_hill,
    'love_mira_3': fourth_bowl,
    'salt_road_bell_custom': oldest_custom,
    'ending_reunion_earned': her_own_terms,
    'eyes_ships': full_bowl,
    'wanderer_intro_02': denn_race,
    'wanderer_intro_04': fool_on_post,
    'wanderer_intro_05': thin_market,
    'wanderer_toll_detour': sheep_track,
    'wanderer_intro_10': bracken_road,
    'wanderer_intro_11': at_the_marker,
    'wanderer_intro_14': cold_firepit,
    'wanderer_intro_16': two_ways,
    'civilian_intro_03': nessa_at_the_door,
    'civilian_intro_05': lambda s: village_gate(s, joss=True),
    'civilian_intro_06': village_gate,
    'civilian_intro_10': goat_war,
    'civilian_intro_12': thrown_wheel,
    'civilian_intro_13': burnt_mill,
    'civilian_intro_14': first_town,
    'civilian_intro_15': rented_room,
    'chapter1_harvest_meet_mira': mira_fence,
    'chapter1_harvest_time_passes': counting_season,
    'chapter1_harvest_end': first_winter,
    'wanderer_tollkeeper_contact': toll_face,
    'wanderer_tollkeeper_hostages_freed': lambda s: toll_face(s, after=True),
    'rumour_salt_road': middle_fire,
    'rep_dispute': barley_dispute,
    'halla_second': merels,
    'halla_last': lambda s: merels(s, leaving=True),
    'event1_settled': salt_gate_quiet,
    'event3_settled': pillar_stumps,
    'event4_settled': eel_and_lantern,
    'event6_settled': end_of_the_road,
    'event8_settled': shut_door,
    'chronicle_settled_end': a_roof,
    'interlude_salt_road_letters': three_letters,
    'wanderer_saoirse_watcher': the_watcher,
    'wanderer_saoirse_flee': lambda s: the_watcher(s, moving=True),
    'dragon_court_glasshouse': glasshouse,
    'dragon_tally_road': shearing,
    'dragon_tally_house': raised_in_a_day,
    'dragon_tally_ridge': third_wall,
    'love_orin_2_clerk': clerk_in_the_lane,
    'love_orin_4': half_struck,
    'civilian_return_fields': yellow_rows,
    'civilian_aldenmoor_dilemma': two_promises,
    'event3_procession': ring_of_things,
    'event3_wake_after': lambda s: ring_of_things(s, night=True),
    'harem_end_square': only_wood_and_iron,
    'event2_well_hour': well_hour,
    'event2_crown_victory': crown_well,
    'event7_last_evening': door_street,
    'event7_strike': lambda s: door_street(s, night=True),
    'event1_crushed': ram_through,
    'event2_veteran': chestnuts,
    'event1_collector_table': thin_mutton,
    'event3_rane': folded_table,
    'event6_cairnwake': sea_road,
    'event5_rolls': roll_room,
    'event5_war_gallery': under_gallery,
    'event5_war_after': doors_yard,
    'event5_coda': first_bread,
    'event4_last_story': tool_row,
    'event3_coda': carts_in,
    'event1_coda': new_timber,
    'salt_road_departure': wheels_at_dawn,
    'event4_mira_check': courier_hedge,
    'event4_contained': twists_off,
    'event6_coda': shingle_market,
    'event8_gathering': who_came,
    'epilogue_tidings': tidings,
    'chapter1_harvest_mira_check': word_moves,
    'event4_eve': black_twist,
    'event5_unfelting': unfelting,
    'event1_last_bell': dumb_bell,
    'dragon_eve': wool_cellar,
    'event1_closed_doors': guild_shut,
    'event2_fenn_falls': beam_held,
    'event5_king': small_king,
    'event6_net_loft': long_net,
    'event6_long_net': lambda s: long_net(s, tying=True),
    'dragon_wren_farewell': second_wall,
    'event4_coda': black_carriage,
    'event7_occupation': damp_square,
    'event2_coda': the_reading,
    'dragon_quill': four_spans,
    'event7_last_road': three_maps,
}

import json
from bpy_extras.object_utils import world_to_camera_view

def depth_pass(scene, path):
    """Distance from the camera as grey (white = 195 m or more), so the
    painter can fade far hills into the sky's colour."""
    m = bpy.data.materials.new('depth')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes['Principled BSDF'])
    cam = nt.nodes.new('ShaderNodeCameraData')
    div = nt.nodes.new('ShaderNodeMath')
    div.operation = 'DIVIDE'
    div.use_clamp = True
    div.inputs[1].default_value = 195.0
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(cam.outputs['View Distance'], div.inputs[0])
    nt.links.new(div.outputs[0], em.inputs['Strength'])
    nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    for o in bpy.data.objects:
        if o.get('haze'):
            o.hide_render = True
        if o.type == 'LIGHT':
            o.hide_render = True
    bpy.context.view_layer.material_override = m
    scene.world = bpy.data.worlds.new('far')  # and the sky is as far as it goes
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1)
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.view_settings.view_transform = 'Raw'
    scene.render.image_settings.color_mode = 'BW'
    scene.render.image_settings.color_depth = '16'
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


# Every other page: one line each in tool/stages.txt.
_stage = pathlib.Path(__file__).with_name('stage.py')
exec(compile(_stage.read_text(), str(_stage), 'exec'), globals())


for i, name in enumerate(NAMES or SETS):
    shot = name.split(':')[1] if ':' in name else 'eye'
    name = name.split(':')[0]
    SHOT[0] = shot
    scene = reset(sum(map(ord, name)))
    GROUND_BUMPS[0] = 0.35
    SETS[name](scene)
    scene.render.filepath = f'{RAW}/{name}.png'
    bpy.ops.render.render(write_still=True)
    # What the painter needs: the hour, and where the sun or moon sits.
    suns = []
    for x, y, z, r, *color in INFO['lights']:
        at = Vector((x, y, z))
        u, v, ahead = world_to_camera_view(scene, scene.camera, at)
        size = r / (at - scene.camera.location).length * scene.camera.data.lens / 36  # share of the width
        suns.append([u, v, size if ahead > 0 else 0, *color])
    with open(f'{RAW}/{name}.json', 'w') as f:
        json.dump({'hour': INFO['hour'], 'interior': INFO['interior'], 'stars': INFO.get('stars', False),
                   'suns': suns, 'shot': shot, 'clouds': INFO.get('clouds', 0)}, f)
    lights = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'POINT']
    if lights:  # a second frame with the fires and windows guttering
        for o in lights:
            o.data.energy *= random.uniform(0.5, 0.8)
        scene.render.filepath = f'{RAW}/{name}_b.png'
        bpy.ops.render.render(write_still=True)
    else:  # never pair this with the second frame of an older render
        pathlib.Path(f'{RAW}/{name}_b.png').unlink(missing_ok=True)
    depth_pass(scene, f'{RAW}/{name}_z.png')
