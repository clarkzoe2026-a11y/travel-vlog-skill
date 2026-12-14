"""Offline end-to-end exercise. Uses synthetic pixels and a tone only."""
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

scripts = Path(__file__).resolve().parents[1] / 'skills' / 'travel-vlog' / 'scripts'
sys.path.insert(0, str(scripts))
from avatar import tabby, tracked_box
from check import audit
from cut import encode, shot
from ink import plane, sparkle, heart
from sound import RATE, blank, duck, master, place, read


def exercise(folder):
    for i in range(60):
        rect = tracked_box([(0, 2, 4, 38, 80), (59, 95, 38, 156, 98)], i)
        x0, y0, x1, y1 = rect
        region = np.s_[y0:y1, x0:x1]
        a = np.zeros((100, 160, 3), np.uint8)
        b = np.full_like(a, 255)
        assert np.array_equal(tabby(a, rect, i)[region], tabby(b, rect, i)[region])
    for index in (-1, 60):
        try:
            tracked_box([(0, 0, 0, 1, 2), (59, 2, 2, 5, 5)], index)
        except ValueError:
            continue
        raise AssertionError('Track must not extrapolate')
    for leg in [1, 2]:
        buf = np.zeros((1080, 1920, 3), np.uint8)
        plane(buf, leg, .5)
        assert buf.any()
        heart(buf, 150, 120, 32)
        sparkle(buf, 500, 310, 8)
    source = folder/'source clip.mp4'
    size = (320, 180)
    poster = folder/'卡片.png'
    rng = np.random.default_rng(9)
    Image.fromarray(rng.integers(0, 256, (280, 312, 3), dtype=np.uint8)).save(poster)
    tone = blank(1)
    tone[:] = (.1*np.sin(np.arange(RATE)*2*np.pi*330/RATE))[:, None]
    master(tone, folder/'tone.wav')
    encode(shot(poster, 1, size=size, zoom=(1, 1.1)), source, size, folder/'tone.wav')
    files = folder/'private'
    subprocess.run([sys.executable, str(scripts/'scout.py'), str(folder), str(files)], check=True)
    assert (files/'board-01.jpg').stat().st_size > 0
    mix = blank(1)
    cue = read(source, 0, 1)
    duck(cue, [(.2, .45)])
    place(mix, 0, cue)
    master(mix, folder/'audio.wav')
    out = folder/'render.mp4'
    frames = shot(source, 1, size=size, stabilize=True)
    encode((tabby(f, (100, 40, 150, 124), j) for j, f in enumerate(frames)),
           out, size, folder/'audio.wav')
    audit(out, 30)
    try:
        encode([], out, size)
    except FileExistsError:
        return
    raise AssertionError('Refuse overwrite')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        exercise(Path(tmp))
    print('OK')
