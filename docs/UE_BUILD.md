# UE Build Orchestrator

Status: orchestrator unit-tested on Linux only. **No Unreal Engine build has been run.**

## Required setup
0. Move the five files from `ci/workflows/` to `.github/workflows/` (they do not run from `ci/`).
1. Self-hosted Windows x64 runner with label `ue-builder`, running under a normal user.
   Suggested: 16+ cores, 64 GB RAM, 500 GB+ free SSD (estimate, not measured).
   Install Git, GitHub CLI, Python 3.11+, and the Visual Studio toolchain listed in the UE 5.9 requirements.
2. Repository variables:
   - `UE_ROOT`: short persistent path, e.g. `D:\ue` (default)
   - `UE_FILM_ENGINE_ROOT`: e.g. `D:\uef` (separate from `UE_ROOT`)
   - `UE_STORE_REPO`: PRIVATE repository for the Releases, default `cuporaft001/UnrealEngine` (public ones are refused)
3. Secret `ENGINE_TOKEN`: fine-grained token, Contents read on the engine repo, read/write on the store repo.
4. Actions > "UE engine build" > Run workflow (default SHA: 5.9.0, `005aa2af`).
   The button appears once the workflow file is on the default branch.

Also install once, as administrator, the VC++ redistributable from `Engine\Extras\Redist`
(the orchestrator does not run `Setup.bat`).

## Behaviour
- Every 150 minutes of compiling, UBT is stopped, a checkpoint is streamed to Releases
  (1.9 GB parts, one on disk at a time), and the build resumes.
- A checkpoint holds Binaries, Intermediate and source timestamps, not sources.
  Restore needs the same commit SHA and the same `UE_ROOT`.
- Exit codes: 2 compile, 3 disk, 4 memory, 5 infrastructure.
- A job that never starts (billing, limits, no runner) is not a compile error: read the run's annotation.
- A failed stage can be re-run; finished stages are skipped.

## Limits
- Verification uses `-nullrhi`: it does not prove that rendering works.
- The package is the built tree without Intermediate and PDB files, not a BuildGraph Installed Build.
- Checkpoint size and upload time are unknown until the first real run.
- Self-hosted runners on a public repository can run code from strangers' pull requests.
  Remove the runner or move these workflows to a private repository before going public.

## Before making the film repository public
Scan the whole history (`gitleaks git .`), rotate any key ever committed (including Fish Audio),
check private assets and LFS files. Engine binaries have their own EULA distribution conditions.
