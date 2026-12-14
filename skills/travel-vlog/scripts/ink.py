"""Small hand-drawn animations on BGR frames. Positions are pixels."""
from math import cos, pi, sin

import cv2 as cv
import numpy as np

CREAM = (225, 247, 255)
GOLD = (69, 210, 255)
RED = (58, 76, 254)
BROWN = (51, 35, 46)


def brush(image, points, width, color=CREAM, progress=1):
    """Tapered stroke drawn along a polyline, with a soft rounded cap."""
    if progress <= 0 or len(points) < 2:
        return
    p = np.asarray(points, float)
    lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    u = np.linspace(0, min(progress, 1), max(2, int(lengths[-1]*min(progress, 1)/3)))
    x, y = [np.interp(u*lengths[-1], lengths, axis) for axis in p.T]
    r = width*(.40+.095*np.sin(pi*u)+.026*np.sin(5*pi*u))*(1-.26*u**12)
    angle = np.arctan2(np.gradient(y), np.gradient(x))
    offset = np.column_stack([-np.sin(angle), np.cos(angle)])*r[:, None]
    center = np.column_stack([x, y])
    shape = np.vstack([center+offset, (center-offset)[::-1]])
    cv.fillPoly(image, [np.int32(shape.round())], color, cv.LINE_AA)
    for i in [0, -1]:
        cv.circle(image, tuple(center[i].round().astype(int)), max(1, round(r[i])), color, -1, cv.LINE_AA)


def sparkle(image, x, y, radius, color=CREAM):
    a = np.linspace(0, 2*pi, 65)
    pts = np.c_[x+radius*np.cos(a)**3*.77, y+radius*np.sin(a)**3]
    cv.fillPoly(image, [pts.astype(np.int32)], color, cv.LINE_AA)


def heart(image, x, y, radius, color=RED, progress=1):
    a = np.linspace(-pi, pi, 120)
    shape = np.c_[16*np.sin(a)**3, -(13*np.cos(a)-5*np.cos(2*a)-2*np.cos(3*a)-np.cos(4*a))]
    brush(image, shape*(radius/16)+[x, y], max(3, radius*.14), color, progress)


def plane(image, leg, u):
    """Cross two 1920 x 1080 shots with a paper plane. Pass leg 1 or 2, progress 0..1."""
    if leg not in (1, 2) or not 0 <= u <= 1:
        raise ValueError('Check leg and progress')

    def path(q):
        if leg == 1:
            return np.array([-140+1218*q, 843-494*q-175*sin(1.95*pi*q)])
        return np.array([1078+986*q, 376-322*q-112*sin(1.68*pi*q)])

    pos = path(u)
    vx, vy = path(u+.008)-path(u-.008)
    angle = np.arctan2(vy, vx)
    z = 1.18-.66*u*u*(3-2*u) if leg == 1 else .52+.18*u
    for k in range(12):
        q = u-.075*z-.031*k
        if q >= .01:
            pts = np.int32([path(f) for f in np.linspace(q-.013, q, 5)])
            cv.polylines(image, [pts], False, CREAM, max(1, round(4-k*.23)), cv.LINE_AA)
    rot = np.array([[cos(angle), sin(angle)], [-sin(angle), cos(angle)]])
    outline = [[112, 0], [-87, -66], [-47, -6], [-60, 45], [-23, 21], [-8, 66]]
    paper = (np.array(outline)*z) @ rot + pos
    facets = [([0, 1, 2], CREAM), ([0, 2, 3], (56, 157, 231)),
              ([0, 3, 4], (60, 91, 199)), ([0, 2, 5], GOLD)]
    for corners, color in facets:
        patch = [np.int32(paper[corners])]
        cv.fillPoly(image, patch, color, cv.LINE_AA)
        cv.polylines(image, patch, True, BROWN, max(1, round(4*z)), cv.LINE_AA)
