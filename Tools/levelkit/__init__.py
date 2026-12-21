"""
The tools every level is built with. Each level keeps its own folder next to this one
(Tools/level1, Tools/level2, ...) with what is particular to it - the layout, the moves its
route asks for, its pictures, how its objects are put together - and takes the rest from here:

    movement  the Pepper's movement model, read from Player.prefab
    moves     ways of steering that model through a jump, a shaft, a launch; the check report
    art       a canvas measured in world units, and the list of a level's pictures
    scene     hand-written Unity scene YAML: objects, prefab instances, the shared rig, verify()
    mapdraw   the design document's map of a level
    preview   a picture of a built scene with its art, without Unity

A level's scripts put Tools/ on the path and import from here:

    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    from levelkit import scene
"""
import os

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(TOOLS)
