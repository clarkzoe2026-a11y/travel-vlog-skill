"""30 fps BGR frame generators for short shots. Width precedes height."""
from pathlib import Path
import json
import subprocess

import cv2 as cv
import numpy as np

from scout import STILL, thumbnail

FPS = 30
HD = (1920, 1080)


def ease(u):
    u = max(0., min(u, 1.))
    return u*u*(3-2*u)


def frame(image, size, focus=(.5, .5), zoom=1., offset=(0., 0.)):
    """Fill the canvas, clamping the center so no edge is exposed."""
    h, w = image.shape[:2]
    W, H = size
    z = max(W/w, H/h) * max(1., zoom)
    x, y = [np.clip(c*s + d, target/(2*z), s-target/(2*z))
            for c, s, d, target in zip(focus, (w, h), offset, size)]
    return cv.warpAffine(image, np.array([[z, 0, W/2-z*x], [0, z, H/2-z*y]]),
                         size, borderMode=cv.BORDER_REPLICATE)


def decode(path, start, count, vf, size):
    cmd = ['ffmpeg', '-v', 'error', '-nostdin', '-threads', '3', '-filter_threads', '2',
           '-ss', str(start), '-i', str(path), '-an', '-vf', vf + ',format=bgr24',
           '-frames:v', str(count), '-f', 'rawvideo', '-']
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for i in range(count):
            block = proc.stdout.read(size[0]*size[1]*3)
            if len(block) != size[0]*size[1]*3:
                raise ValueError(f'{path.name} ended after {i}/{count} frames at {start}s')
            yield np.frombuffer(block, np.uint8).reshape(size[1], size[0], 3)
        if proc.wait():
            raise ValueError(f'Cannot decode {path.name}')


def drift(frames):
    """Estimate background translation. Reject large residuals from moving subjects."""
    pos = [np.zeros(2)]
    prev = None
    for im in frames:
        cur = cv.cvtColor(im, cv.COLOR_BGR2GRAY)
        if prev is not None:
            jump = np.zeros(2)
            pts = cv.goodFeaturesToTrack(prev, 180, .013, 11)
            if pts is not None and len(pts) > 10:
                dest, ok, err = cv.calcOpticalFlowPyrLK(prev, cur, pts, None, winSize=(19, 19))
                delta = (dest-pts)[(ok[:, 0] == 1) & (err[:, 0] < 25), 0]
                if len(delta) >= 9:
                    med = np.median(delta, axis=0)
                    if np.mean(np.linalg.norm(delta-med, axis=1) < 3) > .48:
                        jump = med
            pos.append(pos[-1]+jump)
        prev = cur
    return np.array(pos)


def shot(path, seconds, start=0, size=HD, focus=(.5, .5), zoom=(1.05, 1.05),
         stabilize=False, freeze=False):
    """Yield one continuous shot. Use decoded SDR media, no cuts within stabilized shots."""
    path = Path(path).absolute()
    n = round(seconds*FPS)
    if n < 1 or start < 0:
        raise ValueError('Invalid duration or start')
    if path.suffix.lower() in STILL or freeze:
        src = np.asarray(thumbnail(path, start))[:, :, ::-1].copy() if not freeze else cv.imdecode(
            np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-nostdin',
                '-ss', str(start), '-i', str(path), '-frames:v', '1', '-c:v', 'png',
                '-f', 'image2pipe', '-']), np.uint8), cv.IMREAD_COLOR)
        for i in range(n):
            yield frame(src, size, focus, zoom[0]+(zoom[1]-zoom[0])*ease(i/max(1, n-1)))
        return
    data = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
        '-show_entries', 'stream=width,height,color_transfer:stream_side_data=rotation',
        '-of', 'json', str(path)]))['streams'][0]
    if data.get('color_transfer') in ('arib-std-b67', 'smpte2084'):
        raise ValueError(f'Tone-map HDR footage first: {path.name}')
    w, h = data['width'], data['height']
    if any(m.get('rotation', 0) % 180 for m in data.get('side_data_list', [])):
        w, h = h, w
    # Crop excess edges before streaming 4K. Keep a margin for translation.
    scale = min(w/size[0], h/size[1])
    dims = [min(s, int(scale*t*1.22)//2*2) for s, t in zip((w, h), size)]
    point = [min(s-d, max(0, round(c*s-d/2))) for s, d, c in zip((w, h), dims, focus)]
    center = [(c*s-p)/d for c, s, p, d in zip(focus, (w, h), point, dims)]
    vf = f'fps={FPS},crop={dims[0]}:{dims[1]}:{point[0]}:{point[1]}'
    k = min(1., max(size[0]/dims[0], size[1]/dims[1])*max(zoom))
    full = tuple(round(v*k) for v in dims)
    shift = np.zeros((n, 2))
    if stabilize and n > 4:
        small = tuple(round(v*480/max(dims)) for v in dims)
        track = drift(decode(path, start, n, vf+f',scale={small[0]}:{small[1]}', small))
        smoothed = cv.GaussianBlur(track, (1, 31), 6, borderType=cv.BORDER_REPLICATE)
        shift = (track - smoothed*.60 - np.mean(track, axis=0)*.40) * (np.array(full)/small)
    for i, image in enumerate(decode(path, start, n, vf+f',scale={full[0]}:{full[1]}', full)):
        z = zoom[0]+(zoom[1]-zoom[0])*ease(i/max(1, n-1))
        yield frame(image, size, center, z, shift[i])


def encode(frames, path, size=HD, sound=None, quality=17):
    """Encode only supplied pixels and optional finished mix. Refuse to overwrite."""
    path = Path(path)
    cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-n', '-f', 'rawvideo', '-s',
           f'{size[0]}x{size[1]}', '-r', str(FPS), '-pix_fmt', 'bgr24', '-i', '-']
    if sound:
        cmd += ['-i', str(sound), '-map', '0:v:0', '-map', '1:a:0', '-ar', '48000',
                '-c:a', 'aac', '-b:a', '256k']
    cmd += ['-map_metadata', '-1', '-map_chapters', '-1', '-vf',
            'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(quality),
            '-color_range', 'tv', '-colorspace', 'bt709', '-color_trc', 'bt709',
            '-color_primaries', 'bt709', '-movflags', '+faststart', str(path.absolute())]
    if any(v <= 0 or v % 2 for v in size):
        raise ValueError("H.264 delivery requires positive even dimensions")
    if path.exists():
        raise FileExistsError(path)
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for im in frames:
            if im.shape != (size[1], size[0], 3) or im.dtype != np.uint8:
                raise ValueError('Expected BGR uint8 frame of requested size')
            proc.stdin.write(im.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise ValueError('Encoding failed')
