"""Hand-traced line art of a sad fumo plush (from Shawn's photo, 460 px frame).

draw(scale) returns a uint8 raster (255 = ink) that gen_logo.py traces into
silkscreen polygons. Coordinates are in the 460 x 460 photo frame.
"""
import cv2
import numpy as np

N = 460
WEIGHT = 1.4      # stroke multiplier: keeps every line >= 0.2 mm at a 16 mm logo


def _pl(img, pts, w, s):
    p = (np.array(pts, float) * s).astype(np.int32)
    cv2.polylines(img, [p], False, 255, max(1, int(w * WEIGHT * s)), cv2.LINE_AA)


def _eye(img, s, cx, lid_y, half_w, depth, hl, hl_r):
    """Droopy half-lidded eye: a U-shaped outline hanging from the lid line, filled iris
    with a white ring, and a white highlight."""
    out = np.zeros_like(img)
    cv2.ellipse(out, (int(cx * s), int(lid_y * s)), (int(half_w * s), int(depth * s)),
                0, 0, 180, 255, int(7 * WEIGHT * s), cv2.LINE_AA)
    iris = np.zeros_like(img)
    cv2.ellipse(iris, (int((cx + 2) * s), int(lid_y * s)), (int((half_w - 11) * s), int((depth - 11) * s)),
                0, 0, 180, 255, -1, cv2.LINE_AA)
    iris[: int((lid_y + 8) * s), :] = 0
    cv2.circle(iris, (int(hl[0] * s), int(hl[1] * s)), int(hl_r * s), 0, -1, cv2.LINE_AA)
    img |= out | iris


def draw(s=4.0):
    img = np.zeros((int(N * s), int(N * s)), np.uint8)
    # hair: centre lock and side locks framing the face
    _pl(img, [(112, 2), (160, 45), (205, 105), (245, 165), (278, 205), (298, 222)], 6, s)
    _pl(img, [(365, 2), (342, 60), (320, 120), (306, 180), (298, 222)], 6, s)
    _pl(img, [(398, 2), (425, 55), (442, 120), (452, 200)], 6, s)
    # cheeks
    _pl(img, [(50, 290), (60, 330), (82, 365), (108, 392)], 6, s)
    _pl(img, [(450, 285), (440, 330), (418, 365), (392, 392)], 6, s)
    # eyes (heavy upper lids, droopy)
    _eye(img, s, 117, 180, 58, 118, (82, 202), 11)
    _pl(img, [(30, 190), (95, 180), (150, 175), (186, 172)], 10, s)
    _eye(img, s, 370, 186, 56, 112, (334, 206), 10)
    _pl(img, [(316, 181), (375, 184), (415, 193), (442, 208)], 10, s)
    # brows (sad: slanted, double line)
    _pl(img, [(45, 128), (100, 114), (162, 104)], 5, s)
    _pl(img, [(110, 153), (140, 149), (166, 147)], 4, s)
    _pl(img, [(334, 122), (374, 125), (410, 137)], 5, s)
    _pl(img, [(326, 163), (344, 162), (362, 165)], 4, s)
    # frown
    _pl(img, [(200, 356), (210, 347), (226, 343), (241, 348), (253, 358)], 5, s)
    # bow
    k = np.zeros_like(img)
    cv2.ellipse(k, (int(232 * s), int(422 * s)), (int(24 * s), int(20 * s)), 0, 0, 360, 255, int(6 * WEIGHT * s), cv2.LINE_AA)
    img |= k
    _pl(img, [(210, 410), (165, 398), (118, 396), (88, 418), (112, 446), (165, 440), (210, 432)], 6, s)
    _pl(img, [(254, 410), (300, 396), (342, 396), (376, 420), (350, 448), (300, 442), (254, 432)], 6, s)
    _pl(img, [(150, 405), (125, 420)], 4, s)
    _pl(img, [(315, 405), (345, 422)], 4, s)
    return img




def to_svg(path, s=8.0, eps=1.5):
    """Write the traced art as a single even-odd SVG path (units: photo pixels)."""
    img = draw(s)
    _, img = cv2.threshold(img, 127, 255, cv2.THRESH_BINARY)
    cs, _ = cv2.findContours(img, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    d = []
    for c in cs:
        if cv2.contourArea(c) < 20:
            continue
        p = cv2.approxPolyDP(c, eps, True)[:, 0, :] / s
        d.append("M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in p) + " Z")
    with open(path, "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {N} {N}" width="{N}" height="{N}">\n'
                f'<path fill="#000" fill-rule="evenodd" d="{" ".join(d)}"/>\n</svg>\n')


if __name__ == "__main__":
    import os
    to_svg(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "sad_fumo.svg"))
