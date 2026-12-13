# Unreal Engine 5.6 — Runtime-only build track

This branch is isolated from `main`, `release`, and the earlier UE source-build probe. It targets the existing film project on `ue5-github-pipeline`.

## Goal

Build a **packaged Win64 Game target** from the command line without opening Unreal Editor. The build entry point is:

```powershell
$env:UE_ROOT = "D:\\UE_5.6"
.\\Scripts\\build_runtime.ps1
```

The script calls the engine's `Build.bat` for the `ArkadyFilm` Game target, then `RunUAT.bat BuildCookRun` to compile, cook, stage and package it. The resulting executable is written under `Artifacts/Runtime`.

## Required environment

- Installed Unreal Engine **5.6** source or binary build, including Build.bat, RunUAT.bat, UnrealBuildTool and the Win64 toolchain.
- Windows with Visual Studio C++ build tools and Windows SDK compatible with that engine build.
- Enough disk space for engine, intermediate files and packaged output.

This does **not** download Unreal Engine and does not compile the Unreal Editor target. It does not depend on Blender.

## Important production boundary

A successful packaged Game build is only the first runtime milestone. The current film scene generator at `Content/Python/create_film_sequence.py` is an **Editor Python** script; it cannot run inside a packaged Game. The current C++ module is only a minimal module entry point. Runtime-native scene creation, character assets/rigs, animation, camera sequencing, dialogue playback and frame/video capture still need implementation and testing.

The repository's 30-minute screenplay and 41-shot data remain the production source of truth. This branch does not claim that a 30-minute movie has been rendered.

## Validation

The `UE5 runtime pipeline preflight` workflow checks the project descriptor, Game target, script syntax and command-line build steps. It is a static preflight only. A real package is confirmed only when `build_runtime.ps1` runs on a Windows machine with UE 5.6 installed and reports `RUNTIME_BUILD_OK` plus an executable path and SHA-256.
