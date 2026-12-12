# UE5 cinematic assembly

## First sequence
The first production pass is data-driven:
- `Content/Python/film_shot_plan.json` contains six vertical cinematic shots.
- `Content/Python/create_film_sequence.py` creates `/Game/Cinematics/LS_Film_Master`, spawns CineCameraActors and adds camera-cut sections.
- Run the script from Unreal Editor using **Tools → Execute Python Script** after enabling the Python Editor Script Plugin and Sequencer Scripting plugin.

## Project setup
Open `ArkadyVsHomelander.uproject` in Unreal Engine 5.6. Enable:
- Python Editor Script Plugin
- Sequencer Scripting
- Movie Render Queue

The repository does not include copyrighted character meshes or environment packs. The sequence currently contains camera staging only; character models, rigging, animation, station/city/stratosphere/industrial environments, VFX, audio sync and final render remain production tasks.

## Output target
Vertical 1080×1920, 24 fps. The current shot plan is a six-shot blocking pass, not the finished 30-minute edit.
