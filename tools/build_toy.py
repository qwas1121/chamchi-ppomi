# 3D 파일 없이 공·타원 도형으로 빚는 인형 같은 강아지 (prep.py 로 만든 모델과 같은 뼈대 이름)
# 실행: blender -b --python build_toy.py -- chamchi|ppomi 출력.glb
import bpy, sys, math, random
from mathutils import Vector, Euler

kind, out = sys.argv[sys.argv.index('--') + 1:]
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)

def lin(hexs):  # 화면 색(sRGB) → Blender 색(linear)
    c = [int(hexs[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
def material(name, hexs, rough=0.85, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(hexs), 1)
    b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*lin(hexs), 1)
        b.inputs['Emission Strength'].default_value = emit
    return m

FUR = material('Dog', '#f7f2ea' if kind == 'chamchi' else '#d9995f')
PALE = material('Dog pale', '#fbf8f3' if kind == 'chamchi' else '#e3ab78')  # 주둥이·발은 살짝 밝게
PINK = material('Dog pink', '#f1b8ae')
NOSE = material('Nose', '#5b3b32', 0.35)
EYE = material('Eye', '#0b0807', 0.12)
SHINE = material('Shine', '#ffffff', 0.5, 1.0)

parts = []  # (object, 뼈 이름)
def ball(bone, at, size, mat, rot=(0, 0, 0), ico=False):
    if ico: bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=at)
    else: bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=1, location=at)
    o = bpy.context.active_object
    o.scale = (size, size, size) if isinstance(size, (int, float)) else size
    o.rotation_euler = Euler(rot)
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    parts.append((o, bone))
    return o
# 곱슬: 타원 겉면에 작은 공을 고르게 올린다. keep(dir) 가 False 인 쪽(얼굴 앞 등)은 비운다
def curls(bone, at, size, n, r, keep=lambda d: True):
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n; a = i * 2.39996; q = math.sqrt(1 - z * z)
        d = Vector((math.cos(a) * q, math.sin(a) * q, z))
        if not keep(d): continue
        p = Vector(at) + Vector((d.x * size[0], d.y * size[1], d.z * size[2])) * 0.9
        ball(bone, p, r * random.uniform(0.85, 1.2), FUR, ico=True)

poodle = kind == 'ppomi'
LEGS = [(-0.21, -0.24), (0.21, -0.24), (-0.21, 0.55), (0.21, 0.55)]  # 앞왼, 앞오른, 뒤왼, 뒤오른 (앞 = -Y)
HEAD = (0, -0.5, 1.56)

# 몸
ball('body', (0, 0.2, 0.86), (0.4, 0.6, 0.38), FUR)
ball('body', (0, -0.3, 0.96), (0.36, 0.32, 0.37), FUR)  # 가슴
for i, (x, y) in enumerate(LEGS):
    ball(f'leg{i}', (x, y, 0.42), (0.15, 0.16, 0.36), FUR)
    ball(f'leg{i}', (x, y - 0.05, 0.1), (0.15, 0.19, 0.1), PALE)  # 발
# 머리
ball('head', HEAD, (0.5, 0.47, 0.46), FUR)
ball('head', (0, -0.9, 1.43), (0.2, 0.2, 0.16), PALE)  # 주둥이
ball('head', (0, -1.07, 1.48), (0.075, 0.06, 0.055), NOSE)
for n, s in enumerate((-1, 1)):
    ball(f'eye{n}', (s * 0.2, -0.9, 1.63), (0.088, 0.088, 0.1), EYE)
    ball(f'eye{n}', (s * 0.2 + 0.03, -0.975, 1.675), 0.026, SHINE)

