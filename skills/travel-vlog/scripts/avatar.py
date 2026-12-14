"""Opaque, original tabby animation. No face detection or automatic tracking."""
from math import sin, pi

import cv2 as cv
import numpy as np


def tabby(image, box, tick=0, margin=.16):
    """Paint over a reviewed head box (x0,y0,x1,y1), in current BGR frame pixels.

    The solid ellipse encloses the entire rectangle including its corners. Restore
    no source pixels, even during blinks. Supply a fresh frame for each call.
    """
    x0, y0, x1, y1 = map(int, box)
    height, width = image.shape[:2]
    if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height and 0 <= margin <= 1):
        raise ValueError('Missing or invalid head box')
    x, y = (x0+x1)//2, (y0+y1)//2
    r = int(np.ceil(np.hypot((x1-x0)/2, (y1-y0)/1.16)*(1+margin))) + 3
    # Clip the painted area to the canvas. Erase the box first as a second safeguard.
    image[y0:y1, x0:x1] = (81, 178, 255)
    k = r/200
    pen, paper, coat, stripe = (41, 36, 51), (224, 249, 255), (74, 179, 255), (37, 99, 211)
    pink = (119, 133, 255)

    def at(u, v):
        return round(x+u*k), round(y+v*k)

    def line(points, c, w):
        pts = np.int32([at(*p) for p in points])
        cv.polylines(image, [pts], False, c, max(1, round(w*k)), cv.LINE_AA)
        for p in (pts[0], pts[-1]):
            cv.circle(image, tuple(p), max(1, round(w*k/2)), c, -1, cv.LINE_AA)

    def oval(u, v, a, b, c, angle=0):
        cv.ellipse(image, at(u, v), (max(1, round(k*a)), max(1, round(k*b))),
                   angle, 0, 360, c, -1, cv.LINE_AA)

    def fill(points, c):
        cv.fillPoly(image, [np.int32([at(*p) for p in points])], c, cv.LINE_AA)

    for s in (-1, 1):
        ear = [(s*175, -44), (s*172, -186), (s*160, -199), (s*139, -193), (s*39, -99)]
        line(ear+[ear[0]], paper, 37)
    oval(0, 0, 215, 187, paper)
    for s in (-1, 1):
        ear = [(s*175, -44), (s*172, -186), (s*160, -199), (s*139, -193), (s*39, -99)]
        fill(ear, coat)
        line(ear+[ear[0]], pen, 11)
        fill([(s*149, -74), (s*150, -170), (s*72, -101)], pink)
    oval(0, 0, 205, 177, pen)
    oval(0, 0, 198, 170, coat)
    oval(0, 86, 146, 83, paper)
    oval(0, 48, 49, 63, paper)
    for u in (-43, 0, 43):
        oval(u, -132, 12, 34 if u == 0 else 24, stripe, u*.36)
    for s in (-1, 1):
        for m in (0, 1):
            oval(173*s, -43+m*33, 19, 7, stripe, (12-m*22)*s)
        oval(119*s, 44, 33, 19, pink)
        for dx in (-10, 1, 12):
            line([(119*s+dx, 50), (124*s+dx, 39)], paper, 2)
        ex = s*80
        if 0 <= (tick-24) % 83 < 5 or 0 <= (tick-49) % 107 < 22:
            line([(ex-25, 0), (ex-15, -13), (ex, -19), (ex+14, -14), (ex+25, 0)], pen, 10)
        else:
            oval(ex, -7, 22, 31, pen)
            oval(ex-6, -18, 7, 9, paper)
            oval(ex+8, 4, 4, 5, paper)
        for d in (-1, 1):
            line([(157*s, 51+12*d), (210*s, 57+28*d)], pen, 5)
    opened = 7*sin(tick*pi/17)
    oval(0, 65, 30, 27+opened, pen)
    oval(0, 76+opened, 19, 10, pink)
    for s in (-1, 1):
        oval(23*s, 37, 26, 24, paper)
        line([(0, 39), (9*s, 52), (21*s, 56), (34*s, 53), (43*s, 42)], pen, 7)
    fill([(-15, 24), (15, 24), (0, 43)], pen)
    oval(0, 25, 15, 6, pen)
    return image


def tracked_box(keys, index):
    """Interpolate within one continuous shot. Never guess across unmarked ends."""
    keys = np.asarray(keys, dtype=float)
    if (keys.ndim != 2 or keys.shape[1] != 5 or len(keys) == 0 or not np.isfinite(keys).all()
            or np.any(np.diff(keys[:, 0]) <= 0) or not keys[0, 0] <= index <= keys[-1, 0]):
        raise ValueError('Incomplete track: stop export and review the shot')
    v = [np.interp(index, keys[:, 0], coord) for coord in keys[:, 1:].T]
    return [int(np.floor(x) if i < 2 else np.ceil(x)) for i, x in enumerate(v)]
