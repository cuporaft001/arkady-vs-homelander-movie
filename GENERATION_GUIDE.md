# Production guide — 30-minute film v1.0

## Main pipeline: Unity
**We are making the film in Unity. Runway is not required and is not part of this project.**

- Unity 2022.3.62f1 + URP 14 is the visual engine.
- Cinemachine 2.9.7 handles camera rigs and shot composition.
- Timeline 1.7.6 is the intended editor for shot sequencing, character performance and dialogue cues.
- Output target is vertical 1080×1920 at 24 fps, 30 minutes.
- The 41-sequence master plan is UnityFilm/Assets/Film/Data/FilmShotManifest.json.
- The narrative prompts and visual staging notes are prompts/film_v1_shots.md.
- The locked scenario is in script/scene_00_window.md through script/scene_03_act3.md.

## Character/story lock
- Arkady is canonically stronger than Homelander and retains all supplied powers.
- Denis Orlov is a normal human witness with the original recording.
- Homelander is defeated directly by Arkady and survives.
- The green Rick-and-Morty-style portal appears only in the final 20 seconds.
- Dialogue is Russian. No music is generated or added.

## Unity Editor workflow
1. Open UnityFilm in Unity 2022.3.62f1.
2. Run Arkady Film → Build Station Previsualization and Arkady Film → Build All Location Blockouts to create the current greybox stages and proxy characters.
3. Run Arkady Film → Validate Generated Film Assets to check those assets.
4. Run Arkady Film → Validate 30-Minute Shot Manifest to validate the 41-sequence timing map.
5. Replace the three proxy prefabs with reviewed canonical models and humanoid/facial rigs.
6. Complete the missing sets, then create Cinemachine camera coverage and Timeline tracks per sequence.
7. Bind the Russian dialogue clips and character animation to timeline cues; keep Foley/ambience separate.
8. Render the complete picture from Unity. Keep music absent so the user's soundtrack can be added later.

## Voice production — Fish Audio
GitHub Actions workflow: Generate Russian dialogue package (no music).

The workflow uses the three existing character voice IDs. It requires a valid FISH_API_KEY GitHub Actions secret; never paste API keys into chat or source files. It generates per-line audio, a timing manifest and Russian SRT subtitles. It does not create pictures or a fake movie from dialogue cards.

If the Fish Audio key previously exposed in chat has not been rotated, revoke it and use a newly generated key in the GitHub secret.

## Current limitation
The Unity project currently contains five environment blockout scenes, three primitive proxy prefabs, five simple transform-based previs clips and director components without completed 30-minute timelines. The Unity Editor has not yet been run in the current environment. No final 30-minute video should be claimed until models, rigs, timelines, renders and audio synchronization have all been reviewed.
