"""Anime busts built in Blender: a sculpted head, hair made of tapered
strands, neck, shoulders, clothes and props, each character framed from
their own angle. The render is cut down to a 64x64 pixel portrait by
tool/portrait_pixelate.py, which also paints the eyes, brows and mouth
at the points this script projects (pixel eyes stay crisp; 3D eyes at
64 px turn to mush).

  python3 tool/anime_portraits.py --dump tool/cast.json
  blender -b -P tool/blender_portraits.py -- RAW_DIR [slug ...]
  python3 tool/portrait_pixelate.py RAW_DIR [SHEET.png]

Writes RAW_DIR/<slug>.png (colour, clear background), <slug>_id.png
(flat colour per part, for inner outlines) and <slug>.json (anchors).
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Vector

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['/tmp']
RAW, WANT = ARGS[0], set(ARGS[1:])
CAST = json.load(open(os.path.join(os.path.dirname(__file__), 'cast.json')))
RES = 256


def lin(c):
    """sRGB 0-255 to linear 0-1."""
    return tuple(((v / 255 + 0.055) / 1.055) ** 2.4 if v / 255 > 0.04045 else v / 255 / 12.92 for v in c)


def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mat(color, rough=0.7, metal=0.0, sheen=0.0):
    m = bpy.data.materials.new('m')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(color), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


PARTS = []


def part(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)
    # one id colour per material: all the strands of a head of hair are
    # one part, so no lines are drawn between them
    r = random.Random(m.name)
    o.color = (r.random(), r.random(), r.random(), 1)
    PARTS.append(o)
    return o


def smooth(o, level=1):
    for p in o.data.polygons:
        p.use_smooth = True
    if level:
        o.modifiers.new('s', 'SUBSURF').levels = level
    return o


def sphere(loc, scale, m, segs=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=segs // 2, location=loc)
    o = bpy.context.object
    o.scale = scale
    return part(smooth(o, 0), m)


def cyl(a, b, r, m, r2=None, verts=20):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r if r2 is None else r2,
                                    depth=d.length, location=(a + b) / 2)
    o = bpy.context.object
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return part(smooth(o, 0), m)


def box(loc, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = [s / 2 for s in size]
    o.modifiers.new('b', 'BEVEL').width = 0.04
    return part(o, m)


def mesh_obj(verts, faces, m):
    me = bpy.data.meshes.new('mesh')
    me.from_pydata(verts, [], faces)
    o = bpy.data.objects.new('mesh', me)
    bpy.context.scene.collection.objects.link(o)
    return part(smooth(o, 0), m)


# ------------------------------------------------------------------ head

def head(skin_m, jaw=0.0, chin=0.0):
    """An anime head: a round skull, a small face that narrows to a
    pointed chin, flattened at the front."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=1)
    o = bpy.context.object
    for v in o.data.vertices:
        x, y, z = v.co
        if z < 0.2:
            t = min(1, (0.2 - z) / 1.1)
            x *= 1 - (0.42 - jaw) * t ** 1.4
            if y < 0:
                y *= 1 - 0.1 * t
            z -= (0.08 + chin) * t
        if y < -0.62:
            y = -0.62 + (y + 0.62) * 0.55
        v.co = (x * 1.0, y * 0.95, z * 0.94)
    smooth(o, 1)
    part(o, skin_m)
    # a small nose so the light has something to catch
    sphere((0, -0.69, -0.42), (0.05, 0.06, 0.09), skin_m, segs=12)
    return o


