# Arkady vs Homelander — Unity Film Production

Unity production workspace for the 30-minute cinematic film. This is a film project, not a playable game.

## Current baseline
- Unity Editor: **2022.3.62f1**
- Render pipeline: URP 14
- Cinemachine 2.9.7
- Timeline 1.7.6
- Existing Russian Fish Audio dialogue remains in the repository's audio pipeline.

## Open
1. Open this `UnityFilm` folder in Unity Hub using Unity 2022.3.62f1.
2. Wait for Package Manager to resolve packages.
3. In the editor choose **Arkady Film → Build Station Previsualization** for the station set.
4. Choose **Arkady Film → Build All Location Blockouts** to generate the city street, stratosphere, industrial zone and bridge/railway finale scenes.
5. Open the generated scenes in `Assets/Film/Scenes/`.
6. The all-locations command runs **Arkady Film → Validate Generated Film Assets** automatically; you can rerun that check from the menu at any time.

The station command creates a greybox station set, rails, station building, signal, key light and cinematic camera. The all-locations command creates four additional greybox sets (city street, stratosphere, industrial zone and bridge/railway finale) with reusable materials, camera/light rigs, atmospheric fog and directional shadow-casting lights (soft shadows, high shadow resolution and four cascades). It also creates editable character proxy prefabs for Arkady, Homelander and Denis. These proxies are proportioned staging meshes with costume-color blocking and signature silhouette details; they are not final production models, facial rigs or skinned humanoid rigs. The animation clips are transform-based previs motions, not final combat choreography or motion capture. The aerial cloud scene intentionally uses a broad atmospheric fill rather than hard ground shadows.

## Production milestones
1. Station, street, aerial, industrial and bridge/railway blockouts.
2. Replace primitive geometry with detailed environment assets and set dressing.
3. Integrate canonical character models, rigs and animation.
4. Shot blocking and camera choreography across all three acts.
5. Dialogue timing, Foley, score, compositing and final 1080p render.

## Asset policy
Character reference designs from the production bible are canonical. Do not substitute generic character designs. Final models, rigs, facial animation and environment assets must be imported and reviewed before a final film render is claimed.

## Current limitations
The repository does not yet contain finished 3D character models, rigs, motion capture, final environments or a complete 30-minute Timeline. The current scripts establish the Unity project, five environment blockouts including the station, shadow-capable lighting, and three reusable character proxy prefabs. The editor-side validator checks that all five scenes open and contain cameras, key lights and all three character instances, and that all three prefabs contain the five expected clips. The scripts have been statically reviewed in GitHub, but the Unity Editor has not been run in this environment; the first actual editor execution and visual playback remain to be confirmed inside Unity 2022.3.62f1.