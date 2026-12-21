"""
Level 1 - The Kitchen. Builds the level into Assets/Scenes/Lvl1.unity from layout.py.

    python3 Tools/level1/build_scene.py           rebuild the kitchen, then verify the scene
    python3 Tools/level1/build_scene.py --check   only verify the scene

What it owns: every object whose fileID is in OWNED - the whole Kitchen hierarchy, the
three enemies and their patrol points, and the stripped stand-in for the Player's sprite
that the level exit fades. Each run deletes all of that and writes it again
from layout.py, so a change made to those objects in the editor is lost on the next run:
change layout.py or this file instead. Objects the team adds in the editor get Unity's
own random fileIDs, which fall outside the range and are left alone.

It also moves a few scene objects it does not own: the Player and PlayerSpawn, the camera
bounds, the flies and light shafts under Ambience. The forest parallax is switched off,
since the kitchen's back wall stands where it was. The AudioManager is pointed at the camera
and the seed counter; the kitchen's objects call its Play methods from their events. The
sounds themselves are filled in on the AudioManager, which the build leaves alone.

Every sprite is one of draw_art.py's pictures, so run that first when the art has changed:
this reads each picture's guid from its .meta file.

Unity reads hand-written scene YAML as long as every reference resolves and the
hierarchy agrees with itself. verify() checks both after every build.
"""

import hashlib
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import draw_art  # noqa: E402  (the path has to be set up first)
import layout  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
SCENE = os.path.join(REPO, "Assets", "Scenes", "Lvl1.unity")

OWNED = (2100000000000000000, 2200000000000000000)

# The blockout course this replaced. Deleted on every run; after the first there is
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
PLAYER_SPRITE = 1102457643944670748             # the SpriteRenderer, inside Player.prefab
PLAYER_PREFAB = "Assets/Prefabs/Player/Player.prefab"
PLAYER_SPAWN = 1950000002
CAMERA_BOUNDS_TRANSFORM = 704778788
CAMERA_BOUNDS_POLYGON = 704778787
FOREST_PARALLAX = 1900000001
ENEMIES = 1710000010
AUDIO_MANAGER = 1960000003
MAIN_CAMERA_TRANSFORM = 519420032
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

# --- Look -------------------------------------------------------------------------------
# Every solid's picture, by name, from draw_art.py. Each is drawn at its box's size, or tiled
# across it. The pictures come out as drawn: the tint is white, except where a flat picture
# is coloured in the scene.
SOLID_ART = {
    "Fridge_Side": "enamel_side", "Wall_Right": "enamel_side",
    "Counter_A": "counter_front", "Counter_B": "counter_front", "Counter_C": "counter_front",
    "Stove": "stove_front", "SinkFloor": "steel", "Sill": "sill",
    "CuttingBoard": "cutting_board", "Jar_Paprika": "jar_paprika", "Jar_Turmeric": "jar_turmeric",
    "Jar_Herbs": "jar_herbs", "SaltShaker": "salt_shaker", "SugarBowl": "sugar_bowl",
    "Pot": "pot", "SteamPot": "steam_pot", "SpiceRack": "spice_rack", "Sponge": "sponge",
    "Bowl": "bowl", "PlateStack": "plate_stack", "SoapDish": "soap_dish", "TeaTowel": "tea_towel",
    "OilBottle": "oil_tin", "WallShelf": "wall_shelf", "WallClock": "clock_ledge",
}
TOPS = {"Counter_A": "counter_top", "Counter_B": "counter_top", "Counter_C": "counter_top",
        "Stove": "stove_top"}
MIRRORED = {"Wall_Right"}       # the room's right end faces the other way
WHITE, BACK_WALL, BASIN = "#FFFFFF", "#ECDCC0", "#D5D9DD"

# Sorting orders. The Pepper draws at 2 and the enemies at 0.
ORDER = dict(wall=-100, splash=-99, cabinets=-98, view=-97, fixtures=-95, sash=-95, frame=-94,
             room=0, tops=1, props=1, hazards=3, water=4)

# --- Ambience moved into the kitchen ------------------------------------------------------
# (prefab instance under Ambience, new name, x, y). Flies where a kitchen has them: the
# chopped vegetables, the sugar, the dirty plates, the window.
FLIES = [
    (2040000000000000010, "Fly_Board_A", 2.0, 0.8),
    (2040000000000000020, "Fly_Board_B", 2.45, 0.95),
    (2040000000000000030, "Fly_Sugar_A", 16.2, 1.05),
    (2040000000000000040, "Fly_Sugar_B", 16.75, 1.2),
    (2040000000000000050, "Fly_Sugar_C", 16.5, 0.95),
    (2040000000000000060, "Fly_Plates_A", 43.9, 1.0),
    (2040000000000000070, "Fly_Plates_B", 44.4, 1.15),
    (2040000000000000080, "Fly_Window_A", 68.4, 2.6),
    (2040000000000000090, "Fly_Window_B", 69.1, 2.85),
]
# (prefab instance, name, x, y, scale). Warm downlights hanging from the cabinets' underside
# to the counter. The shaft sprite is 1 x 4 units with its pivot at the top.
CABINET_BOTTOM = 4.6
DOWNLIGHTS = [
    (2040000000000000100, "Downlight_Board", 3.0, CABINET_BOTTOM, (0.9, CABINET_BOTTOM / 4)),
    (2040000000000000110, "Downlight_Jars", 12.6, CABINET_BOTTOM, (0.9, CABINET_BOTTOM / 4)),
    (2040000000000000120, "Downlight_Stove", 25.0, CABINET_BOTTOM, (0.9, CABINET_BOTTOM / 4)),
]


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


