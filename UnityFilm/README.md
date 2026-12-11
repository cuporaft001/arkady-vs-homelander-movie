# Arkady vs Homelander — Unity Film Production

Unity is the visual production and rendering engine; no Runway step is required.

## Open and build
- Unity Editor 2022.3.62f1
- URP 14.0.11, Timeline 1.7.6, Cinemachine 2.9.7
- Master target: 1080x1920, 9:16, 24 fps, 30:00, Russian dialogue

Open the `UnityFilm` folder in Unity Hub. Run **Arkady Film → Build All Location Blockouts** if the proxy prefabs have not yet been created. Then run **Arkady Film → Build 30-Minute Cinematic Assembly**. Open `Assets/Film/Scenes/Film_Assembly.unity` and the `Assets/Film/Timelines/Film_30_Minute_Master.playable` asset. Finally run **Arkady Film → Validate 30-Minute Cinematic Assembly**.

The assembly builder reads the 41-entry shot manifest, creates a stage root for each distinct location, places the three proxy characters, generates per-shot actor blocking clips and camera moves, and assembles activation tracks for location and character cuts. The Timeline is scheduled continuously from 00:00 to 30:00.

## Status and limitations
This is the first editable previs pass using primitive environment blockouts and proxy characters. The generated moves are root transforms and simple proxy gestures, not final rigged performance. Final character meshes, skinning, facial animation, Russian lip-sync, complete VFX, detailed set dressing and audio placement remain future production work. The Unity Editor has not been run in the authoring environment, so actual playback and rendering still need a Unity-side validation.

## Main assets
- `Assets/Film/Data/FilmShotManifest.json` — canonical 41-shot edit plan.
- `Assets/Film/Editor/FilmCinematicAssemblyBuilder.cs` — scene, set, camera and actor blocking generator.
- `Assets/Film/Editor/FilmCinematicAssemblyValidator.cs` — generated assembly checks.
- `Assets/Film/Scenes/Film_Assembly.unity` — generated master assembly scene.
- `Assets/Film/Timelines/Film_30_Minute_Master.playable` — generated master Timeline.
- `Assets/Film/Animation/Generated/` — generated per-shot camera and actor clips.
