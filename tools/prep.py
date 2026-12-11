# Tripo 강아지 모델을 별에서 쓰는 모양으로: 얼룩 지우고 색 맞추기, 반짝이는 눈, 가볍게, 동이와 같은 뼈대
# 실행: blender -b --python prep.py -- 입력.glb 출력.glb 회전도 털색hex
import bpy, bmesh, sys, math, json
import numpy as np
from mathutils import Vector, Matrix

src, out, rot, target = sys.argv[sys.argv.index('--') + 1:]
H = 2.1  # 동이 모델 키 (별에서 0.3배)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1: bpy.ops.object.join()
dog = bpy.context.view_layer.objects.active
dog.name = 'Dog'
for o in list(bpy.context.scene.objects):
    if o is not dog and o.type != 'MESH': bpy.data.objects.remove(o)
dog.parent = None
dog.rotation_mode = 'XYZ'  # glTF로 들어오면 쿼터니언이라 오일러 값이 안 먹는다
dog.rotation_euler = (0, 0, math.radians(float(rot)))  # 머리가 -Y 쪽 (동이와 같게)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# 크기·자리: 발이 z=0, 가운데가 원점, 키 H
co = np.empty(len(dog.data.vertices) * 3); dog.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
mn, mx = co.min(0), co.max(0)
s = H / (mx[2] - mn[2])
co = (co - [(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]]) * s
dog.data.vertices.foreach_set('co', co.ravel()); dog.data.update()
mn, mx = co.min(0), co.max(0)

# ── 텍스처: 회색·파란 얼룩을 털색으로, 털색을 원본 그림 쪽으로 ──
mat = dog.data.materials[0]
nodes = mat.node_tree.nodes
bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
img = bsdf.inputs['Base Color'].links[0].from_node.image
w, h = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
rgb = px[..., :3]
lum = rgb @ np.array([0.3, 0.59, 0.11], dtype=np.float32)
lum0 = lum.copy()  # 눈·코 찾기는 고치기 전 색으로
fur = np.median(rgb[(rgb[..., 0] - rgb[..., 2] > 0.1) & (lum > 0.4)], axis=0)
# 털은 빨강이 파랑보다 꽤 크다. 그 차이가 털의 절반도 안 되면 얼룩으로 보고 털색으로 덮는다
blot = np.clip(1 - (rgb[..., 0] - rgb[..., 2]) / (0.62 * (fur[0] - fur[2])), 0, 1) * (lum > 0.3)
rgb = rgb * (1 - blot[..., None]) + fur * blot[..., None]
want = np.array([int(target[i:i + 2], 16) / 255 for i in (0, 2, 4)], dtype=np.float32)
lum = rgb @ np.array([0.3, 0.59, 0.11], dtype=np.float32)
k = np.clip((lum - 0.15) / 0.25, 0, 1)[..., None]  # 눈·코처럼 어두운 곳은 그대로
rgb = np.clip(rgb * (1 - k) + rgb * (want / fur) * k, 0, 1)
px[..., :3] = rgb
img.pixels.foreach_set(px.ravel())
img.update()
print('fur', fur, '->', want, 'blot px', int((blot > 0.5).sum()))

# 거칠기·금속 맵은 빼고 고정값 (별의 다른 모델과 같게)
for name in ('Roughness', 'Metallic'):
    for l in list(bsdf.inputs[name].links): mat.node_tree.links.remove(l)
bsdf.inputs['Roughness'].default_value = 0.85
bsdf.inputs['Metallic'].default_value = 0.0
mat.name = 'Dog'

