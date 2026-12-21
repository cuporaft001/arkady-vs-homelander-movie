import os, shutil, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "tools"))
from ueo import store as S
from ueo.__main__ import classify, jobs_for, run, Failure, GIB

class Dir:
    def __init__(self, p): self.p = Path(p)
    def ensure(self): self.p.mkdir(exist_ok=True)
    def put(self, f): shutil.copy(f, self.p)
    def get(self, n, d): return Path(shutil.copy(self.p / n, d))
    def names(self): return os.listdir(self.p)
    def delete(self, n): (self.p / n).unlink()

class T(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp())
        self.src = self.t / "src"; (self.src / "a/b").mkdir(parents=True)
        self.f = self.src / "a/b/x.obj"; self.f.write_bytes(os.urandom(50_000))
        os.utime(self.f, ns=(1_700_000_000_123_456_700,) * 2)
        self.st = Dir(self.t / "rel")

    def save(self):
        S.save(self.st, self.src, [self.f], {"kind": "ckpt", "sha": "s"}, part_size=7000)

    def test_roundtrip_and_mtime(self):
        self.save()
        self.assertTrue(S.restore(self.st, "ckpt", self.t / "out", {"sha": "s"}))
        out = self.t / "out/a/b/x.obj"
        self.assertEqual(out.read_bytes(), self.f.read_bytes())
        self.assertEqual(out.stat().st_mtime_ns, self.f.stat().st_mtime_ns)

    def test_wrong_sha_rejected(self):
        self.save()
        self.assertIsNone(S.restore(self.st, "ckpt", self.t / "out", {"sha": "other"}))

    def test_corrupt_latest_falls_back(self):
        self.save(); self.save()
        newest = S.manifests(self.st, "ckpt")[0].split(".")[0]
        (self.st.p / f"{newest}.part0000").write_bytes(b"bad")
        self.assertTrue(S.restore(self.st, "ckpt", self.t / "out", {"sha": "s"}))

    def test_prune(self):
        for _ in range(3): self.save()
        S.prune(self.st, "ckpt")
        self.assertEqual(len(S.manifests(self.st, "ckpt")), 2)

    def test_classify_and_jobs(self):
        self.assertEqual(classify(["x.cpp(1): error C2065: y"]), "compile")
        self.assertEqual(classify(["fatal error C1060: compiler is out of heap space"]), "memory")
        self.assertEqual(classify(["The operation timed out"]), "infra")
        self.assertEqual(jobs_for(32, 64 * GIB), 32)
        self.assertEqual(jobs_for(8, 8 * GIB), 3)

    def test_runner_timeslice_and_disk_guard(self):
        cmd = [sys.executable, "-c", "import time; time.sleep(30)"]
        log = self.t / "l.log"
        self.assertFalse(run(cmd, log, self.t, 0, deadline=__import__("time").monotonic() + 1))
        with self.assertRaises(Failure):
            run(cmd, log, self.t, 10 ** 18)

unittest.main()
