# v2: manta swims head-first along a curved path, seen from below (looking up at the surface).
import bpy, math, os, traceback
import numpy as np

OUT = '/Users/apple/yincheP/_3d'
LOG = os.path.join(OUT, 'scripts', 'swim2_log.txt')
PATH = "M 214 42 C 207 33 206 20 211 8 C 213 3 217 0 220 0 C 217 11 218 22 224 29 C 230 27 240 27 246 29 C 252 22 253 11 250 0 C 253 0 257 3 259 8 C 264 20 263 33 256 42 C 271 48 284 59 300 64 C 340 73 390 53 430 39 C 448 33 462 30 470 33 C 453 45 438 62 423 80 C 394 115 366 149 332 169 C 313 180 296 186 282 182 C 270 179 262 172 256 179 C 252 185 249 194 239 199 C 240 221 242 244 246 264 C 249 279 253 292 253 306 C 249 295 245 283 242 268 C 237 244 235 221 233 200 C 222 197 217 187 214 180 C 209 172 201 179 188 182 C 174 186 157 180 138 169 C 104 149 76 115 47 80 C 32 62 17 45 0 33 C 8 30 22 33 40 39 C 80 53 130 73 170 64 C 186 59 199 48 214 42 Z"
S = 2.0 / 235.0
FRAMES = 300      # 12 s at 25 fps
BEAT = 90         # frames per wing beat
CAM_Z = -18.0

def outline():
    tok = PATH.split(); pts, i, cur = [], 0, None
    while i < len(tok):
        c = tok[i]
        if c == 'M':
            cur = (float(tok[i+1]), float(tok[i+2])); pts.append(cur); i += 3
        elif c == 'C':
            v = [float(t) for t in tok[i+1:i+7]]
            p0, p1, p2, p3 = cur, (v[0], v[1]), (v[2], v[3]), (v[4], v[5])
            for k in range(1, 17):
                t = k / 16.0; u = 1 - t
                pts.append((u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0],
                            u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]))
            cur = p3; i += 7
        else:
            i += 1
    if pts[0] == pts[-1]:
        pts.pop()
    out = []
    for x, y in pts:                      # drop the flat 2D tail; a real 3D tail is built separately
        if y > 200.5:
            continue
        p = ((x - 235.0) * S, -(y - 150.0) * S)
        if not out or abs(p[0]-out[-1][0]) + abs(p[1]-out[-1][1]) > 1e-6:
            out.append(p)
    return np.array(out)

def dist_to_poly(p2, poly):
    a = poly; b = np.roll(poly, -1, axis=0); ab = b - a
    L2 = (ab ** 2).sum(1); L2[L2 == 0] = 1e-12
    out = np.empty(len(p2))
    for i in range(0, len(p2), 3000):
        p = p2[i:i+3000, None, :]
        t = np.clip(((p - a) * ab).sum(2) / L2, 0, 1)
        proj = a + t[..., None] * ab
        out[i:i+3000] = np.sqrt(((p - proj) ** 2).sum(2)).min(1)
    return out

def keep_largest_island(mesh):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(mesh); bm.verts.ensure_lookup_table()
    seen = [False] * len(bm.verts); best = []
    for v in bm.verts:
        if seen[v.index]:
            continue
        stack = [v]; seen[v.index] = True; comp = []
        while stack:
            w = stack.pop(); comp.append(w)
            for e in w.link_edges:
                o = e.other_vert(w)
                if not seen[o.index]:
                    seen[o.index] = True; stack.append(o)
        if len(comp) > len(best):
            best = comp
    keep = set(v.index for v in best)
    dead = [v for v in bm.verts if v.index not in keep]
    nd = len(dead)
    if dead:
        bmesh.ops.delete(bm, geom=dead, context='VERTS')
    bm.to_mesh(mesh); bm.free(); mesh.update()
    return nd

def bez(t, P):
    u = 1 - t
    return tuple(u**3*P[0][k] + 3*u*u*t*P[1][k] + 3*u*t*t*P[2][k] + t**3*P[3][k] for k in (0, 1))

