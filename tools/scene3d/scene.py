"""Blender (bpy) scene for Havis 3D renders: a phone lying on a surface with props, soft light,
depth of field and Havis navy/blue/cyan accents. The phone screen is rendered as dark glass; the
chat is composited onto it afterwards (see render_3d.py), so text stays crisp and screen reflections stay real.

Usage (normally called by render_3d.py):
  python3 tools/scene3d/scene.py job.json
job.json: {"preset": "desk_day", "width": 1080, "height": 1080, "samples": 64, "framing": "right",
           "out": "/path/base.png", "meta": "/path/meta.json", "seed": 3}
framing: "right" (phone on the right, space for text on the left), "bottom" (phone low, text on top),
         "center".
Writes the render and meta.json with the screen's four corners in pixels (tl, tr, br, bl) and its
corner radius in pixels.
"""
import json, math, random, sys
import bpy, bmesh
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view

NAVY, BLUE, CYAN, TINT = '#073340', '#0A78A3', '#19AAD7', '#EAF6FB'

# phone size in metres (a 6.1" class phone)
PW, PH, PT = 0.0716, 0.1476, 0.0080
INSET = 0.0032          # bezel
SCR_R = 0.0085          # screen corner radius


def lin(hexc):
    h = hexc.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)


def mat(name, color, rough=0.5, metal=0.0, coat=0.0, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(color) if isinstance(color, str) else color
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = coat
    if 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = spec
    return m


def wood_mat(name, c1, c2, scale=3.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.45
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (0.5, 16.0, 1.0)
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 5.0
    nz.inputs['Detail'].default_value = 10.0
    nz.inputs['Distortion'].default_value = 0.6
    fine = nt.nodes.new('ShaderNodeTexNoise')
    fine.inputs['Scale'].default_value = 40.0
    fine.inputs['Detail'].default_value = 4.0
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'
    mx.inputs[1].default_value = 0.25
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[0].color = lin(c1)
    ramp.color_ramp.elements[1].color = lin(c2)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], fine.inputs['Vector'])
    nt.links.new(fine.outputs['Fac'], mx.inputs[0])
    nt.links.new(nz.outputs['Fac'], mx.inputs[2])
    nt.links.new(mx.outputs[0], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.03
    nt.links.new(fine.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def stone_mat(name, c1, c2):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.22
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 7.0
    nz.inputs['Detail'].default_value = 12.0
    nz.inputs['Distortion'].default_value = 1.5
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = lin(c1)
    ramp.color_ramp.elements[1].color = lin(c2)
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return m


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def box(name, sx, sy, sz, loc, m, bevel=0.002, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=3, affect='EDGES', profile=0.5)
    bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new(name, me))
    ob.location = loc; ob.rotation_euler = rot
    me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    return ob


def cylinder(name, r, h, loc, m, verts=48, rot=(0, 0, 0), bevel=0.0):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=h)
    if bevel:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if not e.smooth or True], offset=bevel, segments=3, affect='EDGES')
    bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new(name, me))
    ob.location = loc; ob.rotation_euler = rot
    me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    ob.data.shade_auto_smooth(angle=math.radians(40)) if hasattr(ob.data, 'shade_auto_smooth') else None
    return ob


def phone(loc, rz, frame_color):
    """Phone lying flat, screen up. Returns the object and the screen corners in local coords."""
    me = bpy.data.meshes.new('phone')
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(PW, PH, PT), verts=bm.verts)
    vert_edges = [e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co).z) > PT * 0.5]
    bmesh.ops.bevel(bm, geom=vert_edges, offset=0.0105, segments=14, affect='EDGES', profile=0.5)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e not in vert_edges and e.is_valid], offset=0.0016, segments=4,
                    affect='EDGES', profile=0.5)
    bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new('phone', me))
    glass = mat('glass', '#050607', rough=0.04, coat=1.0, spec=0.6)
    metal = mat('frame', frame_color, rough=0.28, metal=1.0)
    me.materials.append(metal); me.materials.append(glass)
    for p in me.polygons:
        p.use_smooth = True
        if p.normal.z > 0.95 and p.center.z > PT * 0.45:
            p.material_index = 1
    ob.location = (loc[0], loc[1], PT / 2); ob.rotation_euler = (0, 0, rz)
    # camera bump on the back is not visible; add a thin speaker slot for realism
    hw, hh = PW / 2 - INSET, PH / 2 - INSET
    z = PT / 2 + 0.00005
    corners = [Vector((-hw, hh, z)), Vector((hw, hh, z)), Vector((hw, -hh, z)), Vector((-hw, -hh, z))]
    return ob, corners


