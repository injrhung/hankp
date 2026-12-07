# Builds the portfolio manta from the Figma silhouette, animates a looping swim,
# renders one transparent preview frame. Run inside Blender.
import bpy, math, os, traceback
import numpy as np

OUT = '/Users/apple/yincheP/_3d'
LOG = os.path.join(OUT, 'scripts', 'build_log.txt')
PATH = "M 214 42 C 207 33 206 20 211 8 C 213 3 217 0 220 0 C 217 11 218 22 224 29 C 230 27 240 27 246 29 C 252 22 253 11 250 0 C 253 0 257 3 259 8 C 264 20 263 33 256 42 C 271 48 284 59 300 64 C 340 73 390 53 430 39 C 448 33 462 30 470 33 C 453 45 438 62 423 80 C 394 115 366 149 332 169 C 313 180 296 186 282 182 C 270 179 262 172 256 179 C 252 185 249 194 239 199 C 240 221 242 244 246 264 C 249 279 253 292 253 306 C 249 295 245 283 242 268 C 237 244 235 221 233 200 C 222 197 217 187 214 180 C 209 172 201 179 188 182 C 174 186 157 180 138 169 C 104 149 76 115 47 80 C 32 62 17 45 0 33 C 8 30 22 33 40 39 C 80 53 130 73 170 64 C 186 59 199 48 214 42 Z"
S = 2.0 / 235.0
FRAMES = 120

def outline():
    tok = PATH.split()
    pts, i, cur = [], 0, None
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
    return np.array([((x - 235.0) * S, -(y - 150.0) * S) for x, y in pts])

def dist_to_poly(p2, poly):
    a = poly; b = np.roll(poly, -1, axis=0); ab = b - a
    L2 = (ab ** 2).sum(1); L2[L2 == 0] = 1e-12
    out = np.empty(len(p2))
    for i in range(0, len(p2), 4000):
        p = p2[i:i+4000, None, :]
        t = np.clip(((p - a) * ab).sum(2) / L2, 0, 1)
        proj = a + t[..., None] * ab
        out[i:i+4000] = np.sqrt(((p - proj) ** 2).sum(2)).min(1)
    return out

def main():
    if bpy.data.filepath and not bpy.data.filepath.startswith(OUT):
        raise RuntimeError('Another .blend is open: ' + bpy.data.filepath)
    for name in ('Cube', 'Light', 'Camera', 'Manta', 'MantaCam', 'MantaSun'):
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
    rm = obj.modifiers.new('remesh', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 0.012
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    dense = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    obj.modifiers.clear(); obj.data = dense; bpy.data.meshes.remove(mesh)
    dense.name = 'Manta'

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

    # shape keys: wing beat + tail sway
    obj.shape_key_add(name='Basis')
    r = np.clip(np.abs(co[:, 0]) / 2.0, 0, 1)
    def key(name, lift):
        k = obj.shape_key_add(name=name)
        c = co.copy()
        c[:, 2] += lift * r ** 1.7
        c[:, 0] *= (1 - 0.12 * abs(lift) / 0.55 * r ** 2)
        k.data.foreach_set('co', c.ravel()); return k
    k_up = key('Up', 0.55); k_dn = key('Down', -0.42)
    k_tail = obj.shape_key_add(name='Tail'); k_tail.slider_min = -1.0
    c = co.copy()
    tmask = (np.abs(c[:, 0]) < 0.14) & (c[:, 1] < -0.42)
    c[tmask, 0] += 0.14 * ((-0.42 - c[tmask, 1]) / 0.9) ** 2
    k_tail.data.foreach_set('co', c.ravel())

    scene.frame_start = 1; scene.frame_end = FRAMES
    scene.render.fps = 30
    for f in range(1, FRAMES + 2, 5):
        ph = 2 * math.pi * (f - 1) / FRAMES
        s = math.sin(ph)
        k_up.value = max(s, 0.0); k_up.keyframe_insert('value', frame=f)
        k_dn.value = max(-s, 0.0); k_dn.keyframe_insert('value', frame=f)
        k_tail.value = math.sin(ph - 1.1); k_tail.keyframe_insert('value', frame=f)
        obj.location = (0, 0, 0.06 * math.sin(ph - 1.6))
        obj.rotation_euler = (0.05 * math.sin(ph - 0.8), 0, 0)
        obj.keyframe_insert('location', frame=f); obj.keyframe_insert('rotation_euler', frame=f)

    # material: dark slate back, pale belly
    mat = bpy.data.materials.get('MantaSkin') or bpy.data.materials.new('MantaSkin')
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(nd for nd in nt.nodes if nd.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    mth = nt.nodes.new('ShaderNodeMath'); mth.operation = 'MULTIPLY_ADD'
    mth.inputs[1].default_value = 0.5; mth.inputs[2].default_value = 0.5
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.42; ramp.color_ramp.elements[0].color = (0.62, 0.70, 0.72, 1)
    ramp.color_ramp.elements[1].position = 0.56; ramp.color_ramp.elements[1].color = (0.045, 0.07, 0.09, 1)
    nt.links.new(tc.outputs['Normal'], sep.inputs[0]); nt.links.new(sep.outputs[2], mth.inputs[0])
    nt.links.new(mth.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.45
    dense.materials.clear(); dense.materials.append(mat)

    # camera above, tilted a little so the form reads; sun from the surface
    cam = bpy.data.objects.new('MantaCam', bpy.data.cameras.new('MantaCam'))
    scene.collection.objects.link(cam)
    cam.location = (0.0, -1.6, 7.2); cam.rotation_euler = (math.radians(12.5), 0, 0)
    cam.data.lens = 50; scene.camera = cam
    sun = bpy.data.objects.new('MantaSun', bpy.data.lights.new('MantaSun', 'SUN'))
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(20), math.radians(-25), 0); sun.data.energy = 3.0
    world = scene.world or bpy.data.worlds.new('World'); scene.world = world
    world.use_nodes = True
    bg = next((nd for nd in world.node_tree.nodes if nd.type == 'BACKGROUND'), None)
    if bg:
        bg.inputs[0].default_value = (0.35, 0.62, 0.72, 1); bg.inputs[1].default_value = 0.7

    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try:
            scene.render.engine = eng; break
        except Exception:
            pass
    scene.render.film_transparent = True
    scene.render.resolution_x = 1600; scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    try:
        scene.view_settings.view_transform = 'Standard'
    except Exception:
        pass

    scene.frame_set(20)
    scene.render.filepath = os.path.join(OUT, 'stills', 'preview_f020.png')
    bpy.ops.render.render(write_still=True)
    scene.frame_set(80)
    scene.render.filepath = os.path.join(OUT, 'stills', 'preview_f080.png')
    bpy.ops.render.render(write_still=True)
    scene.render.filepath = os.path.join(OUT, 'frames', 'v1_manta', 'manta_')
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'scenes', 'manta.blend'))
    return 'OK verts=%d engine=%s blender=%s' % (n, scene.render.engine, bpy.app.version_string)

try:
    msg = main()
except Exception:
    msg = 'ERROR\n' + traceback.format_exc()
with open(LOG, 'w') as fh:
    fh.write(msg)
print(msg)
