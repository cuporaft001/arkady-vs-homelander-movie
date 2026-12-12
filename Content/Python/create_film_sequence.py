"""
UE5 Editor Python: create a starter cinematic Level Sequence and camera cuts.
Run inside Unreal Editor: Tools > Execute Python Script.
This script creates a sequence and camera actors; it does not generate character meshes,
environment art, animation, VFX, or a final rendered film.
"""
import json
import os
import unreal

ROOT = unreal.Paths.project_dir()
PLAN_PATH = os.path.join(ROOT, "Content", "Python", "film_shot_plan.json")
ASSET_PATH = "/Game/Cinematics"
ASSET_NAME = "LS_Film_Master"


def load_plan():
    with open(PLAN_PATH, "r", encoding="utf-8") as handle:
        return json.load(handle)


def create_or_replace_sequence():
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    existing = unreal.load_asset(ASSET_PATH + "/" + ASSET_NAME)
    if existing:
        unreal.EditorAssetLibrary.delete_asset(ASSET_PATH + "/" + ASSET_NAME)
    factory = unreal.LevelSequenceFactoryNew()
    sequence = tools.create_asset(ASSET_NAME, ASSET_PATH, unreal.LevelSequence, factory)
    if not sequence:
        raise RuntimeError("Could not create /Game/Cinematics/LS_Film_Master")
    return sequence


def make_binding_id(binding):
    binding_id = unreal.MovieSceneObjectBindingID()
    binding_id.set_editor_property("guid", binding.get_id())
    binding_id.set_editor_property("space", unreal.MovieSceneObjectBindingSpace.LOCAL)
    return binding_id


def main():
    level_path = "/Game/Maps/FilmMaster"
    unreal.EditorLevelLibrary.new_level(level_path)
    plan = load_plan()
    sequence = create_or_replace_sequence()
    fps = int(plan["frame_rate"])
    sequence.set_display_rate(unreal.FrameRate(numerator=fps, denominator=1))
    shots = plan["shots"]
    sequence.set_playback_start(0)
    sequence.set_playback_end(max(int(shot["end_frame"]) for shot in shots))

    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    camera_cut_track = sequence.add_master_track(unreal.MovieSceneCameraCutTrack)
    if not camera_cut_track:
        raise RuntimeError("Could not create MovieSceneCameraCutTrack")

    for shot in shots:
        location = unreal.Vector(*[float(v) for v in shot["location"]])
        rotation = unreal.Rotator(*[float(v) for v in shot["rotation"]])
        camera = actor_subsystem.spawn_actor_from_class(
            unreal.CineCameraActor, location, rotation
        )
        if not camera:
            raise RuntimeError("Could not spawn camera for " + shot["name"])
        camera.set_actor_label(shot["name"])
        camera_component = camera.get_cine_camera_component()
        camera_component.set_editor_property(
            "current_focal_length", float(shot["focal_length_mm"])
        )
        binding = sequence.add_possessable(camera)
        section = camera_cut_track.add_section()
        section.set_range(int(shot["start_frame"]), int(shot["end_frame"]))
        section.set_camera_binding_id(make_binding_id(binding))

    unreal.EditorAssetLibrary.save_loaded_asset(sequence)
    unreal.EditorLevelLibrary.save_current_level()
    unreal.log("Created cinematic sequence with {} camera shots.".format(len(shots)))
    unreal.log("Next: add environment, character assets, animation, lighting and VFX.")


if __name__ == "__main__":
    main()
