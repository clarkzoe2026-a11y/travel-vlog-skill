"""Make local, numbered contact sheets. Never write to a source file."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import io
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageOps

STILL = {'.jpg', '.jpeg', '.png', '.heic', '.heif', '.webp', '.avif'}
MOVIE = {'.mov', '.mp4', '.m4v', '.mkv', '.webm', '.mts', '.avi'}


def thumbnail(path, second):
    if path.suffix.lower() in STILL:
        try:
            with Image.open(path) as photo:
                return ImageOps.exif_transpose(photo).convert('RGB')
        except OSError:
            # FFmpeg can reconstruct tiled HEIF. Decode before scaling a tile grid.
            cmd = ['-i', str(path)]
    else:
        cmd = ['-ss', str(second), '-i', str(path), '-vf',
               'scale=480:480:force_original_aspect_ratio=decrease,setsar=1']
    res = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-threads', '2', *cmd,
                          '-frames:v', '1', '-an', '-c:v', 'mjpeg', '-f', 'image2pipe', '-'],
                         check=True, capture_output=True)
    return Image.open(io.BytesIO(res.stdout)).convert('RGB')


def inspect(job):
    number, path = job
    row = dict(id=number, file=path.name)
    video = path.suffix.lower() in MOVIE
    tile = Image.new('RGB', (480, 200), '#152327')
    pen = ImageDraw.Draw(tile)
    try:
        if video:
            data = json.loads(subprocess.check_output([
                'ffprobe', '-v', 'error', '-show_entries',
                'format=duration:stream=codec_type,width,height,color_transfer:stream_side_data=rotation',
                '-of', 'json', str(path)]))
            track = next(s for s in data['streams'] if s['codec_type'] == 'video')
            rotation = next((x['rotation'] for x in track.get('side_data_list', []) if 'rotation' in x), 0)
            width, height = track['width'], track['height']
            if rotation % 180:
                width, height = height, width
            duration = float(data['format']['duration'])
            row.update(size=[width, height], seconds=duration, rotation=rotation,
                       transfer=track.get('color_transfer'), audio=any(s['codec_type'] == 'audio' for s in data['streams']))
            times = [round(max(0, min(duration - .12, duration * u)), 3) for u in (.15, .50, .85)]
        else:
            times = [0]
        w = 480 // len(times)
        for n, sec in enumerate(times):
            im = thumbnail(path, sec)
            if not video:
                row.update(still=True, size=list(im.size))
            if max(im.getextrema()[i][1] for i in range(3)) < 5:
                row['error'] = 'Black preview'
            im.thumbnail((w - 2, 174))
            tile.paste(im, (w*n+(w-im.width)//2, (174-im.height)//2))
            if video:
                pen.text((w*n+88, 177), f'{sec:.1f}s', fill='#eddfbe')
    except (OSError, ValueError, KeyError, StopIteration, subprocess.CalledProcessError) as exc:
        row['error'] = type(exc).__name__
    pen.text((7, 177), f'#{number:03d}' + (' !' if 'error' in row else ''), fill='#ffbd50')
    return row, tile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('output', type=Path, help='New directory for private previews')
    args = parser.parse_args()
    paths = sorted(p for p in args.folder.iterdir() if p.is_file() and not p.name.startswith('.')
                   and p.suffix.lower() in STILL | MOVIE)
    if not paths:
        parser.error('No supported media in this directory')
    args.output.mkdir(parents=True, exist_ok=False)
    rows = []
    with ThreadPoolExecutor(3) as pool:
        for index, (item, tile) in enumerate(pool.map(inspect, enumerate(paths, 1))):
            if index % 18 == 0:
                sheet = Image.new('RGB', (1440, 1200), '#152327')
            sheet.paste(tile, (480*(index % 3), 200*((index % 18)//3)))
            if index % 18 == 17 or index == len(paths)-1:
                sheet.save(args.output / f'board-{index//18+1:02d}.jpg', quality=92)
            rows.append(item)
    (args.output / 'index.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'{len(rows)} sources. Review failed IDs:', [row['id'] for row in rows if 'error' in row])


if __name__ == '__main__':
    main()
