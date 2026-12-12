"""Run the character model, rig and animation pipeline on Google Colab."""
import os, pathlib, subprocess, tarfile, json, shutil, urllib.request

ROOT=pathlib.Path("/content/avh")
SRC=ROOT/"source"
TOOLS=SRC/"UE5Film"/"Tools"
ARCHIVE=pathlib.Path("/content/avh_source.tar.gz")
if not ARCHIVE.is_file():
    raise FileNotFoundError("Missing Colab source archive")
with tarfile.open(ARCHIVE,"r:gz") as tf:
    tf.extractall(SRC)

def run(args, env=None):
    print("+"," ".join(map(str,args)),flush=True)
    subprocess.run(list(map(str,args)),check=True,env=env)

# Use the same Blender 4.2.3 build as the interactive project notebook.
run(["apt-get","update","-qq"])
run(["apt-get","install","-y","-qq","ffmpeg","libxrender1","libxi6",
     "libxxf86vm1","libxkbcommon0","libsm6","libgl1"])
BLENDER_DIR=pathlib.Path("/content/blender-4.2.3-linux-x64")
BLENDER_TAR=pathlib.Path("/content/blender-4.2.3-linux-x64.tar.xz")
if not BLENDER_DIR.is_dir():
    if not BLENDER_TAR.is_file():
        url="https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz"
        print("Downloading Blender 4.2.3...",flush=True)
        urllib.request.urlretrieve(url,BLENDER_TAR)
    run(["tar","-xf",str(BLENDER_TAR),"-C","/content"])
BLENDER=str(BLENDER_DIR/"blender")
run([BLENDER,"--version"])
run([BLENDER,"--background","--python",str(TOOLS/"generate_characters.py")])
run([BLENDER,"--background","--python",str(TOOLS/"rig_characters.py")])
env=os.environ.copy()
env["AVH_RENDER"]="1"
run([BLENDER,"--background","--python",str(TOOLS/"animate_characters.py")],env=env)

out=TOOLS/"Exports"/"AnimationTest"
required=[
    "Arkady_Homelander_Denis_AnimationTest.glb",
    "Arkady_Parovozov_AnimationTest.fbx",
    "Homelander_AnimationTest.fbx",
    "Denis_Orlov_AnimationTest.fbx",
]
for name in required:
    p=out/name
    if not p.is_file() or p.stat().st_size<50000:
        raise RuntimeError("Missing or undersized animation export: "+name)

video=out/"AVH_AnimationTest_12s.mp4"
if not video.is_file() or video.stat().st_size<100000:
    print("WARNING: MP4 preview not produced; animation interchange files are still present.")

report={
    "status":"built",
    "engine_target":"Unreal Engine 5.4",
    "compute":"Google Colab runtime",
    "blender":"4.2.3",
    "duration_seconds":12,
    "fps":24,
    "characters":["Arkady Parovozov","Homelander","Denis Orlov"],
    "exports":{p.name:p.stat().st_size for p in out.iterdir() if p.is_file()},
    "mp4_preview":video.is_file() and video.stat().st_size>=100000,
}
(out/"colab_build_report.json").write_text(
    json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8"
)
with tarfile.open("/content/avh_animation_outputs.tar.gz","w:gz") as tf:
    for p in out.iterdir():
        if p.is_file():
            tf.add(p,arcname=p.name)
print(json.dumps(report,ensure_ascii=False,indent=2))
print("COLAB_CHARACTER_ANIMATION_BUILD_OK",flush=True)
