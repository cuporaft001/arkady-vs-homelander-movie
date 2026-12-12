#!/usr/bin/env python3
"""GitHub <-> Google Colab command bridge for the AVH film project.

The notebook keeps this process running in the active Colab runtime.
Commands are read from control/command.json on the colab-control branch.
Only named, built-in operations are accepted; arbitrary shell commands are not.
"""
from __future__ import annotations

import base64
import json
import os
import pathlib
import platform
import shutil
import subprocess
import sys
import tarfile
import time
import traceback
from datetime import datetime, timezone

import requests
from google.colab import userdata

REPO = "cuporaft001/arkady-vs-homelander-movie"
SOURCE_BRANCH = "colab-30min"
CONTROL_BRANCH = "colab-control"
API = f"https://api.github.com/repos/{REPO}"
POLL_SECONDS = 20
MAX_UPLOAD_FILE_BYTES = 90 * 1024 * 1024
TOKEN = os.environ.get("GITHUB_TOKEN") or userdata.get("GITHUB_TOKEN")

if not TOKEN:
    raise RuntimeError(
        "В Colab Secrets нет GITHUB_TOKEN. Добавь Fine-grained PAT "
        "с Contents: Read and write только для cuporaft001/arkady-vs-homelander-movie."
    )

session = requests.Session()
session.headers.update({
    "Accept": "application/vnd.github+json",
    "Authorization": f"Bearer {TOKEN}",
    "X-GitHub-Api-Version": "2022-11-28",
})

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()

def api_get_file(path: str) -> tuple[dict, str]:
    response = session.get(
        f"{API}/contents/{path}",
        params={"ref": CONTROL_BRANCH},
        timeout=30,
    )
    response.raise_for_status()
    item = response.json()
    raw = base64.b64decode(item["content"])
    return json.loads(raw.decode("utf-8")), item["sha"]

def api_write_file(path: str, document: dict, message: str) -> None:
    current, sha = api_get_file(path)
    encoded = json.dumps(document, ensure_ascii=False, indent=2).encode("utf-8")
    payload = {
        "message": message,
        "content": base64.b64encode(encoded).decode("ascii"),
        "sha": sha,
        "branch": CONTROL_BRANCH,
    }
    response = session.put(f"{API}/contents/{path}", json=payload, timeout=30)
    response.raise_for_status()

def run_checked(args, cwd=None, env=None, timeout=None) -> str:
    printable = " ".join(str(x) for x in args)
    print(f"$ {printable}", flush=True)
    completed = subprocess.run(
        [str(x) for x in args],
        cwd=str(cwd) if cwd else None,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout,
        check=True,
    )
    if completed.stdout:
        print(completed.stdout[-12000:], flush=True)
    return completed.stdout or ""

def diagnostics() -> dict:
    data = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "machine": platform.machine(),
        "checked_at": utc_now(),
    }
    try:
        data["nvidia_smi"] = subprocess.run(
            ["nvidia-smi"], text=True, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, timeout=15
        ).stdout[-6000:]
        data["gpu_detected"] = "NVIDIA-SMI" in data["nvidia_smi"]
    except Exception as exc:
        data["gpu_detected"] = False
        data["gpu_error"] = str(exc)
    try:
        import torch
        data["torch_version"] = torch.__version__
        data["cuda_available"] = bool(torch.cuda.is_available())
        if torch.cuda.is_available():
            data["gpu_name"] = torch.cuda.get_device_name(0)
            probe = torch.randn((512, 512), device="cuda")
            _ = probe @ probe
            torch.cuda.synchronize()
            data["cuda_matrix_test"] = "PASS"
    except Exception as exc:
        data["torch_error"] = str(exc)
    disk = shutil.disk_usage("/content")
    data["disk_free_gb"] = round(disk.free / (1024 ** 3), 2)
    return data