def art_guid(art):
    path = draw_art.ASSETS[art]["path"]
    assert os.path.exists(os.path.join(REPO, path + ".meta")), f"{path} is missing: run draw_art.py"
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
        """One of draw_art's pictures. The draw mode follows the picture unless given."""
        if draw_mode is None:
            draw_mode = TILED if draw_art.ASSETS[art]["mode"] == "tile" else SLICED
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


# --- The kitchen --------------------------------------------------------------------------
def odd_count(n):
    """The odd whole number nearest n. An odd number of tiles centred on the pivot ends in
    whole tiles at both edges, whichever corner or centre the renderer tiles from."""
    return max(1, int(round((n - 1) / 2)) * 2 + 1)


def art_node(name, parent, art, x0, x1, y0, y1, order, tint=WHITE, active=True, mirrored=False):
    """A node that shows one of draw_art's pictures over a box. A tiled picture is repeated
    a whole, odd number of times, and the node's scale stretches it the last few percent."""
    w, h = x1 - x0, y1 - y0
    size, sx, sy = (w, h), 1.0, 1.0
    a = draw_art.ASSETS[art]
    if a["mode"] == "tile":
        tw, th = draw_art.natural_size(a)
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
    if draw_art.ASSETS[art]["mode"] == "tile" or mirrored:
        art_node("Front", node, art, x0, x1, y0, y1, order, mirrored=mirrored)
    else:
        node.sprite(art, (x1 - x0, y1 - y0), order)
    return node


def knife_looks(root, h):
    """Blade down in the area that hurts, or raised clear of a jumping Pepper's head."""
    cx, w, blade = (h["x0"] + h["x1"]) / 2, h["x1"] - h["x0"], h["y1"] - h["y0"]
    looks = {}
    for name, bottom in (("Down", h["y0"]), ("Up", h["y1"] + 0.2)):
        knife = art_node(name, root, "knife_blade", cx - w / 2, cx + w / 2, bottom, bottom + blade, ORDER["hazards"])
        art_node("Handle", knife, "knife_handle", cx - 0.1, cx + 0.1, bottom + blade, bottom + blade + 0.45,
                 ORDER["hazards"])
        looks[name] = knife
    up, down = looks["Up"], looks["Down"]
    return {"raised": (up, 0), "wobble": (up, 0.03), "chop": (down, 0), "stuck": (down, 0), "lift": (up, 0)}


def burner_looks(root, h):
    """A ring that is always there, a blue sputter for the tell, the flame column."""
    cx, w, y0, y1 = (h["x0"] + h["x1"]) / 2, h["x1"] - h["x0"], h["y0"], h["y1"]
    art_node("Ring", root, "burner_ring", cx - w / 2 - 0.2, cx + w / 2 + 0.2, y0 - 0.1, y0, ORDER["tops"] + 1)
    sputter = art_node("Sputter", root, "sputter", cx - 0.18, cx + 0.18, y0, y0 + 0.25, ORDER["hazards"])
    flame = art_node("Flame", root, "flame", cx - w / 2, cx + w / 2, y0, y1, ORDER["hazards"])
    return {"sputter": (sputter, 0.015), "flame": (flame, 0.01)}


def drip_looks(root, h):
    """A drop swelling at the spout, its fall as a streak, a splash on the bowl."""
    cx, y0, y1 = (h["x0"] + h["x1"]) / 2, h["y0"], h["y1"]
    swell = art_node("Swell", root, "drop", cx - 0.07, cx + 0.07, y1 - 0.18, y1, ORDER["hazards"])
    fall = art_node("Fall", root, "drip_fall", cx - 0.05, cx + 0.05, y0, y1, ORDER["hazards"])
    splash = art_node("Splash", root, "splash", cx - 0.25, cx + 0.25, y0, y0 + 0.16, ORDER["hazards"])
    return {"swell": (swell, 0.008), "fall": (fall, 0), "splash": (splash, 0)}


HAZARD_LOOKS = {"Knife": knife_looks, "Burner": burner_looks, "Drip": drip_looks}

# The sound each phase starts with, by hazard and phase. The tell gets one, and so does
# the strike, so the rhythm can be heard as well as seen.
PHASE_SOUNDS = {
    ("Knife", "wobble"): "PlayKnifeWobble", ("Knife", "chop"): "PlayKnifeChop",
    ("Burner", "sputter"): "PlayBurnerSputter", ("Burner", "flame"): "PlayBurnerIgnite",
    ("Drip", "fall"): "PlayDripFall", ("Drip", "splash"): "PlayDripSplash",
}


