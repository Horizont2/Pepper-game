"""
Turns the animals' frames into what the levels use: per animal, four clips and an Animator
Controller (Assets/Art/Animals/<Animal>/Animation) and an enemy prefab
(Assets/Prefabs/Enemies/<Animal>.prefab).

    python3 Tools/animals/draw_animals.py     # the frames first
    python3 Tools/animals/build_animals.py

Each prefab is the placeholder it replaces, with the same fight in it - health, damage,
speeds and timing, which the levels were tuned around - and the animal's own look: its
sprite and animator, its collider fitted to the drawn body, its reach moved out by as much
as its body is wider, and the hurt and death animations wired to HitFeedback and EnemyDeath.

    Walk    loops; the default state
    Attack  ToasterAI plays it as the wind-up starts: the strike lands with the hit
    Hurt    HitFeedback plays it on every hit
    Die     EnemyDeath plays it, and it stays on its last frame

Every run writes the same files, so a re-run with nothing changed changes nothing.
"""

import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import draw_animals  # noqa: E402
from draw_animals import ANIMALS, FOOT, PICTURES, frame_name  # noqa: E402
from levelkit import REPO  # noqa: E402
from levelkit.art import FOLDER_META  # noqa: E402

# animal: the placeholder prefab it replaces and its number among the enemy prefabs, which
# sets its objects' fileIDs (5011000000000000000 + number * 100 + n, as the placeholders')
PREFABS = {
    "Pigeon": dict(placeholder="Pig", number=7),
    "Cat": dict(placeholder="Bear", number=8),
    "Beetle": dict(placeholder="Bettle", number=9),
    "FieldMouse": dict(placeholder="Opossum", number=10),
    "Crow": dict(placeholder="Bear", number=11),
}
ENEMY_BASE = 5011000000000000000
ALERT_MARK = 7920000000000000002     # the "!" over its head as it spots the Pepper: its Transform
PLACEHOLDER_NUMBERS = {"Opossum": 0, "Dog": 1, "Bettle": 2, "Slimer": 3, "Dino": 4, "Pig": 5, "Bear": 6}

WALK_FRAME = 0.1            # seconds per walking frame
HURT_TIME = 0.25
DIE_TIMES = (0.0, 0.08, 0.2)
DIE_TIME = 0.6              # under every placeholder's destroyDelay, so it is seen lying still
STRIKE_HOLD = 0.12          # the strike's frame, before the recovery's


def guid(path):
    return hashlib.md5(("pepper-animals:" + path).encode()).hexdigest()


def file_id(*parts):
    """A stable, positive 63-bit fileID for an object inside a generated asset."""
    return int(hashlib.md5(":".join(map(str, parts)).encode()).hexdigest()[:15], 16)


def sprite_ref(animal, anim, i):
    a = PICTURES[frame_name(animal, anim, i)]
    return f"{{fileID: 21300000, guid: {PICTURES.guid_for(a['path'])}, type: 3}}"