def mug(loc, color):
    body = mat('mug', color, rough=0.18, coat=0.6)
    inside = mat('coffee', '#2a1a10', rough=0.08)
    o = cylinder('mug', 0.041, 0.095, (loc[0], loc[1], 0.0475), body, bevel=0.002)
    c = cylinder('coffee', 0.037, 0.002, (loc[0], loc[1], 0.086), inside)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.026, minor_radius=0.0065, location=(loc[0] + 0.047, loc[1], 0.05),
                                     rotation=(math.radians(90), 0, 0))
    h = bpy.context.active_object; h.data.materials.append(body)
    for p in h.data.polygons: p.use_smooth = True
    return o


def notebook(loc, rz, cover):
    c = mat('cover', cover, rough=0.6)
    pages = mat('pages', '#f4f1ea', rough=0.9)
    box('pages', 0.146, 0.206, 0.010, (loc[0], loc[1], 0.006), pages, bevel=0.0008, rot=(0, 0, rz))
    box('cover', 0.150, 0.210, 0.0016, (loc[0], loc[1], 0.0118), c, bevel=0.0006, rot=(0, 0, rz))
    # elastic band
    band = mat('band', NAVY, rough=0.5)
    off = Vector((0.052, 0, 0)); off.rotate(Euler((0, 0, rz)))
    box('band', 0.006, 0.212, 0.0128, (loc[0] + off.x, loc[1] + off.y, 0.0064), band, bevel=0.0003, rot=(0, 0, rz))


def pen(loc, rz):
    m = mat('pen', NAVY, rough=0.25, coat=0.5)
    tip = mat('pentip', '#c9ced2', rough=0.2, metal=1.0)
    cylinder('pen', 0.0045, 0.14, (loc[0], loc[1], 0.0045), m, verts=24, rot=(math.radians(90), 0, rz))


def laptop(loc, rz):
    alu = mat('alu', '#b8bec3', rough=0.32, metal=1.0)
    keys = mat('keys', '#1d2226', rough=0.6)
    disp = bpy.data.materials.new('disp'); disp.use_nodes = True
    e = disp.node_tree.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = lin('#9fd3ea'); e.inputs['Strength'].default_value = 1.2
    disp.node_tree.links.new(e.outputs[0], disp.node_tree.nodes['Material Output'].inputs['Surface'])
    base = box('lapbase', 0.31, 0.215, 0.012, (loc[0], loc[1], 0.006), alu, bevel=0.003, rot=(0, 0, rz))
    kb = box('keyboard', 0.27, 0.10, 0.0006, (0, 0.02, 0.0062), keys, bevel=0)
    kb.parent = base
    lid = box('lid', 0.31, 0.205, 0.006, (0, 0.1075 + 0.0, 0.006 + 0.1), alu, bevel=0.003, rot=(math.radians(-80), 0, 0))
    lid.parent = base
    lid.location = (0, 0.107 + 0.018, 0.006 + 0.101)
    scr = box('lapscreen', 0.29, 0.185, 0.0004, (0, -0.0032, 0), disp, bevel=0)
    scr.parent = lid; scr.location = (0, 0, -0.0032); scr.rotation_euler = (0, 0, 0)
    return base


def cardboard(loc, rz, size=(0.26, 0.2, 0.12)):
    m = mat('cardboard', '#b98a5a', rough=0.85)
    tape = mat('tape', '#d8c39d', rough=0.35)
    b = box('parcel', *size, (loc[0], loc[1], size[2] / 2), m, bevel=0.003, rot=(0, 0, rz))
    t = box('tape', 0.05, size[1] + 0.002, 0.001, (0, 0, size[2] / 2 + 0.0003), tape, bevel=0)
    t.parent = b
    lab = box('label', 0.08, 0.055, 0.0008, (0.06, 0.04, size[2] / 2 + 0.0004), mat('label', '#ffffff', rough=0.7), bevel=0)
    lab.parent = b
    return b


def card_terminal(loc, rz):
    body = mat('term', '#1f2a30', rough=0.35)
    scr = mat('termscr', '#0b1418', rough=0.05, coat=1)
    t = box('terminal', 0.075, 0.16, 0.022, (loc[0], loc[1], 0.011), body, bevel=0.006, rot=(0, 0, rz))
    s = box('termscreen', 0.058, 0.06, 0.001, (0, 0.035, 0.011), scr, bevel=0)
    s.parent = t