def timed_hazard(h, parent):
    x0, x1, y0, y1 = h["x0"], h["x1"], h["y0"], h["y1"]
    root = Node(h["name"], parent, ((x0 + x1) / 2, (y0 + y1) / 2))
    zone = root.box((x1 - x0, y1 - y0), trigger=True)
    kind = next(key for key in HAZARD_LOOKS if h["name"].startswith(key))
    looks = HAZARD_LOOKS[kind](root, h)

    # In the editor, show what the hazard looks like at the moment the level starts
    offset = h.get("offset", 0.0) % layout.cycle_length(h["phases"])
    first = None
    for name, seconds, _ in h["phases"]:
        if offset < seconds:
            first = name
            break
        offset -= seconds
    shown = looks.get(first, (None, 0))[0]
    for visual, _ in looks.values():
        visual.active = visual is shown

    phases = []
    for name, seconds, harmful in h["phases"]:
        visual, shake = looks.get(name, (None, 0))
        method = PHASE_SOUNDS.get((kind, name))
        phases.append(f"  - name: {name}\n    duration: {num(seconds)}\n    harmful: {1 if harmful else 0}\n"
                      f"    visual: {ref(visual.go if visual else 0)}\n    shake: {num(shake)}\n"
                      "    animationState: \n    onStarted:"
                      + unity_event([sound(method, root.tr)] if method else [], indent=6))
    root.script("Assets/Scripts/World/TimedHazard.cs", "TimedHazard", [
        ("player", ref(PLAYER_CONTROLLER)), ("playerHealth", ref(PLAYER_HEALTH)),
        ("trigger", ref(zone)), ("animator", ref(0)),
        ("phases", "\n" + "\n".join(phases)), ("cycleOffset", num(h.get("offset", 0.0))),
        ("damage", h["damage"]), ("strikeInterval", 0.3)])


def build_decor(backdrop):
    """Things on the wall that are only there to look at: no colliders."""
    order = ORDER["fixtures"]
    art_node("Utensils", backdrop, "utensil_rail", 0.4, 3.0, 2.6, 4.3, order)
    art_node("Calendar", backdrop, "calendar", 17.6, 18.4, 2.2, 3.2, order)
    # The clock face hangs under its ledge, between the ledge and the wall shelf
    _, cx0, cx1, cy0, _, _ = layout.solid("WallClock")
    mid = (cx0 + cx1) / 2
    art_node("ClockFace", backdrop, "clock_face", mid - 0.31, mid + 0.31, cy0 - 0.64, cy0 - 0.02, order)
    # Brackets under the shelves, the right one of each pair mirrored
    for shelf in ("SpiceRack", "WallShelf"):
        _, x0, x1, y0, _, _ = layout.solid(shelf)
        for side, x, mirrored in (("L", x0 + 0.3, False), ("R", x1 - 0.3, True)):
            art_node(f"Bracket_{shelf}_{side}", backdrop, "bracket", x - 0.11, x + 0.11, y0 - 0.3, y0, order,
                     mirrored=mirrored)
    # What the knife has been chopping, beside it on the board
    knife = next(h for h in layout.HAZARDS if h["name"] == "Knife")
    board_top = layout.solid("CuttingBoard")[4]
    art_node("ChoppedPepper", backdrop, "board_veg", knife["x1"] - 0.05, knife["x1"] + 2.15, board_top,
             board_top + 0.32, ORDER["props"])


