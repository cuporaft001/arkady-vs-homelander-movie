# Arkady vs Homelander — Unity Film Production

This is the visual production project for the 30-minute film. Unity is the rendering engine; Runway is not used.

## Baseline
- Unity Editor 2022.3.62f1
- URP 14
- Cinemachine 2.9.7
- Timeline 1.7.6
- Target: 1080×1920, 9:16, 24 fps, 30:00, Russian dialogue
- Music intentionally omitted for the current production pass.

## Open and generate the current blockout
1. Open this UnityFilm folder in Unity Hub using Unity 2022.3.62f1.
2. Wait for Package Manager to resolve packages.
3. Use Arkady Film → Build Station Previsualization.
4. Use Arkady Film → Build All Location Blockouts to generate the city street, stratosphere, industrial zone and bridge/railway blockout sets, plus three character proxy prefabs and simple blocking clips.
5. Run Arkady Film → Validate Generated Film Assets.
6. Run Arkady Film → Validate 30-Minute Shot Manifest to check all 41 planned sequences and the exact 30:00 schedule.

## Production data
- Assets/Film/Data/FilmShotManifest.json — structured 41-sequence timeline plan.
- Assets/Film/Scenes/ — current location blockout scenes.
- Assets/Film/Prefabs/ — current character proxies.
- Assets/Film/Animation/ — simple transform-based blocking clips.
- Assets/Film/Editor/ — builders and asset validators.

## Next stages
1. Replace proxy meshes with the canonical detailed character assets and fully rigged humanoid/facial systems.
2. Add missing sets: Vought archive/lab, lunar home, space/near-space, control room, green portal.
3. Build real shot cameras in Cinemachine and assemble 41 sequences in Timeline.
4. Animate actions, flight, facial expressions and Russian lip-sync.
5. Bind Fish Audio dialogue clips and separate effects/ambience tracks.
6. Render the complete picture from Unity and check duration, framing, visual continuity and audio sync.

## Honest current status
The existing project is a validated-by-static-review setup for early stage work: five location blockout scripts/scenes, primitive character proxies, five basic transform-based previs clips and director components. It does not yet include final detailed models, humanoid rigs, completed timelines, final locations or a rendered 30-minute film. The Unity Editor has not yet been executed in this environment, so actual import/playback is not yet confirmed.