def validate_glb(path: pathlib.Path) -> dict:
    import struct
    raw = path.read_bytes()
    if len(raw) < 20:
        raise RuntimeError("GLB file is too small")
    magic, version, total = struct.unpack_from("<4sII", raw, 0)
    if magic != b"glTF" or version != 2 or total != len(raw):
        raise RuntimeError("Invalid GLB container header")
    chunk_len, chunk_type = struct.unpack_from("<I4s", raw, 12)
    if chunk_type != b"JSON":
        raise RuntimeError("GLB JSON chunk is missing")
    doc = json.loads(raw[20:20 + chunk_len].decode("utf-8"))
    skins = len(doc.get("skins", []))
    animations = doc.get("animations", [])
    channels = sum(len(item.get("channels", [])) for item in animations)
    if skins < 3 or not animations or channels < 15:
        raise RuntimeError(
            f"GLB validation failed: skins={skins}, "
            f"animations={len(animations)}, channels={channels}"
        )
    return {"skins": skins, "animations": len(animations), "channels": channels}

def build_animation_test(request_id: str) -> dict:
    safe_id = "".join(ch for ch in request_id if ch.isalnum() or ch in "._-")
    if not safe_id or safe_id != request_id:
        raise ValueError("request_id may contain only letters, digits, dot, underscore and dash")

    work = pathlib.Path("/content/avh-bridge-work")
    source_archive = pathlib.Path("/content/avh_source.tar.gz")
    output_archive = pathlib.Path("/content/avh_animation_outputs.tar.gz")
    if work.exists():
        shutil.rmtree(work)
    if source_archive.exists():
        source_archive.unlink()
    if output_archive.exists():
        output_archive.unlink()

    run_checked([
        "git", "clone", "--depth", "1", "--branch", SOURCE_BRANCH,
        f"https://github.com/{REPO}.git", str(work)
    ], timeout=300)

    tools_dir = work / "UE5Film" / "Tools"
    names = ["generate_characters.py", "rig_characters.py", "animate_characters.py"]
    with tarfile.open(source_archive, "w:gz") as archive:
        for name in names:
            source = tools_dir / name
            if not source.is_file():
                raise FileNotFoundError(source)
            archive.add(source, arcname=f"UE5Film/Tools/{name}")

    job_script = tools_dir / "colab_animation_job.py"
    if not job_script.is_file():
        raise FileNotFoundError(job_script)
    run_checked([sys.executable, str(job_script)], timeout=3 * 60 * 60)

    if not output_archive.is_file() or output_archive.stat().st_size < 1000:
        raise RuntimeError("Colab build did not create its output archive")

    staging = pathlib.Path("/content/avh-bridge-exports")
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    with tarfile.open(output_archive, "r:gz") as archive:
        for member in archive.getmembers():
            target = (staging / member.name).resolve()
            if staging.resolve() not in target.parents and target != staging.resolve():
                raise RuntimeError("Unsafe path in animation archive")
        archive.extractall(staging)

    required = [
        "Arkady_Homelander_Denis_AnimationTest.glb",
        "Arkady_Parovozov_AnimationTest.fbx",
        "Homelander_AnimationTest.fbx",
        "Denis_Orlov_AnimationTest.fbx",
    ]
    for name in required:
        item = staging / name
        if not item.is_file() or item.stat().st_size < 50000:
            raise RuntimeError(f"Missing or undersized animation export: {name}")

    glb_check = validate_glb(staging / required[0])

    export_branch = f"colab-animation-exports/{safe_id}"
    target_dir = work / "UE5Film" / "Exports" / "ColabAnimation" / safe_id
    target_dir.mkdir(parents=True, exist_ok=True)
    included, skipped = [], []
    for item in sorted(staging.iterdir()):
        if not item.is_file():
            continue
        if item.stat().st_size > MAX_UPLOAD_FILE_BYTES:
            skipped.append({"file": item.name, "reason": "over 90 MiB; use Git LFS or artifact storage"})
            continue
        shutil.copy2(item, target_dir / item.name)
        included.append({"file": item.name, "bytes": item.stat().st_size})

    if not included:
        raise RuntimeError("No export files were small enough to publish to GitHub")

    askpass = pathlib.Path("/content/avh-git-askpass.sh")
    askpass.write_text(
        '#!/bin/sh\ncase "$1" in\n'
        '  *Username*) printf "%s\\n" "x-access-token" ;;\n'
        '  *) printf "%s\\n" "$GITHUB_TOKEN" ;;\n'
        'esac\n',
        encoding="utf-8",
    )
    askpass.chmod(0o700)
    git_env = os.environ.copy()
    git_env.update({
        "GITHUB_TOKEN": TOKEN,
        "GIT_ASKPASS": str(askpass),
        "GIT_TERMINAL_PROMPT": "0",
    })

    run_checked(["git", "switch", "-c", export_branch], cwd=work)
    relative = str(target_dir.relative_to(work))
    run_checked(["git", "add", relative], cwd=work)
    run_checked(["git", "config", "user.name", "AVH Colab Bridge"], cwd=work)
    run_checked(["git", "config", "user.email", "colab-bridge@users.noreply.github.com"], cwd=work)
    run_checked(["git", "commit", "-m", f"Publish Colab animation test {safe_id}"], cwd=work)
    run_checked(["git", "push", "--set-upstream", "origin", export_branch], cwd=work, env=git_env, timeout=300)

    return {
        "export_branch": export_branch,
        "export_path": str(target_dir.relative_to(work)),
        "files": included,
        "skipped": skipped,
        "glb_validation": glb_check,
        "checked_at": utc_now(),
    }

