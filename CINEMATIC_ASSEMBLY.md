# UE5 cinematic assembly

## Film target
- Runtime: **30:00 exactly** (1,800 seconds).
- Structure: **41 episodes**.
- Master format: 1080×1920, vertical 9:16, 24 fps.
- Russian screenplay: [SCREENPLAY_RU.md](SCREENPLAY_RU.md).
- Timeline source: `Content/Python/film_shot_plan.json`.

## Generate the current greybox
1. Open `ArkadyVsHomelander.uproject` in Unreal Engine 5.6.
2. Ensure Python Editor Script Plugin, Sequencer Scripting and Movie Render Queue are enabled.
3. In Unreal Editor, run `Content/Python/create_film_sequence.py` via **Tools → Execute Python Script**.
4. The script creates `/Game/Maps/FilmMaster`, a six-location primitive greybox and `/Game/Cinematics/LS_Film_Master` with 41 camera-cut sections spanning 43,200 frames (30 minutes at 24 fps).

## Current production status
The screenplay and editorial timeline now cover all 41 episodes and the full 30-minute runtime. The last episode is exactly 20 seconds (29:40–30:00) and contains the green portal cliffhanger.

The generated environment is still a greybox: station, street, hero entrance, confrontation area, stratosphere and industrial zone use primitive geometry. The 41 camera sections provide editorial coverage of the full timeline, but they do not automatically create final character meshes, likenesses, skeletons, facial rigs, cloth simulation, animation, final environment art, materials, lighting design, destruction, VFX, dialogue sync or a final render.

## Validation boundary
GitHub Actions checks the project descriptor, the 41-episode screenplay, continuous frame ranges, exact 30-minute duration, 41 matching camera shots, Python syntax and C++ source-file presence. Standard GitHub-hosted runners do not include Unreal Engine 5 and a dedicated rendering GPU. A green CI result therefore validates repository structure and data consistency only; it does not prove that the Unreal Editor script executes or that a film render has been produced.
