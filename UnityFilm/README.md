# Arkady vs Homelander — Unity Film Production

Unity is the visual production and rendering engine; no Runway step is required.

## Open and build
- Unity Editor 2022.3.62f1
- URP 14.0.11, Timeline 1.7.6, Cinemachine 2.9.7
- Master target: 1080x1920, 9:16, 24 fps, 30:00, Russian dialogue

To use the detailed Denis model already prepared for this film, copy the `Assets/Film/Models/Characters` folder from the supplied Denis character archive into `UnityFilm/Assets/Film/Models/Characters`, keeping the OBJ and MTL files together, then let Unity import the OBJ. The assembly builder will prefer that model over Denis's simple proxy. If it is absent, the proxy is used. It also creates saved Generic Avatar assets for the three staged characters and the camera rig, so Unity Timeline can animate their transform hierarchies.

Open the `UnityFilm` folder in Unity Hub. Run **Arkady Film → Build All Location Blockouts** if the proxy prefabs have not yet been created. Then run **Arkady Film → Build 30-Minute Cinematic Assembly**. Open `Assets/Film/Scenes/Film_Assembly.unity` and the `Assets/Film/Timelines/Film_30_Minute_Master.playable` asset. Finally run **Arkady Film → Validate 30-Minute Cinematic Assembly**. Install FFmpeg and run **Arkady Film → Render 8-Second Preview MP4** as the first quality check; use **Arkady Film → Render Full 30-Minute MP4** only after reviewing the preview.

The assembly builder reads the 41-entry shot manifest, creates a stage root for each distinct location, places the three proxy characters, generates per-shot actor blocking clips and camera moves, and assembles activation tracks for location and character cuts. The Timeline is scheduled continuously from 00:00 to 30:00.

## Status and limitations
This is the first editable previs pass using primitive environment blockouts and proxy characters. The generated moves are root transforms and simple proxy gestures, not final rigged performance. The render utility streams 1080x1920 RGBA frames from the Unity camera into FFmpeg; it creates an 8-second preview or a full 30-minute H.264 MP4. Final character meshes, skinning, facial animation, Russian lip-sync, complete VFX and detailed set dressing remain future production work. To include dialogue in the MP4, extract `dialogue_mix_30min.mp3` from the 30-minute dialogue ZIP and place it at `Assets/Film/Audio/dialogue_mix_30min.mp3`. Place an optional 30-minute score mix at `Assets/Film/Audio/music_mix_30min.mp3`; the renderer mixes it under dialogue at 28% volume. If only one audio file is present, it is muxed alone; without either file the renderer exports video only. The Unity Editor has not been run in the authoring environment, so actual playback and rendering still need a Unity-side validation.

## Main assets
- `Assets/Film/Data/FilmShotManifest.json` — canonical 41-shot edit plan.
- `Assets/Film/Editor/FilmCinematicAssemblyBuilder.cs` — scene, set, camera and actor blocking generator.
- `Assets/Film/Editor/FilmCinematicAssemblyValidator.cs` — generated assembly checks.
- `Assets/Film/Editor/FilmRenderPipeline.cs` — preview and full MP4 renderer; requires FFmpeg on PATH or the `FFMPEG_PATH` environment variable.
- `Assets/Film/Scenes/Film_Assembly.unity` — generated master assembly scene.
- `Assets/Film/Timelines/Film_30_Minute_Master.playable` — generated master Timeline.
- `Assets/Film/Animation/Generated/` — generated per-shot camera and actor clips.