def main() -> None:
    print("AVH GitHub <-> Colab bridge is online.", flush=True)
    print(f"Repository: {REPO}", flush=True)
    print(f"Control branch: {CONTROL_BRANCH}", flush=True)
    print("Allowed commands: ping, build_animation_test", flush=True)
    last_seen = None
    last_heartbeat = 0.0

    while True:
        try:
            command_doc, _ = api_get_file("control/command.json")
            request_id = str(command_doc.get("request_id", ""))
            command_name = command_doc.get("command", "none")

            if request_id and request_id != "idle" and request_id != last_seen:
                try:
                    current_status, _ = api_get_file("control/status.json")
                except Exception:
                    current_status = {}
                if current_status.get("request_id") == request_id and current_status.get("status") in {"completed", "failed"}:
                    last_seen = request_id
                    time.sleep(POLL_SECONDS)
                    continue

                last_seen = request_id
                running = {
                    "request_id": request_id,
                    "command": command_name,
                    "status": "running",
                    "started_at": utc_now(),
                    "message": "Colab accepted the request.",
                }
                api_write_file("control/status.json", running, f"Colab started {request_id}")
                print(f"Received request {request_id}: {command_name}", flush=True)

                try:
                    if command_name == "ping":
                        result = diagnostics()
                    elif command_name == "build_animation_test":
                        result = build_animation_test(request_id)
                    else:
                        raise ValueError(f"Unsupported command: {command_name}")

                    completed = {
                        "request_id": request_id,
                        "command": command_name,
                        "status": "completed",
                        "started_at": running["started_at"],
                        "finished_at": utc_now(),
                        "message": "Colab finished the request.",
                        "result": result,
                    }
                    api_write_file("control/status.json", completed, f"Colab completed {request_id}")
                    print(f"Completed request {request_id}", flush=True)
                except Exception as exc:
                    failed = {
                        "request_id": request_id,
                        "command": command_name,
                        "status": "failed",
                        "started_at": running["started_at"],
                        "finished_at": utc_now(),
                        "message": str(exc),
                        "traceback": traceback.format_exc()[-12000:],
                    }
                    api_write_file("control/status.json", failed, f"Colab failed {request_id}")
                    print(f"Request failed: {exc}", flush=True)

            now = time.time()
            if now - last_heartbeat >= 300:
                print(f"Bridge waiting for GitHub command ({utc_now()})", flush=True)
                last_heartbeat = now
            time.sleep(POLL_SECONDS)

        except KeyboardInterrupt:
            print("Bridge stopped by user.", flush=True)
            break
        except Exception as exc:
            print(f"Bridge polling error: {exc}", flush=True)
            time.sleep(60)

if __name__ == "__main__":
    main()
