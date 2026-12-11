#!/usr/bin/env python3
"""Headless Blender production builder for Arkady vs Homelander.

Creates a complete 30-minute animated previs scene from the canonical shot
manifest, then renders a requested interval to PNG frames. FFmpeg muxing is
handled by the GitHub Actions workflow so audio can be validated independently.
"""
import argparse
import json
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector

FPS = 24
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "UnityFilm" / "Assets" / "Film" / "Data" / "FilmShotManifest.json"
COLLECTIONS = {}
ACTORS = {}
ACTOR_MESHES = {}
CAMERA = None
TARGET = None


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    p.add_argument("--out", default="out/blender")
    p.add_argument("--mode", choices=("preview", "full", "segment"), default="preview")
    p.add_argument("--preview-seconds", type=float, default=8.0)
    p.add_argument("--segment-start", type=float, default=0.0)
    p.add_argument("--segment-end", type=float, default=300.0)
    return p.parse_args(argv)


def frame_at(seconds):
    return int(round(float(seconds) * FPS)) + 1


def ensure_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def move_to_collection(obj, collection):
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    collection.objects.link(obj)


def mat(name, color, metallic=0.0, roughness=0.55, emission=None):
    material = bpy.data.materials.get(name)
    if material is None:
        material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if emission:
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
                bsdf.inputs["Emission Strength"].default_value = 2.5
            elif "Emission" in bsdf.inputs:
                bsdf.inputs["Emission"].default_value = (*emission, 1.0)
    return material


M = {}

def init_materials():
    return {
        "blue": mat("Arkady cobalt suit", (0.025, 0.09, 0.52), .18, .32),
        "red": mat("Arkady crimson cape", (.68, .018, .035), .08, .4),
        "gold": mat("Hero emblem gold", (.95, .56, .08), .55, .28),
        "navy": mat("Homelander midnight suit", (.012, .035, .12), .22, .3),
        "cape_navy": mat("Homelander dark cape", (.012, .02, .065), .08, .48),
        "skin": mat("Warm skin", (.58, .34, .24), 0, .68),
        "skin_light": mat("Denis skin", (.56, .37, .28), 0, .72),
        "hair": mat("Dark hair", (.035, .024, .02), 0, .8),
        "black": mat("Boots and gloves", (.018, .022, .03), .12, .48),
        "coat": mat("Denis charcoal coat", (.075, .095, .12), .05, .72),
        "shirt": mat("Denis shirt", (.45, .48, .5), 0, .8),
        "concrete": mat("Concrete", (.25, .28, .31), 0, .88),
        "asphalt": mat("Wet asphalt", (.045, .055, .07), .12, .35),
        "glass": mat("Blue tinted glass", (.025, .14, .2), .45, .2),
        "steel": mat("Brushed steel", (.31, .36, .4), .76, .25),
        "wood": mat("Railway sleepers", (.16, .075, .035), 0, .86),
        "warm": mat("Warm brick", (.34, .19, .12), 0, .85),
        "cloud": mat("Storm clouds", (.62, .7, .78), 0, .9),
        "earth": mat("Planet blue", (.025, .12, .44), .08, .5),
        "green": mat("Portal emerald", (.015, .62, .09), .25, .25, (.01, .85, .08)),
        "red_glow": mat("Red heat vision", (.95, .015, .005), .05, .2, (1, .01, .002)),
        "screen": mat("Monitor glow", (.015, .35, .48), .12, .3, (.02, .5, .8)),
    }


def add_mesh_object(name, mesh, location, scale, material, collection, parent=None):
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.location = location
    obj.scale = scale
    if material:
        obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    return obj


