"""Streaming TAR <-> fixed-size parts in GitHub Releases. The manifest is uploaded last."""
import hashlib, io, json, os, re, shutil, subprocess, tarfile, tempfile, time
from pathlib import Path

PART_SIZE = 1_900_000_000
MTIME = "UEO.mtime_ns"

def retry(fn, attempts=4, delay=15):
    for i in range(attempts):
        try:
            return fn()
        except subprocess.CalledProcessError:
            if i == attempts - 1:
                raise
            time.sleep(delay * 2 ** i)

def gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout

class GhStore:
    def __init__(self, repo, tag):
        self.repo, self.tag = repo, tag
        # Engine binaries must never land in a public repository by accident.
        if retry(lambda: gh("api", f"repos/{repo}", "--jq", ".private")).strip() != "true":
            raise SystemExit(f"REFUSED: storage repository {repo} is not private")

    def ensure(self):
        try:
            gh("release", "view", self.tag, "-R", self.repo)
        except subprocess.CalledProcessError:
            retry(lambda: gh("release", "create", self.tag, "-R", self.repo,
                             "--prerelease", "--notes", "UE orchestrator data"))

    def put(self, path):
        retry(lambda: gh("release", "upload", self.tag, str(path), "-R", self.repo, "--clobber"))

    def get(self, name, dest):
        retry(lambda: gh("release", "download", self.tag, "-R", self.repo,
                         "-p", name, "-D", str(dest), "--clobber"))
        return Path(dest) / name

    def names(self):
        out = retry(lambda: gh("release", "view", self.tag, "-R", self.repo, "--json", "assets"))
        return [a["name"] for a in json.loads(out)["assets"]]

    def delete(self, name):
        retry(lambda: gh("release", "delete-asset", self.tag, name, "-R", self.repo, "--yes"))

class PartWriter(io.RawIOBase):
    """Holds at most one part on disk; uploads and deletes it before starting the next."""
    def __init__(self, store, gen, tmp, size):
        self.store, self.gen, self.tmp, self.size = store, gen, Path(tmp), size
        self.parts, self.f, self.n, self.h = [], None, 0, None

    def writable(self):
        return True

    def write(self, data):
        view = memoryview(data)
        total = len(view)
        while view:
            if self.f is None:
                name = f"{self.gen}.part{len(self.parts):04d}"
                self.f, self.n, self.h = open(self.tmp / name, "wb"), 0, hashlib.sha256()
            chunk = view[: self.size - self.n]
            self.f.write(chunk)
            self.h.update(chunk)
            self.n += len(chunk)
            view = view[len(chunk):]
            if self.n == self.size:
                self.flush_part()
        return total

    def flush_part(self):
        if self.f is None:
            return
        self.f.close()
        path = Path(self.f.name)
        self.store.put(path)
        self.parts.append({"name": path.name, "size": self.n, "sha256": self.h.hexdigest()})
        path.unlink()
        self.f = None

class PartReader(io.RawIOBase):
    def __init__(self, store, parts, tmp):
        self.store, self.todo, self.tmp, self.f = store, list(parts), Path(tmp), None

    def readable(self):
        return True

    def readinto(self, buf):
        while True:
            if self.f is None:
                if not self.todo:
                    return 0
                meta = self.todo.pop(0)
                path = self.store.get(meta["name"], self.tmp)
                h = hashlib.sha256()
                with open(path, "rb") as f:
                    for block in iter(lambda: f.read(1 << 22), b""):
                        h.update(block)
                if path.stat().st_size != meta["size"] or h.hexdigest() != meta["sha256"]:
                    raise ValueError(f"corrupt part {meta['name']}")
                self.f = open(path, "rb")
            n = self.f.readinto(buf)
            if n:
                return n
            self.f.close()
            os.unlink(self.f.name)
            self.f = None

def save(store, root, files, meta, tmp=None, part_size=PART_SIZE):
    root = Path(root)
    store.ensure()
    gen = f"{meta['kind']}-{time.time_ns()}"
    with tempfile.TemporaryDirectory(dir=tmp) as td:
        w = PartWriter(store, gen, td, part_size)
        with tarfile.open(fileobj=w, mode="w|", format=tarfile.PAX_FORMAT) as tar:
            for p in files:
                info = tar.gettarinfo(str(p), arcname=p.relative_to(root).as_posix())
                if not info.isreg():
                    continue
                info.pax_headers = {MTIME: str(p.stat().st_mtime_ns)}
                with open(p, "rb") as f:
                    tar.addfile(info, f)
        w.flush_part()
        manifest = Path(td) / f"{gen}.manifest.json"
        manifest.write_text(json.dumps({**meta, "parts": w.parts}))
        store.put(manifest)
    return gen

def manifests(store, kind):
    pat = re.compile(rf"^{kind}-(\d+)\.manifest\.json$")
    found = [(int(m[1]), n) for n in store.names() if (m := pat.match(n))]
    return [n for _, n in sorted(found, reverse=True)]

def load_manifest(store, name, expect, td):
    m = json.loads(store.get(name, td).read_text())
    for key, value in expect.items():
        if m.get(key) != value:
            raise ValueError(f"{name}: {key} is {m.get(key)!r}, expected {value!r}")
    return m

def extract(store, manifest, root, td):
    root = Path(root).resolve()
    reader = io.BufferedReader(PartReader(store, manifest["parts"], td), 1 << 22)
    with tarfile.open(fileobj=reader, mode="r|") as tar:
        for info in tar:
            dest = (root / info.name).resolve()
            if not info.isreg() or not dest.is_relative_to(root):
                raise ValueError(f"unsafe entry {info.name}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tar.extractfile(info) as src, open(dest, "wb") as out:
                shutil.copyfileobj(src, out, 1 << 22)
            ns = int(info.pax_headers[MTIME])
            os.utime(dest, ns=(ns, ns))

def restore(store, kind, root, expect, tmp=None):
    """Newest generation first; falls back to the previous one if it is damaged."""
    for name in manifests(store, kind):
        with tempfile.TemporaryDirectory(dir=tmp) as td:
            try:
                m = load_manifest(store, name, expect, td)
                extract(store, m, root, td)
                return m
            except (ValueError, tarfile.TarError, subprocess.CalledProcessError) as e:
                print(f"::warning::cannot restore {name}: {e}")
    return None

def prune(store, kind, keep=2):
    for name in manifests(store, kind)[keep:]:
        gen = name.removesuffix(".manifest.json")
        store.delete(name)
        for n in store.names():
            if n.startswith(gen + ".part"):
                store.delete(n)
