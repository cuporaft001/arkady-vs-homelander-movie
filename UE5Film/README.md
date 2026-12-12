# UE5 Film Pipeline — animation test

The target engine is Unreal Engine 5.4. Unity is not the production target; Blender is auxiliary for model preparation and rigging.

## 12-second animation blocking test

Run `Content/Python/create_first_shot.py` from the UE5 Python console after opening `ArkadyVsHomelander.uproject`.

The script creates `/Game/Cinematics/LS_AVH_AnimationTest` at 24 fps:
- Arkady flies into frame, brakes in the air and lands in front of Denis.
- Homelander advances toward them.
- Denis retreats while keeping distance.
- The CineCamera performs a slow push-in.
- Rooftop, city silhouettes and moonlit key/rim lighting establish the scene.

**Important:** this is a blocking test using primitive proxy meshes. It is not the final character animation and does not yet use the rigged GLB character models. The script has been committed, but it has not been executed in Unreal Engine in this environment. No rendered video is claimed yet.

## Run and inspect

1. Open `ArkadyVsHomelander.uproject` in Unreal Engine 5.4.
2. Ensure Python Editor Script Plugin and Sequencer Scripting are enabled.
3. Run `Content/Python/create_first_shot.py` in the UE Python console.
4. Open `/Game/Cinematics/LS_AVH_AnimationTest` in Sequencer and scrub the 12-second timeline.
5. Check actor tracks, framing and motion before rendering through Movie Render Queue.

Colab does not include Unreal Engine by default. A real UE 5.4 editor binary and its Python/Sequencer support must be verified before claiming that UE renders run in Colab.
