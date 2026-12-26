# 音效烘焙

`assets/audio/` 里的全部声音都由这里生成。素材是 CC0 实录和物理建模，空间按学校各处的实际尺寸计算，播放时不再依赖录音原件。同一份配方每次烘出的文件逐字节相同，改哪个声音就只动哪个文件。

## 重新烘焙

需要 Python 3.11 以上、`numpy`、`scipy`、`soundfile`、`h5py`，带 libvorbis 的 `ffmpeg`，以及 `vorbis-tools` 里的 `oggenc`。

```bash
export WDFZ_AUDIO_CACHE=~/.cache/wdfz-audio
python tools/audio_bake/fetch.py                          # 下载 288 段录音（约 203 MB）和头部传递函数，逐个核对 SHA-256
python tools/audio_bake/voices.py <Kokoro-82M-v1.1-zh 目录>  # 只需一次：生成广播、点名、低语的合成人声，另需 torch 与 kokoro
python tools/audio_bake/bake.py --prune                   # 全部重烘，四核约两分钟
python tools/audio_bake/bake.py --only foley.door step.   # 只烘名字以此开头的
python tools/audio_bake/credits.py                        # 更新 assets/audio/CREDITS.md
godot --headless --path . --import                        # 导入，新文件的 .ogg.import 一并提交
```

录音原件只留在本机缓存，不进仓库。

## 文件

| 文件 | 内容 |
| --- | --- |
| `bake.py` | 渲染、定响度、编码、写 `index.json` |
| `registry.py` | 配方登记处和各类声音的响度目标 |
| `recipes/` | 配方：脚步、动作、零星环境声、环境循环、威胁、异象、死亡、铃声、过场、开车、界面与音乐 |
| `dsp.py` | 滤波、共振、包络、响度测量、无缝循环 |
| `space.py` | 学校各处的脉冲响应：先按房间尺寸算早期反射，再接分频段衰减的尾音，左右耳用头部传递函数 |
| `material.py`、`sources.json` | 录音的读取与登记（编号、作者、许可、SHA-256、用在哪里） |
| `speech.py`、`voices.py` | 合成人声，以及把它变成耳语、喇叭、收音机、人群的处理 |
| `check_bell_tails.py` | 核对下课铃的前七音没有变，末音与原参数一致 |

## 添加或修改一个声音

```python
@sfx("foley.key", "foley", 4, vary=(.04, .1))     # 名字、类别、几份不同的录制，音高与响度的随机范围
def key(gen, take):
    return …                                        # 44.1 kHz
```

- **单声道**：声音有位置，播放时放在世界里，隔墙会变闷。房间的回响由播放层另外补上。写了 `tails=("hall", "stair")` 就用真实尾音，没写则走混响总线。
- **双声道**：整段场景围着听者，方位已经烘在里面，播放时不再移动。
- **返回 `(声源, 建筑)`**：远处的声音，两部分分开播放，按合起来的响度定级。
- `level` 在类别目标上加减分贝。类别目标见 `registry.py`，所指的是最响 100 毫秒的响度。
- `dread.steps`、`dread.door` 和 `threat.breath` 也是巡察者的预警，最远一档只用两成多的音量播放。改了它们，或者改了环境循环的响度，要在走廊和操场各录一遍，确认还听得见。
- 循环用 `@bed`，配方必须首尾相接（`dsp.seamless`）。索引里的 `db` 把每条循环拉到同一响度，播放层用 `AudioFx.loud(LUFS)` 指定要多响。
- 新录音必须是 CC0，在 `sources.json` 登记后再用。许可不明的一律不用。

双声道文件用 `oggenc` 关掉声道合并来编码。Vorbis 在这种码率下默认会把 1 kHz 以上的左右声道并成一个，环境声的宽度就没了；`ffmpeg` 关不掉这个选项，所以只用它编码单声道。

Godot 的三维声部在开头约 12 毫秒内淡入，脚步和碰撞的起音会被吃掉。`bake.py` 因此给有位置的声音补一小段前导静音，尾音同步后移，配方里不用处理。
