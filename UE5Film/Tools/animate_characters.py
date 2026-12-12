#!/usr/bin/env python3
"""Create a real character-rig animation test from the rigged GLB assets.

This script deliberately refuses proxy/blockout actors. It requires the three
named armatures exported by rig_characters.py and animates their actual bones.
Run in Blender background after generate_characters.py and rig_characters.py.
"""
import bpy
import math
import os
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
EXPORTS = os.path.join(ROOT, "Exports")
SOURCE = os.path.join(EXPORTS, "Arkady_Homelander_Denis_v01.glb")
OUT = os.path.join(EXPORTS, "AnimationTest")
os.makedirs(OUT, exist_ok=True)
FPS = 24
END = 12 * FPS
RENDER = os.environ.get("AVH_RENDER", "1") == "1"

EXPECTED = {
    "ARKADY": ("Arkady_Parovozov_AnimationTest.fbx",),
    "HOMELANDER": ("Homelander_AnimationTest.fbx",),
    "DENIS": ("Denis_Orlov_AnimationTest.fbx",),
}

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def key_object(obj, frame, location=None, rotation=None):
    if location is not None:
        obj.location = location
        obj.keyframe_insert(data_path="location", frame=frame, group="Root Motion")
    if rotation is not None:
        obj.rotation_euler = rotation
        obj.keyframe_insert(data_path="rotation_euler", frame=frame, group="Root Motion")

def key_bone(rig, name, frame, rotation):
    bone = rig.pose.bones.get(name)
    if bone is None:
        return
    bone.rotation_mode = "XYZ"
    bone.rotation_euler = rotation
    bone.keyframe_insert(data_path="rotation_euler", frame=frame, group=name)

def set_interpolation(rig):
    action = rig.animation_data.action if rig.animation_data else None
    if not action:
        return
    for fc in action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"

def create_action(rig, name):
    if rig.animation_data is None:
        rig.animation_data_create()
    action = bpy.data.actions.new(name)
    rig.animation_data.action = action
    return action

def animate_steps(rig, frames, stride=0.22, backwards=False):
    """Key a compact alternating walk/backpedal cycle on the actual leg bones."""
    direction = -1.0 if backwards else 1.0
    for index, frame in enumerate(frames):
        phase = (index % 4) * (math.pi / 2.0)
        for side, phase_offset in (("L", 0.0), ("R", math.pi)):
            swing = math.sin(phase + phase_offset) * stride * direction
            bend = max(0.0, math.sin(phase + phase_offset)) * stride * 1.15
            key_bone(rig, "thigh." + side, frame, (swing, 0.0, 0.0))
            key_bone(rig, "shin." + side, frame, (bend, 0.0, 0.0))
            key_bone(rig, "foot." + side, frame, (-bend * 0.35, 0.0, 0.0))