def plant(loc):
    pot = mat('pot', '#e9e4dc', rough=0.7)
    soil = mat('soil', '#2b1e14', rough=1)
    leaf = mat('leaf', '#2f6b45', rough=0.45)
    cylinder('pot', 0.055, 0.11, (loc[0], loc[1], 0.055), pot, bevel=0.003)
    cylinder('soil', 0.05, 0.003, (loc[0], loc[1], 0.105), soil)
    rnd = random.Random(7)
    for i in range(14):
        a = i / 14 * math.tau + rnd.random() * 0.3
        ln = 0.09 + rnd.random() * 0.06
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(loc[0] + math.cos(a) * ln * 0.45, loc[1] + math.sin(a) * ln * 0.45,
                                                                  0.11 + ln * 0.55), segments=16, ring_count=8)
        lf = bpy.context.active_object
        lf.scale = (ln * 0.5, 0.018, 0.004)
        lf.rotation_euler = (0, math.radians(-35 - rnd.random() * 20), a)
        lf.data.materials.append(leaf)
        for p in lf.data.polygons: p.use_smooth = True


PRESETS = {
    # surface, wall colour, key light colour/strength, accent, props
    'desk_day':   dict(surface=('wood', '#c9a27a', '#a97f58'), wall=NAVY, key=('#fff4e6', 260), fill=('#cfe9f5', 35),
                       accent=(CYAN, 60), world=('#dfeef5', 0.2), props=['laptop', 'mug', 'notebook', 'pen'], frame='#2c3136'),
    'desk_night': dict(surface=('wood', '#6b4a33', '#4a3222'), wall='#04202a', key=('#ffb46b', 90), fill=('#19AAD7', 40),
                       accent=(CYAN, 120), world=('#0a1d26', 0.08), props=['laptop', 'mug', 'notebook'], frame='#3a3f44',
                       glow=True),
    'counter':    dict(surface=('stone', '#e4e1dc', '#c9c4be'), wall=BLUE, key=('#fffaf2', 170), fill=('#e6f4fa', 40),
                       accent=(CYAN, 50), world=('#eaf6fb', 0.15), props=['parcel', 'terminal', 'plant'], frame='#c9ccd0'),
    'reception':  dict(surface=('stone', '#e9edf0', '#cfd6db'), wall=NAVY, key=('#fff7ee', 180), fill=('#d7eef7', 35),
                       accent=(CYAN, 70), world=('#e3f0f6', 0.15), props=['plant', 'notebook', 'mug'], frame='#2c3136'),
    'warehouse':  dict(surface=('stone', '#8f9599', '#6f7579'), wall='#0b2a35', key=('#fff1de', 230), fill=('#bfe3f2', 30),
                       accent=(CYAN, 80), world=('#cfdde3', 0.15), props=['parcel', 'parcel2', 'terminal'], frame='#2c3136'),
}


