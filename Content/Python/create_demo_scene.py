"""
UE5.9 Editor Python: build a standalone 35-second railway-station demo scene.
Run inside Unreal Editor 5.9: Tools > Execute Python Script.
Creates a greybox level, three clearly labeled stand-in characters, a station,
lighting, and a four-shot Level Sequence. No external assets are required.
"""
import os
import unreal

LEVEL_PATH = "/Game/Maps/Demo_Station"
SEQUENCE_PATH = "/Game/Cinematics/LS_Demo_Station"
FPS = 24
DURATION = 35 * FPS

MESH_PATHS = {
    "cube": "/Engine/BasicShapes/Cube.Cube",
    "sphere": "/Engine/BasicShapes/Sphere.Sphere",
    "cylinder": "/Engine/BasicShapes/Cylinder.Cylinder",
}


def mesh_actor(subsystem, kind, label, location, scale, rotation=None):
    mesh = unreal.load_asset(MESH_PATHS[kind])
    if not mesh:
        raise RuntimeError("Engine mesh unavailable: " + MESH_PATHS[kind])
    actor = subsystem.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(*location),
        rotation or unreal.Rotator(0.0, 0.0, 0.0)
    )
    if not actor:
        raise RuntimeError("Could not spawn " + label)
    actor.static_mesh_component.set_static_mesh(mesh)
    actor.set_actor_scale3d(unreal.Vector(*scale))
    actor.set_actor_label(label)
    return actor


def box(subsystem, label, location, scale):
    return mesh_actor(subsystem, "cube", label, location, scale)


def build_station(subsystem):
    # Platform and rail bed
    box(subsystem, "DEMO_Platform", [0, 0, -30], [30, 13, 0.6])
    box(subsystem, "DEMO_Track_Bed", [0, 0, -5], [30, 3.2, 0.18])
    for y in (-105, 105):
        box(subsystem, "DEMO_Rail", [0, y, 12], [30, 0.10, 0.10])
    for x in range(-2700, 3000, 300):
        box(subsystem, "DEMO_Sleeper", [x, 0, 3], [0.35, 2.8, 0.12])

    # Platform edge safety strip and canopy
    box(subsystem, "DEMO_Safety_Edge", [0, -390, 8], [30, 0.22, 0.08])
    box(subsystem, "DEMO_Canopy_Roof", [-150, -520, 620], [19, 4.8, 0.3])
    for x in (-2450, -1250, -50, 1150, 2350):
        box(subsystem, "DEMO_Canopy_Pillar", [x, -520, 300], [0.16, 0.16, 6])

    # Station building, sign and red signal
    box(subsystem, "DEMO_Station_Building", [-1900, -1050, 300], [8, 3, 6])
    box(subsystem, "DEMO_Station_Sign", [-1900, -740, 690], [3.4, 0.12, 0.45])
    box(subsystem, "DEMO_Signal_Post", [1850, 240, 260], [0.12, 0.12, 5.2])
    mesh_actor(subsystem, "sphere", "DEMO_Red_Signal_Lamp",
               [1850, 240, 540], [0.42, 0.42, 0.42])

    # Train blockout beyond the tracks
    box(subsystem, "DEMO_Train_Body", [800, 720, 210], [11, 2.1, 2.1])
    box(subsystem, "DEMO_Train_Window_Band", [800, 500, 300], [9.5, 0.08, 0.55])
    for x in (-500, 0, 500, 1000, 1500, 2000):
        mesh_actor(subsystem, "cylinder", "DEMO_Train_Wheel",
                   [x, 500, 55], [0.48, 0.48, 0.48],
                   unreal.Rotator(90, 0, 0))


def build_character(subsystem, prefix, origin, height, style):
    x, y, z = origin
    # Primitive stand-ins are deliberately not presented as final character models.
    torso_scale = (0.62, 0.38, height * 0.27)
    mesh_actor(subsystem, "cube", prefix + "_Torso",
               [x, y, z + height * 0.53], torso_scale)
    mesh_actor(subsystem, "sphere", prefix + "_Head",
               [x, y, z + height * 0.88], [0.34, 0.34, 0.34])
    for side in (-1, 1):
        mesh_actor(subsystem, "cylinder", prefix + "_Leg",
                   [x + side * 0.22, y, z + height * 0.19],
                   [0.16, 0.16, height * 0.20])
        mesh_actor(subsystem, "cylinder", prefix + "_Arm",
                   [x + side * 0.72, y, z + height * 0.55],
                   [0.13, 0.13, height * 0.22],
                   unreal.Rotator(0, 0, side * -12))
    if style == "arkady":
        # Cape and chest emblem establish the silhouette in the blockout.
        box(subsystem, prefix + "_Cape",
            [x, y + 34, z + height * 0.55], [0.62, 0.08, height * 0.34])
        mesh_actor(subsystem, "sphere", prefix + "_Chest_Emblem",
                   [x, y - 40, z + height * 0.61], [0.18, 0.08, 0.18])
    elif style == "homelander":
        box(subsystem, prefix + "_Shoulder_Cape",
            [x, y + 28, z + height * 0.55], [0.72, 0.07, height * 0.31])
    return (x, y, z + height * 0.55)