def surface(obj, x, z):
    """The point on the front of [obj] at (x, z)."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    inv = obj.matrix_world.inverted()
    origin = inv @ Vector((x, -5, z))
    hit, loc, *_ = ev.ray_cast(origin, Vector((0, 1, 0)))
    return obj.matrix_world @ loc if hit else Vector((x, -0.7, z))


def strand(p0, p1, p2, w, m, flat=0.42, n=9, ring=6, twist=0.0):
    """A lock of hair: a flattened tube along a curve that tapers to a
    point. Width lies along the skull, not out from it."""
    p0, p1, p2 = Vector(p0), Vector(p1), Vector(p2)
    verts, faces = [], []
    for i in range(n + 1):
        t = i / n
        p = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2
        tan = (2 * (1 - t) * (p1 - p0) + 2 * t * (p2 - p1)).normalized()
        out = Vector((p.x, p.y, p.z * 0.6)).normalized()
        side = tan.cross(out).normalized()
        norm = side.cross(tan).normalized()
        r = w * (1 - t) ** 0.85 + 0.004
        for k in range(ring):
            a = 2 * math.pi * k / ring + twist
            verts.append(p + side * math.cos(a) * r + norm * math.sin(a) * r * flat)
    for i in range(n):
        for k in range(ring):
            a, b = i * ring + k, i * ring + (k + 1) % ring
            faces.append((a, b, b + ring, a + ring))
    return mesh_obj([tuple(v) for v in verts], faces, m)


def cap(m, front=0.32, side=-0.15, back=-0.55, r=1.06):
    """The hair on the skull, cut along a hairline."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=r)
    o = bpy.context.object
    bm = bmesh.new()
    bm.from_mesh(o.data)
    kill = []
    for v in bm.verts:
        x, y, z = v.co
        fy = max(0.0, -y / r)  # 1 at the front
        line = side + (front - side) * fy ** 1.5 if y < 0 else side + (back - side) * (y / r)
        if z < line:
            kill.append(v)
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    o.scale = (0.98, 0.98, 1.0)
    return part(smooth(o, 1), m)


def hair(p, m, rng):
    style = p.get('hairstyle', 'short')
    fem = p.get('fem')
    if style in ('hood', 'helm'):
        return
    part_x = p.get('part', rng.choice((-0.25, 0.0, 0.25, 0.35)))
    cap(m, back=-0.7 if style in ('short', 'fringe', 'crown') else -0.9)
    # bangs: locks from the crown falling over the brow
    nb = p.get('bangs', rng.randint(7, 10) if fem else rng.randint(6, 8))
    brow = p.get('brow', 0.12 if style != 'fringe' else -0.02)
    for i in range(nb):
        u = i / (nb - 1)
        a = math.radians(-78 + 156 * u)
        sx, cy = math.sin(a), -math.cos(a)
        away = abs(sx - part_x)
        root = (part_x + (sx - part_x) * 0.35, cy * 0.45 - 0.1, 1.0)
        tipz = brow + rng.uniform(-0.1, 0.12) - (0.35 if abs(sx) > 0.75 else 0) * (1 if fem else 0.5)
        tip = (sx * 1.02 + (0.12 if sx > part_x else -0.12) * away, cy * 1.0 - 0.1, tipz)
        ctrl = (sx * 1.12, cy * 1.22 - 0.12, 0.78)
        strand(root, ctrl, tip, rng.uniform(0.17, 0.24), m)
    # side locks framing the face
    if fem or style in ('long', 'bob', 'tied', 'braid', 'fringe'):
        ln = {'long': -1.5, 'bob': -0.85, 'braid': -0.9, 'tied': -0.75}.get(style, -0.55)
        for s in (-1, 1):
            for k in range(2):
                strand((s * 0.82, -0.35 + k * 0.18, 0.6), (s * 1.08, -0.55 + k * 0.2, -0.1),
                       (s * (0.98 + k * 0.08), -0.45 + k * 0.22, ln + rng.uniform(-0.15, 0.1)),
                       0.2, m)
    # back and length
    if style in ('long', 'bob', 'wild', 'braid', 'tied', 'bun', 'short', 'fringe', 'crown'):
        length = {'long': -2.9, 'bob': -1.0, 'wild': -0.6, 'short': -0.45, 'fringe': -0.5,
                  'crown': -0.6}.get(style, -0.55)
        for i in range(16):
            a = math.radians(-120 + 240 * i / 15)
            sx, sy = math.sin(a), math.cos(a)  # around the back
            flare = 1.15 if style == 'long' else 1.1
            strand((sx * 0.5, sy * 0.5 + 0.1, 0.95), (sx * 1.25, sy * 1.2 + 0.1, 0.2),
                   (sx * flare, sy * flare + 0.2, length + rng.uniform(-0.2, 0.15)),
                   0.34 if style != 'wild' else 0.28, m)
    if style == 'wild':
        for i in range(10):
            a = rng.uniform(0, 2 * math.pi)
            strand((math.sin(a) * 0.4, math.cos(a) * 0.4 + 0.2, 0.9),
                   (math.sin(a) * 1.2, math.cos(a) * 1.2 + 0.2, 1.1),
                   (math.sin(a) * 1.5, math.cos(a) * 1.5 + 0.3, 0.6 + rng.uniform(-0.3, 0.3)), 0.2, m)
    if style == 'tied':  # a high ponytail
        top = (0.0, 0.85, 0.75)
        sphere(top, (0.17, 0.17, 0.17), mat(p['hair_rgb']), segs=12)
        for k in range(7):
            strand(top, (rng.uniform(-0.3, 0.3), 1.6, 0.9), (rng.uniform(-0.5, 0.5), 1.5, -1.3 + rng.uniform(-0.3, 0.3)),
                   0.2, m)
    if style == 'bun':
        sphere((0, 0.55, 0.95), (0.42, 0.42, 0.38), m)
    if style == 'braid':
        for k in range(8):
            sphere((0.75 + k * 0.02, -0.25 - k * 0.05, -0.6 - k * 0.27), (0.17, 0.17, 0.2), m, segs=12)
    if p.get('ahoge', fem and rng.random() < 0.5 or p.get('ahoge')):
        strand((0.05, -0.1, 1.04), (0.1, -0.3, 1.6), (0.45, -0.25, 1.4), 0.07, m)


