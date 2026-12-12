import unreal
FPS = 24
SECONDS = 8

def spawn(asset_path, label, loc, scale):
    asset = unreal.load_asset(asset_path)
    if not asset: raise RuntimeError("Missing engine asset: " + asset_path)
    actor = unreal.EditorLevelLibrary.spawn_actor_from_object(asset, unreal.Vector(*loc), unreal.Rotator(0,0,0))
    actor.set_actor_label("AVH_" + label)
    actor.set_actor_scale3d(unreal.Vector(*scale))
    return actor

def main():
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label().startswith("AVH_"): unreal.EditorLevelLibrary.destroy_actor(a)
    cube="/Engine/BasicShapes/Cube.Cube"; sphere="/Engine/BasicShapes/Sphere.Sphere"; plane="/Engine/BasicShapes/Plane.Plane"
    spawn(plane,"Rooftop",(0,0,0),(35,24,1))
    spawn(cube,"Parapet",(0,1050,110),(35,1,1.1))
    for i in range(9):
        h=350+(i%4)*170
        spawn(cube,"City_%02d"%i,(-2600+i*650,3200,h/2),(2.2,2.2,h/100))
    def character(name,x,y,z,body,head):
        spawn(cube,name+"_Body",(x,y,z+95),body)
        spawn(sphere,name+"_Head",(x,y,z+235),head)
    character("Arkady",-900,-200,0,(.65,.48,1.25),(.48,.48,.48))
    character("Homelander",900,250,0,(.62,.46,1.25),(.47,.47,.47))
    character("Denis",100,-1250,0,(.42,.36,1.0),(.34,.34,.34))
    sun=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.DirectionalLight,unreal.Vector(0,0,1800),unreal.Rotator(-38,-35,0))
    sun.set_actor_label("AVH_Moon_Key")
    sun.get_component_by_class(unreal.DirectionalLightComponent).set_editor_property("intensity",8.0)
    warm=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.RectLight,unreal.Vector(1200,600,500),unreal.Rotator(-15,210,0))
    warm.set_actor_label("AVH_Warm_Rim")
    warm.get_component_by_class(unreal.RectLightComponent).set_editor_property("intensity",18000.0)
    seq=unreal.AssetToolsHelpers.get_asset_tools().create_asset("LS_AVH_FirstConfrontation","/Game/Cinematics",unreal.LevelSequence,unreal.LevelSequenceFactoryNew())
    seq.set_display_rate(unreal.FrameRate(FPS,1)); seq.set_playback_start(0); seq.set_playback_end(SECONDS*FPS)
    cam=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.CineCameraActor,unreal.Vector(-2300,-3400,1250),unreal.Rotator(-8,30,0))
    cam.set_actor_label("AVH_CineCamera")
    binding=seq.add_possessable(cam)
    cut=seq.add_track(unreal.MovieSceneCameraCutTrack); section=cut.add_section(); section.set_range(0,SECONDS*FPS); section.set_camera_binding_id(binding.get_id())
    track=seq.add_track(unreal.MovieScene3DTransformTrack,binding); sec=track.add_section(); sec.set_range(0,SECONDS*FPS)
    channels=sec.get_channels()
    start=(-2300,-3400,1250); end=(-650,-2100,850)
    for ch,a,b in zip(channels[:3],start,end): ch.add_key(unreal.FrameNumber(0),a); ch.add_key(unreal.FrameNumber(SECONDS*FPS),b)
    for ch,a,b in zip(channels[3:6],(-8,30,0),(-4,12,0)): ch.add_key(unreal.FrameNumber(0),a); ch.add_key(unreal.FrameNumber(SECONDS*FPS),b)
    unreal.EditorAssetLibrary.save_loaded_asset(seq); unreal.EditorLevelLibrary.save_current_level()
    unreal.log("[AVH UE5] Created 8-second, 24-fps rooftop confrontation sequence.")
    unreal.log("[AVH UE5] Character meshes are blocking proxies, not final models.")

if __name__=="__main__": main()
