# Custom Unreal Engine 5.9 — Runtime build track

This branch is isolated from `main` and `release`. It targets the film project with the custom Unreal Engine source repository:

- Engine repository: `cuporaft001/UnrealEngine`
- Engine branch: `ue5-build-probe`
- Engine line: Unreal Engine 5.9
- Film project branch: `ue5-runtime-pipeline`

## Goal

Build a **packaged Win64 Game target** from the command line without opening Unreal Editor.

After the custom engine source has been bootstrapped and its required build tools are ready:

```powershell
$env:UE_ROOT = "D:\\path\\to\\UnrealEngine"
.\\Scripts\\build_runtime.ps1
```

The script verifies the engine's `Engine/Build/Build.version` is 5.9, calls `Build.bat` for the `ArkadyFilm` Game target, then calls `RunUAT.bat BuildCookRun` to compile, cook, stage and package it. The resulting executable is written under `Artifacts/Runtime`.

## Required engine preparation

The custom source repository is not yet a completed binary engine installation. Its previous Windows build successfully checked out the source, downloaded dependencies, built UnrealBuildTool and generated project files. The Unreal Editor compilation was later cancelled at 1,842 / 9,644 actions (about 19%); therefore no completed Editor binary or packaged film runtime is claimed.

Before running the film package script, the custom engine checkout must have:

- UE 5.9 source and dependencies from `Setup.bat`;
- generated UnrealBuildTool from `GenerateProjectFiles.bat`;
- Windows Visual Studio C++ build tools and Windows SDK compatible with this engine branch;
- enough disk space for intermediate files and packaged output.

The Game target can be built independently of the Editor target. This runtime track does not launch or compile `UnrealEditor`.

## Important production boundary

A successful packaged Game build is only the first runtime milestone. The current film scene generator at `Content/Python/create_film_sequence.py` is an **Editor Python** script; it cannot run inside a packaged Game. The current C++ module is only a minimal module entry point. Runtime-native scene creation, character assets/rigs, animation, camera sequencing, dialogue playback and frame/video capture still need implementation and testing.

The repository's 30-minute screenplay and 41-shot data remain the production source of truth. This branch does not claim that a 30-minute movie has been rendered.

## Validation

The `UE5 runtime pipeline preflight` workflow checks the project descriptor, UE 5.9 Game target, PowerShell syntax and documented build requirements. It is a static preflight only. A real package is confirmed only when `build_runtime.ps1` runs against the custom UE 5.9 checkout and reports `RUNTIME_BUILD_OK` plus an executable path and SHA-256.