# ------------------------------------------------------------------ body

def body(p, cloth_m, skin_m, trim_m, rng):
    wear = p.get('wear')
    cyl((0, 0.1, -0.6), (0, 0.15, -1.45), 0.3, skin_m)
    sphere((0, 0.25, -2.40), (1.75 if p.get('fem') else 2.0, 0.85, 1.05), cloth_m, segs=32)
    bpy.ops.mesh.primitive_torus_add(location=(0, 0.12, -1.50), major_radius=0.36, minor_radius=0.09)
    part(smooth(bpy.context.object, 0), trim_m if wear in ('robe', 'nun') else cloth_m)
    if wear == 'armor':
        for s in (-1, 1):
            sphere((s * 1.45, 0.25, -1.80), (0.75, 0.7, 0.55), mat((150, 156, 168), 0.3, 0.9))
        box((0, -0.45, -2.25), (1.6, 0.25, 0.8), mat((120, 126, 138), 0.35, 0.9))
    elif wear == 'cloak':
        sphere((0, 0.35, -2.20), (2.15, 1.05, 1.0), cloth_m)
        sphere((0, -0.55, -1.80), (0.14, 0.08, 0.14), trim_m, segs=12)
    elif wear == 'apron':
        box((0, -0.6, -2.60), (1.3, 0.12, 1.4), mat((222, 210, 188)))
    elif wear == 'fur':
        fur = mat(tuple(int(c * 0.6 + 200 * 0.4) for c in p['cloth_rgb']))
        for k in range(14):
            a = math.radians(-170 + 340 * k / 13)
            sphere((math.sin(a) * 1.1, math.cos(a) * 0.55 + 0.2, -2.05 + rng.uniform(-0.1, 0.1)),
                   (0.38, 0.38, 0.3), fur, segs=12)
    elif wear == 'robe':
        for s in (-1, 1):
            box((s * 0.28, -0.62, -2.05), (0.12, 0.1, 1.1), trim_m, rot=(0, s * 0.45, 0))
    elif wear == 'nun':
        box((0, -0.55, -2.55), (1.2, 0.15, 1.6), trim_m)
        veil = cap(mat((30, 28, 36)), front=0.58, side=-1.3, back=-1.3, r=1.28)  # the black veil
        veil.visible_shadow = False
        veil.location.y = 0.12
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=1.2, depth=0.24, location=(0, 0.05, 0.47))
        part(smooth(bpy.context.object, 0), mat((236, 232, 222)))  # the white band
        bpy.ops.mesh.primitive_torus_add(location=(0, -0.2, -1.65), major_radius=0.55, minor_radius=0.03)
        part(bpy.context.object, mat((230, 160, 60), 0.3, 1.0))  # gold chain
    elif wear == 'shirt':
        for s in (-1, 1):
            box((s * 0.25, -0.45, -1.60), (0.42, 0.1, 0.28), mat((250, 248, 244)), rot=(0.3, s * 0.5, 0))
    if p.get('tie'):
        box((0, -0.62, -2.15), (0.2, 0.08, 0.9), trim_m)
    if p.get('gauntlet'):
        iron = mat((70, 80, 94), 0.35, 0.85)
        cyl((1.2, -0.9, -3.05), (0.95, -1.05, -0.4), 0.26, iron)
        sphere((0.92, -1.05, -0.15), (0.3, 0.26, 0.34), iron, segs=16)
        for k in range(3):
            box((0.78 + k * 0.03, -1.22, -0.05 + k * 0.12 - 0.12), (0.22, 0.12, 0.09), iron)
    if p.get('helm'):
        helm = mat(hexrgb(p['helm']), 0.35, 0.8)
        cap(helm, front=0.35, side=0.1, back=-0.2, r=1.12)
        box((0, -0.72, 0.15), (0.1, 0.1, 0.7), helm)
    if p.get('hairstyle') == 'hood':
        hood = cap(cloth_m, front=0.62, side=-1.3, back=-1.4, r=1.3)
        hood.location.y = 0.15
        hood.visible_shadow = False
    if p.get('hairstyle') == 'crown':
        gold = mat((214, 172, 64), 0.25, 1.0)
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.8, depth=0.25, location=(0, 0.1, 1.0))
        part(bpy.context.object, gold)
        for k in range(6):
            a = 2 * math.pi * k / 6
            bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.12, depth=0.4,
                                            location=(math.sin(a) * 0.8, math.cos(a) * 0.8 + 0.1, 1.3))
            part(bpy.context.object, gold)
    if p.get('circlet'):
        bpy.ops.mesh.primitive_torus_add(location=(0, 0.05, 0.45), major_radius=1.02, minor_radius=0.035,
                                         rotation=(0.25, 0, 0))
        part(bpy.context.object, mat((220, 180, 70), 0.25, 1.0))
    if p.get('horns'):
        horn = mat((50, 36, 44), 0.5)
        for s in (-1, 1):
            strand((s * 0.55, -0.1, 0.85), (s * 1.0, -0.3, 1.5), (s * 1.3, 0.1, 1.9), 0.18, horn, flat=1.0)
    if p.get('beard'):
        bm = mat(p['hair_rgb'])
        long = p['beard'] == 'long'
        for i in range(11):
            a = math.radians(-70 + 140 * i / 10)
            strand((math.sin(a) * 0.6, -math.cos(a) * 0.55 + 0.05, -0.3),
                   (math.sin(a) * 0.62, -math.cos(a) * 0.72, -0.75),
                   (math.sin(a) * 0.3, -0.62, -1.0 - (1.0 if long else 0.1) + rng.uniform(-0.1, 0.1)),
                   0.2, bm)


