# Unity production plan — 30-minute film v1.0

**Unity is the visual production and rendering engine. Runway is not part of this pipeline.**

- Engine: Unity 2022.3.62f1
- Render pipeline: URP 14
- Camera / shot work: Cinemachine 2.9.7
- Edit / animation sequencing: Timeline 1.7.6
- Master: 1080×1920, 9:16, 24 fps, 30:00
- Language: Russian
- Music: disabled/empty during this production pass

## Sequence map
The complete structured edit plan is Assets/Film/Data/FilmShotManifest.json. It has 41 continuous sequences from 00:00 to 30:00. Each entry describes its time range, location, characters and staging brief. The matching narrative prompt reference is prompts/film_v1_shots.md; the locked dialogue and story are in script/.

| Reel | Timecode | Unity set / sequence |
|---|---:|---|
| 01 | 00:00–02:00 | Vought archive, lab footage and Denis escape |
| 02 | 02:00–05:00 | Railway station, Homelander finds witness |
| 03 | 05:00–09:00 | Lunar home, space flight, Arkady's arrival and first clash |
| 04 | 09:00–13:00 | City street chase and rescue |
| 05 | 13:00–17:00 | Stratosphere / near-space confrontation |
| 06 | 17:00–22:00 | Industrial plant, workers rescued, evidence transmitted |
| 07 | 22:00–28:30 | Final threat and direct fight; Arkady clearly overpowers Homelander |
| 08 | 28:30–29:40 | Aftermath, Denis releases proof, fourth-wall safety message |
| 09 | 29:40–30:00 | Emerald portal stinger |

## Unity-native pipeline
1. Generate/replace final character assets, rig and face controls inside Unity project. Existing *_Proxy prefabs are only blocking meshes.
2. Upgrade the five existing environment blockouts and add the Vought archive, lunar home, space transit, near-space, control room and portal sets.
3. Build camera coverage with Cinemachine and create editable Timeline sequences from the structured shot manifest.
4. Bind character animation, facial/lip-sync and VFX to those Timelines.
5. Import Fish Audio Russian voice clips and bind them to dialogue cues; generate Foley/ambience as separate layers.
6. Render the picture from Unity at 1080×1920 / 24 fps. Export dialogue/effects separately or as an aligned mix.
7. Keep the music bus empty. User adds music after picture lock.

## Validation
Unity menu: Arkady Film → Validate 30-Minute Shot Manifest checks 41 unique sequences, no gaps or overlaps, exact 00:00–30:00 duration, 1080×1920, 9:16, 24 fps, Unity as visual engine and music disabled.

The existing Arkady Film → Validate Generated Film Assets checks the current blockout scenes and proxy prefabs. Passing these checks does not prove that the visual scenes are final or the movie has been rendered.

## Current honest status
The repo currently has five environment blockout scenes, three primitive proxy prefabs, five simple transform-blocking clips and empty director components. There is no finished 30-minute Timeline, final rigged character geometry, lip-sync, complete VFX, or rendered film yet. The manifest and validator are the editorial basis for the next Unity implementation step, not a finished video.
