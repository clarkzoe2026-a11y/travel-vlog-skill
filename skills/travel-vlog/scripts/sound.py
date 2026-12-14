"""Utilities for a 48 kHz stereo timeline. Times are seconds, levels are RMS dBFS."""
import json
import subprocess

import numpy as np

RATE = 48000


def blank(seconds):
    return np.zeros((round(seconds*RATE), 2), np.float32)


def read(path, start, duration, level=-21, speech=False, fade=(.08, .16)):
    filters = 'highpass=f=90,equalizer=f=2700:t=q:w=1.2:g=1.7' if speech else 'anull'
    pcm = subprocess.check_output(['ffmpeg', '-v', 'error', '-nostdin', '-ss', str(start),
        '-i', str(path), '-t', str(duration), '-map', '0:a:0', '-af', filters,
        '-ac', '2', '-ar', str(RATE), '-f', 'f32le', '-'])
    x = np.frombuffer(pcm, '<f4').reshape(-1, 2).copy()
    if not len(x):
        raise ValueError('No audio in selection')
    if speech:
        x = x*.5 + .5*x.mean(axis=1, keepdims=True)
    # Use active blocks for gain, so the silence between words stays quiet.
    power = np.add.reduceat(np.mean(x*x, axis=1), np.arange(0, len(x), 2400))/2400
    rms = np.sqrt(np.percentile(power, 85))
    x *= min(16., 10**(level/20) / max(rms, .00001))
    t = np.arange(len(x))/RATE
    for a, sec in zip([t, t[::-1]], fade):
        if sec > 0:
            x *= np.sin(np.minimum(1, a/sec)*np.pi/2)[:, None]
    return x


def place(mix, time, data):
    i = round(time*RATE)
    if not 0 <= i < len(mix):
        raise ValueError('Cue outside the mix')
    length = min(len(data), len(mix)-i)
    mix[i:i+length] += data[:length]


def duck(music, passages, gain=.25, ramp=.35):
    """Lower the music around [(start, end), ...] with no compounded overlap."""
    t = np.arange(len(music))/RATE
    env = np.ones(len(t), np.float32)
    for start, end in passages:
        a, b = np.searchsorted(t, [start-ramp, end+ramp])
        curve = np.interp(t[a:b], [start-ramp, start, end, end+ramp], [1, gain, gain, 1])
        env[a:b] = np.minimum(env[a:b], curve)
    music *= env[:, None]


def master(mix, output):
    """Two-pass loudness normalization before AAC. Verify the encoded file separately."""
    cmd = ['ffmpeg', '-nostdin', '-n', '-hide_banner', '-f', 'f32le', '-ar', str(RATE),
           '-ac', '2', '-i', '-', '-af']
    target = 'loudnorm=I=-16:TP=-1.8:LRA=11'
    data = np.ascontiguousarray(mix, dtype='<f4').tobytes()
    r = subprocess.run(cmd+[target+':print_format=json', '-f', 'null', '-'],
                       input=data, capture_output=True, check=True)
    report = json.loads(r.stderr[r.stderr.rfind(b'{'):r.stderr.rfind(b'}')+1])
    args = (':measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}'
            ':measured_thresh={input_thresh}:offset={target_offset}:linear=true').format(**report)
    subprocess.run(cmd+[target+args, '-v', 'error', '-ar', str(RATE), '-c:a', 'pcm_s24le',
                        str(output)], input=data, check=True)
