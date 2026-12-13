"""
UE5.9 Editor Python: build a primitive environment blockout and cinematic camera sequence.
Run from Unreal Editor: Tools > Execute Python Script.
This is a greybox/blocking pass. It does not create final character assets, materials,
animation, VFX, sound synchronization or a finished film.
"""
import json
import os
import unreal

ROOT = unreal.Paths.project_dir()
PLAN_PATH = os.path.join(ROOT, "Content", "Python", "film_shot_plan.json")
ASSET_PATH = "/Game/Cinematics"
ASSET_NAME = "LS_Film_Master"

MESHES = {
    "cube": "/Engine/BasicShapes/Cube.Cube",
    "cylinder": "/Engine/BasicShapes/Cylinder.Cylinder",
    "sphere": "/Engine/BasicShapes/Sphere.Sphere",
}


def load_plan():
    with open(PLAN_PATH, "r", encoding="utf-8") as handle:
        return json.load(handle)


def spawn_mesh(subsystem, mesh_key, label, location, scale, rotation=None):
    mesh = unreal.load_asset(MESHES[mesh_key])
    if not mesh:
        raise RuntimeError("Missing engine basic mesh: " + MESHES[mesh_key])
    rotation = rotation or unreal.Rotator(0.0, 0.0, 0.0)
    actor = subsystem.spawn_actor_from_class(
        unreal.StaticMeshActor, unreal.Vector(*location), rotation
    )
    if not actor:
        raise RuntimeError("Could not spawn blockout mesh: " + label)
    actor.static_mesh_component.set_static_mesh(mesh)
    actor.set_actor_scale3d(unreal.Vector(*scale))
    actor.set_actor_label(label)
    return actor


def cube(subsystem, label, location, scale):
    return spawn_mesh(subsystem, "cube", label, location, scale)


def cylinder(subsystem, label, location, scale):
    return spawn_mesh(subsystem, "cylinder", label, location, scale)


def build_station(subsystem):
    cube(subsystem, "STATION_Ground", [0, 0, -35], [34, 24, 0.7])
    cube(subsystem, "STATION_Platform_North", [0, 430, 20], [25, 4.5, 0.4])
    cube(subsystem, "STATION_Platform_South", [0, -430, 20], [25, 4.5, 0.4])
    cube(subsystem, "STATION_Rail_Left", [0, -110, 0], [32, 0.12, 0.12])
    cube(subsystem, "STATION_Rail_Right", [0, 110, 0], [32, 0.12, 0.12])
    cube(subsystem, "STATION_Building", [-950, 650, 260], [8, 3, 5.2])
    cube(subsystem, "STATION_Roof", [-950, 650, 560], [9, 3.8, 0.35])
    for x in (-650, -250, 150, 550):
        cube(subsystem, "STATION_Canopy_Pillar", [x, 430, 180], [0.18, 0.18, 3.6])
    cube(subsystem, "SIGNAL_Post", [900, 180, 260], [0.16, 0.16, 5.2])
    spawn_mesh(subsystem, "sphere", "SIGNAL_Red_Lamp", [900, 180, 540], [0.55, 0.55, 0.55])


def build_street(subsystem):
    x = 6000
    cube(subsystem, "STREET_Road", [x, 0, -35], [36, 24, 0.7])
    for i, y in enumerate((-950, 950)):
        cube(subsystem, "STREET_Building_Block_" + str(i), [x - 950, y, 420], [7, 3, 8.4])
        cube(subsystem, "STREET_Building_Block_" + str(i+2), [x + 950, y, 320], [6, 3, 6.4])
    cube(subsystem, "STREET_Damaged_Vehicle_Blockout", [x + 150, -100, 90], [2.4, 1.1, 0.9])


def build_entrance(subsystem):
    x = 12000
    cube(subsystem, "ENTRANCE_Ground", [x, 0, -35], [28, 20, 0.7])
    cube(subsystem, "ENTRANCE_Backdrop", [x, 650, 260], [10, 0.5, 5.2])
    cube(subsystem, "ENTRANCE_Signal_Pole", [x + 650, 120, 230], [0.15, 0.15, 4.6])
    spawn_mesh(subsystem, "sphere", "ENTRANCE_Red_Signal", [x + 650, 120, 470], [0.45, 0.45, 0.45])


