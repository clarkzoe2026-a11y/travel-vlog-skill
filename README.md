# 旅行剪辑手记 · travel-vlog

[![旅行剪辑手记宣传片，点击下载高清 MP4](docs/trailer.jpg)](https://github.com/clarkzoe2026-a11y/travel-vlog-skill/releases/download/v1.0.0/travel-vlog-trailer.mp4)

**[看宣传片 · 31 秒](https://github.com/clarkzoe2026-a11y/travel-vlog-skill/releases/download/v1.0.0/travel-vlog-trailer.mp4)**　·　[下载 Codex Skill](https://github.com/clarkzoe2026-a11y/travel-vlog-skill/releases/download/v1.0.0/travel-vlog.zip)　·　[阅读剪辑方法](skills/travel-vlog/references/editing.md)

“没拍呢？”
“拍了，一直在拍呢。”

一句随口的对白，就能把相册里的小巷、夜船和一座桥连成故事。这个 Codex skill 帮你从本地照片、手机视频和现场录音里找出这样的瞬间，再把它剪成一支有开头、有回应的旅行短片。

## 装好后这样说

> 用 $travel-vlog 剪这个目录里的旅行素材。片头用现场对话，留下好笑的反应，避开晃得厉害的镜头。结尾有回味。给我一支横版旅行片，保留原始文件。

> 再做一支独立预告。孩子露脸的地方用不透明卡通头像全程遮住，去掉姓名和童声。检查反射、背景屏幕和封面，先只交给我看。

## 安装

把 [travel-vlog.zip](https://github.com/clarkzoe2026-a11y/travel-vlog-skill/releases/download/v1.0.0/travel-vlog.zip) 解压出的 `travel-vlog` 目录放进 `~/.codex/skills/`。也可以请 Codex 安装本仓库的 [skills/travel-vlog](skills/travel-vlog) 目录。已有同名技能时保留旧版再更新。新会话里用 `$travel-vlog` 调用。

如果想直接运行脚本，准备 Python 3.10 或更高版本，以及含 libx264、AAC 和 loudnorm 的 FFmpeg 和 ffprobe。在仓库根目录的独立 Python 环境中运行以下命令。

```sh
python -m pip install -r skills/travel-vlog/requirements.txt
python tests/smoke.py
```

测试只使用合成图案与测试音。用自己的素材时，把媒体目录与新建的预览目录分别传给选片工具。

```sh
python skills/travel-vlog/scripts/scout.py "./footage" "./private-previews"
```

## 它能做什么

| 剪辑环节 | 工具与取舍 |
| --- | --- |
| 选片 | 编号联系表、方向与声音信息。看实拍，听原话，挑出有反应的镜头 |
| 画面 | 横竖重构图、轻微防抖、静帧推拉、手绘纸飞机和爱心 |
| 声音 | 分离原声与配乐时间线，对白时音乐让位，双遍响度处理 |
| 隐私 | 手动标注每一镜的头部范围，用会眨眼的猫咪头像遮挡。超出轨迹立即报错 |
| 导出 | 1080p 工作示例、H.264 与 AAC 编码、全片解码和元数据检查 |

脚本负责可重复的操作，故事和时间线由 Codex 结合素材设计。头像工具依赖正确标注，不能自动识别所有人脸。公开前仍需逐帧核对，并确认画面、声音和音乐可以对外使用。宣传片里的对白以文字呈现，未使用家庭现场录音。

[渲染示例](skills/travel-vlog/references/render.md)　·　[公开版检查清单](skills/travel-vlog/references/privacy.md)　·　[完整 skill](skills/travel-vlog/SKILL.md)