def write(path, text, importer="NativeFormatImporter", main_id=None):
    full = os.path.join(REPO, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w").write(text)
    meta = f"fileFormatVersion: 2\nguid: {guid(path)}\n{importer}:\n  externalObjects: {{}}\n"
    if main_id is not None:
        meta += f"  mainObjectFileID: {main_id}\n"
    meta += "  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
    open(full + ".meta", "w").write(meta)


def folder(path):
    meta = os.path.join(REPO, path + ".meta")
    if not os.path.exists(meta):
        open(meta, "w").write(FOLDER_META.format(guid=guid(path)))


def num(v):
    return f"{v:.6f}".rstrip("0").rstrip(".") if v != int(v) else str(int(v))


# --- Clips --------------------------------------------------------------------------------
def clip(name, keys, stop, loop):
    """A sprite clip: keys are (time, sprite reference). Non-looping clips repeat their last
    sprite at the end, so it holds until the clip stops."""
    if not loop and keys[-1][0] < stop:
        keys = keys + [(stop, keys[-1][1])]
    curve = "".join(f"    - time: {num(t)}\n      value: {s}\n" for t, s in keys)
    mapping = "".join(f"    - {s}\n" for _, s in keys)
    return f"""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!74 &7400000
AnimationClip:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_Name: {name}
  serializedVersion: 6
  m_Legacy: 0
  m_Compressed: 0
  m_UseHighQualityCurve: 1
  m_RotationCurves: []
  m_CompressedRotationCurves: []
  m_EulerCurves: []
  m_PositionCurves: []
  m_ScaleCurves: []
  m_FloatCurves: []
  m_PPtrCurves:
  - curve:
{curve}    attribute: m_Sprite
    path:
    classID: 212
    script: {{fileID: 0}}
  m_SampleRate: 60
  m_WrapMode: 0
  m_Bounds:
    m_Center: {{x: 0, y: 0, z: 0}}
    m_Extent: {{x: 0, y: 0, z: 0}}
  m_ClipBindingConstant:
    genericBindings:
    - serializedVersion: 2
      path: 0
      attribute: 0
      script: {{fileID: 0}}
      typeID: 212
      customType: 23
      isPPtrCurve: 1
    pptrCurveMapping:
{mapping}  m_AnimationClipSettings:
    serializedVersion: 2
    m_AdditiveReferencePoseClip: {{fileID: 0}}
    m_AdditiveReferencePoseTime: 0
    m_StartTime: 0
    m_StopTime: {num(stop)}
    m_OrientationOffsetY: 0
    m_Level: 0
    m_CycleOffset: 0
    m_HasAdditiveReferencePose: 0
    m_LoopTime: {1 if loop else 0}
    m_LoopBlend: 0
    m_LoopBlendOrientation: 0
    m_LoopBlendPositionY: 0
    m_LoopBlendPositionXZ: 0
    m_KeepOriginalOrientation: 0
    m_KeepOriginalPositionY: 1
    m_KeepOriginalPositionXZ: 0
    m_HeightFromFeet: 0
    m_Mirror: 0
  m_EditorCurves: []
  m_EulerEditorCurves: []
  m_HasGenericRootTransform: 0
  m_HasMotionFloatCurves: 0
  m_Events: []
"""


def clips(animal, ai):
    """The four clips, the attack timed to this enemy's wind-up and recovery."""
    poses, _ = ANIMALS[animal]["frames"]
    walk = [(i * WALK_FRAME, sprite_ref(animal, "walk", i)) for i in range(len(poses["walk"]))]
    windup, recovery = ai["attackWindup"], ai["attackRecovery"]
    attack = [(0.0, sprite_ref(animal, "attack", 0)), (windup, sprite_ref(animal, "attack", 1)),
              (windup + STRIKE_HOLD, sprite_ref(animal, "attack", 2))]
    hurt = [(0.0, sprite_ref(animal, "hurt", 0))]
    die = [(t, sprite_ref(animal, "die", i)) for i, t in enumerate(DIE_TIMES)]
    return {
        "Walk": (walk, len(walk) * WALK_FRAME, True),
        "Attack": (attack, windup + recovery, False),
        "Hurt": (hurt, HURT_TIME, False),
        "Die": (die, DIE_TIME, False),
    }


# --- The Animator Controller --------------------------------------------------------------
def controller(animal, clip_guids):
    """Walk by default. Attack and Hurt go back to Walk when they end; Die stays."""
    machine = file_id(animal, "machine")
    states = {name: file_id(animal, "state", name) for name in ("Walk", "Attack", "Hurt", "Die")}
    back = {name: file_id(animal, "back", name) for name in ("Attack", "Hurt")}
    docs = [f"""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!91 &9100000
AnimatorController:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_Name: {animal}
  serializedVersion: 5
  m_AnimatorParameters: []
  m_AnimatorLayers:
  - serializedVersion: 5
    m_Name: Base Layer
    m_StateMachine: {{fileID: {machine}}}
    m_Mask: {{fileID: 0}}
    m_Motions: []
    m_Behaviours: []
    m_BlendingMode: 0
    m_SyncedLayerIndex: -1
    m_DefaultWeight: 0
    m_IKPass: 0
    m_SyncedLayerAffectsTiming: 0
    m_Controller: {{fileID: 9100000}}
"""]
    for k, (name, sid) in enumerate(states.items()):
        transitions = f"\n  - {{fileID: {back[name]}}}" if name in back else " []"
        docs.append(f"""--- !u!1102 &{sid}
AnimatorState:
  serializedVersion: 6
  m_ObjectHideFlags: 1
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_Name: {name}
  m_Speed: 1
  m_CycleOffset: 0
  m_Transitions:{transitions}
  m_StateMachineBehaviours: []
  m_Position: {{x: 50, y: 50, z: 0}}
  m_IKOnFeet: 0
  m_WriteDefaultValues: 1
  m_Mirror: 0
  m_SpeedParameterActive: 0
  m_MirrorParameterActive: 0
  m_CycleOffsetParameterActive: 0
  m_TimeParameterActive: 0
  m_Motion: {{fileID: 7400000, guid: {clip_guids[name]}, type: 2}}
  m_Tag:
  m_SpeedParameter:
  m_MirrorParameter:
  m_CycleOffsetParameter:
  m_TimeParameter:
""")
    for name, tid in back.items():
        docs.append(f"""--- !u!1101 &{tid}
AnimatorStateTransition:
  m_ObjectHideFlags: 1
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_Name:
  m_Conditions: []
  m_DstStateMachine: {{fileID: 0}}
  m_DstState: {{fileID: {states["Walk"]}}}
  m_Solo: 0
  m_Mute: 0
  m_IsExit: 0
  serializedVersion: 3
  m_TransitionDuration: 0
  m_TransitionOffset: 0
  m_ExitTime: 1
  m_HasExitTime: 1
  m_HasFixedDuration: 1
  m_InterruptionSource: 0
  m_OrderedInterruption: 1
  m_CanTransitionToSelf: 1
""")
    children = "".join(f"  - serializedVersion: 1\n    m_State: {{fileID: {sid}}}\n"
                       f"    m_Position: {{x: {300 + 250 * (k % 2)}, y: {60 + 90 * (k // 2)}, z: 0}}\n"
                       for k, sid in enumerate(states.values()))
    docs.append(f"""--- !u!1107 &{machine}
AnimatorStateMachine:
  serializedVersion: 6
  m_ObjectHideFlags: 1
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_Name: Base Layer
  m_ChildStates:
{children}  m_ChildStateMachines: []
  m_AnyStateTransitions: []
  m_EntryTransitions: []
  m_StateMachineTransitions: {{}}
  m_StateMachineBehaviours: []
  m_AnyStatePosition: {{x: 50, y: 20, z: 0}}
  m_EntryPosition: {{x: 50, y: 120, z: 0}}
  m_ExitPosition: {{x: 800, y: 120, z: 0}}
  m_ParentStateMachinePosition: {{x: 800, y: 20, z: 0}}
  m_DefaultState: {{fileID: {states["Walk"]}}}
""")
    return "".join(docs)


# --- The prefab ---------------------------------------------------------------------------
def blocks(text):
    return re.split(r"(?m)^(?=--- !u!)", text)


def field(block, name):
    m = re.search(rf"(?m)^  {name}: (.*)$", block)
    return m.group(1) if m else None


def set_field(block, name, value):
    new, n = re.subn(rf"(?m)^(  {name}: ).*$", lambda m: m.group(1) + value, block, count=1)
    assert n == 1, f"no {name}"
    return new


def add_fields(block, pairs):
    return block.rstrip("\n") + "\n" + "".join(f"  {k}: {v}\n" for k, v in pairs)


def body_collider(animal):
    """The collider's size and its offset from the pivot, the frame's middle: as wide as the
    drawn body, from the feet up to its back. The body is in the middle of the frame, so the
    offset is straight down."""
    w, h = ANIMALS[animal]["frame"]["size"]
    x0, x1, top = ANIMALS[animal]["body"]
    size = (x1 - x0, top)
    return size, (0.0, -h / 2 + FOOT + top / 2)


def alert_height(animal):
    """Just over the top of its head as it walks, from the pivot."""
    poses, draw = ANIMALS[animal]["frames"]
    _, _, top = draw_animals.extent(draw, poses["walk"])
    return -ANIMALS[animal]["frame"]["size"][1] / 2 + top + 0.1


def prefab(animal, controller_guid):
    spec = PREFABS[animal]
    old_name = spec["placeholder"]
    text = open(os.path.join(REPO, f"Assets/Prefabs/Enemies/{old_name}.prefab")).read()
    old_base = ENEMY_BASE + PLACEHOLDER_NUMBERS[old_name] * 100
    new_base = ENEMY_BASE + spec["number"] * 100

    def renumber(m):
        v = int(m.group(0))
        return str(v - old_base + new_base) if old_base <= v < old_base + 100 else m.group(0)
    text = re.sub(r"\b5011\d{15}\b", renumber, text)

    root_go, root_tr = new_base + 1, new_base + 2
    renderer, anim_id, collider = new_base + 3, new_base + 4, new_base + 6
    ai_id, hit_id, death_id = new_base + 8, new_base + 9, new_base + 10
    (cw, ch), (ox, oy) = body_collider(animal)
    fw, fh = ANIMALS[animal]["frame"]["size"]
    out = []
    ai = None
    for b in blocks(text):
        head = b.split("\n", 1)[0]
        if head.endswith(f"&{root_go}"):
            b = set_field(b, "m_Name", animal)
        elif head.endswith(f"&{renderer}"):
            b = set_field(b, "m_Sprite", sprite_ref(animal, "walk", 0))
            b = set_field(b, "m_Size", f"{{x: {num(fw)}, y: {num(fh)}}}")
        elif head.endswith(f"&{anim_id}"):
            b = set_field(b, "m_Controller", f"{{fileID: 9100000, guid: {controller_guid}, type: 2}}")
        elif head.endswith(f"&{collider}"):
            b = set_field(b, "m_Offset", f"{{x: {num(ox)}, y: {num(round(oy, 4))}}}")
            b = set_field(b, "m_Size", f"{{x: {num(round(cw, 4))}, y: {num(round(ch, 4))}}}")
            b = set_field(b, "m_Direction", "1" if cw > ch else "0")
            old_w = float(re.search(r"m_Size: \{x: ([\d.]+)", blocks_of(old_name)[collider - new_base + old_base]).group(1))
            wider = (cw - old_w) / 2
        elif head.endswith(f"&{ai_id}"):
            ai = b
            continue
        elif head.endswith(f"&{hit_id}"):
            b = add_fields(b, [("animator", f"{{fileID: {anim_id}}}"), ("hurtAnimName", "Hurt")])
        elif head.endswith(f"&{death_id}"):
            b = set_field(b, "hideBodyOnDeath", "0")
            b = add_fields(b, [("animator", f"{{fileID: {anim_id}}}"), ("deathAnimName", "Die")])
        elif head.endswith(f"&{ALERT_MARK}"):
            b = set_field(b, "m_LocalPosition", f"{{x: 0, y: {num(round(alert_height(animal), 4))}, z: 0}}")
        elif head.startswith("--- !u!4 ") and field(b, "m_Father") == f"{{fileID: {root_tr}}}":
            # The death burst and the hit debris come off the body's middle, not the frame's
            b = set_field(b, "m_LocalPosition", f"{{x: 0, y: {num(round(oy, 4))}, z: 0}}")
        out.append(b)
    # The reach moves out by as much as the body is wider than the placeholder's
    timing = {k: float(field(ai, k)) for k in ("stopDistance", "attackRange", "attackWindup", "attackRecovery")}
    ai = set_field(ai, "spriteFacesRight", "1")
    ai = set_field(ai, "attackAnimName", "Attack")
    ai = set_field(ai, "stopDistance", num(round(timing["stopDistance"] + wider, 3)))
    ai = set_field(ai, "attackRange", num(round(timing["attackRange"] + wider, 3)))
    out.insert(next(i for i, b in enumerate(out) if b.split("\n", 1)[0].endswith(f"&{death_id}")) + 1, ai)
    return "".join(out), timing


_BLOCKS = {}


def blocks_of(name):
    """The placeholder's objects by fileID."""
    if name not in _BLOCKS:
        text = open(os.path.join(REPO, f"Assets/Prefabs/Enemies/{name}.prefab")).read()
        _BLOCKS[name] = {int(re.match(r"--- !u!\d+ &(\d+)", b).group(1)): b for b in blocks(text) if b.startswith("---")}
    return _BLOCKS[name]


def main():
    for animal in ANIMALS:
        base = f"{PICTURES.root}/{animal}"
        folder(f"{base}/Animation")
        # The prefab first: it reads the placeholder's timing, which the attack clip follows
        controller_path = f"{base}/Animation/{animal}.controller"
        text, timing = prefab(animal, guid(controller_path))
        clip_guids = {}
        for name, (keys, stop, loop) in clips(animal, timing).items():
            path = f"{base}/Animation/{animal}_{name}.anim"
            write(path, clip(f"{animal}_{name}", keys, stop, loop), main_id=7400000)
            clip_guids[name] = guid(path)
        write(controller_path, controller(animal, clip_guids), main_id=9100000)
        write(f"Assets/Prefabs/Enemies/{animal}.prefab", text, importer="PrefabImporter")
        print(f"{animal:<11} from {PREFABS[animal]['placeholder']:<8} reach {timing['stopDistance']:.2f}/"
              f"{timing['attackRange']:.2f} -> {field(blocks_of_text(text, ENEMY_BASE + PREFABS[animal]['number'] * 100 + 8), 'stopDistance')}/"
              f"{field(blocks_of_text(text, ENEMY_BASE + PREFABS[animal]['number'] * 100 + 8), 'attackRange')}")


def blocks_of_text(text, fid):
    return next(b for b in blocks(text) if b.split("\n", 1)[0].endswith(f"&{fid}"))


if __name__ == "__main__":
    main()
