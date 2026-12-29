"""Pale Dragon's animations for BPGen: animimport entries of the FBX files tools/blender/pd_anims.py builds on her kit skeleton (pattern:
SniperAX scripts/sniperax/anims.py). The animations are ours (posed by script, scripts/paledragon/poses.py); the skeleton they are
imported on is the game's own asset, named by path and never packed.
  python3 scripts/paledragon/anims.py spec [<dir with the FBX files>]   -> anims.json + manifest.txt there (default build/anim),
                                                                         run with BPGen -manifest=<dir>/manifest.txt
Curves: the reload "No Montage" 1 until RELOAD_FREE s before the end (the game's montage lock), stepped; the hold poses none (the
AnimBP takes only their first frame and sets its curves itself); the shot none (an additive against its own first frame, BPGen
"additive": "frame0", for the montage in the game's "Additive" slot as the game's Female_Shotgun_Fire).
The sequences carry no notifies; the montages do (MONTAGES, built by assets/gen/gen_paledragon.py in the main manifest), as the game's
shotgun montages: CharacterEvent_Notify with Event ShakeBody (shot), NewMag / MagIn (reload; one MagIn per shell). fbx_sha1 makes BPGen
import a changed file."""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paledragon import poses as P

SPEC = "anims.json"
NOTIFY = "/Game/Project/Classes/Notify/CharacterEvent_Notify"
RELOAD_FREE = 0.15
# (clip, slot, blend in, blend out): the shot in "Additive" (0.05 / 0.1 as the game's), the reload in "UpperBody" (as the game's, 0.15
# in; out = RELOAD_FREE, so the auto blend out starts as "No Montage" drops)
MONTAGES = (("Fire", "Additive", 0.05, 0.1), ("Reload", "UpperBody", 0.15, RELOAD_FREE))
EVENTS = {"Fire": P.FIRE_EVENTS, "Reload": P.RELOAD_EVENTS}
EVENT_TRACK = 0
W = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def anim_dir(): return os.path.join(W, "build", "anim")


def end(name): return (P.frames_of(name) - 1) / float(P.FPS)


def curves(name):
    if name == "Reload":
        return {"No Montage": [[0.0, 1.0, "constant"], [round(end(name) - RELOAD_FREE, 4), 0.0, "constant"]]}
    return {}


def montage_path(name): return P.ROOT + "/AM_PD_" + name


def montage_notifies(name):
    return [{"time": float(t), "class": NOTIFY, "values": {"Event": e}, "track": EVENT_TRACK} for e, t in EVENTS[name]]


def entry(name, fbx_dir):
    path = P.anim_path(name); base = path.rsplit("/", 1)[1]; fbx = os.path.join(fbx_dir, base + ".fbx")
    if not os.path.exists(fbx): sys.exit("anims: %s missing, run tools/blender/pd_anims.py first" % fbx)
    with open(fbx, "rb") as fh: sha = hashlib.sha1(fh.read()).hexdigest()
    e = {"type": "animimport", "path": path, "skeleton": P.SKELETON, "fbx": base + ".fbx", "fbx_sha1": sha,
         "curves": curves(name), "markers": [], "notifies": []}
    if name in P.ADDITIVE: e["additive"] = "frame0"
    return e


def spec(fbx_dir):
    return {"assets": [entry(n, fbx_dir) for n, _, _ in P.CLIPS]}


def write(fbx_dir):
    with open(os.path.join(fbx_dir, SPEC), "w") as fh: json.dump(spec(fbx_dir), fh, indent=1)
    with open(os.path.join(fbx_dir, "manifest.txt"), "w") as fh: fh.write(SPEC + "\n")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "spec":
        d = sys.argv[2] if len(sys.argv) > 2 else anim_dir()
        write(d); print("ANIMS SPEC OK %s" % d)
    else: sys.exit(__doc__)
