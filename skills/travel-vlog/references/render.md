# 本地剪辑示例

在装有 Python 3.10 以上、FFmpeg、ffprobe 的环境中使用。FFmpeg 需支持 libx264、AAC、loudnorm。用现有 Python 环境或在制作目录建立虚拟环境，再用 `python -m pip install -r /path/to/travel-vlog/requirements.txt`。HEIC 需要可解码图块的 FFmpeg 或 Pillow 插件。源视频以 SDR 为目标，先把 HDR 做色调映射并检查肤色。

复制以下示例到私有制作目录的 `movie.py`。先设置环境变量 `TRAVEL_SKILL` 指向安装的技能目录，`MEDIA` 指向本次素材目录。替换示例文件、对白入点、时长和坐标。所有音频时间用秒，画面坐标用最终像素。保持 `mix.wav` 和 `film.mp4` 为新文件。

```python
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(os.environ['TRAVEL_SKILL']) / 'scripts'))
from cut import FPS, encode, shot
from ink import plane
from sound import blank, duck, master, place, read

src = Path(os.environ['MEDIA'])
# 每一行是素材、源入点、成片长度、构图中心、起止放大率
cuts = [('river.mov', 2.1, 4.0, (.50, .52), (1.08, 1.08)),
        ('gate.jpg', 0, 2.4, (.49, .46), (1.02, 1.06)),
        ('garden.jpg', 0, 2.0, (.56, .50), (1.07, 1.02))]
duration = sum(round(c[2]*FPS) for c in cuts)/FPS

def pictures():
    for k, (name, start, length, center, scale) in enumerate(cuts):
        frames = shot(src / name, length, start, focus=center, zoom=scale, stabilize=k == 0)
        for i, im in enumerate(frames):
            if k in (1, 2):
                plane(im, k, i/(round(length*FPS)-1))
            yield im

mix = blank(duration)
score = read(src / 'score.wav', 0, duration, -19, fade=(.2, .8))
duck(score, [(.2, 3.4)])
place(mix, 0, score)
place(mix, .2, read(src / 'river.mov', 2.3, 3.2, -18, speech=True))
master(mix, 'mix.wav')
encode(pictures(), 'film.mp4', sound='mix.wav')
```

用 `python scripts/check.py film.mp4 --frames 252` 对应以上长度。改变切点后重新计算帧数。用 `ffmpeg -hide_banner -i film.mp4 -af ebur128=peak=true:framelog=verbose -vn -f null -` 检查响度与峰值，最后回听。

## 画面与声音

- `shot` 返回 30 fps 的 BGR 数组，可用 `size=(1080,1920)` 竖排。宽高用正偶数。横竖构图默认居中铺满。不同窗口可分别取帧，再按相同帧数拼在同一画布上。默认保留原速，`freeze=True` 用一个高分辨率视频帧做静态推拉。稳定选项只修小幅位移。未补偿的旋转、强晃和透视变化需要换镜或另做处理。
- `ink.brush`、`ink.heart` 和 `ink.sparkle` 可与场景对应。纸飞机的两段路径按 1920 × 1080 设计。加字时用支持目标语言的本地字体，检查字形和安全边距。
- `sound.read` 的目标值是片段电平。合成后 `sound.master` 以 −16 LUFS、−1.8 dBTP 为起点做双遍处理。音乐、环境音和对白独立选择。编码只接收指定的混音，默认输出无声画面。声音长度要与画面一致。
- `encode` 拒绝覆盖已有文件。编码异常后按未完成文件处理，改用新路径重新导出。不要用没有审核的中间文件作公开链接。

## 遮挡示例

先读 [公开版逐帧检查](privacy.md)。以下坐标只用于说明语法，不能直接套在真实人物上。按每一镜的画面重标。每一行依次是帧号、左、上、右、下，右下边界不计入框内。

```python
from avatar import tabby, tracked_box

keys = [(0, 610, 240, 832, 516), (29, 600, 226, 824, 523)]
for index, image in enumerate(shot(src/'portrait.mov', 1.0)):
    tabby(image, tracked_box(keys, index), index)
    # 此处输出已遮挡的 image，下一镜重新设置关键帧
```