def add_camera(subsystem, sequence, cut_track, name, start, end,
               location, target, focal_length):
    camera = subsystem.spawn_actor_from_class(
        unreal.CineCameraActor,
        unreal.Vector(*location),
        unreal.MathLibrary.find_look_at_rotation(
            unreal.Vector(*location), unreal.Vector(*target)
        )
    )
    if not camera:
        raise RuntimeError("Could not spawn camera " + name)
    camera.set_actor_label(name)
    camera.get_cine_camera_component().set_editor_property(
        "current_focal_length", float(focal_length)
    )
    binding = sequence.add_possessable(camera)
    section = cut_track.add_section()
    section.set_range(int(start), int(end))
    binding_id = unreal.MovieSceneObjectBindingID()
    binding_id.set_editor_property("guid", binding.get_id())
    binding_id.set_editor_property(
        "space", unreal.MovieSceneObjectBindingSpace.LOCAL
    )
    section.set_camera_binding_id(binding_id)


def create_sequence():
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    asset_name = SEQUENCE_PATH
    if unreal.EditorAssetLibrary.does_asset_exist(asset_name):
        unreal.EditorAssetLibrary.delete_asset(asset_name)
    sequence = tools.create_asset(
        "LS_Demo_Station", "/Game/Cinematics",
        unreal.LevelSequence, unreal.LevelSequenceFactoryNew()
    )
    if not sequence:
        raise RuntimeError("Could not create demo Level Sequence")
    sequence.set_display_rate(unreal.FrameRate(numerator=FPS, denominator=1))
    sequence.set_playback_start(0)
    sequence.set_playback_end(DURATION)
    return sequence


def main():
    if unreal.EditorAssetLibrary.does_asset_exist(LEVEL_PATH):
        unreal.EditorAssetLibrary.delete_asset(LEVEL_PATH)
    if not unreal.EditorLevelLibrary.new_level(LEVEL_PATH):
        raise RuntimeError("Could not create level " + LEVEL_PATH)

    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    build_station(subsystem)

    arkady = build_character(subsystem, "ARKADY_BLOCKOUT",
                             (-650, -250, 20), 360, "arkady")
    homelander = build_character(subsystem, "HOMELANDER_BLOCKOUT",
                                 (450, -250, 20), 350, "homelander")
    denis = build_character(subsystem, "DENIS_BLOCKOUT",
                            (-1150, -430, 20), 300, "denis")

    # Lighting and atmosphere
    sun = subsystem.spawn_actor_from_class(
        unreal.DirectionalLight, unreal.Vector(0, 0, 1200),
        unreal.Rotator(-35, -25, 0)
    )
    if sun:
        sun.set_actor_label("DEMO_Sunset_Key_Light")
        sun_component = sun.get_component_by_class(unreal.DirectionalLightComponent)
        if sun_component:
            sun_component.set_editor_property("intensity", 8.0)
    sky = subsystem.spawn_actor_from_class(
        unreal.SkyLight, unreal.Vector(0, 0, 900), unreal.Rotator(0, 0, 0)
    )
    if sky:
        sky.set_actor_label("DEMO_Sky_Fill")
        sky_component = sky.get_component_by_class(unreal.SkyLightComponent)
        if sky_component:
            sky_component.set_editor_property("intensity", 0.8)

    sequence = create_sequence()
    cuts = sequence.add_master_track(unreal.MovieSceneCameraCutTrack)
    if not cuts:
        raise RuntimeError("Could not create camera cut track")

    # Four distinct views: establish location, threat, hero reveal, three-shot.
    add_camera(subsystem, sequence, cuts, "DEMO_CAM_01_WIDE",
               0, 240, [-2100, -2600, 1150], [-100, 0, 250], 32)
    add_camera(subsystem, sequence, cuts, "DEMO_CAM_02_THREAT",
               240, 480, [1250, -1450, 700], [homelander[0], homelander[1], 230], 55)
    add_camera(subsystem, sequence, cuts, "DEMO_CAM_03_ARKADY_REVEAL",
               480, 660, [-1550, -1250, 800], [arkady[0], arkady[1], 220], 50)
    add_camera(subsystem, sequence, cuts, "DEMO_CAM_04_HEROES_AND_DENIS",
               660, DURATION, [-1900, -2250, 950], [-250, -300, 240], 40)

    unreal.EditorAssetLibrary.save_loaded_asset(sequence)
    unreal.EditorLevelLibrary.save_current_level()
    unreal.log("DEMO READY: /Game/Maps/Demo_Station")
    unreal.log("SEQUENCE READY: /Game/Cinematics/LS_Demo_Station (35 seconds, 24 fps)")
    unreal.log("NOTE: primitive greybox stand-ins only; final character assets are not included.")


if __name__ == "__main__":
    main()
