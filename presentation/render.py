"""Cycles replay of the first avoidance manoeuvre. Requires presentation.export."""

import json
import math
import os
import random
from math import pi

import bpy as b
import numpy as np
from mathutils import Matrix, Vector

b.ops.wm.read_factory_settings(use_empty=True)
s = b.context.scene
s.render.engine = "CYCLES"
pref = b.context.preferences.addons["cycles"].preferences
pref.compute_device_type = "OPTIX"
pref.get_devices()
for dev in pref.devices:
    dev.use = dev.type == "OPTIX"
s.cycles.device = "GPU"
s.cycles.samples = int(os.getenv("SPP", "6"))
s.cycles.max_bounces = 4
s.cycles.use_denoising = True
s.cycles.denoiser = "OPTIX"
s.cycles.use_light_tree = False
s.render.resolution_x = int(os.getenv("WIDTH", "960"))
s.render.resolution_y = s.render.resolution_x * 9 // 16
s.render.fps = 25
s.render.use_persistent_data = True
s.view_settings.look = "AgX - Medium High Contrast"
s.world = b.data.worlds.new("Sky")
s.world.color = (0.24, 0.32, 0.45)
random.seed(3)


def mat(name, c, r=0.4, m=0, e=0):
    a = b.data.materials.new(name)
    a.use_nodes = True
    p = a.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*c, 1)
    p.inputs["Roughness"].default_value = r
    p.inputs["Metallic"].default_value = m
    if e:
        p.inputs["Emission Color"].default_value = (*c, 1)
        p.inputs["Emission Strength"].default_value = e
    return a


def obj(name, mesh, loc):
    o = b.data.objects.new(name, mesh)
    s.collection.objects.link(o)
    o.location = loc
    return o


def mesh(name, v, f, ma):
    a = b.data.meshes.new(name)
    a.from_pydata(v, [], f)
    a.update()
    a.materials.append(ma)
    return a


def cube(loc, d, ma, bev=0):
    x, y, z = [i / 2 for i in d]
    v = [
        (a * x, c * y, h * z)
        for h in [-1, 1]
        for a, c in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ]
    o = obj(
        ma.name,
        mesh(
            "Box",
            v,
            [
                (3, 2, 1, 0),
                (4, 5, 6, 7),
                (0, 1, 5, 4),
                (1, 2, 6, 5),
                (2, 3, 7, 6),
                (3, 0, 4, 7),
            ],
            ma,
        ),
        loc,
    )
    if bev:
        mod = o.modifiers.new("Edge", "BEVEL")
        mod.width = bev
        mod.segments = 3
    return o


def line(points, ma, r):
    a = b.data.curves.new("Cord", "CURVE")
    a.dimensions = "3D"
    a.bevel_depth = r
    a.bevel_resolution = 2
    sp = a.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for pt, p in zip(sp.points, points):
        pt.co = (*p, 1)
    a.materials.append(ma)
    return obj("Line", a, (0, 0, 0))


white = mat("Enamel", (0.87, 0.86, 0.79), 0.28)
navy = mat("Padding", (0.015, 0.048, 0.095))
teal = mat("Teal", (0.008, 0.225, 0.245), 0.28)
dark = mat("Graphite", (0.012, 0.017, 0.024))
red = mat("Vermilion", (0.87, 0.063, 0.012))
light = mat("Glass", (0.72, 0.86, 1), 0.2, 0, 5)
cord = mat("Braid", (0.54, 0.55, 0.49))
wood = []
for i in range(10):
    a = mat("Maple", (0.53, 0.29, 0.12), 0.245)
    t = a.node_tree
    p = t.nodes["Principled BSDF"]
    p.inputs["Coat Weight"].default_value = 0.32
    co = t.nodes.new("ShaderNodeTexCoord")
    mul = t.nodes.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = (4, 145, 3)
    noise = t.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1
    noise.inputs["Detail"].default_value = 4
    ramp = t.nodes.new("ShaderNodeValToRGB")
    k = random.uniform(0.78, 1.08)
    for el, col in zip(
        ramp.color_ramp.elements, [(0.29, 0.116, 0.039), (0.87, 0.59, 0.31)]
    ):
        el.color = (*(k * c for c in col), 1)
    for u, v in [
        (co.outputs["Object"], mul.inputs[0]),
        (mul.outputs[0], noise.inputs[0]),
        (noise.outputs[0], ramp.inputs[0]),
        (ramp.outputs[0], p.inputs[0]),
    ]:
        t.links.new(u, v)
    wood.append(a)
cube((0, 0, -0.024), (10, 9, 0.02), dark)
for j in range(-38, 39):
    for i in range(-3, 4):
        cube(
            (i * 1.25 + j % 3 * 0.415, j * 0.105, -0.008),
            (1.2495, 0.1047, 0.016),
            random.choice(wood),
            0.00025,
        )


