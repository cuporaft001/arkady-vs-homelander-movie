#!/usr/bin/env python3
"""Build exportable skeletons and rigid skin weights for the generated GLB characters.

This is a first animation-ready rig for the current modular procedural meshes.
Each mesh piece is weighted 100% to a semantic bone, so the skeleton animates
body parts cleanly without pretending the blockout geometry has smooth skin
deformation. Facial jaw and brows have independent controls. Replace with
production topology/skin weights during the final character-art pass.
Run after generate_characters.py with Blender 4.x.
"""
import bpy
import os
import sys
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "Exports")
NAMES = {
    "Arkady_Parovozov_v01.glb": ["ARKADY"],
    "Homelander_v01.glb": ["HOMELANDER"],
    "Denis_Orlov_v01.glb": ["DENIS"],
    "Arkady_Homelander_Denis_v01.glb": ["ARKADY", "HOMELANDER", "DENIS"],
}


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def world_bounds(obj):
    pts = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return pts


def center_x(objects):
    xs = [p.x for obj in objects for p in world_bounds(obj)]
    if not xs:
        raise RuntimeError("Cannot calculate character bounds")
    return (min(xs) + max(xs)) * 0.5


def side_for(obj, cx):
    pts = world_bounds(obj)
    x = sum(p.x for p in pts) / len(pts)
    return "L" if x < cx else "R"


def bone_for(obj, cx):
    n = obj.name.lower()
    side = side_for(obj, cx)
    if "cape" in n:
        return "cape"
    if "brow" in n or "eyebrow" in n:
        return "brow." + side
    if "jaw" in n or "mouth" in n or "smile" in n:
        return "jaw"
    if any(k in n for k in ("head", "eye", "pupil", "nose", "ear", "curl", "hair", "cheek")):
        return "head"
    if "neck" in n or "collar" in n:
        return "neck"
    if "boot" in n or "foot" in n:
        return "foot." + side
    if "shin" in n or "knee" in n:
        return "shin." + side
    if "thigh" in n:
        return "thigh." + side
    if any(k in n for k in ("finger", "thumb", "hand", "glove")):
        return "hand." + side
    if any(k in n for k in ("forearm", "elbow", "cuff")):
        return "forearm." + side
    if any(k in n for k in ("shoulder", "upper arm", "upper sleeve")):
        return "upper_arm." + side
    if "pelvis" in n or "brief" in n:
        return "pelvis"
    if any(k in n for k in ("chest", "abdomen", "torso", "belt", "buckle",
                             "badge", "locomotive", "shirt front", "pauldron",
                             "feather", "suit piping")):
        return "chest"
    if any(k in n for k in ("bag", "strap", "phone", "screen", "clasp")):
        return "pelvis"
    return "spine"


def make_armature(prefix, objects):
    cx = center_x(objects)
    arm_data = bpy.data.armatures.new(prefix + "_Skeleton")
    arm_obj = bpy.data.objects.new(prefix + "_Rig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    arm_obj.show_in_front = True

    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add(name, head, tail, parent=None):
        b = eb.new(name)
        b.head = head
        b.tail = tail
        if parent:
            b.parent = eb[parent]
        return b

    add("root", (cx, 0, 0.05), (cx, 0, 2.45))
    add("pelvis", (cx, 0, 2.35), (cx, 0, 2.95), "root")
    add("spine", (cx, 0, 2.75), (cx, 0, 3.55), "pelvis")
    add("chest", (cx, 0, 3.45), (cx, 0, 4.22), "spine")
    add("neck", (cx, 0, 4.18), (cx, 0, 4.68), "chest")
    add("head", (cx, 0, 4.58), (cx, 0, 5.42), "neck")
    add("jaw", (cx, -0.02, 4.72), (cx, -0.02, 4.91), "head")
    add("brow.L", (cx - 0.15, -0.02, 5.12), (cx - 0.15, -0.02, 5.28), "head")
    add("brow.R", (cx + 0.15, -0.02, 5.12), (cx + 0.15, -0.02, 5.28), "head")
    for s, label in ((-1, "L"), (1, "R")):
        add("upper_arm." + label, (cx + s * 0.62, 0, 4.08),
            (cx + s * 0.91, -0.02, 3.46), "chest")
        add("forearm." + label, (cx + s * 0.91, -0.02, 3.46),
            (cx + s * 0.62, -0.18, 2.98), "upper_arm." + label)
        add("hand." + label, (cx + s * 0.62, -0.18, 2.98),
            (cx + s * 0.52, -0.28, 2.72), "forearm." + label)
        add("thigh." + label, (cx + s * 0.25, 0, 2.55),
            (cx + s * 0.25, 0, 1.55), "pelvis")
        add("shin." + label, (cx + s * 0.25, 0, 1.55),
            (cx + s * 0.25, 0, 0.67), "thigh." + label)
        add("foot." + label, (cx + s * 0.25, 0, 0.67),
            (cx + s * 0.25, -0.28, 0.22), "shin." + label)
    add("cape", (cx, 0.24, 4.28), (cx, 0.34, 1.12), "chest")
    bpy.ops.object.mode_set(mode="OBJECT")

    bone_names = {b.name for b in arm_data.bones}
    for obj in objects:
        if obj.type != "MESH":
            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
            bpy.ops.object.convert(target="MESH")
            obj.select_set(False)
        if obj.type != "MESH" or not obj.data.vertices:
            continue
        target_bone = bone_for(obj, cx)
        if target_bone not in bone_names:
            target_bone = "spine"
        group = obj.vertex_groups.new(name=target_bone)
        group.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
        modifier = obj.modifiers.new("Deform | " + prefix + " skeleton", "ARMATURE")
        modifier.object = arm_obj
        world = obj.matrix_world.copy()
        obj.parent = arm_obj
        obj.matrix_world = world

    return arm_obj


def rig_file(filename, prefixes):
    source = os.path.join(OUT, filename)
    if not os.path.isfile(source):
        raise FileNotFoundError(source)
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=source)
    imported = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    rigs = []
    for prefix in prefixes:
        group = [o for o in imported if o.name.upper().startswith(prefix)]
        if not group:
            raise RuntimeError(f"No meshes found for {prefix} in {filename}")
        rigs.append(make_armature(prefix, group))

    bpy.ops.object.select_all(action="DESELECT")
    for obj in list(bpy.context.scene.objects):
        if obj.type in {"MESH", "ARMATURE"}:
            obj.select_set(True)
    bpy.context.view_layer.objects.active = rigs[0]
    bpy.ops.export_scene.gltf(
        filepath=source,
        export_format="GLB",
        use_selection=True,
        export_skins=True,
        export_animations=False,
        export_apply=False,
    )
    print(f"RIGGED_OK {filename}: meshes={len(imported)} rigs={len(rigs)}")


def main():
    for filename, prefixes in NAMES.items():
        rig_file(filename, prefixes)
    print("ALL_RIGS_EXPORTED")


if __name__ == "__main__":
    main()
