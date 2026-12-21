import argparse, base64, ctypes, json, os, re, shutil, subprocess, sys, threading, time
from pathlib import Path
from . import store as S

GIB = 1024 ** 3
STAGES = ["prepare", "ubt", "modules", "editor"]
OUTPUT_DIRS = {"Binaries", "Intermediate"}
EXIT = {"compile": 2, "disk": 3, "memory": 4, "infra": 5}

def ram_bytes():
    if os.name != "nt":
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + \
                   [(n, ctypes.c_ulonglong) for n in ("total", "a", "b", "c", "d", "e", "f")]
    s = Status(); s.length = ctypes.sizeof(s)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
    return s.total

def jobs_for(cpu, ram, per_job=1.5 * GIB, reserve=3 * GIB):
    return max(1, min(cpu, int((ram - reserve) // per_job)))

def classify(lines):
    text = "\n".join(lines)
    if re.search(r"No space left|not enough space on the disk|C1085.*space|LNK1180", text, re.I):
        return "disk"
    if re.search(r"C1060|C3859|C1076|LNK1102|out of memory|paging file is too small", text, re.I):
        return "memory"
    if re.search(r"(fatal )?error (C|LNK|CS|MSB)\d+|: error:", text):
        return "compile"
    return "infra"

class Failure(Exception):
    def __init__(self, kind, msg):
        super().__init__(msg); self.kind = kind

def kill_tree(p):
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
    else:
        os.killpg(p.pid, 9)
    p.wait()

def run(cmd, log, cwd, min_free, deadline=None):
    """Returns True when finished, False when stopped for a checkpoint."""
    log.parent.mkdir(parents=True, exist_ok=True)
    tail = []
    p = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, errors="replace",
                         start_new_session=os.name != "nt")
    def pump():
        with open(log, "a", encoding="utf-8") as f:
            for line in p.stdout:
                f.write(line); print(line, end="", flush=True)
                if re.search(r"error|memory|space", line, re.I):
                    tail.append(line); del tail[:-200]
    t = threading.Thread(target=pump, daemon=True); t.start()
    while p.poll() is None:
        if shutil.disk_usage(cwd).free < min_free:
            kill_tree(p); raise Failure("disk", "free space below limit, build stopped")
        if deadline and time.monotonic() > deadline:
            kill_tree(p); t.join(30); return False
        time.sleep(min(10, 0.2 if deadline and deadline - time.monotonic() < 10 else 2))
    t.join(30)
    if p.returncode:
        raise Failure(classify(tail), f"exit {p.returncode}, see {log}")
    return True

def walk(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in (".git", ".ueo")]
        for f in files:
            p = Path(d) / f
            if not p.is_symlink():
                yield p

def is_output(root, p):
    return bool(OUTPUT_DIRS & set(p.relative_to(root).parts[:-1]))

class Engine:
    def __init__(self, a):
        self.a = a
        self.root = Path(a.root).resolve()
        if not re.fullmatch(r"[0-9a-f]{40}", a.sha):
            raise SystemExit("--sha must be a full 40-character commit SHA")
        self.meta = self.root / ".ueo"
        self.meta.mkdir(parents=True, exist_ok=True)
        self.state_file = self.meta / "state.json"
        self.state = json.loads(self.state_file.read_text()) if self.state_file.exists() else {}
        if self.state.get("sha", a.sha) != a.sha:
            raise SystemExit("UE_ROOT holds another commit; use a different directory")
        self.state.setdefault("sha", a.sha)
        self.state.setdefault("done", [])

    def commit_state(self):
        self.state_file.write_text(json.dumps(self.state, indent=1))

    def store(self, prefix="ue-ckpt"):
        return S.GhStore(self.a.store_repo, f"{prefix}-{self.a.sha[:12]}")

    def run(self, cmd, name, deadline=None):
        return run(cmd, self.meta / "logs" / f"{name}.log", self.root,
                   self.a.min_free_gb * GIB, deadline)

    def checkpoint(self):
        # Sources come back from git; only their timestamps are saved.
        times = {p.relative_to(self.root).as_posix(): [p.stat().st_size, p.stat().st_mtime_ns]
                 for p in walk(self.root) if not is_output(self.root, p)}
        (self.meta / "mtimes.json").write_text(json.dumps(times))
        self.commit_state()
        files = [p for p in walk(self.root) if is_output(self.root, p)]
        files += [self.meta / "mtimes.json", self.state_file]
        st = self.store()
        S.save(st, self.root, files, {"kind": "ckpt", "sha": self.a.sha, "root": str(self.root)})
        S.prune(st, "ckpt")

    def restore(self):
        st = self.store(); st.ensure()
        # UBT records absolute paths, so the engine must sit at the same path.
        if not S.restore(st, "ckpt", self.root, {"sha": self.a.sha, "root": str(self.root)}):
            if S.manifests(st, "ckpt"):
                raise Failure("infra", "checkpoints exist but none could be restored")
            return
        for rel, (size, ns) in json.loads((self.meta / "mtimes.json").read_text()).items():
            p = self.root / rel
            if p.is_file() and p.stat().st_size == size:
                os.utime(p, ns=(ns, ns))
        self.state = json.loads(self.state_file.read_text())

    def prepare(self):
        token = os.environ["GH_TOKEN"]
        auth = base64.b64encode(f"x-access-token:{token}".encode()).decode()
        os.environ.update(GIT_CONFIG_COUNT="1",
                          GIT_CONFIG_KEY_0="http.https://github.com/.extraheader",
                          GIT_CONFIG_VALUE_0=f"AUTHORIZATION: basic {auth}")
        if not (self.root / ".git").exists():
            self.run(["git", "init"], "prepare")
        self.run(["git", "config", "core.longpaths", "true"], "prepare")
        url = f"https://github.com/{self.a.engine_repo}.git"
        S.retry(lambda: subprocess.run(["git", "fetch", "--depth", "1", url, self.a.sha],
                                       cwd=self.root, check=True))
        self.run(["git", "checkout", "--detach", "--force", self.a.sha], "prepare")
        exe = self.root / "Engine/Binaries/DotNET/GitDependencies/win-x64/GitDependencies.exe"
        setup = [str(exe), "--force"] + [f"--exclude={x}" for x in
                 ("Android", "IOS", "TVOS", "Mac", "Linux", "LinuxArm64")]
        for attempt in range(3):
            try:
                self.run(setup, "setup"); break
            except Failure as e:
                if e.kind != "infra" or attempt == 2:
                    raise
                time.sleep(60)

    def ubt_build(self, target, jobs):
        """Slices the build so a checkpoint is taken every --slice-minutes."""
        script = str(self.root / "Engine/Build/BatchFiles/Build.bat")
        stalls = 0
        while True:
            cmd = ["cmd", "/c", script, target, "Win64", "Development", "-WaitMutex",
                   "-NoHotReloadFromIDE", f"-MaxParallelActions={jobs}"]
            deadline = time.monotonic() + self.a.slice_minutes * 60
            before = self.count_objects()
            try:
                if self.run(cmd, target, deadline):
                    return
            except Failure as e:
                if e.kind == "memory" and jobs > 1:
                    jobs //= 2
                    print(f"::warning::out of memory, retrying with {jobs} jobs")
                    continue
                if e.kind == "compile":
                    self.checkpoint()
                raise
            for p in walk(self.root):  # half-written outputs of killed compilers
                if is_output(self.root, p) and p.suffix in (".obj", ".pch", ".lib", ".dll", ".exe") \
                        and p.stat().st_size == 0:
                    p.unlink()
            stalls = stalls + 1 if self.count_objects() <= before else 0
            if stalls >= 2:
                raise Failure("infra", "no new object files in two slices")
            self.checkpoint()

    def count_objects(self):
        return sum(1 for p in walk(self.root) if p.suffix == ".obj")

    def build(self):
        jobs = self.a.jobs or jobs_for(os.cpu_count() or 1, ram_bytes())
        free = shutil.disk_usage(self.root).free // GIB
        print(f"cpu={os.cpu_count()} ram={ram_bytes() // GIB}GiB free={free}GiB jobs={jobs}")
        if "editor" not in self.state["done"] and free < self.a.need_free_gb \
                and not self.state["done"]:
            raise Failure("disk", f"{free} GiB free, {self.a.need_free_gb} required to start")
        fresh = not self.state["done"]
        for stage in STAGES:
            if stage in self.state["done"]:
                continue
            print(f"::group::{stage}", flush=True)
            if stage == "prepare":
                self.prepare()
                if fresh:
                    self.restore()
                    if "prepare" in self.state["done"]:
                        print("::endgroup::")
                        continue
            elif stage == "ubt":
                self.run(["cmd", "/c", r"Engine\Build\BatchFiles\BuildUBT.bat"], "ubt")
            elif stage == "modules":
                for t in ("ShaderCompileWorker", "UnrealPak", "InterchangeWorker", "EpicWebHelper"):
                    self.ubt_build(t, jobs)
            else:
                self.ubt_build("UnrealEditor", jobs)
            self.state["done"].append(stage)
            self.commit_state()
            if stage != "ubt":
                self.checkpoint()
            print("::endgroup::", flush=True)

    def verify(self):
        b = self.root / "Engine/Binaries/Win64"
        need = ["UnrealEditor.exe", "UnrealEditor-Cmd.exe", "ShaderCompileWorker.exe",
                "UnrealEditor-Core.dll", "UnrealEditor-Engine.dll",
                "UnrealEditor-LevelSequence.dll", "UnrealEditor-Sequencer.dll"]
        missing = [n for n in need if not (b / n).is_file()]
        if not (self.root / "Engine/Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll").is_file():
            missing.append("UnrealBuildTool.dll")
        if not any(self.root.glob("Engine/Plugins/**/UnrealEditor-MovieRenderPipelineCore.dll")):
            missing.append("UnrealEditor-MovieRenderPipelineCore.dll")
        if missing:
            raise Failure("compile", "missing: " + ", ".join(missing))
        probe = self.meta / "probe.py"
        marker = self.meta / "probe.ok"
        marker.unlink(missing_ok=True)
        probe.write_text("import unreal\nunreal.LevelSequence\nunreal.MoviePipelineQueueSubsystem\n"
                         f"open(r'{marker}','w').write('ok')\n")
        project = Path(self.a.project).resolve() if self.a.project else self.meta / "Probe.uproject"
        if not self.a.project:
            project.write_text('{"FileVersion":3}')
        self.run([str(b / "UnrealEditor-Cmd.exe"), str(project), "-run=pythonscript",
                  f"-script={probe}", "-EnablePlugins=PythonScriptPlugin,MovieRenderPipeline",
                  "-unattended", "-nullrhi", "-nosplash", "-stdout"], "verify",
                 time.monotonic() + 3 * 3600)
        if not marker.exists():
            raise Failure("infra", "editor did not execute the probe script")
        (self.meta / "verified.json").write_text(json.dumps(
            {"sha": self.a.sha, "project": bool(self.a.project), "rendering_tested": False}))

    def package(self):
        v = self.meta / "verified.json"
        if not v.exists() or json.loads(v.read_text())["sha"] != self.a.sha:
            raise Failure("infra", "run verify first")
        files = [p for p in walk(self.root)
                 if "Intermediate" not in p.relative_to(self.root).parts and p.suffix != ".pdb"]
        st = self.store("ue-engine")
        S.save(st, self.root, files + [v], {"kind": "engine", "sha": self.a.sha, "verified": True})
        S.prune(st, "engine")

    def fetch(self):
        v = self.meta / "verified.json"
        if v.exists():
            if json.loads(v.read_text())["sha"] == self.a.sha:
                return
            raise Failure("infra", "UE_ROOT holds another engine commit; use an empty directory")
        if not S.restore(self.store("ue-engine"), "engine", self.root,
                         {"sha": self.a.sha, "verified": True}):
            raise Failure("infra", "no verified engine release for this commit")

def main(argv=None):
    ap = argparse.ArgumentParser(prog="ueo")
    ap.add_argument("command", choices=["build", "checkpoint", "verify", "package", "fetch"])
    ap.add_argument("--root", default=os.environ.get("UE_ROOT"))
    ap.add_argument("--sha", default=os.environ.get("UE_SHA", ""))
    ap.add_argument("--engine-repo", default="cuporaft001/UnrealEngine")
    ap.add_argument("--store-repo", default=os.environ.get("UE_STORE_REPO"))
    ap.add_argument("--project")
    ap.add_argument("--jobs", type=int, default=int(os.environ.get("UE_JOBS") or 0))
    ap.add_argument("--slice-minutes", type=float, default=150)
    ap.add_argument("--min-free-gb", type=int, default=25)
    ap.add_argument("--need-free-gb", type=int, default=350)
    a = ap.parse_args(argv)
    if not a.root or not a.store_repo:
        ap.error("set UE_ROOT and UE_STORE_REPO")
    try:
        getattr(Engine(a), a.command)()
    except Failure as e:
        print(f"::error title=UEO {e.kind}::{e}")
        return EXIT[e.kind]
    return 0

if __name__ == "__main__":
    sys.exit(main())
