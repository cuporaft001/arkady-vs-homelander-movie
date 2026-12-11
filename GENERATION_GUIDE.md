# Production guide — 30-minute film v1.0

## Current story lock
The shooting script is in `script/scene_00_window.md` through `script/scene_03_act3.md`. The current canon and character rules are in `01_production_bible.md`. The cinematic prompt plan is `prompts/film_v1_shots.md`.

- Arkady is canonically stronger than Homelander and keeps all stated powers.
- Denis Orlov is an ordinary human witness with the original recording.
- Homelander is defeated by Arkady directly and is not killed.
- The green Rick-and-Morty-style portal appears only in the final 20 seconds.
- Dialogue is Russian. Music is intentionally excluded.

## Voice production
GitHub Actions workflow: **Generate Russian dialogue package (no music)**.

1. Open the repository's Actions tab.
2. Select the workflow and tap **Run workflow**.
3. The workflow requires a valid `FISH_API_KEY` secret in repository Settings → Secrets and variables → Actions.
4. It generates three voices using the voice IDs already recorded in the workflow, then creates a dialogue manifest and Russian SRT subtitles.
5. The artifact contains individual voice clips, combined dialogue and subtitles. It does not contain music or a fake dialogue-card movie.

Never paste an API key into chat or commit it to the repository. If the Fish Audio key previously exposed in chat has not been rotated, revoke it and use a newly generated key in the GitHub secret.

## Cinematic video generation
The 41 blocks in `prompts/film_v1_shots.md` are the shot-generation plan, not completed clips. To create real moving footage, connect a video-generation provider such as Runway in ChatGPT and generate short clips from the corresponding blocks.

Recommended sequence:
1. Start with the prologue and the first station-arrival shots to validate visual continuity.
2. Use the same Arkady, Homelander and Denis reference images for every generation batch.
3. Generate one clear action per clip; use close-ups and reaction shots separately when character designs drift.
4. Review the result against the continuity checklist before moving on.
5. Assemble the moving shots with the separately generated dialogue and effects. Leave the music track empty so the user's own music can be added later.

Do not use the former dialogue-card animatic as the finished film. The final deliverable must contain moving scenes, stable character designs and synchronized Russian dialogue.