# ------------------------------------------------------------------ shot

def shot(p, rng):
    """Every face gets its own angle: a turn, a tilt, a camera above or below."""
    yaw = p.get('yaw', rng.choice((-1, 1)) * rng.uniform(14, 34))
    roll = p.get('roll', rng.uniform(-7, 7))
    pitch = p.get('pitch', rng.uniform(-8, 6))
    return math.radians(yaw), math.radians(roll), math.radians(pitch)


def build(p):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    PARTS.clear()
    rng = random.Random(sum(map(ord, p['name'])) * 7)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.samples = 24
    s.cycles.use_denoising = True
    s.render.resolution_x = s.render.resolution_y = RES
    s.render.film_transparent = True
    s.render.dither_intensity = 0  # noise would break the id pass
    s.view_settings.view_transform = 'Standard'
    p['cloth_rgb'] = hexrgb(p.get('cloth', '#5B6C8C'))
    skin_m = mat(p['skin_rgb'], 0.55)
    hair_m = mat(p['hair_rgb'], 0.35)
    cloth_m = mat(p['cloth_rgb'], 0.8)
    trim_m = mat(hexrgb(p.get('trim', '#C2BEC6')), 0.4, 0.3)
    h = head(skin_m, jaw=0.12 if p.get('square') else 0.0, chin=0.05 if p.get('age') == 'old' else 0.0)
    if p.get('hairstyle') not in ('long', 'hood', 'bob') and not p.get('veil'):
        for s_ in (-1, 1):
            sphere((s_ * 0.9, 0.05, -0.08), (0.12, 0.2, 0.26), skin_m, segs=12)
    if not p.get('veil'):
        hair(p, hair_m, rng)
    else:
        q = dict(p, hairstyle='long', brow=0.2, bangs=9, part=0.0, ahoge=False)
        hair(q, hair_m, rng)
    body(p, cloth_m, skin_m, trim_m, rng)

    # the whole figure turns and tilts together; the camera stays put
    yaw, roll, pitch = shot(p, rng)
    bpy.ops.object.empty_add(location=(0, 0, -1.0))
    pivot = bpy.context.object
    for o in PARTS:
        o.parent = pivot
        o.matrix_parent_inverse = pivot.matrix_world.inverted()
    pivot.rotation_euler = Euler((pitch, roll, yaw), 'XYZ')
    bpy.context.view_layer.update()

    # anchors on the face, found before turning, then carried round with it
    pivot.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    pts = {
        'eye_l': surface(h, -0.36, -0.12), 'eye_r': surface(h, 0.36, -0.12),
        'mouth': surface(h, 0.0, -0.66), 'nose': surface(h, 0.0, -0.42),
        'cheek_l': surface(h, -0.5, -0.38), 'cheek_r': surface(h, 0.5, -0.38),
    }
    local = {k: pivot.matrix_world.inverted() @ v for k, v in pts.items()}
    pivot.rotation_euler = Euler((pitch, roll, yaw), 'XYZ')
    bpy.context.view_layer.update()

    bpy.ops.object.camera_add(location=(0, -10.5, -0.35))
    cam = bpy.context.object
    cam.data.lens = 128
    cam.rotation_euler = (Vector((0, 0, -0.32)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    s.camera = cam

    # light: a warm key from the upper left, a cool rim from behind
    for rot, color, energy in (((math.radians(50), 0, math.radians(-35)), (1, 0.95, 0.88), 4.0),
                               ((math.radians(110), 0, math.radians(150)), (0.7, 0.85, 1.0), 6.0),
                               ((math.radians(75), 0, math.radians(15)), (0.95, 0.88, 1.0), 2.2)):
        bpy.ops.object.light_add(type='SUN', rotation=rot)
        bpy.context.object.data.color, bpy.context.object.data.energy = color, energy
    w = bpy.data.worlds.new('w')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.25, 0.25, 0.3, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
    s.world = w

    def px(v):
        c = world_to_camera_view(s, cam, pivot.matrix_world @ v)
        return [c[0] * 64, (1 - c[1]) * 64]
    anchors = {k: px(v) for k, v in local.items()}
    anchors['yaw'] = math.degrees(yaw)
    anchors['roll'] = math.degrees(roll)
    with open(f"{RAW}/{p['slug']}.json", 'w') as f:
        json.dump(anchors, f)
    return s


def id_pass(s, path):
    """Each part in its own flat colour, so the painter can draw lines
    where hair meets face, collar meets neck."""
    m = bpy.data.materials.new('id')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes['Principled BSDF'])
    info = nt.nodes.new('ShaderNodeObjectInfo')
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(info.outputs['Color'], em.inputs['Color'])
    nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    bpy.context.view_layer.material_override = m
    s.cycles.samples = 1
    s.cycles.use_denoising = False
    s.cycles.filter_width = 0.01
    s.view_settings.view_transform = 'Raw'
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


# The heroines are posed by hand, after the reference pictures.
OVERRIDES = {
    'vesper': dict(yaw=24, roll=-6, pitch=6),
    'rhosyn': dict(yaw=-12, roll=11, pitch=-4, part=0.35, ahoge=True, bangs=8),
    'mira': dict(yaw=-28, roll=4, pitch=0, part=-0.3, ahoge=True),
    'karr': dict(yaw=30, roll=-3, pitch=-9, part=0.25),
    'corenna': dict(yaw=-16, roll=-4, pitch=4, part=0.0, bangs=10, circlet=True),
}

for p in CAST:
    if WANT and p['slug'] not in WANT:
        continue
    p.update(OVERRIDES.get(p['slug'], {}))
    s = build(p)
    s.render.filepath = f"{RAW}/{p['slug']}.png"
    bpy.ops.render.render(write_still=True)
    id_pass(s, f"{RAW}/{p['slug']}_id.png")
