# UE5 + GitHub production pipeline

## Decision
Unreal Engine 5 remains the film engine. GitHub is the sole project platform and source of truth. GitHub Actions performs repository-side automation and validation.

## Current repository state
- `ArkadyVsHomelander.uproject` is the UE 5.9 project descriptor.
- `Source/ArkadyFilm` contains the minimal C++ game/editor targets.
- Existing scripts under `build/` remain available for dialogue and animatic generation.
- Existing `UnityFilm/` files are retained as legacy material; they are not the film's engine.
- `.github/workflows/ue5-preflight.yml` validates the descriptor, C++ scaffold and Python syntax.

## Honest execution boundary
Standard GitHub-hosted Actions runners do not include Unreal Engine 5 or a dedicated GPU. The preflight workflow therefore does not pretend to compile UE5 or render frames. A real UE5 build/render requires an authorized runner with a licensed UE installation and suitable GPU; this repository does not provision or pay for one.

## Next production milestones
1. Add the UE5 level and cinematic assembly pipeline (Sequencer / Movie Render Queue).
2. Add source-controlled configuration and small project assets.
3. Keep large binary assets out of Git history unless Git LFS capacity is explicitly available.
4. When a real UE5 runner is available, add a separate build/render workflow and verify its output artifacts.

## Secrets
Never commit Fish Audio API keys. Store them only in GitHub Actions repository secrets. Voice IDs are identifiers, not API credentials.