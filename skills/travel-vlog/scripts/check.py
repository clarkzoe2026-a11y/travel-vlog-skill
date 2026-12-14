"""Decode the delivery file, inspect tracks, and flag black or frozen frames for review."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np


def audit(path, expected=None):
    path = str(Path(path).resolve())
    meta = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams',
            '-show_format', '-show_chapters', '-of', 'json', path]))
    streams = meta['streams']
    if sorted(s['codec_type'] for s in streams) != ['audio', 'video'] or meta.get('chapters'):
        raise ValueError('Expected one video stream, one audio stream and no chapters')
    v = next(s for s in streams if s['codec_type'] == 'video')
    a = next(s for s in streams if s['codec_type'] == 'audio')
    num, den = map(int, v['avg_frame_rate'].split('/'))
    frame = den/num
    if abs(float(v['duration'])-float(a['duration'])) > frame or abs(
            float(v['start_time'])-float(a['start_time'])) > frame:
        raise ValueError('A/V duration or starting offset differs by more than a frame')
    for item in [meta['format'], v, a]:
        tags = item.get('tags', {})
        print('Review metadata locally:', tags)
        if any(any(key in name.lower() for key in ['date', 'time', 'location', 'gps', 'artist',
                'author', 'comment', 'copyright', 'serial']) for name in tags):
            raise ValueError('Check for identifying tags before sharing')
    cmd = ['ffmpeg', '-v', 'error', '-nostdin', '-xerror', '-i', path]
    count = still = 0
    black, holds, prev = [], [], None
    with subprocess.Popen(cmd+['-an', '-vf', 'scale=192:108,format=gray',
                          '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE) as proc:
        while True:
            data = proc.stdout.read(192*108)
            if not data:
                break
            pix = np.frombuffer(data, np.uint8).astype(np.int16)
            if pix.size != 192*108:
                raise ValueError('Incomplete decoded frame')
            if np.count_nonzero(pix > 12) < pix.size*.01:
                black.append(count)
            still = still+1 if prev is not None and np.abs(prev-pix).mean() < .16 else 0
            if still == round(.6/frame):
                holds.append(count-still)
            prev = pix
            count += 1
        if proc.wait():
            raise ValueError('Decode error')
    subprocess.run(cmd+['-vn', '-f', 'null', '-'], check=True)
    if not count or (expected is not None and expected != count) or abs(count*frame-float(v['duration'])) > frame:
        raise ValueError(f'Unexpected actual frame count: {count}')
    print(v['codec_name'], v['width'], v['height'], a['codec_name'], count, 'frames', v['duration'], 's')
    print('Review dark frames:', black[:24], 'possible holds starting at:', holds[:24])
    print('Inspect footage separately for people, text, reflections, voices and music.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('video')
    p.add_argument('--frames', type=int)
    args = p.parse_args()
    audit(args.video, args.frames)