def build_confrontation(subsystem):
    x = 18000
    cube(subsystem, "DUEL_Ground", [x, 0, -35], [30, 22, 0.7])
    cube(subsystem, "DUEL_Backdrop_Left", [x - 800, 700, 250], [4, 0.4, 5])
    cube(subsystem, "DUEL_Backdrop_Right", [x + 800, 700, 250], [4, 0.4, 5])


def build_stratosphere(subsystem):
    x = 24000
    spawn_mesh(subsystem, "sphere", "SKY_Earth_Horizon_Blockout", [x, 900, 1000], [28, 28, 28])
    for i, offset in enumerate((-900, -300, 400, 1000)):
        spawn_mesh(subsystem, "sphere", "SKY_Cloud_Blockout_" + str(i),
                   [x + offset, 200, 1250 + (i % 2) * 180], [5, 2.5, 1.2])


def build_industrial(subsystem):
    x = 30000
    cube(subsystem, "FACTORY_Ground", [x, 0, -35], [36, 26, 0.7])
    for i, offset in enumerate((-900, 0, 900)):
        cylinder(subsystem, "FACTORY_Tank_" + str(i), [x + offset, 500, 300], [2.4, 2.4, 6])
        cube(subsystem, "FACTORY_Tank_Leg_" + str(i), [x + offset, 500, 80], [2.8, 2.8, 0.3])
    cube(subsystem, "FACTORY_Crane_Beam", [x, 850, 850], [15, 0.35, 0.35])
    cube(subsystem, "FACTORY_Crane_Left", [x - 1300, 850, 420], [0.35, 0.35, 8.4])
    cube(subsystem, "FACTORY_Crane_Right", [x + 1300, 850, 420], [0.35, 0.35, 8.4])


def build_environment(subsystem):
    build_station(subsystem)
    build_street(subsystem)
    build_entrance(subsystem)
    build_confrontation(subsystem)
    build_stratosphere(subsystem)
    build_industrial(subsystem)


def create_sequence():
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    asset_name = ASSET_PATH + "/" + ASSET_NAME
    existing = unreal.load_asset(asset_name)
    if existing:
        unreal.EditorAssetLibrary.delete_asset(asset_name)
    sequence = tools.create_asset(
        ASSET_NAME, ASSET_PATH, unreal.LevelSequence, unreal.LevelSequenceFactoryNew()
    )
    if not sequence:
        raise RuntimeError("Could not create " + asset_name)
    return sequence


def make_binding_id(binding):
    binding_id = unreal.MovieSceneObjectBindingID()
    binding_id.set_editor_property("guid", binding.get_id())
    binding_id.set_editor_property("space", unreal.MovieSceneObjectBindingSpace.LOCAL)
    return binding_id


def main():
    plan = load_plan()
    if not unreal.EditorLevelLibrary.new_level("/Game/Maps/FilmMaster"):
        raise RuntimeError("Could not create /Game/Maps/FilmMaster")
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    build_environment(subsystem)

    sequence = create_sequence()
    fps = int(plan["frame_rate"])
    sequence.set_display_rate(unreal.FrameRate(numerator=fps, denominator=1))
    shots = plan["shots"]
    sequence.set_playback_start(0)
    sequence.set_playback_end(max(int(s["end_frame"]) for s in shots))
    cut_track = sequence.add_master_track(unreal.MovieSceneCameraCutTrack)
    if not cut_track:
        raise RuntimeError("Could not create camera cut track")

    for shot in shots:
        location = unreal.Vector(*[float(v) for v in shot["location"]])
        target = unreal.Vector(*[float(v) for v in shot["target"]])
        rotation = unreal.MathLibrary.find_look_at_rotation(location, target)
        camera = subsystem.spawn_actor_from_class(unreal.CineCameraActor, location, rotation)
        if not camera:
            raise RuntimeError("Could not spawn camera for " + shot["name"])
        camera.set_actor_label(shot["name"])
        camera.get_cine_camera_component().set_editor_property(
            "current_focal_length", float(shot["focal_length_mm"])
        )
        binding = sequence.add_possessable(camera)
        section = cut_track.add_section()
        section.set_range(int(shot["start_frame"]), int(shot["end_frame"]))
        section.set_camera_binding_id(make_binding_id(binding))

    unreal.EditorAssetLibrary.save_loaded_asset(sequence)
    unreal.EditorLevelLibrary.save_current_level()
    unreal.log("Created FilmMaster greybox and {} camera shots.".format(len(shots)))
    unreal.log("Greybox only: replace primitives with approved meshes, materials, animation and VFX.")


if __name__ == "__main__":
    main()
