# 驾驶与死亡演出 · 前后录音

[PR #132](https://github.com/wd-fz/wdfz/pull/132) · 2026-12-26 · Godot 4.7.2 · Linux

每份 FLAC 都先放改动前的声音，静音一秒，再放改动后的声音。**请先调低播放音量**，碰撞和玻璃碎裂的峰值较高。播放器若有响度均衡，建议关闭。

| 对照录音 | 后半段开始 | 可以听什么（相对每段的起点） |
| --- | ---: | --- |
| [驾驶](drive.flac) | 12.00 秒 | 0–2 秒匀速，2 秒起有六步追赶声，4 秒压过积水，4.5 秒侧滑，6 秒蹭右侧护栏，7.5 秒经过颠簸路面，9 秒撞击 |
| [雨中死亡](rain.flac) | 7.25 秒 | 1 秒后留意铺在雨点下的持续雨声，3 秒左右听感转入水下，5.2 秒最后一滴水 |
| [撞车演出](crash.flac) | 6.65 秒 | 0.85 秒比较球鞋和轮胎，2.55 秒玻璃碎裂，之后留意双闪的继电器声，最后一次在 4.75 秒 |
| [电梯短版](short.flac) | 3.05 秒 | 关门后在 0.60 秒跳剪。旧版跳到了门轴声，新版保留死亡主题声，1.05 秒起能听到到层铃声 |

![四组录音的电平随时间变化](levels.webp)

## 读数

[逐段电平与触发记录](measurements.json)中的 `cues` 记录逻辑帧和音效 ID，每秒 60 帧。持续层没有逐帧列入。下表取同一时间窗内两声道全部浮点样本的均方根，按满刻度换算为 dBFS。数值包含当时的所有声音，无法把某一个声源的独立增益从中读出。

| 片段与时间窗 | 改动前 | 改动后 |
| --- | ---: | ---: |
| 匀速行驶 0.5–1.9 秒 | −16.07 | −27.54 |
| 同车速，有追赶脚步 2–4 秒 | −16.02 | −22.74 |
| 雨中 1.5–2.8 秒 | −33.17 | −23.25 |
| 撞车后 4.75–5.10 秒 | −33.13 | −34.21 |
| 电梯短版第一次跳剪后 0.60–1.05 秒 | −32.13 | −16.74 |

匀速段比旧版低 11.47 dB。追赶开始后，旧版相对自己的匀速段只高 0.05 dB，新版高 4.80 dB。撞车结尾的变化主要是声源和节奏，最后一声从界面点击换成了双闪。听感、远近、手机扬声器表现及真机声画同步仍需人工复核。

## 复测

基线为 [23dc65fd](https://github.com/wd-fz/wdfz/commit/23dc65fdf5f035ac573ac7d5a14cca733c7017b8)，改动版的游戏代码和资源来自 [a8904e72](https://github.com/wd-fz/wdfz/commit/a8904e723e3fdf1c18840800be052e5c2f3d4da6)。两边都用同一份[采集脚本](../../../tools/benchmarks/sound_capture.gd)，用 Dummy 驱动实时运行，主音量 100%，在压缩器和限制器之后采集 44.1 kHz 双声道。录音期间采集缓冲区丢帧数增量为零。每段演出多留 0.25 秒供观察收尾。

驾驶使用固定车况输入，速度 24 m/s，最后一撞降到 8 m/s。旧版按当时的引擎变调和追赶规则播放，新版调用 `DriveSounds.step` 和道路混音。雨中与撞车两段使用档案馆的完整演出和镜头。档案馆只播长版，所以电梯用同一场景和听者，清除长版队列后调用第三次死亡对应的 `DeathCG.begin_live`。这里没有修改玩家存档或用脚本代替玩家完成一局。

在包含这两个工具的仓库根目录执行。需要 Godot、Git、Python、NumPy 和 FFmpeg。预留两个独立导入目录的空间，采集时不要加 `--fixed-fps`。音频来自[项目声音库及其授权记录](../../../assets/audio/CREDITS.md)。

```bash
set -e
out=$(mktemp -d)
script="$PWD/tools/benchmarks/sound_capture.gd"
git worktree add --detach "$out/old" 23dc65fd
git worktree add --detach "$out/new" a8904e72
for side in old new; do
  export XDG_DATA_HOME="$out/$side-data" XDG_CONFIG_HOME="$out/$side-config" XDG_CACHE_HOME="$out/$side-cache"
  godot --headless --editor --path "$out/$side" --import
  godot --headless --audio-driver Dummy --max-fps 60 --path "$out/$side" --script "$script" -- "$out/$side-takes"
done
python tools/benchmarks/sound_compare.py "$out/old-takes" "$out/new-takes" "$out/report"
git worktree remove "$out/old"
git worktree remove "$out/new"
echo "$out/report"
```

[对照工具](../../../tools/benchmarks/sound_compare.py)检查样本数、采样率、静音与削波，输出电平和触发记录。试听文件只量化到 16 位并拼接，编码后逐样本核对解码结果，没有对两版分别调音量。实时混音的音频块边界和空间声起点可能略有浮动。图按 50 毫秒分窗绘制，精确区间数据以 JSON 为准。录音与图表位于 Godot 忽略的 `pictures/` 目录。
