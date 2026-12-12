# UE5 Film Pipeline — real character animation test

The final film engine is **Unreal Engine 5.4**. Unity is not the production target. Blender is used only as a technical asset-preparation and animation tool inside the Google Colab pipeline.

## Character animation test — GitHub → Google Colab → UE5

The old primitive-proxy blocking script has been removed. Character animation must use the rigged Arkady, Homelander and Denis meshes.

Open the notebook in Google Colab:

[UE5Film/Colab/AVH_Colab_Character_Animation.ipynb](Colab/AVH_Colab_Character_Animation.ipynb)

The notebook:
1. Clones branch `production/30min-film-v1` from GitHub.
2. Builds the current character meshes and skeletons using the repository's asset scripts.
3. Animates the actual armatures and bones: Arkady's flight/braking/landing, Homelander's threatening advance, and Denis's retreat while protecting the phone evidence.
4. Exports three FBX files for UE5, one animated GLB, and an optional 12-second MP4 preview.
5. Checks file sizes, the GLB container, skeletons and animation clips before packaging the result.
6. Provides a separate publish step that pushes FBX/GLB/Blend/JSON exports to `colab-animation-exports/<timestamp>` without overwriting the production branch.

### Private GitHub repository access

The repository is private. Add a Colab Secret named `GITHUB_TOKEN` with a fine-grained GitHub token restricted to this repository and **Contents: Read and write** permission. Do not paste the token into notebook cells or commit it to GitHub. The notebook keeps Git authentication active for the whole runtime, performs a full (non-shallow) clone, and verifies write access with `git push --dry-run`.

### Import into Unreal Engine 5.4

Import the three FBX files from the downloaded archive into `/Game/Characters/AnimationTest`. Import each as a Skeletal Mesh with animation enabled. Check the skeleton hierarchy, material slots, scale, facing direction and animation playback before assembling the shot in Sequencer.

**Honest status:** the Colab notebook and rig-driven animation script are committed, but this environment cannot launch the user's Google Colab session. Therefore no Colab run, FBX/GLB animation artifact or MP4 render is being claimed yet. The notebook performs its own output validation when run. UE5 import and final Sequencer render are still pending.
