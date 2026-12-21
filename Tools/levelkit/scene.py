"""
Hand-written Unity scene YAML, shared by every level's build_scene.py.

A level owns the objects whose fileID is in OWNED: its whole hierarchy, its enemies and
their patrol points. Each build deletes all of that and writes it again from the level's
layout, so a change made to those objects in the editor is lost on the next run: change the
layout or the build instead. Objects the team adds in the editor get Unity's own random
fileIDs, which fall outside the range and are left alone.

Every level's scene carries the same rig, first made in the kitchen: the Main Camera and the
Cinemachine camera with its confiner, the Global Light, the Player, PlayerSpawn, the HUD, the
Audio object and the Enemies group. A new level's scene starts as a copy of the kitchen's with
the kitchen taken out (seed()); from then on it is a scene of its own. The build moves the
parts of the rig a level has to move - the Player and its spawn, the camera bounds - and hangs
its enemies under Enemies.

Unity reads hand-written scene YAML as long as every reference resolves and the hierarchy
agrees with itself. verify() checks both after every build.
"""

import hashlib
import math
import os
import re
import sys

from . import REPO
from .art import natural_size
from .moves import cycle_length

LVL1 = os.path.join(REPO, "Assets", "Scenes", "Lvl1.unity")

OWNED = (2100000000000000000, 2200000000000000000)

# The blockout course the kitchen replaced. Deleted on every run; after the first there is
# nothing left in it. The course itself lives on in Assets/Scenes/Sandbox.unity.
LEGACY = (2000000000000000000, 2040000000000000000)

# --- Scene objects outside the owned range ----------------------------------------------
PLAYER_INSTANCE = 1308043381
PLAYER_ROOT_TRANSFORM = 3092881144596631807     # inside Player.prefab
PLAYER_ROOT = 1308043382                        # the stripped root Transform, in the scene
PLAYER_CONTROLLER = 1960000012                  # stripped PepperController
PLAYER_HEALTH = 1960000011                      # stripped HealthComponent
PLAYER_DEATH = 1960000015                       # stripped PlayerDeath
PLAYER_COMBAT = 1960000013                      # stripped PepperCombat
PLAYER_PARRY = 1960000014                       # stripped PepperParry
PLAYER_BODY = 1960000017                        # stripped Rigidbody2D
PLAYER_GEMS = 1960000016                        # stripped ResourceCounter: the gems
PLAYER_SPRITE = 1102457643944670748             # the SpriteRenderer, inside Player.prefab
PLAYER_PREFAB = "Assets/Prefabs/Player/Player.prefab"
RUN_PROGRESS = "Assets/Data/RunProgress.asset"   # what the Pepper carries to the next level
PLAYER_SPAWN = 1950000002
CAMERA_BOUNDS_TRANSFORM = 704778788
CAMERA_BOUNDS_POLYGON = 704778787
ENEMIES = 1710000010
AUDIO_MANAGER = 1960000003
MAIN_CAMERA_TRANSFORM = 519420032
FOLLOW_CAMERA_TRANSFORM = 409772381               # the CinemachineCamera that follows the Pepper
SCENE_ROOTS = 9223372036854775807

# Cinemachine 3.1.7's scripts, by guid: their source lives in the package, not the project
CM_CAMERA = "f9dfa5b682dcd46bda6128250e975f58"
CM_POSITION_COMPOSER = "886251e9a18ece04ea8e61686c173e1b"
CM_CONFINER_2D = "f453f694addf4275988fac205bc91968"

# --- Heights above a standing surface ---------------------------------------------------
# The Pepper's feet are 0.211 below its pivot (CapsuleCollider2D offset -0.0455, height
# 0.331). A pivot 0.25 up puts it a hair above the floor, so it settles rather than spawning
# inside it. Checkpoints and hazard markers are respawn anchors, so they sit at the same height.
STAND = 0.25
PATROL_STAND = 0.15
FEET = 0.211        # pivot to feet, for places the Pepper is put exactly rather than dropped

# --- The level's pictures ---------------------------------------------------------------
# Set by the level's build with use_pictures(): its levelkit.art.Pictures, which says for each
# picture where its file is and how it is shown.
PICTURES = None
WHITE = "#FFFFFF"


def use_pictures(pictures):
    global PICTURES
    PICTURES = pictures


# --- Small helpers ------------------------------------------------------------------------
def fid(path, slot):
    """A fileID that stays the same for the same object from one run to the next, so
    re-running with an unchanged layout leaves the scene file unchanged."""
    digest = int(hashlib.sha1(path.encode()).hexdigest(), 16) % 10 ** 16
    return OWNED[0] + digest * 10 + slot


GO, TR, SR, COL, MONO, INST, STRIPPED = range(7)