def area(loc, target, power, size, color):
    a = b.data.lights.new("Softbox", "AREA")
    a.energy = power
    a.shape = "DISK"
    a.size = size
    a.color = color
    o = obj("Light", a, loc)
    o.rotation_euler = (
        (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    )


area((0.55, -1.15, 1.7), (0, 0, 0), 55, 1.45, (1, 0.91, 0.8))
area((-1.55, 0.65, 1.65), (0, 0, 0), 110, 1.3, (0.76, 0.86, 1))
area((1, 1.8, 2.4), (0, 0, 0), 65, 1.8, (1, 0.94, 0.87))
data = np.load(os.getenv("VISUAL", "build/visual.npz"))
frames = data["frames"]
parts = []
for i, name in enumerate(data["names"]):
    c = data["colors"][i, :3] ** 2.2
    if "lens" in name:
        c = (0.006, 0.012, 0.02)
    ma = mat(
        str(name),
        c,
        0.17 if "lens" in name else 0.34,
        0.65 if "bearing" in name else 0.05,
    )
    o = obj(
        str(name),
        mesh(str(name), data[f"v{i}"].tolist(), data[f"f{i}"].tolist(), ma),
        (0, 0, 0),
    )
    parts.append(o)
cam = obj("Courtside", b.data.cameras.new("Courtside"), (0, 0, 0))
s.camera = cam
cam.data.clip_start = 0.01
cam.data.lens = 53
cam.data.dof.use_dof = True
cam.data.dof.aperture_fstop = 5.6

report = json.load(open(os.getenv("REPLAY", "evidence/local-replay.json")))
for j in range(4):
    y = 1.74 + 0.28 * j
    cube((2, y, 0.075 * (j + 1)), (6.4, 0.28, 0.15 * (j + 1)), navy, 0.006)
    for i in range(19):
        x = -0.88 + 0.32 * i
        c = red if i % 7 == 3 else teal
        cube((x, y, 0.15 * (j + 1) + 0.018), (0.284, 0.232, 0.036), c, 0.013)
        cube((x, y + 0.105, 0.15 * (j + 1) + 0.109), (0.284, 0.028, 0.20), c, 0.013)
cube((2, 3, 1.6), (7.6, 0.1, 3.2), navy)
for i in range(15):
    cube((-1.32 + 0.47 * i, 2.92, 1.72), (0.436, 0.04, 1.38), light)
for x, y in data["posts"]:
    for z, r, h, c in [
        (0.18, 0.105, 0.36, red),
        (0.027, 0.106, 0.022, navy),
        (0.255, 0.106, 0.022, white),
        (0.305, 0.106, 0.022, white),
        (0.362, 0.099, 0.008, navy),
    ]:
        b.ops.mesh.primitive_cylinder_add(
            vertices=64, location=(x, y, z), radius=r, depth=h
        )
        o = b.context.object
        o.data.materials.append(c)
        mod = o.modifiers.new("Rim", "BEVEL")
        mod.width = 0.003
        mod.segments = 3
for y in [-1.4, 1.4]:
    cube((2, y, 0.0001), (6, 0.017, 0.0002), white)
line(
    [
        (2 + 0.695 * math.cos(t), 0.695 * math.sin(t), 0)
        for t in np.linspace(0, 2 * pi, 160)
    ],
    white,
    0.005,
)
glow = mat("Selected", (0.005, 0.94, 0.46), 0.3, 0, 1.6)
alt = mat("Alternate", (0.025, 0.25, 0.94), 0.3, 0, 0.7)
veto = mat("Rejected", (1, 0.026, 0.008), 0.3, 0, 1.1)
curves = [line([(0, 0, 0.01)] * 20, alt, 0.003) for _ in range(7)]
cam.data.lens = 48
for idx in range(int(os.getenv("START", "100")), int(os.getenv("END", "400")), 4):
    f = frames[idx]
    for o, p, m in zip(
        parts,
        f[3 : 3 + 3 * len(parts)].reshape(-1, 3),
        f[3 + 3 * len(parts) :].reshape(-1, 3, 3),
    ):
        o.matrix_world = Matrix.Translation(p) @ Matrix(m).to_4x4()
    dec = report["decisions"][idx // 10]
    for j, curve in enumerate(curves):
        chosen = j == dec["selected"]
        curve.data.materials[0] = (
            glow if chosen else veto if dec["gap"][j] < 0.035 else alt
        )
        curve.data.bevel_depth = 0.006 if chosen else 0.002
        for pt, xy in zip(curve.data.splines[0].points, dec["paths"][j]):
            pt.co = (*xy, 0.013 if chosen else 0.007, 1)
    center = Vector(frames[idx - 6 : idx + 7, :3].mean(0))
    target = center + Vector((0.12, 0, -0.013))
    cam.location = center + Vector((-0.5, -0.88, 0.43))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = (cam.location - center).length
    s.render.filepath = os.path.abspath(
        os.path.join(os.getenv("FRAMES", "build/frames"), f"{idx:04d}.png")
    )
    b.ops.render.render(write_still=True)