def build(job):
    p = PRESETS[job.get('preset', 'desk_day')]
    rnd = random.Random(job.get('seed', 1))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(job.get('samples', 64))
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.render.resolution_x, sc.render.resolution_y = job['width'], job['height']
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'AgX' if 'AgX' in [v.identifier for v in bpy.types.ColorManagedViewSettings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast' if sc.view_settings.view_transform == 'AgX' else 'Medium High Contrast'
    except TypeError:
        pass

    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = lin(p['world'][0]); bg.inputs['Strength'].default_value = p['world'][1]

    kind, c1, c2 = p['surface']
    sm = wood_mat('surface', c1, c2) if kind == 'wood' else stone_mat('surface', c1, c2)
    box('surface', 3.0, 2.0, 0.04, (0, 0.2, -0.02), sm, bevel=0)
    # wall behind, far away (out of focus), brand colour, with a cyan accent strip
    wall = mat('wall', p['wall'], rough=0.9)
    box('wall', 4.0, 0.05, 2.0, (0, 0.95, 1.0), wall, bevel=0)
    strip = bpy.data.materials.new('strip'); strip.use_nodes = True
    em = strip.node_tree.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = lin(p['accent'][0]); em.inputs['Strength'].default_value = 6.0
    strip.node_tree.links.new(em.outputs[0], strip.node_tree.nodes['Material Output'].inputs['Surface'])
    box('strip', 4.0, 0.02, 0.02, (0, 0.92, 0.32), strip, bevel=0)

    rz = math.radians(job.get('phone_rot', rnd.uniform(-14, -6)))
    ph, corners = phone((0, 0), rz, p['frame'])

    props = p['props']
    if 'laptop' in props: laptop((-0.10, 0.36), math.radians(6))
    if 'mug' in props: mug((-0.13, 0.13), NAVY if p['wall'] != NAVY else '#f3f5f6')
    if 'notebook' in props: notebook((-0.17, -0.05), math.radians(12), CYAN if 'night' not in job.get('preset', '') else BLUE)
    if 'pen' in props: pen((-0.105, -0.10), math.radians(-28))
    if 'parcel' in props: cardboard((-0.20, 0.17), math.radians(-12))
    if 'parcel2' in props: cardboard((0.05, 0.40), math.radians(20), size=(0.32, 0.24, 0.16))
    if 'terminal' in props: card_terminal((-0.11, -0.06), math.radians(18))
    if 'plant' in props: plant((0.12, 0.22))

    # lights
    def area(name, color, power, loc, size, target=(0, 0, 0)):
        ld = bpy.data.lights.new(name, 'AREA'); ld.color = lin(color)[:3]; ld.energy = power; ld.size = size
        lo = link(bpy.data.objects.new(name, ld)); lo.location = loc
        lo.visible_camera = False; lo.visible_glossy = name != 'glow'
        d = Vector(target) - Vector(loc); lo.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        return lo
    area('key', p['key'][0], p['key'][1], (-1.2, -0.6, 1.5), 1.4)
    area('fill', p['fill'][0], p['fill'][1], (1.3, -0.9, 0.9), 1.6)
    area('rim', p['accent'][0], p['accent'][1], (1.1, 0.5, 0.18), 0.6, target=(0, 0.1, 0.05))
    if p.get('glow'):
        # soft cool glow from the phone screen onto the desk
        area('glow', '#cfe8ff', 1.5, (0, 0, 0.03), 0.07, target=(0, 0, 0))

    # camera: looks at the phone; distance sets its size, lens shift places it in the frame
    fr = job.get('framing', 'right')
    W, H = job['width'], job['height']
    aspect = W / H
    # target screen box: (centre x, centre y, height) as fractions of the frame
    box_t = {'right': (0.70, 0.50, 0.80), 'bottom': (0.50, 0.515, 0.42), 'center': (0.5, 0.5, 0.78)}[fr]
    if fr == 'right' and aspect > 1.4:
        box_t = (0.80, 0.50, 0.86)
    box_t = job.get('box', box_t)
    cam_d = bpy.data.cameras.new('cam'); cam_d.lens = float(job.get('lens', 60))
    cam_d.dof.use_dof = True
    cam_d.dof.aperture_fstop = float(job.get('fstop', 4.0))
    cam_d.sensor_fit = 'AUTO'
    cam = link(bpy.data.objects.new('cam', cam_d)); sc.camera = cam
    fe = link(bpy.data.objects.new('focus', None)); fe.location = (0, 0, PT)
    cam_d.dof.focus_object = fe
    az = math.radians(job.get('azimuth', -90 + rnd.uniform(-5, 5)))
    e = math.radians(job.get('elevation', 56 if fr != 'bottom' else 68))
    dirv = Vector((math.cos(az) * math.cos(e), math.sin(az) * math.cos(e), math.sin(e)))

    def project(d):
        cam.location = Vector((0, 0, PT)) + dirv * d
        cam.rotation_euler = (Vector((0, 0, PT)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.view_layer.update()
        out = []
        for c in corners:
            v = world_to_camera_view(sc, cam, ph.matrix_world @ c)
            out.append((v.x, 1 - v.y))
        return out
    lo_d, hi_d = 0.08, 2.0
    for _ in range(40):
        d = (lo_d + hi_d) / 2
        pts = project(d)
        hfrac = max(p_[1] for p_ in pts) - min(p_[1] for p_ in pts)
        if hfrac > box_t[2]: lo_d = d
        else: hi_d = d
    pts = project(d)
    cx = (max(p_[0] for p_ in pts) + min(p_[0] for p_ in pts)) / 2
    cy = (max(p_[1] for p_ in pts) + min(p_[1] for p_ in pts)) / 2
    big = max(W, H)
    cam_d.shift_x = -(box_t[0] - cx) * W / big
    cam_d.shift_y = (box_t[1] - cy) * H / big
    bpy.context.view_layer.update()
    pts = []
    for c in corners:
        wc = ph.matrix_world @ c
        v = world_to_camera_view(sc, cam, wc)
        pts.append([v.x * W, (1 - v.y) * H])
    # approximate screen corner radius in pixels
    sw = ((pts[1][0] - pts[0][0]) ** 2 + (pts[1][1] - pts[0][1]) ** 2) ** 0.5
    rad = sw * SCR_R / (PW - 2 * INSET)
    return sc, pts, rad


def main():
    job = json.load(open(sys.argv[1]))
    sc, pts, rad = build(job)
    json.dump({'screen': pts, 'radius': rad, 'width': job['width'], 'height': job['height']}, open(job['meta'], 'w'))
    if job.get('no_render'):
        return
    sc.render.filepath = job['out']
    sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