def build_kitchen():
    """The Kitchen hierarchy, plus the nodes and instances that hang under Enemies."""
    gem = Prefab("Assets/Prefabs/World/Gem.prefab", 6100000000000000001, 6100000000000000002,
                 renderer=6100000000000000003, pickup=6100000000000000006)
    cherry = Prefab("Assets/Prefabs/World/Cherry.prefab", 6200000000000000001, 6200000000000000002)
    checkpoint = Prefab("Assets/Prefabs/World/Checkpoint.prefab", 6300000000000000001,
                        6300000000000000002, script=6300000000000000004)
    light_shaft = Prefab("Assets/Prefabs/World/LightShaft.prefab", 6500000000000000001,
                         6500000000000000002, renderer=6500000000000000003)
    enemy_prefabs = {
        "Bettle": Prefab("Assets/Prefabs/Enemies/Bettle.prefab", 5011000000000000201,
                         5011000000000000202, ai=5011000000000000208),
        "Opossum": Prefab("Assets/Prefabs/Enemies/Opossum.prefab", 5011000000000000001,
                          5011000000000000002, ai=5011000000000000008),
        "Bear": Prefab("Assets/Prefabs/Enemies/Bear.prefab", 5011000000000000601,
                       5011000000000000602, ai=5011000000000000608),
    }

    kitchen = Node("Kitchen")
    backdrop = Node("Backdrop", kitchen)
    room = Node("Room", kitchen)
    props = Node("Props", kitchen)
    sink = Node("Sink", kitchen)
    hazards = Node("Hazards", kitchen)
    pickups = Node("Pickups", kitchen)
    checkpoints = Node("Checkpoints", kitchen)
    quest = Node("Quest", kitchen)

    # Back wall. No colliders: it is all behind the playfield.
    cb = layout.CAMERA_BOUNDS
    art_node("Wall", backdrop, "plain", cb["x0"], cb["x1"], cb["y0"], cb["y1"], ORDER["wall"], tint=BACK_WALL)
    art_node("Backsplash", backdrop, "wall_tiles", -3.0, 72.0, 0.0, CABINET_BOTTOM, ORDER["splash"])
    art_node("UpperCabinets", backdrop, "upper_cabinets", -3.0, 46.0, CABINET_BOTTOM, cb["y1"], ORDER["cabinets"])
    art_node("CabinetShadow", backdrop, "cabinet_shadow", -3.0, 46.0, CABINET_BOTTOM - 0.45, CABINET_BOTTOM,
             ORDER["cabinets"])
    # A wooden rail tops the tiles where there are no cabinets, up to the window frame
    art_node("PictureRail", backdrop, "counter_top", 46.0, layout.WINDOW["x0"] - 0.2, CABINET_BOTTOM,
             CABINET_BOTTOM + 0.12, ORDER["fixtures"])
    drip = next(h for h in layout.HAZARDS if h["name"] == "Drip")
    art_node("Tap_Riser", backdrop, "chrome_bar", 39.95, 40.2, 0.0, drip["y1"] + 0.22, ORDER["fixtures"])
    art_node("Tap_Spout", backdrop, "chrome_bar", 39.95, drip["x1"] + 0.2, drip["y1"], drip["y1"] + 0.22,
             ORDER["fixtures"])
    towel = layout.solid("TeaTowel")
    art_node("TowelRail", backdrop, "towel_rail", towel[1] - 0.4, towel[2] + 0.4, towel[4], towel[4] + 0.12,
             ORDER["fixtures"])
    build_decor(backdrop)

    # Every solid: on the Ground layer, which is also the wall layer
    sponge = steam = None
    for name, x0, x1, y0, y1, kind in layout.SOLIDS:
        if name == "Latch":
            continue    # built with the window, in build_quest
        art = SOLID_ART[name]
        if kind == "structure":
            node = solid_node(name, room, x0, x1, y0, y1, art, ORDER["room"], mirrored=name in MIRRORED)
            if name in TOPS:
                art_node("Top", node, TOPS[name], x0, x1, y1 - 0.12, y1, ORDER["tops"])
        elif kind == "bouncy":
            # The collider stays put on the root; the squash goes on a sprite-only child
            sponge = Node(name, sink, ((x0 + x1) / 2, (y0 + y1) / 2), layer=6)
            sponge.box((x1 - x0, y1 - y0))
            sponge.visual = art_node("Visual", sponge, art, x0, x1, y0, y1, ORDER["props"])
        else:
            node = solid_node(name, props, x0, x1, y0, y1, art, ORDER["props"])
            if name == "SteamPot":
                steam = node

    # Behind the water: the inside of the sink
    sink_floor = layout.solid("SinkFloor")
    art_node("Basin", sink, "steel", sink_floor[1], sink_floor[2], sink_floor[4], 0.0, ORDER["splash"], tint=BASIN)

    # The steam pot: a trigger over the lid that throws on the burst
    vent_spec = next(h for h in layout.HAZARDS if h["name"] == "SteamPot")
    vx0, vx1, vy0, vy1 = vent_spec["x0"], vent_spec["x1"], vent_spec["y0"], vent_spec["y1"]
    vent = Node("SteamVent", steam, ((vx0 + vx1) / 2, (vy0 + vy1) / 2))
    vent_trigger = vent.box((vx1 - vx0, vy1 - vy0), trigger=True)
    pot = layout.solid("SteamPot")
    rattle = art_node("LidRattle", vent, "lid_rattle", pot[1] + 0.1, pot[2] - 0.1, pot[4] - 0.08, pot[4] + 0.06,
                      ORDER["hazards"], active=False)
    plume = art_node("Steam", vent, "steam", vx0 - 0.05, vx1 + 0.05, vy0, vy0 + 2.6, ORDER["hazards"], active=False)
    vent.script("Assets/Scripts/World/Launcher.cs", "Launcher", [
        ("player", ref(PLAYER_CONTROLLER)), ("zone", ref(vent_trigger)), ("mode", 1),
        ("launchSpeed", num(vent_spec["launch"])),
        ("idleTime", num(vent_spec["idle"])), ("warningTime", num(vent_spec["warning"])),
        ("burstTime", num(vent_spec["burst"])), ("cycleOffset", 0),
        ("warningVisual", ref(rattle.go)), ("burstVisual", ref(plume.go)),
        ("squashVisual", ref(0)), ("squashAmount", 0.35), ("squashTime", 0.18), ("rearmTime", 0.15),
        ("onWarning", unity_event([sound("PlaySteamRattle", vent.tr)])),
        ("onBurst", unity_event([sound("PlaySteamBurst", vent.tr)])), ("onLaunched", unity_event())])

    # The sponge throws on every landing
    sponge_spec = next(h for h in layout.HAZARDS if h["name"] == "Sponge")
    sponge_collider = fid(sponge.path, COL)
    sponge.script("Assets/Scripts/World/Launcher.cs", "Launcher", [
        ("player", ref(PLAYER_CONTROLLER)), ("zone", ref(sponge_collider)), ("mode", 0),
        ("launchSpeed", num(sponge_spec["launch"])),
        ("idleTime", 1.8), ("warningTime", 0.6), ("burstTime", 0.4), ("cycleOffset", 0),
        ("warningVisual", ref(0)), ("burstVisual", ref(0)),
        ("squashVisual", ref(sponge.visual.tr)), ("squashAmount", 0.35), ("squashTime", 0.18),
        ("rearmTime", 0.15), ("onWarning", unity_event()), ("onBurst", unity_event()),
        ("onLaunched", unity_event([sound("PlaySpongeBounce", sponge.tr)]))])

    # The water and the safe spots it puts the Pepper back on
    markers = []
    for mx, my in layout.HAZARD_MARKERS:
        on = next(s for s in layout.SOLIDS if abs(s[4] - my) < 1e-6 and s[1] <= mx <= s[2])
        marker = Node(f"Marker_{on[0]}", sink, (mx, my + STAND))
        trigger = marker.box((0.8, 0.5), trigger=True, offset=(0, 0.25 - STAND))
        markers.append(marker.script("Assets/Scripts/World/HazardMarker.cs", "HazardMarker", [
            ("player", ref(PLAYER_CONTROLLER)), ("trigger", ref(trigger))]))
    water_spec = next(h for h in layout.HAZARDS if h["name"] == "SinkWater")
    wx0, wx1, wy0, wy1 = water_spec["x0"], water_spec["x1"], water_spec["y0"], water_spec["y1"]
    water = Node("Water", sink, ((wx0 + wx1) / 2, (wy0 + wy1) / 2))
    art_node("Surface", water, "water", wx0, wx1, wy0, wy1, ORDER["water"])     # its scale fits the tiles
    water_trigger = water.box((water_spec["x1"] - water_spec["x0"], water_spec["y1"] - water_spec["y0"]),
                              trigger=True)
    water.script("Assets/Scripts/World/KillZone.cs", "KillZone", [
        ("player", ref(PLAYER_CONTROLLER)), ("playerHealth", ref(PLAYER_HEALTH)),
        ("trigger", ref(water_trigger)), ("markers", ref_list(markers)),
        ("damage", water_spec["damage"]), ("onFellIn", unity_event([sound("PlayFallInWater", water.tr)]))])

    # Timed hazards: a trigger over the area that hurts, and a greybox visual per phase
    for h in layout.HAZARDS:
        if h["kind"] == "TimedHazard":
            timed_hazard(h, hazards)

    # Pickups. Seeds are gems recoloured, counted apart from the gems.
    seed_counter = Node("SeedCounter", quest)
    seeds = seed_counter.script("Assets/Scripts/Core/ResourceCounter.cs", "ResourceCounter", [
        ("startingAmount", 0), ("maxAmount", len(layout.SEEDS))])
    for i, (x, y) in enumerate(layout.GEMS, 1):
        Instance(f"Gem_{i:02d}", gem, (x, y), pickups)
    for i, (x, y) in enumerate(layout.CHERRIES, 1):
        Instance(f"Cherry_{i}", cherry, (x, y), pickups)
    for name, x, y in layout.SEEDS:
        seed = Instance(name, gem, (x, y), pickups, scale=(1.3, 1.3))
        seed.override("renderer", "m_Color.r", "0.55")
        seed.override("renderer", "m_Color.g", "0.95")
        seed.override("renderer", "m_Color.b", "0.45")
        seed.override("pickup", "counter", "", seeds)

    extras = build_quest(quest, seeds, light_shaft)

    for i, (_, x, y) in enumerate(layout.CHECKPOINTS, 1):
        cp = Instance(f"Checkpoint_{i}", checkpoint, (x, y + STAND), checkpoints)
        cp.override("script", "playerDeath", "", PLAYER_DEATH)
        cp.override("script", "playerHealth", "", PLAYER_HEALTH)
        cp.override("script", "respawnAnchor", "", cp.tr)

    # Enemies go under the scene's Enemies group, each with its two patrol points
    under_enemies = []
    for name, prefab_name, x0, x1, y in layout.ENEMIES:
        prefab = enemy_prefabs[prefab_name]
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
        under_enemies += [a, b, enemy]

    return kitchen, under_enemies, extras, seeds