def animate_arkady(rig):
    create_action(rig, "ARKADY_FlyIn_Brake_Land")
    # Starts outside the frame, arrives quickly, brakes, then settles into a
    # confident protective stance between the witness and Homelander.
    for f, loc, rot in [
        (1,   (-1.15, 0.0, 0.15), (0.0, math.radians(-8), math.radians(-8))),
        (48,  (-0.65, 0.0, 1.05), (0.0, math.radians(-3), math.radians(-3))),
        (96,  ( 0.05, 0.0, 0.62), (0.0, math.radians( 2), 0.0)),
        (132, ( 0.18, 0.0, 0.08), (0.0, 0.0, 0.0)),
        (END, ( 0.18, 0.0, 0.00), (0.0, 0.0, 0.0)),
    ]:
        key_object(rig, f, loc, rot)
    for f, shoulder, head, chest in [
        (1,  (0.15, 0.0, -0.55), (0.10, 0.0, -0.10), (0.10, 0.0, -0.08)),
        (48, (0.08, 0.0, -0.30), (0.05, 0.0, -0.05), (0.05, 0.0, -0.04)),
        (96, (0.02, 0.0, -0.10), (0.0, 0.0, 0.05), (0.0, 0.0, 0.0)),
        (132,(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
        (END,(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
    ]:
        for side in ("L", "R"):
            key_bone(rig, "upper_arm." + side, f, shoulder if side == "L" else (-shoulder[0], shoulder[1], -shoulder[2]))
        key_bone(rig, "head", f, head)
        key_bone(rig, "chest", f, chest)
    # Legs tuck during flight and extend for the landing.
    for f, thigh, shin in [(1, 0.28, -0.18), (48, 0.20, -0.10), (96, 0.08, -0.04), (132, 0.0, 0.0), (END, 0.0, 0.0)]:
        for side in ("L", "R"):
            key_bone(rig, "thigh." + side, f, (thigh, 0.0, 0.0))
            key_bone(rig, "shin." + side, f, (shin, 0.0, 0.0))
    # Cape follows the flight and settles after landing.
    for f, angle in [(1, -0.35), (48, -0.22), (96, 0.18), (132, 0.02), (END, 0.0)]:
        key_bone(rig, "cape", f, (angle, 0.0, 0.0))
    set_interpolation(rig)

def animate_homelander(rig):
    create_action(rig, "HOMELANDER_Threatening_Advance")
    # Controlled predatory advance; he stops when Arkady interposes himself.
    for f, loc, rot in [
        (1,   (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
        (72,  (-0.22, 0.0, 0.0), (0.0, 0.0, math.radians(-2))),
        (144, (-0.62, 0.0, 0.0), (0.0, 0.0, math.radians(-4))),
        (192, (-0.62, 0.0, 0.0), (0.0, 0.0, math.radians(-4))),
        (END, (-0.62, 0.0, 0.0), (0.0, 0.0, math.radians(-4))),
    ]:
        key_object(rig, f, loc, rot)
    for f, head, chest, arm in [
        (1,   (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0.0),
        (72,  (0.02, 0.0, 0.04), (0.02, 0.0, 0.0), 0.10),
        (144, (0.05, 0.0, 0.08), (0.04, 0.0, 0.0), 0.16),
        (192, (0.02, 0.0, 0.12), (0.0, 0.0, 0.0), 0.06),
        (END, (0.02, 0.0, 0.12), (0.0, 0.0, 0.0), 0.06),
    ]:
        key_bone(rig, "head", f, head)
        key_bone(rig, "chest", f, chest)
        for side in ("L", "R"):
            key_bone(rig, "upper_arm." + side, f, (arm, 0.0, 0.0))
    animate_steps(rig, list(range(1, 146, 12)), stride=0.20, backwards=False)
    set_interpolation(rig)

def animate_denis(rig):
    create_action(rig, "DENIS_Retreat_Protect_Evidence")
    # Denis keeps the phone raised, backs away, then steadies himself behind Arkady.
    for f, loc, rot in [
        (1,   (0.0, 0.0, 0.0), (0.0, 0.0, math.radians(4))),
        (72,  (0.18, 0.0, 0.0), (0.0, 0.0, math.radians(7))),
        (144, (0.52, 0.0, 0.0), (0.0, 0.0, math.radians(10))),
        (192, (0.52, 0.0, 0.0), (0.0, 0.0, math.radians(10))),
        (END, (0.52, 0.0, 0.0), (0.0, 0.0, math.radians(10))),
    ]:
        key_object(rig, f, loc, rot)
    for f, head, chest, arm in [
        (1,   (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0.0),
        (72,  (0.04, 0.0, -0.06), (0.03, 0.0, 0.0), -0.05),
        (144, (0.06, 0.0, -0.12), (0.05, 0.0, 0.0), -0.08),
        (192, (0.02, 0.0, -0.05), (0.0, 0.0, 0.0), 0.0),
        (END, (0.02, 0.0, -0.05), (0.0, 0.0, 0.0), 0.0),
    ]:
        key_bone(rig, "head", f, head)
        key_bone(rig, "chest", f, chest)
        key_bone(rig, "upper_arm.R", f, (arm, 0.0, 0.0))
    animate_steps(rig, list(range(1, 146, 12)), stride=0.15, backwards=True)
    # Keep the phone hand lifted toward the evidence being recorded.
    for f, bend in [(1, -0.10), (72, -0.18), (144, -0.22), (END, -0.22)]:
        key_bone(rig, "forearm.R", f, (bend, 0.0, 0.0))
    set_interpolation(rig)

def setup_camera_and_lights():
    # A clean cinematic preview setup; the character meshes remain the actual
    # rigged GLB assets, never primitive stand-ins.
    bpy.ops.mesh.primitive_plane_add(size=200, location=(1.0, 0.0, -0.08))
    floor = bpy.context.object
    floor.name = "PreviewStage_Floor"
    floor_mat = bpy.data.materials.new("PreviewStage_Matte")
    floor_mat.diffuse_color = (0.018, 0.024, 0.04, 1)
    floor.data.materials.append(floor_mat)

    bpy.ops.object.camera_add(location=(1.2, -17.5, 5.2))
    cam = bpy.context.object
    cam.name = "AVH_AnimationTest_Camera"
    target = Vector((1.0, 0.0, 2.65))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 48
    bpy.context.scene.camera = cam

    def area(name, loc, power, color, size):
        bpy.ops.object.light_add(type="AREA", location=loc)
        light = bpy.context.object
        light.name = name
        light.data.energy = power
        light.data.color = color
        light.data.shape = "DISK"
        light.data.size = size
        light.rotation_euler = (Vector((1.0, 0.0, 2.8)) - light.location).to_track_quat("-Z", "Y").to_euler()
    area("Key_Warm", (-4.0, -7.0, 9.0), 1800, (1.0, 0.78, 0.62), 7.0)
    area("Rim_Cool", (4.0, 3.0, 7.0), 2300, (0.30, 0.52, 1.0), 5.0)
    area("Fill_Soft", (5.0, -5.0, 4.0), 900, (0.65, 0.75, 1.0), 6.0)

def export_fbx_for_rig(rig, filename):
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    for child in rig.children_recursive:
        if child.type == "MESH":
            child.select_set(True)
    bpy.context.view_layer.objects.active = rig
    path = os.path.join(OUT, filename)
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"},
        add_leaf_bones=False, bake_anim=True, bake_anim_use_all_bones=True,
        bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False,
        axis_forward="-Z", axis_up="Y", apply_scale_options="FBX_SCALE_ALL"
    )
    require(os.path.isfile(path) and os.path.getsize(path) > 50000, "FBX export failed: " + path)
    print("FBX_OK", filename, os.path.getsize(path))

def main():
    require(os.path.isfile(SOURCE), "Missing rigged GLB: " + SOURCE)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=SOURCE)

    rigs = {}
    for prefix in EXPECTED:
        matches = [o for o in bpy.context.scene.objects
                   if o.type == "ARMATURE" and o.name.upper().startswith(prefix)]
        require(len(matches) == 1, f"Expected exactly one {prefix} armature, found {len(matches)}")
        rigs[prefix] = matches[0]
        required_bones = {"root", "pelvis", "spine", "chest", "neck", "head", "cape"}
        actual = {b.name for b in matches[0].data.bones}
        require(required_bones.issubset(actual), f"{prefix} rig missing bones: {required_bones - actual}")

    animate_arkady(rigs["ARKADY"])
    animate_homelander(rigs["HOMELANDER"])
    animate_denis(rigs["DENIS"])
    setup_camera_and_lights()

    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = END
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.filepath = os.path.join(OUT, "AVH_AnimationTest_12s.mp4")
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
    scene.world.color = (0.012, 0.016, 0.028)
    scene.view_settings.view_transform = "Standard"

    # Export an animated GLB and UE5-ready FBX files before optional preview rendering.
    glb_path = os.path.join(OUT, "Arkady_Homelander_Denis_AnimationTest.glb")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=glb_path, export_format="GLB", use_selection=True,
        export_skins=True, export_animations=True, export_animation_mode="ACTIONS",
        export_apply=False
    )
    require(os.path.isfile(glb_path) and os.path.getsize(glb_path) > 100000, "Animated GLB export failed")
    print("GLB_OK", glb_path, os.path.getsize(glb_path))

    for prefix, (filename,) in EXPECTED.items():
        export_fbx_for_rig(rigs[prefix], filename)

    if RENDER:
        scene.render.filepath = os.path.join(OUT, "AVH_AnimationTest_12s.mp4")
        try:
            bpy.ops.render.render(animation=True)
            require(os.path.isfile(scene.render.filepath) and os.path.getsize(scene.render.filepath) > 100000,
                    "Preview video render failed")
            print("MP4_OK", scene.render.filepath, os.path.getsize(scene.render.filepath))
        except Exception as exc:
            # Keep the verified FBX/GLB animation deliverables even if headless
            # EEVEE video rendering is unavailable on the Colab VM.
            print("MP4_RENDER_FAILED", repr(exc))
    else:
        print("RENDER_SKIPPED set AVH_RENDER=1 to render MP4")

    scene.frame_set(132)
    blend_path = os.path.join(OUT, "AVH_AnimationTest.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    report = {
        "status": "built",
        "fps": FPS,
        "duration_seconds": 12,
        "frame_range": [1, END],
        "characters": {},
        "engine_target": "Unreal Engine 5.4",
        "animation_source": "actual imported character armatures",
    }
    for prefix, rig in rigs.items():
        act = rig.animation_data.action if rig.animation_data else None
        report["characters"][prefix] = {
            "armature": rig.name,
            "bones": len(rig.data.bones),
            "action": act.name if act else None,
            "curves": len(act.fcurves) if act else 0,
        }
    report["mp4_preview"] = os.path.isfile(scene.render.filepath) and os.path.getsize(scene.render.filepath) > 100000
    with open(os.path.join(OUT, "animation_report.json"), "w", encoding="utf-8") as handle:
        import json
        json.dump(report, handle, ensure_ascii=False, indent=2)

    print("ANIMATION_TEST_COMPLETE")
    for name in sorted(os.listdir(OUT)):
        path = os.path.join(OUT, name)
        if os.path.isfile(path):
            print("OUTPUT", name, os.path.getsize(path))

if __name__ == "__main__":
    main()