if poodle:
    face = lambda d: not (d.y < -0.45 and d.z < 0.45)  # 얼굴 앞은 매끈하게 둔다
    curls('head', HEAD, (0.5, 0.47, 0.46), 70, 0.13, face)
    curls('head', (0, -0.46, 1.96), (0.26, 0.26, 0.2), 14, 0.13)  # 정수리 퐁퐁
    for s in (-1, 1):  # 길게 늘어진 곱슬 귀
        ball('head', (s * 0.56, -0.42, 1.36), (0.17, 0.2, 0.36), FUR)
        curls('head', (s * 0.56, -0.42, 1.36), (0.17, 0.2, 0.36), 26, 0.115)
    curls('body', (0, 0.2, 0.86), (0.4, 0.6, 0.38), 70, 0.135)
    curls('body', (0, -0.3, 0.96), (0.36, 0.32, 0.37), 30, 0.13)
    for i, (x, y) in enumerate(LEGS): curls(f'leg{i}', (x, y, 0.42), (0.135, 0.145, 0.33), 18, 0.085, lambda d: d.z > -0.75)
    ball('tail', (0, 0.84, 1.16), 0.15, FUR)  # 동그란 꼬리
    curls('tail', (0, 0.84, 1.16), (0.15, 0.15, 0.15), 12, 0.085)
    TAIL = (0, 0.74, 1.08)
else:
    for s in (-1, 1):
        ball('head', (s * 0.33, -0.66, 1.37), (0.2, 0.19, 0.17), FUR)  # 볼털
        ball('head', (s * 0.62, -0.44, 1.6), (0.27, 0.085, 0.17), FUR, (0, s * 0.45, 0))  # 옆으로 팔랑이는 귀
        ball('head', (s * 0.64, -0.5, 1.58), (0.15, 0.04, 0.085), PINK, (0, s * 0.45, 0))
    for x, y, z, tilt in [(-0.12, -0.74, 2.0, -0.5), (0.02, -0.78, 2.04, 0), (0.15, -0.72, 2.0, 0.5), (-0.03, -0.56, 2.06, 0.1)]:
        ball('head', (x, y, z), (0.07, 0.09, 0.16), FUR, (0.5, tilt, 0))  # 삐죽 선 머리털
    for x, z in [(-0.17, 0.86), (0, 0.78), (0.17, 0.86)]:
        ball('body', (x, -0.52, z), (0.1, 0.09, 0.19), FUR, (-0.35, 0, 0))  # 가슴털
    for i in range(6):  # 위로 말려 올라간 복슬 꼬리
        a = i / 5 * 2.0
        ball('tail', (0, 0.76 + math.sin(a) * 0.3 - (1 - math.cos(a)) * 0.05, 1.05 + (1 - math.cos(a)) * 0.34), 0.175 - i * 0.014, FUR)
    TAIL = (0, 0.72, 1.02)

# 한 덩어리로: 조각마다 자기 뼈에 통째로 붙는다
for o, bone in parts:
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.vertex_groups.new(name=bone).add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
bpy.ops.object.select_all(action='DESELECT')
for o, _ in parts: o.select_set(True)
dog = parts[0][0]; bpy.context.view_layer.objects.active = dog
bpy.ops.object.join(); dog.name = 'Dog'

arm = bpy.data.armatures.new('Rig'); rig = bpy.data.objects.new('Rig', arm)
bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
def bone(name, at, parent=None):
    b = arm.edit_bones.new(name); b.head = Vector(at); b.tail = Vector(at) + Vector((0, 0, 0.46)); b.roll = 0
    if parent: b.parent = arm.edit_bones[parent]
bone('body', (0, 0.15, 0.76))
bone('head', (0, -0.32, 1.2), 'body')
bone('eye0', (-0.2, -0.9, 1.63), 'head'); bone('eye1', (0.2, -0.9, 1.63), 'head')
bone('hat', (0, -0.5, 2.0), 'head')
for i, (x, y) in enumerate(LEGS): bone(f'leg{i}', (x, y, 0.66), 'body')
bone('tail', TAIL, 'body')
bpy.ops.object.mode_set(mode='OBJECT')
dog.parent = rig
dog.modifiers.new('Rig', 'ARMATURE').object = rig
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_animations=False)
print('saved', out, 'tris', sum(len(p.vertices) - 2 for p in dog.data.polygons))