# --- The way out ----------------------------------------------------------------------------
SASH_OPEN = 0.22        # an open sash's width, seen from inside, as a fraction of its shut width


def player_sprite():
    """The Pepper's SpriteRenderer as the scene sees it: a stripped stand-in for the one in
    the prefab, so the exit can fade it."""
    prefab = Prefab(PLAYER_PREFAB, PLAYER_SPRITE, PLAYER_ROOT_TRANSFORM)
    f = fid("Player/SpriteRenderer", STRIPPED)
    return f, (f"--- !u!212 &{f} stripped\nSpriteRenderer:\n"
               f"  m_CorrespondingSourceObject: {{fileID: {PLAYER_SPRITE}, guid: {prefab.guid}, type: 3}}\n"
               f"  m_PrefabInstance: {{fileID: {PLAYER_INSTANCE}}}\n  m_PrefabAsset: {{fileID: 0}}\n")


def build_window(quest, light_shaft):
    """The window: shut, open, the swing between, the light and the leaves it lets in."""
    win = layout.WINDOW
    x0, x1, y0, y1 = win["x0"], win["x1"], win["y0"], win["y1"]
    mid_x, mid_y = (x0 + x1) / 2, (y0 + y1) / 2
    sill_top = layout.solid("Sill")[4]

    window = Node("Window", quest, (mid_x, mid_y))
    # The garden at sunset is always there behind the glass: the goal, seen from the start
    art_node("View", window, "window_view", x0, x1, y0, y1, ORDER["view"])
    art_node("Frame", window, "window_frame", x0 - 0.2, x1 + 0.2, sill_top, y1 + 0.2, ORDER["frame"])

    # Shut, the two sashes meet in the middle. Open, the same sashes start there and swing.
    half = (x1 - x0) / 2
    shut = Node("Shut", window, (mid_x, mid_y))
    art_node("Sash_L", shut, "sash", x0, mid_x, y0, y1, ORDER["sash"])
    art_node("Sash_R", shut, "sash", mid_x, x1, y0, y1, ORDER["sash"], mirrored=True)

    opened = Node("Open", window, (mid_x, mid_y), active=False)

    # Each sash hangs on a hinge at its outer edge. The hinge's x scale is the open look; the
    # sash is placed as if the hinge were unscaled, and the scale squeezes it into place.
    sashes = []
    for side, hinge_x, sign in (("L", x0, 1), ("R", x1, -1)):
        hinge = Node(f"Hinge_{side}", opened, (hinge_x, mid_y), scale=(sign * SASH_OPEN, 1))
        art_node("Sash", hinge, "sash", hinge_x, hinge_x + half, y0, y1, ORDER["sash"])
        sashes.append(hinge.tr)

    # The evening light, slanting in from the top of the window toward the room
    light = Instance("EveningLight", light_shaft, (mid_x + 0.6, y1 - 0.1), opened,
                     scale=(2.2, 1.35), angle=-28)
    light.override("renderer", "m_Color.r", "1")
    light.override("renderer", "m_Color.g", "0.74")
    light.override("renderer", "m_Color.b", "0.48")
    light.override("renderer", "m_Color.a", "0.3")

    # Leaves blowing in. The field wraps at its edges: a leaf that leaves on the left comes
    # back at the window, as the next one blowing in.
    centre = (x1 - 4.0, mid_y - 0.2)
    leaves = Node("Leaves", opened, centre)
    leaf = draw_art.natural_size(draw_art.ASSETS["leaf"])
    motes = [Node(f"Leaf_{i}", leaves, centre).sprite("leaf", leaf, ORDER["props"], draw_mode=SIMPLE)
             for i in range(1, 9)]
    leaves.script("Assets/Scripts/World/AmbientDrifters.cs", "AmbientDrifters", [
        ("motes", ref_list(motes)), ("variants", "[]"), ("followTarget", ref(0)),
        ("area", vec2(8.0, y1 - y0)),
        ("tints", "\n" + "\n".join(f"  - {colour(c)}" for c in ("#8DB255", "#C9A23A", "#D2733A"))),
        ("scaleRange", vec2(0.25, 0.42)), ("alphaRange", vec2(0.6, 0.95)), ("twinkleSpeed", 0.15),
        ("driftX", vec2(-0.75, -0.35)), ("driftY", vec2(-0.25, 0.05)),
        ("swayAmplitude", 0.25), ("swaySpeed", 0.9), ("sizeDrivesSpeed", 0.5)])

    return window, shut, opened, sashes