# ── 눈·코 찾기: 텍스처에서 어두운 점이 칠해진 정점 ──
me = dog.data
uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
lv = np.empty(len(me.loops), dtype=np.int64); me.loops.foreach_get('vertex_index', lv)
ix = np.clip((uv[:, 0] % 1) * w, 0, w - 1).astype(int); iy = np.clip((uv[:, 1] % 1) * h, 0, h - 1).astype(int)
dark_loop = lum0[iy, ix] < 0.28
dark = np.zeros(len(me.vertices), bool); dark[lv[dark_loop]] = True
front = co[:, 1] < mn[1] + (mx[1] - mn[1]) * 0.45
upper = co[:, 2] > H * 0.5
pts = co[dark & front & upper]
# k-means 3개 (눈 둘 + 코)
cent = pts[np.argsort(pts[:, 1])[[0, len(pts) // 2, -1]]].copy()
for _ in range(30):
    lab = np.argmin(((pts[:, None] - cent[None]) ** 2).sum(-1), 1)
    cent = np.array([pts[lab == i].mean(0) if (lab == i).any() else cent[i] for i in range(3)])
size = [int((lab == i).sum()) for i in range(3)]
nose_i = int(np.argmin(cent[:, 2]))  # 셋 중 가장 낮은 게 코 (고개를 돌리고 있어도 맞다)
eyes_i = sorted([i for i in range(3) if i != nose_i], key=lambda i: cent[i][0])  # eye0 = x가 작은 쪽 (동이와 같게)
eyes = [cent[i] for i in eyes_i]
eye_pts = [pts[lab == i] for i in eyes_i]
eye_r = [np.percentile(np.linalg.norm(pts[lab == i] - cent[i], axis=1), 90) for i in eyes_i]
nose = cent[nose_i]
print('dark pts', len(pts), 'clusters', size, 'nose', nose, 'eyes', eyes, 'eye r', eye_r)

# 가볍게
mod = dog.modifiers.new('dec', 'DECIMATE')
mod.ratio = 40000 / len(dog.data.polygons)
bpy.ops.object.modifier_apply(modifier='dec')

co = np.empty(len(dog.data.vertices) * 3); dog.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
me = dog.data
# 눈알: 까맣고 반짝이는 공 + 하얀 빛 점. 얼굴 표면 바깥으로 살짝 나오게
def material(name, color, rough, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*color, 1)
        b.inputs['Emission Strength'].default_value = emit
    return m
eye_mat, shine_mat = material('Eye', (0.02, 0.012, 0.01), 0.12), material('Shine', (1, 1, 1), 0.5, 1.0)
from mathutils.kdtree import KDTree
kd = KDTree(len(co))
for i, c in enumerate(co): kd.insert(Vector(c), i)
kd.balance()
me.calc_normals_split() if hasattr(me, 'calc_normals_split') else None
nrm = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', nrm); nrm = nrm.reshape(-1, 3)
eye_objs = []
r = max(float(np.mean(eye_r)) * 1.25, H * 0.03)  # 두 눈은 같은 크기
for n_, e in enumerate(eyes):
    near = [i for _, i, _ in kd.find_n(Vector(e), 30)]
    out_dir = Vector(nrm[near].mean(0)).normalized()
    # 그려진 눈의 가장 바깥 면을 기준으로 같은 깊이만큼 묻는다 (한쪽만 파묻히거나 튀어나오지 않게)
    surf = max(float(Vector(q).dot(out_dir)) for q in eye_pts[n_])
    centre = Vector(e) + out_dir * (surf - float(Vector(e).dot(out_dir)) - r * 0.45)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=r, location=centre)
    ball = bpy.context.active_object; ball.name = f'eye{n_}'; ball.data.materials.append(eye_mat)
    ball.scale = (1, 1, 1.12)  # 살짝 세로로 긴 눈
    shine_at = centre + out_dir * r * 0.82 + Vector((0, 0, r * 0.38))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=r * 0.22, location=shine_at)
    sh = bpy.context.active_object; sh.data.materials.append(shine_mat)
    eye_objs.append((ball, sh, centre))

# ── 뼈대: 동이 모델과 같은 이름·방향(모두 위로 선 뼈) ──
low = co[co[:, 2] < H * 0.15]
lc = np.array([[a, b] for a in (low[:, 0].min(), low[:, 0].max()) for b in (low[:, 1].min(), low[:, 1].max())], float)
for _ in range(30):
    ll = np.argmin(((low[:, None, :2] - lc[None]) ** 2).sum(-1), 1)
    lc = np.array([low[ll == i, :2].mean(0) for i in range(4)])
# 동이 순서: leg0 앞왼, leg1 앞오른, leg2 뒤왼, leg3 뒤오른 (앞 = -Y, 왼 = -X)
fr = sorted(lc, key=lambda p: p[1]); legs = sorted(fr[:2], key=lambda p: p[0]) + sorted(fr[2:], key=lambda p: p[0])
leg_top = H * 0.42
eyes_mid = (eyes[0] + eyes[1]) / 2
front_y = (legs[0][1] + legs[1][1]) / 2
neck = np.array([0, front_y, eyes_mid[2] - H * 0.2])
tail_base = np.array([0, mx[1] - (mx[1] - mn[1]) * 0.12, H * 0.62])
print('legs', legs, 'neck', neck, 'tail', tail_base)

arm = bpy.data.armatures.new('Rig'); rig = bpy.data.objects.new('Rig', arm)
bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
L = H * 0.22
def bone(name, at, parent=None):
    b = arm.edit_bones.new(name); b.head = Vector(at); b.tail = Vector(at) + Vector((0, 0, L)); b.roll = 0
    if parent: b.parent = arm.edit_bones[parent]
body_at = (0, (mn[1] + mx[1]) / 2, H * 0.36)
bone('body', body_at)
bone('head', neck, 'body')
bone('eye0', eye_objs[0][2], 'head'); bone('eye1', eye_objs[1][2], 'head')
bone('hat', (eyes_mid[0], eyes_mid[1] + H * 0.05, eyes_mid[2] + H * 0.18), 'head')
for i, p in enumerate(legs): bone(f'leg{i}', (p[0], p[1], leg_top), 'body')
bone('tail', tail_base, 'body')
bpy.ops.object.mode_set(mode='OBJECT')

# ── 무게: 머리·다리·꼬리 영역은 부드럽게 경계, 나머지는 몸 ──
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
nvec = eyes_mid - neck; nvec /= np.linalg.norm(nvec)
w_head = sstep(-H * 0.02, H * 0.07, (co - neck) @ nvec)
w_leg = sstep(leg_top + H * 0.04, leg_top - H * 0.1, co[:, 2]) * (1 - w_head)
leg_d = np.sqrt(((co[:, None, :2] - np.array(legs)[None]) ** 2).sum(-1))
leg_of = np.argmin(leg_d, 1)
leg_r = np.percentile(np.sqrt(((low[:, None, :2] - np.array(legs)[None]) ** 2).sum(-1)).min(1), 90)  # 다리 굵기
w_leg *= sstep(leg_r * 2.1, leg_r * 1.3, leg_d.min(1))  # 다리 기둥 근처만. 다리 사이 배는 몸에 남긴다
w_tail = sstep(tail_base[1] - H * 0.03, tail_base[1] + H * 0.06, co[:, 1]) * sstep(tail_base[2] - H * 0.08, tail_base[2] + H * 0.02, co[:, 2]) * (1 - w_head)
w_body = np.clip(1 - w_head - w_leg - w_tail, 0, 1)
groups = {n: dog.vertex_groups.new(name=n) for n in ['body', 'head', 'eye0', 'eye1', 'hat', 'leg0', 'leg1', 'leg2', 'leg3', 'tail']}
for i in range(len(co)):
    for n, wv in (('body', w_body[i]), ('head', w_head[i]), ('tail', w_tail[i]), (f'leg{leg_of[i]}', w_leg[i])):
        if wv > 0.001: groups[n].add([i], float(wv), 'REPLACE')
# 눈알은 눈 뼈에 (깜빡일 때 위아래로 납작), 빛 점도 같이
for n_, (ball, sh, _) in enumerate(eye_objs):
    for o in (ball, sh):
        g = o.vertex_groups.new(name=f'eye{n_}'); g.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
bpy.ops.object.select_all(action='DESELECT')
for ball, sh, _ in eye_objs: ball.select_set(True); sh.select_set(True)
dog.select_set(True); bpy.context.view_layer.objects.active = dog
bpy.ops.object.join()
dog.parent = rig
am = dog.modifiers.new('Rig', 'ARMATURE'); am.object = rig

# 텍스처는 1024로
for im in bpy.data.images:
    if im.size[0] > 1024: im.scale(1024, 1024)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=88, export_apply=False, export_animations=False)
bpy.ops.wm.save_as_mainfile(filepath=out.replace('.glb', '.blend'))
print('saved', out)
