# UE5 cinematic assembly

## Generate the first greybox
1. Open `ArkadyVsHomelander.uproject` in Unreal Engine 5.6.
2. Ensure Python Editor Script Plugin, Sequencer Scripting and Movie Render Queue are enabled.
3. In Unreal Editor, run `Content/Python/create_film_sequence.py` via **Tools → Execute Python Script**.
4. The script creates `/Game/Maps/FilmMaster`, a six-location primitive greybox and `/Game/Cinematics/LS_Film_Master` with six camera-cut sections.

## Shot layout
The six blockout areas are arranged separately in the level: railway station, landing street, Arkady entrance, confrontation, stratosphere and industrial finale. The shot plan is 1080×1920 at 24 fps. Each current shot is a 90-second placeholder, giving a 9-minute blocking sequence, not the finished 30-minute film.

## What this pass does not do
It does not create final character meshes, likenesses, skeletons, facial rigs, cloth simulation, animation, final environment art, materials, lighting design, destruction, VFX, dialogue sync or a final render. Those require real assets and execution inside UE5. The GitHub Actions preflight validates source files only; it cannot run the UE Editor or GPU render on standard hosted runners.