def build_quest(quest, seeds, light_shaft):
    """The latch, the window it opens, the flowerpot, the way out, and the camera reveal
    that first shows the window. Returns the extra documents the build has to write."""
    sprite_ref, sprite_doc = player_sprite()
    window, shut, opened, sashes = build_window(quest, light_shaft)
    sill_top = layout.solid("Sill")[4]

    # The way out: live once the window is open
    ez = layout.EXIT_ZONE
    exit_node = Node("Exit", window, ((ez["x0"] + ez["x1"]) / 2, (ez["y0"] + ez["y1"]) / 2), active=False)
    exit_trigger = exit_node.box((ez["x1"] - ez["x0"], ez["y1"] - ez["y0"]), trigger=True)
    stand = Node("StandSpot", exit_node, (layout.EXIT_STAND_X, sill_top + FEET))
    hop_x, hop_y = layout.EXIT_HOP_TO
    hop = Node("HopTarget", exit_node, (hop_x, hop_y + FEET))

    gate = window.script("Assets/Scripts/World/WindowGate.cs", "WindowGate", [
        ("hideWhenOpen", ref_list([shut.go])), ("showWhenOpen", ref_list([opened.go, exit_node.go])),
        ("sashes", ref_list(sashes)), ("swingTime", 0.7),
        ("onOpened", unity_event([sound("PlayWindowOpened", window.tr)]))])

    # The latch: knocked flat by a landing, and the window opens
    _, x0, x1, y0, y1, _ = layout.solid("Latch")
    cx, hinge_y = (x0 + x1) / 2, y0 + 0.1
    latch = Node("Latch", quest, (cx, (y0 + y1) / 2), layer=6)
    body = latch.box((x1 - x0, y1 - y0))
    art_node("Base", latch, "latch_base", x0 - 0.05, x1 + 0.05, y0, hinge_y, ORDER["props"])
    up = art_node("Up", latch, "latch_up", x0, x1, hinge_y, y1, ORDER["props"])
    # Lying flat to the right of its hinge; the lever swings it down from upright
    down = Node("Down", latch, (cx, hinge_y), active=False)
    length = y1 - hinge_y
    art_node("Lever", down, "latch_down", cx, cx + length, hinge_y - 0.15, hinge_y + 0.15, ORDER["props"])
    latch.script("Assets/Scripts/World/LatchLever.cs", "LatchLever", [
        ("player", ref(PLAYER_CONTROLLER)), ("body", ref(body)), ("upLook", ref(up.go)),
        ("downLook", ref(down.tr)), ("fallTime", 0.14), ("fallFrom", 90),
        ("onPulled", unity_event([(gate, "WindowGate, Assembly-CSharp", "Open"),
                                  sound("PlayLatchPulled", latch.tr)]))])

    # The flowerpot, and the sprout that comes up in it when the seeds are planted. The
    # sprout grows from its pivot, down in the soil, and draws behind the pot.
    pot_x, pot_y = layout.FLOWERPOT
    pot = art_node("Flowerpot", quest, "flowerpot", pot_x - 0.4, pot_x + 0.4, pot_y, pot_y + 0.5, ORDER["props"])
    sprout = Node("Sprout", pot, (pot_x, pot_y + 0.4), active=False)
    art_node("Plant", sprout, "sprout", pot_x - 0.3, pot_x + 0.3, pot_y + 0.4, pot_y + 1.0, ORDER["room"])

    exit_node.script("Assets/Scripts/World/LevelExit.cs", "LevelExit", [
        ("player", ref(PLAYER_CONTROLLER)), ("combat", ref(PLAYER_COMBAT)), ("parry", ref(PLAYER_PARRY)),
        ("playerHealth", ref(PLAYER_HEALTH)), ("playerBody", ref(PLAYER_BODY)), ("playerSprite", ref(sprite_ref)),
        ("trigger", ref(exit_trigger)), ("standSpot", ref(stand.tr)), ("walkSpeed", 2.4),
        ("hopTarget", ref(hop.tr)), ("hopHeight", 0.8), ("hopTime", 0.5),
        ("outTime", 0.7), ("outRise", 0.35), ("outScale", 0.35),
        ("seeds", ref(seeds)), ("seedsNeeded", len(layout.SEEDS)), ("sprout", ref(sprout.tr)),
        ("plantDelay", 0.4), ("growTime", 0.45), ("admireTime", 1.1),
        ("fade", ref(0)), ("fadeDelay", 0.4), ("fadeTime", 1.2), ("endCard", ref(0)),
        ("nextScene", layout.NEXT_SCENE),
        ("onExitStarted", unity_event([sound("PlayLevelComplete")])),
        ("onSprouted", unity_event([sound("PlaySprout", sprout.tr)])), ("onFinished", unity_event())])

    build_reveal(quest)
    return [sprite_doc]