def cube(name, location, scale, material, collection, parent=None, bevel=0.0):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    verts = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
             (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
    faces = [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(4,0,3,7)]
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = add_mesh_object(name, mesh, location, scale, material, collection, parent)
    if bevel:
        mod = obj.modifiers.new("Soft manufactured edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    return obj


def uv_sphere(name, location, scale, material, collection, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, location=location)
    obj = bpy.context.object
    obj.name = name
    move_to_collection(obj, collection)
    obj.scale = scale
    obj.data.materials.append(material)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    if parent:
        obj.parent = parent
    return obj


def cylinder_between(name, a, b, radius, material, collection, parent=None):
    a, b = Vector(a), Vector(b)
    delta = b - a
    mid = (a + b) * .5
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius, depth=max(delta.length, .001), location=mid)
    obj = bpy.context.object
    obj.name = name
    move_to_collection(obj, collection)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = delta.to_track_quat("Z", "Y")
    obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    return obj


def actor_root(name):
    root = bpy.data.objects.new(name + "_ROOT", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = .6
    bpy.context.scene.collection.objects.link(root)
    return root


def build_character(name):
    col = ensure_collection("CHARACTER_" + name)
    root = actor_root(name)
    meshes = []

    def part(obj):
        meshes.append(obj)
        return obj

    if name == "Arkady":
        suit, cape, trim, skin = M["blue"], M["red"], M["gold"], M["skin"]
    elif name == "Homelander":
        suit, cape, trim, skin = M["navy"], M["cape_navy"], M["gold"], M["skin"]
    else:
        suit, cape, trim, skin = M["coat"], None, M["shirt"], M["skin_light"]

    part(uv_sphere(name+"_Torso", (0,0,1.52), (.43,.26,.68), suit, col, root))
    part(uv_sphere(name+"_Chest", (0,-.015,1.83), (.49,.285,.34), suit, col, root))
    part(uv_sphere(name+"_Head", (0,-.01,2.52), (.245,.23,.31), skin, col, root))
    part(cylinder_between(name+"_Neck", (0,0,2.19), (0,0,2.32), .105, skin, col, root))
    part(uv_sphere(name+"_Hair", (0,.005,2.72), (.25,.225,.13), M["hair"] if name=="Denis" else suit, col, root))
    # Eyes and brows face the camera-facing -Y direction.
    for side in (-1, 1):
        part(uv_sphere(name+"_Eye", (side*.09,-.218,2.55), (.028,.018,.022), M["black"], col, root))
        part(cube(name+"_Brow", (side*.09,-.22,2.60), (.052,.018,.012), M["hair"], col, root))
        arm_mat = suit
        part(cylinder_between(name+"_UpperArm", (side*.40,0,1.95), (side*.53,-.01,1.39), .115, arm_mat, col, root))
        part(cylinder_between(name+"_Forearm", (side*.53,-.01,1.39), (side*.54,-.055,.95), .095, arm_mat, col, root))
        part(uv_sphere(name+"_Hand", (side*.54,-.07,.89), (.11,.095,.12), M["black"] if name!="Denis" else skin, col, root))
        part(cylinder_between(name+"_Thigh", (side*.19,0,.92), (side*.2,0,.40), .14, suit, col, root))
        part(cylinder_between(name+"_Shin", (side*.2,0,.40), (side*.2,-.035,.13), .105, suit, col, root))
        part(uv_sphere(name+"_Boot", (side*.2,-.1,.10), (.14,.25,.12), M["black"], col, root))

    if cape:
        part(cube(name+"_Cape", (0,.245,1.48), (.48,.045,.82), cape, col, root, .025))
    if name == "Arkady":
        part(cube("Arkady_Train_Emblem_H", (0,-.302,1.88), (.19,.018,.035), trim, col, root))
        part(cube("Arkady_Train_Emblem_V", (0,-.308,1.92), (.035,.018,.10), trim, col, root))
        part(cube("Arkady_Belt", (0,-.01,1.05), (.41,.285,.075), M["gold"], col, root))
    elif name == "Homelander":
        for side in (-1, 1):
            part(uv_sphere("Homelander_Gold_Shoulder", (side*.45,-.01,2.07), (.23,.27,.12), trim, col, root))
        part(cube("Homelander_Chest_Stripe", (0,-.30,1.60), (.045,.018,.42), trim, col, root))
        part(cube("Homelander_Belt", (0,0,1.05), (.42,.28,.07), trim, col, root))
    else:
        part(cube("Denis_Shirt_Front", (0,-.267,1.58), (.18,.018,.42), trim, col, root))
        part(cube("Denis_Evidence_Bag", (.52,.08,.86), (.18,.12,.27), M["wood"], col, root))

    ACTORS[name] = root
    ACTOR_MESHES[name] = meshes
    return root


def stage_ground(col, material=None, size=(48, 34)):
    # Resolve global material at call time; defaults are evaluated before main()
    # initializes the Blender datablocks.
    if material is None:
        material = M["asphalt"]
    return cube("Stage_Ground", (0,0,-.12), (size[0],size[1],.12), material, col, bevel=.05)


def build_stage(scene_name):
    col = ensure_collection("SET_" + scene_name)
    stage_ground(col, M["asphalt"] if "Vought" not in scene_name else M["concrete"])
    if "Vought" in scene_name or "Control" in scene_name:
        cube("Archive_Back_Wall", (0,4,2.7), (15,.25,2.7), M["concrete"], col)
        for x in (-7,-4,-1,2,5,8):
            cube("Server_Rack", (x,2.5,1.4), (.48,1.2,1.4), M["navy"], col, bevel=.05)
            for z in (1,1.5,2):
                cube("Server_LED", (x,-.01,z), (.30,.015,.025), M["screen"], col)
        cube("Security_Desk", (-1,-2,.75), (2.8,.75,.12), M["steel"], col, bevel=.1)
        for x in (-2.4,-1.4,-.4,.6):
            cube("Monitor_Screen", (x,-2,1.45), (.38,.07,.45), M["screen"], col)
        for x in (-10,10):
            cube("Corridor_Pillar", (x,0,2.5), (.5,7,2.5), M["glass"], col)
        for y in (-4,0,4):
            cube("Ceiling_Light", (0,y,5.25), (2.5,.4,.06), M["gold"], col)
    elif "Station" in scene_name or "Railway" in scene_name:
        cube("Platform", (0,0,.08), (24,9,.12), M["concrete"], col)
        cube("Rail_Bed", (0,8,.03), (24,2.2,.10), M["wood"], col)
        for x in range(-23,24,2):
            cube("Rail_Sleeper", (x,8,.18), (.18,2,.10), M["wood"], col)
        for y in (7.2,8.8):
            cube("Rail", (0,y,.31), (24,.07,.07), M["steel"], col)
        cube("Station_Roof", (0,1.2,5.5), (18,5,.22), M["navy"], col)
        for x in range(-16,17,8):
            cylinder_between("Station_Pillar", (x,2,0), (x,2,5.5), .13, M["steel"], col)
        cube("Timetable", (7,-2,2), (1.2,.12,1.1), M["navy"], col)
        cube("Timetable_Glow", (7,-2.14,2), (.95,.02,.78), M["screen"], col)
    elif "City" in scene_name or "Street" in scene_name:
        cube("Main_Road", (0,0,.04), (48,8,.1), M["asphalt"], col)
        for x in range(-22,23,5):
            cube("Road_Dash", (x,0,.11), (1.3,.10,.018), M["gold"], col)
            for y in (-9,9):
                height = 8 + (abs(x)%3)*2
                cube("City_Tower", (x,y,height), (2.1,2.4,height), M["glass"], col)
                cube("Building_Lightband", (x,y-1.23,height*.75), (1.8,.025,.10), M["screen"], col)
        cube("Bus_Blockout", (-5,-1,1), (3.4,1.2,1.15), M["gold"], col, bevel=.14)
    elif "Lunar" in scene_name:
        stage_ground(col, M["concrete"], (38,38))
        uv_sphere("Earth_Over_Horizon", (10,12,16), (5,5,5), M["earth"], col)
        for i in range(24):
            x = math.sin(i*12.7)*15
            y = math.cos(i*8.3)*15
            uv_sphere("Moon_Rock", (x,y,.05), (.3+i%3*.15,.25+i%2*.2,.2), M["concrete"], col)
        cube("Lunar_Module", (-9,5,2.1), (2.7,2.3,2.1), M["steel"], col)
    elif "Space" in scene_name or "Near" in scene_name:
        uv_sphere("Earth", (0,22,-15), (16,16,16), M["earth"], col)
        for i in range(90):
            x = math.sin(i*17.2)*28
            y = math.cos(i*9.3)*25
            z = 2 + (i%9)*3
            uv_sphere("Star", (x,y,z), (.045,.045,.045), M["gold"], col)
    elif "Stratosphere" in scene_name:
        for i in range(26):
            x = (i%7-3)*6
            y = (i//7)*5-8
            z = 3+(i%4)*1.3
            uv_sphere("Cloud_Mass", (x,y,z), (3.5,2.6,1.5), M["cloud"], col)
        cube("Blue_Horizon", (0,15,-8), (42,15,.2), M["earth"], col)
    elif "Industrial" in scene_name or "Bridge" in scene_name:
        cube("Factory_Hall", (0,10,5), (16,3,5), M["navy"], col)
        for x in (-12,-6,0,6,12):
            cylinder_between("Industrial_Pipe", (x,4,.2), (x,4,7), .32, M["steel"], col)
            cube("Catwalk", (x,4,5.5), (2.2,1.1,.12), M["steel"], col)
        for x in range(-18,19,6):
            cylinder_between("Bridge_Pylon", (x,-9,.1), (x,-9,6), .18, M["steel"], col)
        cube("River", (0,-14,-2), (42,8,.08), M["earth"], col)
    if "Portal" in scene_name or "Stinger" in scene_name:
        for i in range(48):
            a = math.tau*i/48
            uv_sphere("Emerald_Portal_Rim", (math.cos(a)*3.3,3,2.5+math.sin(a)*3.3),
                      (.18,.28,.18), M["green"], col)
        uv_sphere("Portal_Core", (0,3,2.5), (2.8,.18,2.8), M["green"], col)
    return col


def key_visibility(objects, frame, visible):
    for obj in objects:
        obj.hide_render = not visible
        obj.keyframe_insert(data_path="hide_render", frame=frame)


def camera_setup(scene):
    global CAMERA, TARGET
    data = bpy.data.cameras.new("Film_Camera_Data")
    CAMERA = bpy.data.objects.new("Film_Camera", data)
    scene.collection.objects.link(CAMERA)
    CAMERA.data.lens = 47
    CAMERA.data.sensor_fit = "VERTICAL"
    CAMERA.data.sensor_height = 24
    CAMERA.data.dof.use_dof = True
    CAMERA.data.dof.aperture_fstop = 4.0
    TARGET = bpy.data.objects.new("Camera_Focus", None)
    scene.collection.objects.link(TARGET)
    constraint = CAMERA.constraints.new("TRACK_TO")
    constraint.target = TARGET
    constraint.track_axis = "TRACK_NEGATIVE_Z"
    constraint.up_axis = "UP_Z"
    scene.camera = CAMERA


def shot_camera_points(shot, index):
    scene = shot.get("scene", "")
    chars = shot.get("characters", [])
    aerial = any(word in scene.lower() for word in ("space", "near", "lunar", "stratosphere"))
    if "Denis" in chars and "Arkady" not in chars and "Homelander" not in chars:
        target = Vector((0, -0.5, 1.6))
    elif aerial:
        target = Vector((0, 0, 7.5))
    else:
        target = Vector((0, 0, 1.65))
    style = index % 4
    offsets = [(4.8,-11,4.0), (-5.5,-9.5,3.3), (0,-13,7.0), (7,-12,5.1)]
    offset = Vector(offsets[style])
    return target, target+offset, target+offset+Vector((1.1 if index%2==0 else -1.1, 1.4, .45))


def animate_scene(data, start_seconds=0.0, end_seconds=1800.0):
    selected_shots = [shot for shot in data["shots"] if float(shot["endSeconds"]) > start_seconds and float(shot["startSeconds"]) < end_seconds]
    if not selected_shots:
        raise ValueError("No shots overlap the requested render interval.")
    print("BLENDER_SELECTED_SHOTS=" + ",".join(shot["id"] for shot in selected_shots), flush=True)
    all_set_objects = {}
    for shot in selected_shots:
        key = shot["scene"]
        if key not in COLLECTIONS:
            COLLECTIONS[key] = build_stage(key)
        all_set_objects[key] = list(COLLECTIONS[key].all_objects)

    actor_names = sorted({name for shot in selected_shots for name in shot.get("characters", []) if name in ("Arkady", "Homelander", "Denis")})
    for name in actor_names:
        build_character(name)

    for shot in selected_shots:
        shot_start = max(float(shot["startSeconds"]), start_seconds)
        shot_end = min(float(shot["endSeconds"]), end_seconds)
        frame = frame_at(shot_start)
        active = set(shot.get("characters", []))
        stage = shot["scene"]
        for name, col in COLLECTIONS.items():
            key_visibility(list(col.all_objects), frame, name == stage)
        for name, root in ACTORS.items():
            key_visibility([root]+ACTOR_MESHES[name], frame, name in active)
            if name in active:
                base = {"Arkady":(-2,0,0), "Homelander":(2.2,0,0), "Denis":(0,-2.3,0)}[name]
                aerial = any(word in stage.lower() for word in ("space","near","lunar","stratosphere"))
                z = 7.5 if aerial and name != "Denis" else base[2]
                start = Vector((base[0],base[1],z))
                end = start.copy()
                title = shot.get("title","").lower()
                if "arriv" in title or "land" in title:
                    start = Vector((-4,-1,7)); end = Vector((-1.4,-.2,0))
                elif name == "Homelander" and any(w in title for w in ("punch","attack","strike")):
                    start = Vector((4,0,0)); end = Vector((.9,0,0))
                elif name == "Denis":
                    end += Vector((.7,0,0))
                elif aerial and name == "Arkady":
                    end += Vector((2.2,1.4,.8))
                root.location = start
                root.keyframe_insert(data_path="location", frame=frame)
                root.location = end
                root.keyframe_insert(data_path="location", frame=max(frame+1, frame_at(shot_end)-1))
                root.rotation_euler.z = 0 if name != "Homelander" else math.radians(-12)
                root.keyframe_insert(data_path="rotation_euler", frame=frame)
                root.rotation_euler.z += math.radians(7)
                root.keyframe_insert(data_path="rotation_euler", frame=max(frame+1, frame_at(shot["endSeconds"])-1))

        target, cam_start, cam_end = shot_camera_points(shot, int(shot["id"]))
        CAMERA.location = cam_start
        CAMERA.keyframe_insert(data_path="location", frame=frame)
        move_frame = min(frame_at(shot["endSeconds"])-1, frame + max(24, int((shot_end-shot_start)*FPS*.78)))
        CAMERA.location = cam_end
        CAMERA.keyframe_insert(data_path="location", frame=max(frame+1, move_frame))
        TARGET.location = target
        TARGET.keyframe_insert(data_path="location", frame=frame)
        TARGET.location = target + Vector((.25,0,.1))
        TARGET.keyframe_insert(data_path="location", frame=max(frame+1, move_frame))

    # Blender 5.0 removed Action.fcurves; keep the version-neutral keyframe
    # data inserted above. Boolean hide_render channels use discrete values.


def setup_scene(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.render.image_settings.color_depth = "8"
    scene.render.fps = FPS
    scene.world.color = (.025,.035,.06)
    world = scene.world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (.012,.02,.045,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = .35

    sun_data = bpy.data.lights.new("Soft_Key_Sun", "SUN")
    sun = bpy.data.objects.new("Soft_Key_Sun", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(25), math.radians(-18), math.radians(-28))
    sun_data.energy = 2.2
    sun_data.angle = math.radians(18)

    for name, loc, energy, size, color in [
        ("Warm_Fill", (3,-8,6), 800, 7, (1,.68,.43)),
        ("Blue_Rim", (-6,3,5), 1100, 6, (.24,.48,1)),
        ("Front_Softbox", (0,-5,8), 500, 5, (1,.9,.78)),
    ]:
        d = bpy.data.lights.new(name, "AREA")
        o = bpy.data.objects.new(name, d)
        scene.collection.objects.link(o)
        o.location = loc
        d.energy = energy
        d.shape = "DISK"
        d.size = size
        o.rotation_euler = (math.radians(20),0,0)

    camera_setup(scene)


def validate_manifest(data):
    shots = data.get("shots", [])
    if len(shots) != 41:
        raise ValueError("The canonical film manifest must contain exactly 41 shots.")
    if abs(float(data.get("runtimeSeconds", 0))-1800) > .01:
        raise ValueError("The film manifest must describe exactly 30 minutes.")
    if int(data.get("frameRate", 0)) != 24:
        raise ValueError("The target frame rate must be 24 fps.")
    cursor = 0.0
    for shot in shots:
        if abs(float(shot["startSeconds"])-cursor) > .01:
            raise ValueError("Timeline gap/overlap at shot " + str(shot.get("id")))
        if float(shot["endSeconds"]) <= float(shot["startSeconds"]):
            raise ValueError("Invalid shot duration: " + str(shot.get("id")))
        cursor = float(shot["endSeconds"])
    if abs(cursor-1800) > .01:
        raise ValueError("Last shot does not end at 30:00.")


def main():
    args = parse_args()
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    validate_manifest(manifest)
    out = Path(args.out).resolve()
    frames_dir = out / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    # Start with a clean file so the script is safe to rerun in CI.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global M
    M = init_materials()
    scene = bpy.context.scene
    if scene.world is None:
        scene.world = bpy.data.worlds.new("Film_World")
    setup_scene(scene)

    runtime = 1800.0
    if args.mode == "preview":
        start_seconds, end_seconds = 0.0, min(args.preview_seconds, 8.0)
        width, height = 540, 960
        samples = 8
    elif args.mode == "segment":
        start_seconds, end_seconds = args.segment_start, args.segment_end
        if start_seconds < 0 or end_seconds > runtime or end_seconds <= start_seconds:
            raise ValueError("Invalid segment interval.")
        width, height = 720, 1280
        samples = 8
    else:
        start_seconds, end_seconds = 0.0, runtime
        width, height = 1080, 1920
        samples = 8

    print("BLENDER_SCENE_BUILD_BEGIN interval=%.2f-%.2f" % (start_seconds, end_seconds), flush=True)
    animate_scene(manifest, start_seconds, end_seconds)
    print("BLENDER_SCENE_BUILD_DONE objects=%d" % len(bpy.data.objects), flush=True)

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    if args.mode == "preview":
        # Fast CPU-friendly preview; reserve Cycles for the high-quality full pass.
        scene.render.engine = "BLENDER_EEVEE"
        if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 8
    else:
        scene.render.engine = "CYCLES"
        scene.cycles.samples = samples
    scene.frame_start = frame_at(start_seconds)
    scene.frame_end = frame_at(end_seconds)-1
    scene.render.filepath = str(frames_dir / "frame_")
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_percentage = 100

    blend_path = out / "Arkady_vs_Homelander.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print("BLENDER_ENGINE=" + scene.render.engine, flush=True)
    print("BLENDER_BUILD_OK shots=%d timeline=%ds frames=%d-%d" % (
        len(manifest["shots"]), int(runtime), scene.frame_start, scene.frame_end))
    print("BLENDER_RENDER_BEGIN mode=%s resolution=%dx%d fps=%d" % (args.mode,width,height,FPS))
    bpy.ops.render.render(animation=True)
    print("BLENDER_RENDER_DONE frames=%d output=%s" % (
        scene.frame_end-scene.frame_start+1, frames_dir))


if __name__ == "__main__":
    main()
