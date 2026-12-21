"""
Far layers. A parallax layer (Assets/Scripts/Camera/ParallaxLayer.cs, anchored) is laid out as
it looks with the camera at its anchor. With the camera at (cx, cy) it has moved by
(factor * (cx - ax), vertical * (cy - ay)): factor 1 travels with the camera, infinitely far
away, and 0 stands still. A layer is a dict with x0, x1, y0, y1 (as laid out), factor and
vertical.

These helpers let a level's check.py prove that a layer covers what the camera can see of it
from anywhere the camera can be, so no edge of a far picture ever comes into view.
"""


def offset(layer, anchor, cx, cy):
    return layer["factor"] * (cx - anchor[0]), layer["vertical"] * (cy - anchor[1])


def seen_at(layer, anchor, point, camera):
    """Where a point laid out on the layer is in the world, with the camera at camera."""
    ox, oy = offset(layer, anchor, *camera)
    return point[0] + ox, point[1] + oy


def views(bounds, ortho, aspect, x_range=None, step=0.2):
    """Every view a camera of this size can show inside the bounds, as (cx, cy, half width,
    half height). x_range narrows where its centre can be, for a camera used in one place."""
    hh, hw = ortho, ortho * aspect
    x_lo, x_hi = bounds["x0"] + hw, bounds["x1"] - hw
    if x_range:
        x_lo, x_hi = max(x_lo, x_range[0]), min(x_hi, x_range[1])
    y_lo, y_hi = bounds["y0"] + hh, bounds["y1"] - hh
    nx = max(1, int((x_hi - x_lo) / step))
    ny = max(1, int((y_hi - y_lo) / step))
    for i in range(nx + 1):
        for j in range(ny + 1):
            yield x_lo + (x_hi - x_lo) * i / nx, y_lo + (y_hi - y_lo) * j / ny, hw, hh


def worst_cover(layer, anchor, cameras, need):
    """need(cx, cy, hw, hh) gives the world rectangle (x0, x1, y0, y1) the layer has to cover
    from that view, or None; y0 and y1 may be None for a band that only has to span the width.
    Returns the smallest margin found (below 0 is a gap) and the view it was found from."""
    worst, where = float("inf"), None
    for cx, cy, hw, hh in cameras:
        rect = need(cx, cy, hw, hh)
        if rect is None or rect[1] <= rect[0]:
            continue
        ox, oy = offset(layer, anchor, cx, cy)
        margins = [rect[0] - ox - layer["x0"], layer["x1"] - (rect[1] - ox)]
        if rect[2] is not None and rect[3] > rect[2]:
            margins += [rect[2] - oy - layer["y0"], layer["y1"] - (rect[3] - oy)]
        m = min(margins)
        if m < worst:
            worst, where = m, (round(cx, 2), round(cy, 2))
    return worst, where


def coverage_row(label, layer, anchor, cameras, need, required=True):
    """A row for moves.report(): the layer covers every view, with its worst margin."""
    margin, where = worst_cover(layer, anchor, list(cameras), need)
    detail = f"{margin:.2f} units to spare at worst" if margin >= 0 else f"a {-margin:.2f} gap, camera at {where}"
    return label, required, margin >= 0, detail