def build_reveal(quest):
    """On the shelf past CP3 the view slides right to the window: a second Cinemachine
    camera, off until the Pepper stands in the zone. It follows the Pepper from further
    back with the Pepper near the left edge; the confiner keeps the view in the room."""
    rz = layout.REVEAL_ZONE
    reveal = Node("CameraReveal", quest, ((rz["x0"] + rz["x1"]) / 2, (rz["y0"] + rz["y1"]) / 2))
    trigger = reveal.box((rz["x1"] - rz["x0"], rz["y1"] - rz["y0"]), trigger=True)

    win = layout.WINDOW
    camera = Node("RevealCamera", reveal, (win["x0"] - 2.8, (win["y0"] + win["y1"]) / 2))
    cm = camera.script(None, "Unity.Cinemachine::Unity.Cinemachine.CinemachineCamera", [
        ("Priority", "\n    Enabled: 1\n    m_Value: 10"), ("OutputChannel", 1), ("StandbyUpdate", 2),
        ("m_StreamingVersion", 20241001), ("m_LegacyPriority", 0),
        ("Target", f"\n    TrackingTarget: {ref(PLAYER_ROOT)}\n    LookAtTarget: {{fileID: 0}}\n"
                   "    CustomLookAtTarget: 0"),
        ("Lens", "\n    FieldOfView: 34\n"
                 f"    OrthographicSize: {num(layout.REVEAL_CAMERA['ortho_size'])}\n"
                 "    NearClipPlane: 0.3\n    FarClipPlane: 1000\n    Dutch: 0\n    ModeOverride: 0\n"
                 "    PhysicalProperties:\n      GateFit: 2\n      SensorSize: {x: 21.946, y: 16.002}\n"
                 "      LensShift: {x: 0, y: 0}\n      FocusDistance: 10\n      Iso: 200\n"
                 "      ShutterSpeed: 0.005\n      Aperture: 16\n      BladeCount: 5\n"
                 "      Curvature: {x: 2, y: 11}\n      BarrelClipping: 0.25\n      Anamorphism: 0"),
        ("BlendHint", 0)], slot=7, enabled=False, guid=CM_CAMERA)
    camera.script(None, "Unity.Cinemachine::Unity.Cinemachine.CinemachinePositionComposer", [
        ("CameraDistance", 10), ("DeadZoneDepth", 0),
        ("Composition", f"\n    ScreenPosition: {vec2(layout.REVEAL_CAMERA['screen_x'], 0)}\n"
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


# --- Reading and patching the scene -------------------------------------------------------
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


def patch(docs, under_enemies, seeds):
    by_id = {doc_id(d): i for i, d in enumerate(docs)}

    def edit(f, fn):
        assert f in by_id, f"scene object {f} is missing"
        docs[by_id[f]] = fn(docs[by_id[f]])

    for f in (PLAYER_CONTROLLER, PLAYER_HEALTH, PLAYER_DEATH):
        assert f in by_id, f"the Player's component {f} is missing from the scene"
    assert "AudioManager" in docs[by_id[AUDIO_MANAGER]], "the AudioManager is missing from the scene"

    # The AudioManager hears from the camera and counts the seeds apart from the gems
    edit(AUDIO_MANAGER, lambda d: set_field(set_field(d, "listener", ref(MAIN_CAMERA_TRANSFORM)),
                                            "questItems", ref(seeds)))

    sx, sy = layout.SPAWN
    spawn = (num(sx), num(sy + STAND))
    edit(PLAYER_INSTANCE, lambda d: set_mod(set_mod(d, "m_LocalPosition.x", spawn[0]), "m_LocalPosition.y", spawn[1]))
    edit(PLAYER_SPAWN, lambda d: set_line(d, "m_LocalPosition", f"{{x: {spawn[0]}, y: {spawn[1]}, z: 0}}"))

    cb = layout.CAMERA_BOUNDS
    corners = [(cb["x0"], cb["y0"]), (cb["x1"], cb["y0"]), (cb["x1"], cb["y1"]), (cb["x0"], cb["y1"])]
    path = "".join(("    - - " if i == 0 else "      - ") + f"{{x: {num(x)}, y: {num(y)}}}\n"
                   for i, (x, y) in enumerate(corners))
    edit(CAMERA_BOUNDS_TRANSFORM, lambda d: set_line(d, "m_LocalPosition", "{x: 0, y: 0, z: 0}"))
    edit(CAMERA_BOUNDS_POLYGON, lambda d: re.sub(r"(    m_Paths:\n)(?:    - - [^\n]*\n|      - [^\n]*\n)+",
                                                 lambda m: m.group(1) + path, d, count=1))

    edit(FOREST_PARALLAX, lambda d: set_line(d, "m_IsActive", "0"))

    edit(ENEMIES, lambda d: re.sub(r"  m_Children:(?: \[\]\n|\n(?:  - [^\n]*\n)+)",
                                   "  m_Children:\n" + "".join(f"  - {{fileID: {n.tr}}}\n" for n in under_enemies),
                                   d, count=1))

    for inst, name, x, y in FLIES:
        edit(inst, lambda d, name=name, x=x, y=y: set_mod(set_mod(set_mod(
            d, "m_Name", name), "m_LocalPosition.x", num(x)), "m_LocalPosition.y", num(y)))
    for inst, name, x, y, (scx, scy) in DOWNLIGHTS:
        edit(inst, lambda d, name=name, x=x, y=y, scx=scx, scy=scy: set_mod(set_mod(set_mod(set_mod(set_mod(
            d, "m_Name", name), "m_LocalPosition.x", num(x)), "m_LocalPosition.y", num(y)),
            "m_LocalScale.x", num(scx)), "m_LocalScale.y", num(scy)))

    return docs


def set_roots(roots_doc, present, kitchen_root):
    """Drop roots that no longer exist, keep the rest in their order, add the kitchen."""
    ids = [int(x) for x in re.findall(r"  - \{fileID: (-?\d+)\}", roots_doc)]
    ids = [x for x in ids if x in present]
    if kitchen_root not in ids:
        ids.append(kitchen_root)
    return roots_doc.split("  m_Roots:")[0] + "  m_Roots:\n" + "".join(f"  - {{fileID: {x}}}\n" for x in ids)


def build():
    head, docs = split(open(SCENE).read())

    def owned(d):
        f = doc_id(d)
        return OWNED[0] <= f < OWNED[1] or LEGACY[0] <= f < LEGACY[1]

    docs = [d for d in docs if not owned(d)]
    roots_doc = docs.pop()
    assert doc_id(roots_doc) == SCENE_ROOTS, "SceneRoots is expected to be the last document"

    kitchen, under_enemies, extras, seeds = build_kitchen()
    generated = kitchen.emit()
    for n in under_enemies:
        generated += n.emit()
    generated += extras

    docs = patch(docs, under_enemies, seeds)
    present = {doc_id(d) for d in docs + generated}
    roots_doc = set_roots(roots_doc, present, kitchen.tr)

    out = head + "".join(d if d.endswith("\n") else d + "\n" for d in docs + generated + [roots_doc])
    open(SCENE, "w").write(out)
    return out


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


def main():
    text = open(SCENE).read() if "--check" in sys.argv else build()
    problems = verify(text)
    for p in problems[:40]:
        print("PROBLEM:", p)
    _, docs = split(text)
    print(f"{len(docs)} objects, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