def main():
    for name in ('Cube', 'Light', 'Camera', 'MantaTail', 'Manta', 'MantaCam', 'MantaSun'):
        o = bpy.data.objects.get(name)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    scene = bpy.context.scene
    poly = outline()

    mesh = bpy.data.meshes.new('MantaFlat')
    mesh.from_pydata([(x, y, 0.0) for x, y in poly], [], [list(range(len(poly)))])
    mesh.update()
    obj = bpy.data.objects.new('Manta', mesh)
    scene.collection.objects.link(obj)
    so = obj.modifiers.new('solid', 'SOLIDIFY'); so.thickness = 0.06; so.offset = 0.0
    rm = obj.modifiers.new('remesh', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 0.008
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    dense = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    obj.modifiers.clear(); obj.data = dense; bpy.data.meshes.remove(mesh)
    dense.name = 'Manta'
    removed = keep_largest_island(dense)

    n = len(dense.vertices)
    co = np.empty(n * 3); dense.vertices.foreach_get('co', co); co = co.reshape(n, 3)
    x, y, z0 = co[:, 0], co[:, 1], co[:, 2]
    d = dist_to_poly(co[:, :2], poly)
    wing = 0.045 * np.sqrt(np.clip(d / 0.35, 0, 1))
    e = np.clip(d / 0.2, 0, 1); e = e * e * (3 - 2 * e)
    body = 0.17 * np.exp(-(x / 0.42) ** 2) * np.exp(-((y - 0.25) / 0.75) ** 2) * e
    frac = np.clip(z0 / 0.03, -1, 1)
    co[:, 2] = np.where(frac > 0, frac * (wing + body), frac * (0.6 * wing + 0.35 * body))
    dense.vertices.foreach_set('co', co.ravel())
    dense.polygons.foreach_set('use_smooth', [True] * len(dense.polygons))
    dense.update()

    # wing beat as a travelling wave: z = A r^1.6 sin(wt - PHI r)  ->  two keys (sin / cos parts)
    obj.shape_key_add(name='Basis')
    r = np.clip(np.abs(co[:, 0]) / 2.0, 0, 1)
    A, PHI = 0.62, 1.5
    amp = A * r ** 1.6
    def key(name, dz):
        k = obj.shape_key_add(name=name); k.slider_min = -1.0; k.slider_max = 1.0
        c = co.copy(); c[:, 2] += dz
        c[:, 0] *= (1 - 0.06 * r ** 2)
        k.data.foreach_set('co', c.ravel()); return k
    k_s = key('BeatSin', amp * np.cos(PHI * r))
    k_c = key('BeatCos', -amp * np.sin(PHI * r))
    # real tail: a tapered round whip along the body axis, with its own travelling wave
    N, SEG, L, Y0, CX = 70, 10, 1.35, -0.34, 0.004
    tv, tf, ts = [], [], []
    for i in range(N):
        sfrac = i / (N - 1)
        rad = 0.0035 + 0.034 * (1 - sfrac) ** 1.7
        for j in range(SEG):
            ang = 2 * math.pi * j / SEG
            tv.append((CX + rad * math.cos(ang), Y0 - sfrac * L, 0.7 * rad * math.sin(ang)))
            ts.append(sfrac)
    for i in range(N - 1):
        for j in range(SEG):
            a0 = i * SEG + j; a1 = i * SEG + (j + 1) % SEG
            tf.append((a0, a1, a1 + SEG, a0 + SEG))
    tv.append((CX, Y0 - L - 0.004, 0.0)); ts.append(1.0)
    tip = len(tv) - 1
    for j in range(SEG):
        tf.append(((N - 1) * SEG + j, (N - 1) * SEG + (j + 1) % SEG, tip))
    tmesh = bpy.data.meshes.new('MantaTail'); tmesh.from_pydata(tv, [], tf); tmesh.update()
    tmesh.polygons.foreach_set('use_smooth', [True] * len(tmesh.polygons))
    tail = bpy.data.objects.new('MantaTail', tmesh)
    scene.collection.objects.link(tail); tail.parent = obj
    tco = np.array(tv); tsa = np.array(ts)
    tail.shape_key_add(name='Basis')
    def tkey(name, dx, dz=None):
        k = tail.shape_key_add(name=name); k.slider_min = -1.0; k.slider_max = 1.0
        c = tco.copy(); c[:, 0] += dx
        if dz is not None:
            c[:, 2] += dz
        k.data.foreach_set('co', c.ravel()); return k
    TA, TK = 0.13 * tsa ** 1.6, 2.4
    t_s = tkey('WaveSin', TA * np.cos(TK * tsa))
    t_c = tkey('WaveCos', -TA * np.sin(TK * tsa))
    t_bend = tkey('Bend', 0.55 * tsa ** 2)                 # trails behind in turns
    t_lift = tkey('Lift', 0 * tsa, 0.22 * tsa ** 1.8)      # lags the body's rise and fall

    scene.frame_start = 1; scene.frame_end = FRAMES
    scene.render.fps = 25
    # camera sits below and looks straight up: screen x = world x, screen y = -world y
    P = [(9.6, -3.0), (2.5, -3.6), (-2.5, 0.6), (-9.8, 2.9)]          # screen-space path
    def pose(f):
        t = (f - 1) / (FRAMES - 1)
        sx, sy = bez(t, P); ax, ay = bez(min(t + 0.004, 1.0), P); bx, by = bez(max(t - 0.004, 0.0), P)
        wx, wy = sx, -sy
        yaw = math.atan2(-(ay - by), ax - bx) - math.pi / 2
        return wx, wy, yaw
    prev_yaw = None
    for f in range(1, FRAMES + 1, 3):
        ph = 2 * math.pi * (f - 1) / BEAT
        k_s.value = math.sin(ph); k_s.keyframe_insert('value', frame=f)
        k_c.value = math.cos(ph); k_c.keyframe_insert('value', frame=f)
        wx, wy, yaw = pose(f)
        if prev_yaw is not None:                      # keep yaw continuous
            while yaw - prev_yaw > math.pi: yaw -= 2 * math.pi
            while yaw - prev_yaw < -math.pi: yaw += 2 * math.pi
        _, _, yaw2 = pose(min(f + 12, FRAMES))
        while yaw2 - yaw > math.pi: yaw2 -= 2 * math.pi
        while yaw2 - yaw < -math.pi: yaw2 += 2 * math.pi
        roll = max(-0.35, min(0.35, (yaw2 - yaw) * 2.2))   # bank into the turn
        bob = 0.10 * math.sin(ph - 1.9)                    # body rises on the down-stroke
        pitch = 0.06 * math.sin(ph - 0.9)
        obj.location = (wx, wy, bob)
        obj.rotation_mode = 'XYZ'
        obj.rotation_euler = (pitch, roll, yaw)
        obj.keyframe_insert('location', frame=f); obj.keyframe_insert('rotation_euler', frame=f)
        tp = ph * 0.5 - 0.7
        t_s.value = math.sin(tp); t_s.keyframe_insert('value', frame=f)
        t_c.value = math.cos(tp); t_c.keyframe_insert('value', frame=f)
        t_bend.value = max(-1.0, min(1.0, -(yaw2 - yaw) * 2.5)); t_bend.keyframe_insert('value', frame=f)
        t_lift.value = math.sin(ph - 1.9 - 1.2); t_lift.keyframe_insert('value', frame=f)
        prev_yaw = yaw

    mat = bpy.data.materials.get('MantaSkin')
    if mat:
        bpy.data.materials.remove(mat)
    mat = bpy.data.materials.new('MantaSkin'); mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(nd for nd in nt.nodes if nd.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    mth = nt.nodes.new('ShaderNodeMath'); mth.operation = 'MULTIPLY_ADD'
    mth.inputs[1].default_value = 0.5; mth.inputs[2].default_value = 0.5
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.42; ramp.color_ramp.elements[0].color = (0.70, 0.78, 0.80, 1)
    ramp.color_ramp.elements[1].position = 0.56; ramp.color_ramp.elements[1].color = (0.045, 0.07, 0.09, 1)
    nt.links.new(tc.outputs['Normal'], sep.inputs[0]); nt.links.new(sep.outputs[2], mth.inputs[0])
    nt.links.new(mth.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.5
    dense.materials.clear(); dense.materials.append(mat)
    tmesh.materials.append(mat)

    cam = bpy.data.objects.new('MantaCam', bpy.data.cameras.new('MantaCam'))
    scene.collection.objects.link(cam)
    cam.location = (0.0, 0.0, CAM_Z); cam.rotation_euler = (math.pi, 0, 0)
    cam.data.lens = 50; cam.data.clip_end = 200; scene.camera = cam
    sun = bpy.data.objects.new('MantaSun', bpy.data.lights.new('MantaSun', 'SUN'))
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(15), math.radians(-10), 0); sun.data.energy = 4.0   # light from the surface
    world = scene.world or bpy.data.worlds.new('World'); scene.world = world
    world.use_nodes = True
    bg = next((nd for nd in world.node_tree.nodes if nd.type == 'BACKGROUND'), None)
    if bg:
        bg.inputs[0].default_value = (0.10, 0.42, 0.50, 1); bg.inputs[1].default_value = 0.35

    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try:
            scene.render.engine = eng; break
        except Exception:
            pass
    try:
        scene.eevee.taa_render_samples = 16
    except Exception:
        pass
    scene.render.film_transparent = True
    scene.render.resolution_x = 1920; scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    try:
        scene.view_settings.view_transform = 'Standard'
    except Exception:
        pass
    for f in (90, 170):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(OUT, 'stills', 'swim2_check_f%03d.png' % f)
        bpy.ops.render.render(write_still=True)
    scene.render.filepath = os.path.join(OUT, 'frames', 'swim2_up', 'manta_up_')
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'scenes', 'manta_swim2.blend'))
    return 'OK verts=%d islands_removed_verts=%d' % (n, removed)

try:
    msg = main()
except Exception:
    msg = 'ERROR\n' + traceback.format_exc()
with open(LOG, 'w') as fh:
    fh.write(msg)
print(msg)
