import unreal

FPS = 24
SECONDS = 12
PREFIX = "AVH_TEST_"

def spawn_mesh(asset_path, label, location, scale):
    asset = unreal.load_asset(asset_path)
    if not asset:
        raise RuntimeError("Missing engine mesh: " + asset_path)
    actor = unreal.EditorLevelLibrary.spawn_actor_from_object(
        asset, unreal.Vector(*location), unreal.Rotator(0, 0, 0))
    actor.set_actor_label(PREFIX + label)
    actor.set_actor_scale3d(unreal.Vector(*scale))
    return actor

def spawn_light(actor_class, label, location, rotation):
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        actor_class, unreal.Vector(*location), unreal.Rotator(*rotation))
    actor.set_actor_label(PREFIX + label)
    return actor

def animate_transform(sequence, actor, keys):
    binding = sequence.add_possessable(actor)
    track = binding.add_track(unreal.MovieScene3DTransformTrack)
    section = track.add_section()
    section.set_range(0, SECONDS * FPS)
    channels = section.get_channels()
    # UE transform channels: location XYZ, rotation XYZ, scale XYZ.
    for frame, location, rotation in keys:
        for i in range(3):
            channels[i].add_key(unreal.FrameNumber(frame), float(location[i]))
            channels[i + 3].add_key(unreal.FrameNumber(frame), float(rotation[i]))
    return binding

def animate_camera(sequence, camera):
    binding = sequence.add_possessable(camera)
    cut = sequence.add_track(unreal.MovieSceneCameraCutTrack)
    cut_section = cut.add_section()
    cut_section.set_range(0, SECONDS * FPS)
    cut_section.set_camera_binding_id(binding.get_id())
    track = binding.add_track(unreal.MovieScene3DTransformTrack)
    section = track.add_section()
    section.set_range(0, SECONDS * FPS)
    channels = section.get_channels()
    start = (-2500, -4200, 1450)
    end = (-900, -2450, 1050)
    start_rot = (-10, 28, 0)
    end_rot = (-5, 18, 0)
    for i in range(3):
        channels[i].add_key(unreal.FrameNumber(0), float(start[i]))
        channels[i].add_key(unreal.FrameNumber(SECONDS * FPS), float(end[i]))
        channels[i + 3].add_key(unreal.FrameNumber(0), float(start_rot[i]))
        channels[i + 3].add_key(unreal.FrameNumber(SECONDS * FPS), float(end_rot[i]))

def main():
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label().startswith(PREFIX):
            unreal.EditorLevelLibrary.destroy_actor(actor)

    cube = "/Engine/BasicShapes/Cube.Cube"
    sphere = "/Engine/BasicShapes/Sphere.Sphere"
    plane = "/Engine/BasicShapes/Plane.Plane"

    spawn_mesh(plane, "Rooftop", (0, 0, -20), (38, 27, 1))
    spawn_mesh(cube, "Parapet", (0, 1050, 100), (38, 1, 1))
    for i in range(10):
        height = 380 + (i % 4) * 190
        spawn_mesh(cube, "City_%02d" % i,
                   (-3100 + i * 680, 3300, height / 2),
                   (2.5, 2.5, height / 100))

    # Blocking proxies: deliberately simple; final rigged GLBs are imported later.
    ark_body = spawn_mesh(cube, "Arkady_Body", (-1700, -150, 135), (0.65, 0.48, 1.35))
    ark_head = spawn_mesh(sphere, "Arkady_Head", (-1700, -150, 325), (0.48, 0.48, 0.48))
    home_body = spawn_mesh(cube, "Homelander_Body", (950, 180, 135), (0.62, 0.46, 1.3))
    home_head = spawn_mesh(sphere, "Homelander_Head", (950, 180, 325), (0.47, 0.47, 0.47))
    denis_body = spawn_mesh(cube, "Denis_Body", (150, -1250, 110), (0.42, 0.36, 1.05))
    denis_head = spawn_mesh(sphere, "Denis_Head", (150, -1250, 265), (0.34, 0.34, 0.34))

    # Arkady flies into frame, brakes in the air, then lands between Denis and Homelander.
    ark_keys = [
        (0, (-1700, -150, 135), (0, 0, 0)),
        (72, (-1050, -150, 650), (0, 0, 0)),
        (144, (-420, -120, 470), (0, 0, 0)),
        (216, (-300, -100, 135), (0, 0, 0)),
        (288, (-300, -100, 135), (0, 0, 0)),
    ]
    for actor in (ark_body, ark_head):
        animate_transform(None, actor, []) if False else None
    # Build actor transform tracks on the sequence below.

    home_keys = [
        (0, (950, 180, 135), (0, 0, 180)),
        (96, (760, 150, 135), (0, 0, 180)),
        (192, (420, 40, 135), (0, 0, 180)),
        (288, (420, 40, 135), (0, 0, 180)),
    ]
    denis_keys = [
        (0, (150, -1250, 110), (0, 0, -10)),
        (96, (120, -1450, 110), (0, 0, -10)),
        (192, (80, -1650, 110), (0, 0, -10)),
        (288, (80, -1650, 110), (0, 0, -10)),
    ]

    sun = spawn_light(unreal.DirectionalLight, "Moon_Key", (0, 0, 1900), (-38, -35, 0))
    sun.get_component_by_class(unreal.DirectionalLightComponent).set_editor_property("intensity", 8.0)
    rim = spawn_light(unreal.RectLight, "Cold_Rim", (1200, 650, 650), (-15, 210, 0))
    rim.get_component_by_class(unreal.RectLightComponent).set_editor_property("intensity", 22000.0)

    tools = unreal.AssetToolsHelpers.get_asset_tools()
    if unreal.EditorAssetLibrary.does_asset_exist("/Game/Cinematics/LS_AVH_AnimationTest"):
        unreal.EditorAssetLibrary.delete_asset("/Game/Cinematics/LS_AVH_AnimationTest")
    sequence = tools.create_asset(
        "LS_AVH_AnimationTest", "/Game/Cinematics",
        unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    sequence.set_display_rate(unreal.FrameRate(FPS, 1))
    sequence.set_playback_start(0)
    sequence.set_playback_end(SECONDS * FPS)

    for actor in (ark_body, ark_head):
        animate_transform(sequence, actor, ark_keys)
    for actor in (home_body, home_head):
        animate_transform(sequence, actor, home_keys)
    for actor in (denis_body, denis_head):
        animate_transform(sequence, actor, denis_keys)

    camera = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.CineCameraActor, unreal.Vector(-2500, -4200, 1450),
        unreal.Rotator(-10, 28, 0))
    camera.set_actor_label(PREFIX + "CineCamera")
    animate_camera(sequence, camera)

    unreal.EditorAssetLibrary.save_loaded_asset(sequence)
    unreal.EditorLevelLibrary.save_current_level()
    unreal.log("[AVH] Animation test created: 12 seconds, 24 fps.")
    unreal.log("[AVH] Blocking only: Arkady fly-in/landing, Homelander advance, Denis retreat, camera push-in.")
    unreal.log("[AVH] Open /Game/Cinematics/LS_AVH_AnimationTest in Sequencer.")

if __name__ == "__main__":
    main()