def num(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def colour(hex_code, alpha=1.0):
    h = hex_code.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return f"{{r: {num(round(r, 3))}, g: {num(round(g, 3))}, b: {num(round(b, 3))}, a: {num(alpha)}}}"


def guid_of(asset):
    meta = open(os.path.join(REPO, asset + ".meta")).read()
    return re.search(r"^guid: (\w+)", meta, re.M).group(1)


def asset_ref(asset):
    """A reference to a ScriptableObject asset, such as the RunProgress."""
    return f"{{fileID: 11400000, guid: {guid_of(asset)}, type: 2}}"


def art_guid(art):
    path = PICTURES[art]["path"]
    assert os.path.exists(os.path.join(REPO, path + ".meta")), \
        f"{path} is missing: run the level's draw_art.py"
    return guid_of(path)


def ref(f):
    return f"{{fileID: {f}}}"


def ref_list(fids):
    return "\n" + "\n".join(f"  - {{fileID: {f}}}" for f in fids)


# --- YAML for one object or component -----------------------------------------------------
def game_object(f, name, layer, active, components):
    comps = "".join(f"  - component: {{fileID: {c}}}\n" for c in components)
    return (f"--- !u!1 &{f}\nGameObject:\n"
            "  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n"
            f"  serializedVersion: 6\n  m_Component:\n{comps}"
            f"  m_Layer: {layer}\n  m_Name: {name}\n  m_TagString: Untagged\n"
            "  m_Icon: {fileID: 0}\n  m_NavMeshLayer: 0\n  m_StaticEditorFlags: 0\n"
            f"  m_IsActive: {1 if active else 0}\n")


def transform(f, go, father, children, local, scale=(1, 1)):
    kids = ("  m_Children: []\n" if not children else
            "  m_Children:\n" + "".join(f"  - {{fileID: {c}}}\n" for c in children))
    return (f"--- !u!4 &{f}\nTransform:\n"
            "  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n"
            f"  m_GameObject: {{fileID: {go}}}\n  serializedVersion: 2\n"
            "  m_LocalRotation: {x: 0, y: 0, z: 0, w: 1}\n"
            f"  m_LocalPosition: {{x: {num(local[0])}, y: {num(local[1])}, z: 0}}\n"
            f"  m_LocalScale: {{x: {num(scale[0])}, y: {num(scale[1])}, z: 1}}\n"
            "  m_ConstrainProportionsScale: 0\n"
            f"{kids}  m_Father: {{fileID: {father}}}\n"
            "  m_LocalEulerAnglesHint: {x: 0, y: 0, z: 0}\n")


SIMPLE, SLICED, TILED = 0, 1, 2      # SpriteRenderer draw modes


def sprite_renderer(f, go, size, tint, order, sprite_guid, draw_mode=SLICED):
    # The block Unity 6000.3 writes for a sprite. Sliced with no border stretches a picture
    # drawn at its box's size over the box exactly; tiled repeats one; simple is for things
    # whose scale is set at runtime, like drifting leaves.
    return (f"--- !u!212 &{f}\nSpriteRenderer:\n  serializedVersion: 2\n"
            "  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n"
            f"  m_GameObject: {{fileID: {go}}}\n  m_Enabled: 1\n"
            "  m_CastShadows: 0\n  m_ReceiveShadows: 0\n  m_DynamicOccludee: 1\n"
            "  m_StaticShadowCaster: 0\n  m_MotionVectors: 1\n  m_LightProbeUsage: 1\n"
            "  m_ReflectionProbeUsage: 1\n  m_RayTracingMode: 0\n  m_RayTraceProcedural: 0\n"
            "  m_RayTracingAccelStructBuildFlagsOverride: 0\n  m_RayTracingAccelStructBuildFlags: 1\n"
            "  m_SmallMeshCulling: 1\n  m_ForceMeshLod: -1\n  m_MeshLodSelectionBias: 0\n"
            "  m_RenderingLayerMask: 1\n  m_RendererPriority: 0\n  m_Materials:\n"
            "  - {fileID: 10754, guid: 0000000000000000f000000000000000, type: 0}\n"
            "  m_StaticBatchInfo:\n    firstSubMesh: 0\n    subMeshCount: 0\n"
            "  m_StaticBatchRoot: {fileID: 0}\n  m_ProbeAnchor: {fileID: 0}\n"
            "  m_LightProbeVolumeOverride: {fileID: 0}\n  m_ScaleInLightmap: 1\n  m_ReceiveGI: 1\n"
            "  m_PreserveUVs: 0\n  m_IgnoreNormalsForChartDetection: 0\n  m_ImportantGI: 0\n"
            "  m_StitchLightmapSeams: 1\n  m_SelectedEditorRenderState: 0\n  m_MinimumChartSize: 4\n"
            "  m_AutoUVMaxDistance: 0.5\n  m_AutoUVMaxAngle: 89\n  m_LightmapParameters: {fileID: 0}\n"
            "  m_GlobalIlluminationMeshLod: 0\n  m_SortingLayerID: 0\n  m_SortingLayer: 0\n"
            f"  m_SortingOrder: {order}\n  m_MaskInteraction: 0\n"
            f"  m_Sprite: {{fileID: 21300000, guid: {sprite_guid}, type: 3}}\n"
            f"  m_Color: {tint}\n  m_FlipX: 0\n  m_FlipY: 0\n  m_DrawMode: {draw_mode}\n"
            f"  m_Size: {{x: {num(size[0])}, y: {num(size[1])}}}\n"
            "  m_AdaptiveModeThreshold: 0.5\n  m_SpriteTileMode: 0\n  m_WasSpriteAssigned: 1\n"
            "  m_SpriteSortPoint: 0\n")


def box_collider(f, go, size, trigger, offset=(0, 0)):
    return (f"--- !u!61 &{f}\nBoxCollider2D:\n"
            "  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n"
            f"  m_GameObject: {{fileID: {go}}}\n  m_Enabled: 1\n  serializedVersion: 3\n"
            "  m_Density: 1\n  m_Material: {fileID: 0}\n"
            "  m_IncludeLayers:\n    serializedVersion: 2\n    m_Bits: 0\n"
            "  m_ExcludeLayers:\n    serializedVersion: 2\n    m_Bits: 0\n"
            "  m_LayerOverridePriority: 0\n"
            "  m_ForceSendLayers:\n    serializedVersion: 2\n    m_Bits: 4294967295\n"
            "  m_ForceReceiveLayers:\n    serializedVersion: 2\n    m_Bits: 4294967295\n"
            "  m_ContactCaptureLayers:\n    serializedVersion: 2\n    m_Bits: 4294967295\n"
            "  m_CallbackLayers:\n    serializedVersion: 2\n    m_Bits: 4294967295\n"
            f"  m_IsTrigger: {1 if trigger else 0}\n  m_UsedByEffector: 0\n"
            "  m_CompositeOperation: 0\n  m_CompositeOrder: 0\n"
            f"  m_Offset: {{x: {num(offset[0])}, y: {num(offset[1])}}}\n"
            "  m_SpriteTilingProperty:\n    border: {x: 0, y: 0, z: 0, w: 0}\n"
            "    pivot: {x: 0, y: 0}\n    oldSize: {x: 0, y: 0}\n    newSize: {x: 0, y: 0}\n"
            "    adaptiveTilingThreshold: 0\n    drawMode: 0\n    adaptiveTiling: 0\n"
            "  m_AutoTiling: 0\n"
            f"  m_Size: {{x: {num(size[0])}, y: {num(size[1])}}}\n  m_EdgeRadius: 0\n")


def mono(f, go, script_guid, cls, fields, enabled=True):
    """cls is the class name for project scripts, or the full Assembly::Namespace.Class
    identifier for a package's."""
    # A list or block value starts on its own line, so its key gets no trailing space
    body = "".join(f"  {k}:{'' if str(v).startswith(chr(10)) else ' '}{v}\n" for k, v in fields)
    identifier = cls if "::" in cls else f"Assembly-CSharp::{cls}"
    return (f"--- !u!114 &{f}\nMonoBehaviour:\n"
            "  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n"
            f"  m_GameObject: {{fileID: {go}}}\n  m_Enabled: {1 if enabled else 0}\n  m_EditorHideFlags: 0\n"
            f"  m_Script: {{fileID: 11500000, guid: {script_guid}, type: 3}}\n"
            f"  m_Name: \n  m_EditorClassIdentifier: {identifier}\n" + body)


def unity_event(calls=(), indent=4):
    """A UnityEvent, wired the way the Inspector wires calls that run in play mode only.
    Each call is (target component, "Type, Assembly", method) for a method with no
    argument, or with (object, "Type, Assembly") after it for one taking an object.
    indent is where the event's own fields start: deeper for an event inside a list."""
    pad = " " * indent
    if not calls:
        return f"\n{pad}m_PersistentCalls:\n{pad}  m_Calls: []"
    out = f"\n{pad}m_PersistentCalls:\n{pad}  m_Calls:"
    for target, type_name, method, *argument in calls:
        arg, arg_type = argument or (0, "UnityEngine.Object, UnityEngine")
        out += (f"\n{pad}  - m_Target: {ref(target)}\n{pad}    m_TargetAssemblyTypeName: {type_name}\n"
                f"{pad}    m_MethodName: {method}\n{pad}    m_Mode: {2 if argument else 1}\n{pad}    m_Arguments:\n"
                f"{pad}      m_ObjectArgument: {ref(arg)}\n"
                f"{pad}      m_ObjectArgumentAssemblyTypeName: {arg_type}\n"
                f"{pad}      m_IntArgument: 0\n{pad}      m_FloatArgument: 0\n{pad}      m_StringArgument: \n"
                f"{pad}      m_BoolArgument: 0\n{pad}    m_CallState: 2")
    return out


def sound(method, at=None):
    """A call to one of the AudioManager's Play methods. at is the Transform the sound comes
    from, for the methods that fade it with distance."""
    call = (AUDIO_MANAGER, "AudioManager, Assembly-CSharp", method)
    return call + (at, "UnityEngine.Transform, UnityEngine") if at else call


def vec2(x, y):
    return f"{{x: {num(x)}, y: {num(y)}}}"


# --- The hierarchy ------------------------------------------------------------------------
class Node:
    """A scene GameObject with a Transform. Positions are given in world space; the
    Transform gets them relative to the parent when written out."""

    def __init__(self, name, parent=None, at=(0.0, 0.0), layer=0, active=True,
                 father=None, scale=(1, 1), path=None):
        self.name, self.parent, self.world = name, parent, at
        self.layer, self.active, self.scale = layer, active, scale
        self.path = path or (f"{parent.path}/{name}" if parent else name)
        # A node hung under an object the build does not own (the Enemies group)
        self.external_father = father
        self.components = []
        self.children = []
        if parent is not None:
            parent.children.append(self)

    go = property(lambda self: fid(self.path, GO))
    tr = property(lambda self: fid(self.path, TR))

    def sprite(self, art, size, order, tint=WHITE, draw_mode=None):
        """One of the level's pictures. The draw mode follows the picture unless given."""
        if draw_mode is None:
            draw_mode = TILED if PICTURES[art]["mode"] == "tile" else SLICED
        f = fid(self.path, SR)
        self.components.append((f, sprite_renderer(f, self.go, size, colour(tint), order, art_guid(art),
                                                   draw_mode)))
        return f

    def box(self, size, trigger=False, offset=(0, 0)):
        f = fid(self.path, COL)
        self.components.append((f, box_collider(f, self.go, size, trigger, offset)))
        return f

    def script(self, asset, cls, fields, slot=None, enabled=True, guid=None):
        """A MonoBehaviour. A second one on the same object needs its own slot (7 to 9); a
        package's script is given by guid, since its source is not in the project."""
        f = fid(self.path, MONO if slot is None else slot)
        self.components.append((f, mono(f, self.go, guid or guid_of(asset), cls, fields, enabled)))
        return f

    def emit(self):
        father = self.parent.tr if self.parent else (self.external_father or 0)
        px, py = self.parent.world if self.parent else (0.0, 0.0)
        local = (self.world[0] - px, self.world[1] - py)
        out = [game_object(self.go, self.name, self.layer, self.active,
                           [self.tr] + [c for c, _ in self.components]),
               transform(self.tr, self.go, father, [c.tr for c in self.children], local, self.scale)]
        out += [y for _, y in self.components]
        for child in self.children:
            out += child.emit()
        return out


class Prefab:
    def __init__(self, asset, go, tr, **inside):
        self.asset, self.guid = asset, guid_of(asset)
        self.go, self.tr, self.inside = go, tr, inside
        text = open(os.path.join(REPO, asset)).read()
        for f in [go, tr, *inside.values()]:
            assert f"&{f}" in text, f"{asset} has no object {f}; update build_scene.py"
        self.text = text


class Instance:
    """A prefab instance. Its Transform in the scene is a stripped stand-in."""

    def __init__(self, name, prefab, at, parent=None, father=None, scale=None, path=None, angle=0.0):
        self.name, self.prefab, self.world, self.parent = name, prefab, at, parent
        self.path = path or (f"{parent.path}/{name}" if parent else name)
        self.external_father = father
        self.scale, self.angle = scale, angle
        self.mods = []
        if parent is not None:
            parent.children.append(self)

    inst = property(lambda self: fid(self.path, INST))
    tr = property(lambda self: fid(self.path, STRIPPED))

    def override(self, inside, prop, value="", reference=0):
        self.mods.append((self.prefab.inside[inside] if isinstance(inside, str) else inside,
                          prop, value, reference))

    def emit(self):
        p = self.prefab
        father = self.parent.tr if self.parent else (self.external_father or 0)
        px, py = self.parent.world if self.parent else (0.0, 0.0)
        half = math.radians(self.angle) / 2
        mods = [(p.go, "m_Name", self.name, 0),
                (p.tr, "m_LocalPosition.x", num(self.world[0] - px), 0),
                (p.tr, "m_LocalPosition.y", num(self.world[1] - py), 0),
                (p.tr, "m_LocalPosition.z", "0", 0),
                (p.tr, "m_LocalRotation.w", num(math.cos(half)), 0),
                (p.tr, "m_LocalRotation.x", "0", 0),
                (p.tr, "m_LocalRotation.y", "0", 0),
                (p.tr, "m_LocalRotation.z", num(math.sin(half)), 0),
                (p.tr, "m_LocalEulerAnglesHint.x", "0", 0),
                (p.tr, "m_LocalEulerAnglesHint.y", "0", 0),
                (p.tr, "m_LocalEulerAnglesHint.z", num(self.angle), 0)]
        if self.scale:
            mods += [(p.tr, "m_LocalScale.x", num(self.scale[0]), 0),
                     (p.tr, "m_LocalScale.y", num(self.scale[1]), 0)]
        mods += self.mods
        body = "".join(
            f"    - target: {{fileID: {t}, guid: {p.guid}, type: 3}}\n"
            f"      propertyPath: {prop}\n      value: {value}\n"
            f"      objectReference: {{fileID: {r}}}\n" for t, prop, value, r in mods)
        return [(f"--- !u!1001 &{self.inst}\nPrefabInstance:\n"
                 "  m_ObjectHideFlags: 0\n  serializedVersion: 2\n  m_Modification:\n"
                 "    serializedVersion: 3\n"
                 f"    m_TransformParent: {{fileID: {father}}}\n"
                 "    m_Modifications:\n" + body +
                 "    m_RemovedComponents: []\n    m_RemovedGameObjects: []\n"
                 "    m_AddedGameObjects: []\n    m_AddedComponents: []\n"
                 f"  m_SourcePrefab: {{fileID: 100100000, guid: {p.guid}, type: 3}}\n"),
                (f"--- !u!4 &{self.tr} stripped\nTransform:\n"
                 f"  m_CorrespondingSourceObject: {{fileID: {p.tr}, guid: {p.guid}, type: 3}}\n"
                 f"  m_PrefabInstance: {{fileID: {self.inst}}}\n  m_PrefabAsset: {{fileID: 0}}\n")]


def body_bottom(prefab):
    """How far below its pivot an enemy's solid collider ends, read from the prefab."""
    for block in re.split(r"(?m)^(?=--- !u!)", prefab.text):
        if re.match(r"--- !u!(61|70) ", block) and "m_IsTrigger: 0" in block:
            oy = float(re.search(r"m_Offset: \{x: [-\d.e]+, y: ([-\d.e]+)\}", block).group(1))
            sy = float(re.search(r"m_Size: \{x: [-\d.e]+, y: ([-\d.e]+)\}", block).group(1))
            return oy - sy / 2
    raise ValueError(f"no solid collider in {prefab.asset}")




# --- Prefabs every level uses ------------------------------------------------------------
def gem_prefab():
    return Prefab("Assets/Prefabs/World/Gem.prefab", 6100000000000000001, 6100000000000000002,
                  renderer=6100000000000000003, pickup=6100000000000000006)


def cherry_prefab():
    return Prefab("Assets/Prefabs/World/Cherry.prefab", 6200000000000000001, 6200000000000000002)


def checkpoint_prefab():
    return Prefab("Assets/Prefabs/World/Checkpoint.prefab", 6300000000000000001,
                  6300000000000000002, script=6300000000000000004)


def light_shaft_prefab():
    return Prefab("Assets/Prefabs/World/LightShaft.prefab", 6500000000000000001,
                  6500000000000000002, renderer=6500000000000000003)


# The enemy prefabs number their objects alike: 50110000000000N0 01 the GameObject, 02 its
# Transform, 08 the ToasterAI.
# The placeholders, then the drawn animals (Tools/animals/build_animals.py numbers them the same)
ENEMY_NUMBERS = {"Opossum": 0, "Dog": 1, "Bettle": 2, "Slimer": 3, "Dino": 4, "Pig": 5, "Bear": 6,
                 "Pigeon": 7, "Cat": 8, "Beetle": 9, "FieldMouse": 10, "Crow": 11}


def enemy_prefab(name):
    base = 5011000000000000000 + ENEMY_NUMBERS[name] * 100
    return Prefab(f"Assets/Prefabs/Enemies/{name}.prefab", base + 1, base + 2, ai=base + 8)


# --- Building blocks ---------------------------------------------------------------------
def odd_count(n):
    """The odd whole number nearest n. An odd number of tiles centred on the pivot ends in
    whole tiles at both edges, whichever corner or centre the renderer tiles from."""
    return max(1, int(round((n - 1) / 2)) * 2 + 1)


def art_node(name, parent, art, x0, x1, y0, y1, order, tint=WHITE, active=True, mirrored=False):
    """A node that shows one of the level's pictures over a box. A tiled picture is repeated
    a whole, odd number of times, and the node's scale stretches it the last few percent."""
    w, h = x1 - x0, y1 - y0
    size, sx, sy = (w, h), 1.0, 1.0
    a = PICTURES[art]
    if a["mode"] == "tile":
        tw, th = natural_size(a)
        nx, ny = odd_count(w / tw), odd_count(h / th)
        size, sx, sy = (nx * tw, ny * th), w / (nx * tw), h / (ny * th)
    node = Node(name, parent, ((x0 + x1) / 2, (y0 + y1) / 2), active=active,
                scale=(-sx if mirrored else sx, sy))
    node.sprite(art, size, order, tint)
    return node


def solid_node(name, parent, x0, x1, y0, y1, art, order, mirrored=False):
    """A solid on the Ground layer. A tiled picture goes on a child, whose scale fits the
    tiles, so the collider keeps the box's own size."""
    node = Node(name, parent, ((x0 + x1) / 2, (y0 + y1) / 2), layer=6)
    node.box((x1 - x0, y1 - y0))
    if PICTURES[art]["mode"] == "tile" or mirrored:
        art_node("Front", node, art, x0, x1, y0, y1, order, mirrored=mirrored)
    else:
        node.sprite(art, (x1 - x0, y1 - y0), order)
    return node


def timed_hazard(h, parent, looks, sounds):
    """A trigger over the area that hurts, and a look per phase. looks maps the start of a
    hazard's name to a function that builds its looks under the root and returns them by
    phase as (node, shake); sounds maps (that start, phase) to the AudioManager method the
    phase starts with."""
    x0, x1, y0, y1 = h["x0"], h["x1"], h["y0"], h["y1"]
    root = Node(h["name"], parent, ((x0 + x1) / 2, (y0 + y1) / 2))
    zone = root.box((x1 - x0, y1 - y0), trigger=True)
    kind = next(key for key in looks if h["name"].startswith(key))
    shown_by_phase = looks[kind](root, h)

    # In the editor, show what the hazard looks like at the moment the level starts
    offset = h.get("offset", 0.0) % cycle_length(h["phases"])
    first = None
    for name, seconds, _ in h["phases"]:
        if offset < seconds:
            first = name
            break
        offset -= seconds
    shown = shown_by_phase.get(first, (None, 0))[0]
    for visual, _ in shown_by_phase.values():
        visual.active = visual is shown

    phases = []
    for name, seconds, harmful in h["phases"]:
        visual, shake = shown_by_phase.get(name, (None, 0))
        method = sounds.get((kind, name))
        phases.append(f"  - name: {name}\n    duration: {num(seconds)}\n    harmful: {1 if harmful else 0}\n"
                      f"    visual: {ref(visual.go if visual else 0)}\n    shake: {num(shake)}\n"
                      "    animationState: \n    onStarted:"
                      + unity_event([sound(method, root.tr)] if method else [], indent=6))
    root.script("Assets/Scripts/World/TimedHazard.cs", "TimedHazard", [
        ("player", ref(PLAYER_CONTROLLER)), ("playerHealth", ref(PLAYER_HEALTH)),
        ("trigger", ref(zone)), ("animator", ref(0)),
        ("phases", "\n" + "\n".join(phases)), ("cycleOffset", num(h.get("offset", 0.0))),
        ("damage", h["damage"]), ("strikeInterval", 0.3)])
    return root


def launcher(node, zone, mode, speed, idle=1.8, warning=0.6, burst=0.4, warning_visual=0, burst_visual=0,
             squash=0, on_warning=(), on_burst=(), on_launched=()):
    """A Launcher: mode 0 throws on every landing (a sponge, an awning), mode 1 on a timed
    burst (steam). squash is the Transform that squashes on a throw."""
    return node.script("Assets/Scripts/World/Launcher.cs", "Launcher", [
        ("player", ref(PLAYER_CONTROLLER)), ("zone", ref(zone)), ("mode", mode),
        ("launchSpeed", num(speed)),
        ("idleTime", num(idle)), ("warningTime", num(warning)),
        ("burstTime", num(burst)), ("cycleOffset", 0),
        ("warningVisual", ref(warning_visual)), ("burstVisual", ref(burst_visual)),
        ("squashVisual", ref(squash)), ("squashAmount", 0.35), ("squashTime", 0.18), ("rearmTime", 0.15),
        ("onWarning", unity_event(on_warning)), ("onBurst", unity_event(on_burst)),
        ("onLaunched", unity_event(on_launched))])


def hazard_markers(parent, points, solids):
    """The safe spots a kill zone puts the Pepper back on, each standing on a solid."""
    markers = []
    for mx, my in points:
        on = next(s for s in solids if abs(s[4] - my) < 1e-6 and s[1] <= mx <= s[2])
        marker = Node(f"Marker_{on[0]}", parent, (mx, my + STAND))
        trigger = marker.box((0.8, 0.5), trigger=True, offset=(0, 0.25 - STAND))
        markers.append(marker.script("Assets/Scripts/World/HazardMarker.cs", "HazardMarker", [
            ("player", ref(PLAYER_CONTROLLER)), ("trigger", ref(trigger))]))
    return markers


def kill_zone(name, parent, spec, markers, surface, order, fell_in=None):
    """Water or a drop that costs health and puts the Pepper back on the last marker. The
    surface picture goes on a child, whose scale fits its tiles, so the trigger keeps its size."""
    x0, x1, y0, y1 = spec["x0"], spec["x1"], spec["y0"], spec["y1"]
    node = Node(name, parent, ((x0 + x1) / 2, (y0 + y1) / 2))
    if surface:
        art_node("Surface", node, surface, x0, x1, y0, y1, order)
    trigger = node.box((x1 - x0, y1 - y0), trigger=True)
    node.script("Assets/Scripts/World/KillZone.cs", "KillZone", [
        ("player", ref(PLAYER_CONTROLLER)), ("playerHealth", ref(PLAYER_HEALTH)),
        ("trigger", ref(trigger)), ("markers", ref_list(markers)),
        ("damage", spec["damage"]), ("onFellIn", unity_event([sound(fell_in, node.tr)] if fell_in else []))])
    return node


def counter(name, parent, most):
    """A ResourceCounter for a level's quest items, counted apart from the gems."""
    return Node(name, parent).script("Assets/Scripts/Core/ResourceCounter.cs", "ResourceCounter", [
        ("startingAmount", 0), ("maxAmount", most)])


def pickups(parent, gems, cherries, seeds=(), seed_counter=0, gem=None, cherry=None):
    """Gems, cherries, and seeds: gems recoloured green, counted on the seed counter."""
    gem, cherry = gem or gem_prefab(), cherry or cherry_prefab()
    for i, (x, y) in enumerate(gems, 1):
        Instance(f"Gem_{i:02d}", gem, (x, y), parent)
    for i, (x, y) in enumerate(cherries, 1):
        Instance(f"Cherry_{i}", cherry, (x, y), parent)
    for name, x, y in seeds:
        seed = Instance(name, gem, (x, y), parent, scale=(1.3, 1.3))
        seed.override("renderer", "m_Color.r", "0.55")
        seed.override("renderer", "m_Color.g", "0.95")
        seed.override("renderer", "m_Color.b", "0.45")
        seed.override("pickup", "counter", "", seed_counter)


def checkpoints(parent, points, prefab=None):
    prefab = prefab or checkpoint_prefab()
    for i, (_, x, y) in enumerate(points, 1):
        cp = Instance(f"Checkpoint_{i}", prefab, (x, y + STAND), parent)
        cp.override("script", "playerDeath", "", PLAYER_DEATH)
        cp.override("script", "playerHealth", "", PLAYER_HEALTH)
        cp.override("script", "respawnAnchor", "", cp.tr)


def enemies(table, prefabs=None):
    """Each enemy under the scene's Enemies group, with its two patrol points. table rows are
    (name, prefab name, patrol x0, patrol x1, y). Returns the nodes to hang under Enemies."""
    prefabs = prefabs or {}
    out = []
    for name, prefab_name, x0, x1, y in table:
        prefab = prefabs.get(prefab_name) or enemy_prefab(prefab_name)
        a = Node(f"Patrol_{name}_A", at=(x0, y + PATROL_STAND), father=ENEMIES,
                 path=f"Enemies/Patrol_{name}_A")
        b = Node(f"Patrol_{name}_B", at=(x1, y + PATROL_STAND), father=ENEMIES,
                 path=f"Enemies/Patrol_{name}_B")
        standing = y - body_bottom(prefab) + 0.02
        enemy = Instance(name, prefab, ((x0 + x1) / 2, standing), father=ENEMIES,
                         path=f"Enemies/{name}")
        enemy.override("ai", "patrolPoints.Array.size", "2")
        enemy.override("ai", "'patrolPoints.Array.data[0]'", "", a.tr)
        enemy.override("ai", "'patrolPoints.Array.data[1]'", "", b.tr)
        out += [a, b, enemy]
    return out


def player_sprite():
    """The Pepper's SpriteRenderer as the scene sees it: a stripped stand-in for the one in
    the prefab, so a level exit can fade it. Returns its fileID and its document."""
    prefab = Prefab(PLAYER_PREFAB, PLAYER_SPRITE, PLAYER_ROOT_TRANSFORM)
    f = fid("Player/SpriteRenderer", STRIPPED)
    return f, (f"--- !u!212 &{f} stripped\nSpriteRenderer:\n"
               f"  m_CorrespondingSourceObject: {{fileID: {PLAYER_SPRITE}, guid: {prefab.guid}, type: 3}}\n"
               f"  m_PrefabInstance: {{fileID: {PLAYER_INSTANCE}}}\n  m_PrefabAsset: {{fileID: 0}}\n")


def level_exit(node, trigger, sprite, stand, hop, next_scene, seeds=0, seeds_needed=0, sprout=0,
               hop_height=0.8, hop_time=0.5, out_time=0.7, out_rise=0.35, out_scale=0.35,
               on_started=(), on_sprouted=(), on_finished=()):
    """The LevelExit: the controls go, the seeds are planted if they all came along, the Pepper
    hops to hop and goes, and next_scene loads. stand, hop and sprout are Transforms."""
    return node.script("Assets/Scripts/World/LevelExit.cs", "LevelExit", [
        ("player", ref(PLAYER_CONTROLLER)), ("combat", ref(PLAYER_COMBAT)), ("parry", ref(PLAYER_PARRY)),
        ("playerHealth", ref(PLAYER_HEALTH)), ("playerBody", ref(PLAYER_BODY)), ("playerSprite", ref(sprite)),
        ("trigger", ref(trigger)), ("standSpot", ref(stand)), ("walkSpeed", 2.4),
        ("hopTarget", ref(hop)), ("hopHeight", num(hop_height)), ("hopTime", num(hop_time)),
        ("outTime", num(out_time)), ("outRise", num(out_rise)), ("outScale", num(out_scale)),
        ("seeds", ref(seeds)), ("seedsNeeded", seeds_needed), ("sprout", ref(sprout)),
        ("plantDelay", 0.4), ("growTime", 0.45), ("admireTime", 1.1),
        ("fade", ref(0)), ("fadeDelay", 0.4), ("fadeTime", 1.2), ("endCard", ref(0)),
        ("nextScene", next_scene), ("runProgress", asset_ref(RUN_PROGRESS)), ("gems", ref(PLAYER_GEMS)),
        ("onExitStarted", unity_event(on_started)),
        ("onSprouted", unity_event(on_sprouted)), ("onFinished", unity_event(on_finished))])


def level_entrance(node, sprite, start, step, land, from_scale=1.0, fade_in=False, start_delay=0.3,
                   come_time=0.6, hop_height=0.5, hop_time=0.45, hop_turns=0.0, settle_time=0.15, props=(),
                   on_started=(), on_landed=(), on_finished=()):
    """The LevelEntrance: the Pepper appears at start, comes forward to step, growing from
    from_scale (and fading in), hops to land, turning over hop_turns times on the way, and the
    controls are back. start, step and land
    are Transforms. props move meanwhile, each (transform, travel, delay, time, accelerate,
    switch off after)."""
    moves = "".join(f"\n  - target: {ref(target)}\n    travel: {vec2(*travel)}\n    delay: {num(delay)}\n"
                    f"    time: {num(time)}\n    accelerate: {1 if accelerate else 0}\n"
                    f"    switchOffAfter: {1 if switch_off else 0}"
                    for target, travel, delay, time, accelerate, switch_off in props) or "[]"
    return node.script("Assets/Scripts/World/LevelEntrance.cs", "LevelEntrance", [
        ("player", ref(PLAYER_CONTROLLER)), ("combat", ref(PLAYER_COMBAT)), ("parry", ref(PLAYER_PARRY)),
        ("playerHealth", ref(PLAYER_HEALTH)), ("playerBody", ref(PLAYER_BODY)), ("playerSprite", ref(sprite)),
        ("from", ref(start)), ("fromScale", num(from_scale)), ("fadeIn", 1 if fade_in else 0),
        ("stepOut", ref(step)), ("startDelay", num(start_delay)), ("comeTime", num(come_time)),
        ("landOn", ref(land)), ("hopHeight", num(hop_height)), ("hopTime", num(hop_time)),
        ("hopTurns", num(hop_turns)), ("settleTime", num(settle_time)), ("props", moves),
        ("onStarted", unity_event(on_started)), ("onLanded", unity_event(on_landed)),
        ("onFinished", unity_event(on_finished))])


def reveal_camera(parent, zone, at, ortho_size, screen_x):
    """A zone that hands the view to a second Cinemachine camera while the Pepper stands in
    it: further back, with the Pepper off centre by screen_x, confined like the main one."""
    reveal = Node("CameraReveal", parent, ((zone["x0"] + zone["x1"]) / 2, (zone["y0"] + zone["y1"]) / 2))
    trigger = reveal.box((zone["x1"] - zone["x0"], zone["y1"] - zone["y0"]), trigger=True)

    camera = Node("RevealCamera", reveal, at)
    cm = camera.script(None, "Unity.Cinemachine::Unity.Cinemachine.CinemachineCamera", [
        ("Priority", "\n    Enabled: 1\n    m_Value: 10"), ("OutputChannel", 1), ("StandbyUpdate", 2),
        ("m_StreamingVersion", 20241001), ("m_LegacyPriority", 0),
        ("Target", f"\n    TrackingTarget: {ref(PLAYER_ROOT)}\n    LookAtTarget: {{fileID: 0}}\n"
                   "    CustomLookAtTarget: 0"),
        ("Lens", "\n    FieldOfView: 34\n"
                 f"    OrthographicSize: {num(ortho_size)}\n"
                 "    NearClipPlane: 0.3\n    FarClipPlane: 1000\n    Dutch: 0\n    ModeOverride: 0\n"
                 "    PhysicalProperties:\n      GateFit: 2\n      SensorSize: {x: 21.946, y: 16.002}\n"
                 "      LensShift: {x: 0, y: 0}\n      FocusDistance: 10\n      Iso: 200\n"
                 "      ShutterSpeed: 0.005\n      Aperture: 16\n      BladeCount: 5\n"
                 "      Curvature: {x: 2, y: 11}\n      BarrelClipping: 0.25\n      Anamorphism: 0"),
        ("BlendHint", 0)], slot=7, enabled=False, guid=CM_CAMERA)
    camera.script(None, "Unity.Cinemachine::Unity.Cinemachine.CinemachinePositionComposer", [
        ("CameraDistance", 10), ("DeadZoneDepth", 0),
        ("Composition", f"\n    ScreenPosition: {vec2(screen_x, 0)}\n"
                        "    DeadZone:\n      Enabled: 0\n      Size: {x: 0.2, y: 0.2}\n"
                        "    HardLimits:\n      Enabled: 0\n      Size: {x: 0.8, y: 0.8}\n"
                        "      Offset: {x: 0, y: 0}"),
        ("CenterOnActivate", 1), ("TargetOffset", "{x: 0, y: 0, z: 0}"), ("Damping", "{x: 0.6, y: 0.6, z: 0}"),
        ("Lookahead", "\n    Enabled: 0\n    Time: 0\n    Smoothing: 0\n    IgnoreY: 0")],
        slot=8, guid=CM_POSITION_COMPOSER)
    camera.script(None, "Unity.Cinemachine::Unity.Cinemachine.CinemachineConfiner2D", [
        ("BoundingShape2D", ref(CAMERA_BOUNDS_POLYGON)), ("Damping", 0.5), ("SlowingDistance", 0.8),
        ("OversizeWindow", "\n    Enabled: 0\n    MaxWindowSize: 0\n    Padding: 0"),
        ("m_LegacyMaxWindowSize", -2)], slot=9, guid=CM_CONFINER_2D)

    reveal.script("Assets/Scripts/Camera/CameraRevealZone.cs", "CameraRevealZone", [
        ("player", ref(PLAYER_CONTROLLER)), ("trigger", ref(trigger)), ("revealCamera", ref(cm)),
        ("settleTime", 0.25)])
    return reveal


def parallax(node, factor, vertical=1.0, drift=0.0, anchor=None):
    """A ParallaxLayer on a backdrop node, moving against the Main Camera. With an anchor, the
    layer is where it is placed when the camera is at anchor, wherever the camera starts."""
    return node.script("Assets/Scripts/Camera/ParallaxLayer.cs", "ParallaxLayer", [
        ("cameraTransform", ref(MAIN_CAMERA_TRANSFORM)), ("parallaxFactor", num(factor)),
        ("verticalFactor", num(vertical)), ("anchored", 1 if anchor else 0),
        ("anchor", vec2(*(anchor or (0, 0)))), ("autoScrollSpeed", num(drift)), ("infiniteScroll", 0),
        ("tileWidth", 0), ("spriteRenderer", ref(0))])


def drifters(parent, name, mote, centre, art, count, area, tints, order, scale_range, drift_x, drift_y,
             alpha_range=(0.6, 0.95), sway=(0.25, 0.9), twinkle=0.15, follow=0):
    """Things blowing about: leaves, petals, motes, each a <mote>_<n> child. The field wraps
    at its edges: one that leaves on one side comes back on the other."""
    node = Node(name, parent, centre)
    size = natural_size(PICTURES[art])
    motes = [Node(f"{mote}_{i}", node, centre).sprite(art, size, order, draw_mode=SIMPLE)
             for i in range(1, count + 1)]
    node.script("Assets/Scripts/World/AmbientDrifters.cs", "AmbientDrifters", [
        ("motes", ref_list(motes)), ("variants", "[]"), ("followTarget", ref(follow)),
        ("area", vec2(*area)),
        ("tints", "\n" + "\n".join(f"  - {colour(c)}" for c in tints)),
        ("scaleRange", vec2(*scale_range)), ("alphaRange", vec2(*alpha_range)), ("twinkleSpeed", twinkle),
        ("driftX", vec2(*drift_x)), ("driftY", vec2(*drift_y)),
        ("swayAmplitude", sway[0]), ("swaySpeed", sway[1]), ("sizeDrivesSpeed", 0.5)])
    return node


# --- Reading and patching a scene ----------------------------------------------------------
def split(text):
    head, _, rest = text.partition("--- !u!")
    docs = re.split(r"(?m)^(?=--- !u!)", "--- !u!" + rest)
    return head, [d for d in docs if d]


def doc_id(doc):
    return int(re.match(r"--- !u!\d+ &(-?\d+)", doc).group(1))


def set_line(doc, key, value):
    new, n = re.subn(rf"(?m)^(  {re.escape(key)}: ).*$", lambda m: m.group(1) + value, doc, count=1)
    assert n == 1, f"{key} not found"
    return new


def set_mod(doc, prop, value):
    pattern = rf"(propertyPath: {re.escape(prop)}\n\s+value: )[^\n]*"
    new, n = re.subn(pattern, lambda m: m.group(1) + value, doc, count=1)
    assert n == 1, f"modification {prop} not found"
    return new


def set_field(doc, key, value):
    """Set a component's field, adding it if Unity has not written that field yet."""
    if re.search(rf"(?m)^  {re.escape(key)}:", doc):
        return set_line(doc, key, value)
    return doc.rstrip("\n") + f"\n  {key}: {value}\n"


def set_roots(roots_doc, present, level_root):
    """Drop roots that no longer exist, keep the rest in their order, add the level's root."""
    ids = [int(x) for x in re.findall(r"  - \{fileID: (-?\d+)\}", roots_doc)]
    ids = [x for x in ids if x in present]
    if level_root not in ids:
        ids.append(level_root)
    return roots_doc.split("  m_Roots:")[0] + "  m_Roots:\n" + "".join(f"  - {{fileID: {x}}}\n" for x in ids)



# --- Verification -------------------------------------------------------------------------
def verify(text):
    """Every local reference resolves, and the hierarchy agrees with itself both ways."""
    problems = []
    _, docs = split(text)
    ids = [doc_id(d) for d in docs]
    dupes = {f for f in ids if ids.count(f) > 1}
    if dupes:
        problems.append(f"duplicate fileIDs: {sorted(dupes)[:5]}")
    by_id = {doc_id(d): d for d in docs}

    if doc_id(docs[-1]) != SCENE_ROOTS:
        problems.append("SceneRoots is not the last document")

    for f, d in by_id.items():
        for r in re.findall(r"\{fileID: (-?\d+)\}", d):
            if int(r) != 0 and int(r) not in by_id:
                problems.append(f"{f} refers to missing {r}")

    transforms = {f: d for f, d in by_id.items()
                  if re.match(r"--- !u!(4|224) &-?\d+( stripped)?\n", d)}
    instances = {f: d for f, d in by_id.items() if re.match(r"--- !u!1001 ", d)}

    def children_of(d):
        block = re.search(r"  m_Children:(?: \[\]|\n((?:  - [^\n]*\n)+))", d)
        return [int(x) for x in re.findall(r"fileID: (-?\d+)", block.group(1) or "")] if block else []

    def father_of(f):
        d = by_id[f]
        if " stripped" in d.split("\n")[0]:
            inst = int(re.search(r"m_PrefabInstance: \{fileID: (-?\d+)\}", d).group(1))
            return int(re.search(r"m_TransformParent: \{fileID: (-?\d+)\}", by_id[inst]).group(1))
        return int(re.search(r"m_Father: \{fileID: (-?\d+)\}", d).group(1))

    root_transforms = set()
    for f, d in transforms.items():
        father = father_of(f)
        if father == 0:
            root_transforms.add(f)
        elif f not in children_of(by_id[father]):
            problems.append(f"{f} names {father} as parent, which does not list it")
        for c in children_of(d):
            if c in by_id and father_of(c) != f:
                problems.append(f"{f} lists {c} as a child, which names another parent")
    for f, d in instances.items():
        parent = int(re.search(r"m_TransformParent: \{fileID: (-?\d+)\}", d).group(1))
        stripped = [t for t, td in transforms.items() if f"m_PrefabInstance: {{fileID: {f}}}" in td
                    and " stripped" in td.split("\n")[0]]
        if parent == 0:
            root_transforms.add(f)
            root_transforms.difference_update(stripped)
        elif stripped and stripped[0] not in children_of(by_id[parent]):
            problems.append(f"instance {f} is missing from its parent's children")

    listed = {int(x) for x in re.findall(r"  - \{fileID: (-?\d+)\}", by_id[SCENE_ROOTS])}
    for f in root_transforms - listed:
        problems.append(f"root {f} is not in SceneRoots")
    for f in listed - root_transforms:
        problems.append(f"SceneRoots lists {f}, which is not a root")

    for f, d in by_id.items():
        if re.match(r"--- !u!1 ", d):
            for c in re.findall(r"component: \{fileID: (-?\d+)\}", d):
                cd = by_id.get(int(c), "")
                if f"m_GameObject: {{fileID: {f}}}" not in cd:
                    problems.append(f"GameObject {f} lists component {c}, which belongs elsewhere")
    return problems


# --- The rig every level shares ------------------------------------------------------------
def patch_rig(docs, spawn, bounds, under_enemies, quest_items=0):
    """Moves the parts of the rig a level has to move, in the documents the build did not
    write: the Player and PlayerSpawn to spawn (feet on the floor), the camera's confiner to
    bounds, the level's enemies under Enemies. The AudioManager hears from the Main Camera and
    plays the quest-item sound on quest_items, a ResourceCounter (0 for none). Returns an
    edit(fileID, fn) for the level's own changes."""
    by_id = {doc_id(d): i for i, d in enumerate(docs)}

    def edit(f, fn):
        assert f in by_id, f"scene object {f} is missing"
        docs[by_id[f]] = fn(docs[by_id[f]])

    for f in (PLAYER_CONTROLLER, PLAYER_HEALTH, PLAYER_DEATH):
        assert f in by_id, f"the Player's component {f} is missing from the scene"
    assert "AudioManager" in docs[by_id[AUDIO_MANAGER]], "the AudioManager is missing from the scene"

    # The AudioManager hears from the camera and counts the quest items apart from the gems
    edit(AUDIO_MANAGER, lambda d: set_field(set_field(d, "listener", ref(MAIN_CAMERA_TRANSFORM)),
                                            "questItems", ref(quest_items)))

    sx, sy = spawn
    at = (num(sx), num(sy + STAND))
    edit(PLAYER_INSTANCE, lambda d: set_mod(set_mod(d, "m_LocalPosition.x", at[0]), "m_LocalPosition.y", at[1]))
    edit(PLAYER_SPAWN, lambda d: set_line(d, "m_LocalPosition", f"{{x: {at[0]}, y: {at[1]}, z: 0}}"))

    corners = [(bounds["x0"], bounds["y0"]), (bounds["x1"], bounds["y0"]),
               (bounds["x1"], bounds["y1"]), (bounds["x0"], bounds["y1"])]
    path = "".join(("    - - " if i == 0 else "      - ") + f"{{x: {num(x)}, y: {num(y)}}}\n"
                   for i, (x, y) in enumerate(corners))
    edit(CAMERA_BOUNDS_TRANSFORM, lambda d: set_line(d, "m_LocalPosition", "{x: 0, y: 0, z: 0}"))
    edit(CAMERA_BOUNDS_POLYGON, lambda d: re.sub(r"(    m_Paths:\n)(?:    - - [^\n]*\n|      - [^\n]*\n)+",
                                                 lambda m: m.group(1) + path, d, count=1))

    edit(ENEMIES, lambda d: re.sub(r"  m_Children:(?: \[\]\n|\n(?:  - [^\n]*\n)+)",
                                   "  m_Children:\n" + "".join(f"  - {{fileID: {n.tr}}}\n" for n in under_enemies),
                                   d, count=1))
    return edit


def start_cameras(edit, at):
    """Puts the Main Camera and the follow camera where the view starts. Cinemachine moves
    them on the first frame anyway; what this changes is the camera position a ParallaxLayer
    samples in Awake, so a layer pinned to the camera can be placed against it."""
    for f in (MAIN_CAMERA_TRANSFORM, FOLLOW_CAMERA_TRANSFORM):
        edit(f, lambda d: set_line(d, "m_LocalPosition", f"{{x: {num(at[0])}, y: {num(at[1])}, z: -10}}"))


def tint_global_light(docs, tint):
    """The colour of the scene's Global Light 2D, which every lit sprite is multiplied by."""
    lights = [i for i, d in enumerate(docs) if "m_LightType: 4" in d]
    assert len(lights) == 1, "expected one global light in the scene"
    docs[lights[0]] = set_line(docs[lights[0]], "m_Color", colour(tint))


def remove_subtree(docs, tr):
    """Takes a Transform out of the scene with everything under it: its GameObject and that
    object's components, its children, and prefab instances hung under it."""
    by_id = {doc_id(d): d for d in docs}
    gone = set()

    def children_of(d):
        block = re.search(r"  m_Children:(?: \[\]|\n((?:  - [^\n]*\n)+))", d)
        return [int(x) for x in re.findall(r"fileID: (-?\d+)", block.group(1) or "")] if block else []

    def take(t):
        d = by_id[t]
        if " stripped" in d.split("\n")[0]:
            inst = int(re.search(r"m_PrefabInstance: \{fileID: (-?\d+)\}", d).group(1))
            gone.add(inst)
            gone.update(f for f, x in by_id.items() if f"m_PrefabInstance: {{fileID: {inst}}}" in x)
            return
        go = int(re.search(r"m_GameObject: \{fileID: (-?\d+)\}", d).group(1))
        gone.add(go)
        gone.update(int(c) for c in re.findall(r"component: \{fileID: (-?\d+)\}", by_id[go]))
        for c in children_of(d):
            take(c)

    d = by_id[tr]
    if " stripped" in d.split("\n")[0]:
        inst = int(re.search(r"m_PrefabInstance: \{fileID: (-?\d+)\}", d).group(1))
        father = int(re.search(r"m_TransformParent: \{fileID: (-?\d+)\}", by_id[inst]).group(1))
    else:
        father = int(re.search(r"m_Father: \{fileID: (-?\d+)\}", d).group(1))
    take(tr)
    out = [d for d in docs if doc_id(d) not in gone]
    if father:
        out = [re.sub(rf"  - \{{fileID: {tr}\}}\n", "", d) if doc_id(d) == father else d for d in out]
    return out


def seed(target, drop, guid_salt="pepper-scene:"):
    """Makes a new level's scene, once: the kitchen's scene with the kitchen taken out. drop
    lists the Transforms of the kitchen's own objects outside the owned range (its backdrop,
    its flies). The lighting data stays the kitchen's, so the copy points at none. Later runs
    leave the scene as it is, with whatever the team has added to it."""
    if os.path.exists(target):
        return False
    head, docs = split(open(LVL1).read())
    docs = [d for d in docs if not (OWNED[0] <= doc_id(d) < OWNED[1] or LEGACY[0] <= doc_id(d) < LEGACY[1])]
    for tr in drop:
        docs = remove_subtree(docs, tr)
    present = {doc_id(d) for d in docs}
    roots = docs.pop()
    ids = [int(x) for x in re.findall(r"  - \{fileID: (-?\d+)\}", roots)]
    roots = roots.split("  m_Roots:")[0] + "  m_Roots:\n" + "".join(
        f"  - {{fileID: {x}}}\n" for x in ids if x in present)
    docs = [re.sub(r"m_LightingDataAsset: \{[^}]*\}", "m_LightingDataAsset: {fileID: 0}", d) for d in docs]
    docs = [re.sub(r"  m_Children:\n(?:  - \{fileID: -?\d+\}\n)+", "  m_Children: []\n", d)
            if doc_id(d) == ENEMIES else d for d in docs]
    open(target, "w").write(head + "".join(d if d.endswith("\n") else d + "\n" for d in docs + [roots]))
    rel = os.path.relpath(target, REPO)
    guid = hashlib.md5((guid_salt + rel).encode()).hexdigest()
    open(target + ".meta", "w").write(f"fileFormatVersion: 2\nguid: {guid}\nDefaultImporter:\n"
                                      "  externalObjects: {}\n  userData: \n  assetBundleName: \n"
                                      "  assetBundleVariant: \n")
    return True


def scene_guid(path):
    return guid_of(os.path.relpath(path, REPO))


# --- Writing the level -----------------------------------------------------------------------
def build(path, make, patch):
    """make() builds the level's nodes and returns (root, under_enemies, extras, context);
    extras are documents written as they are. patch(docs, under_enemies, context) moves the
    rig. The owned objects are written fresh; everything else keeps its place."""
    head, docs = split(open(path).read())

    def owned(d):
        f = doc_id(d)
        return OWNED[0] <= f < OWNED[1] or LEGACY[0] <= f < LEGACY[1]

    docs = [d for d in docs if not owned(d)]
    roots_doc = docs.pop()
    assert doc_id(roots_doc) == SCENE_ROOTS, "SceneRoots is expected to be the last document"

    root, under_enemies, extras, context = make()
    generated = root.emit()
    for n in under_enemies:
        generated += n.emit()
    generated += extras

    docs = patch(docs, under_enemies, context)
    present = {doc_id(d) for d in docs + generated}
    roots_doc = set_roots(roots_doc, present, root.tr)

    out = head + "".join(d if d.endswith("\n") else d + "\n" for d in docs + generated + [roots_doc])
    open(path, "w").write(out)
    return out


def main(path, make, patch):
    """python3 build_scene.py builds the level and verifies it; --check only verifies."""
    text = open(path).read() if "--check" in sys.argv else build(path, make, patch)
    problems = verify(text)
    for p in problems[:40]:
        print("PROBLEM:", p)
    _, docs = split(text)
    print(f"{len(docs)} objects, {len(problems)} problems")
    return 1 if problems else 0
