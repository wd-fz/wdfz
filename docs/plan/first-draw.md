# 跨楼与档案首帧复查

2026-12-23 · [主线基线 3e666cc5](https://github.com/wd-fz/wdfz/commit/3e666cc517548053730c7b3fe0bf5aff410ee97f) · [上轮采样](cinematic-performance.md#冷缓存首段仍超时)

## 跨楼

[入校队列](../../game/presentation/world/campus/campus_resident.gd)先处理出生点、门外可见区域与连廊。有余量时再按顺序准备行政楼一楼、地下车库和实验楼二楼。在独立的 96 × 54 视口中用目标区域的灯光、材质和相机绘制一次。下次绘制完成后把同一份模型挂到原有碰撞区域上。临时视口不生成玩家，不复制场景，也不接管主相机。

这三个区域沿用普通区域的可见性与数量上限。移动流式模式最多在入校时使用三个非永久名额，留出一个给临时跨区。收到内存压力时放弃额外任务，保留当前位置和必须加载的区域。切档或退出后丢弃过期模型。普通移动时不补做离屏绘制。

原版软件 Vulkan 在首次进入行政楼时超过 30 秒。定位阶段试用两个入口的模型副本预绘制，一次冷启动通过全部 45 次跨区。首次进入行政楼用了 604 毫秒，进入车库用了 1,291 毫秒。随后连廊到实验楼二楼的最长帧仍达 18,551 毫秒，因此正式实现也覆盖此处。这些是定位数据，副本方案未提交。

## 档案馆

- [档案列表](../../game/app/archive_flow.gd)对停留 250 毫秒的已解锁按钮预读一个场景文件。换项时等待前一份后台读取完成。取消、关闭列表或收到内存警告时释放预读，正式点击仍重新检查解锁。网页和无窗口模式不做悬停预读。
- 准备时先隐藏菜单与列表，释放全景。使用原有加载层，支持立即返回。首帧用实际相机、灯光、演员和场景绘制。若引擎的专用管线编译计数增长，再覆盖下一次绘制。全程保留正常渲染循环。
- [演出时钟](../../game/presentation/cinematics/archive_stage.gd)在首帧绘制期间暂停，跳过按钮隐藏。切换到可见画面时不把等待时间交给导演。每段重播的独立混音器暂存起始音效与现场声音，开演后只触发一次，取消时清空。
- 新增[从列表点击开始的采样器](../../tools/benchmarks/replay_entry.gd)，分别记录点击到可见、准备最长帧、遮罩下的绘制以及连续五个可见帧。提前绘制仍需时间，阅读文件、编译着色器和显存上传不能仅靠首个可见帧的数字衡量。

## 复测方法

Godot 4.7.2，Linux X11，Vulkan Mobile，Mesa llvmpipe，960 × 540。使用打包流程临时生成的四档外景。校园脚本每轮使用新的用户、配置、缓存目录，新局冷启动后在同一目录另启进程继续游戏。每次执行 23 次去程和 22 次回程，保留 30 秒门槛。档案测试在每组开始前重新创建上述三个目录，以同一进程内再次点播区别热缓存。软件渲染与其他回归可能争用 CPU。这里没有独立显卡、Android 或 iOS 真机数据。

```sh
python tools/check.py --static-only
python tools/lan_manifest.py --check
python tools/benchmarks/campus_load.py --route --display x11 --renderer mobile --quality 0 --resolution 960x540 --samples 5 --timeout 1400
godot --display-driver x11 --windowed --resolution 960x540 --rendering-method mobile --rendering-driver vulkan --audio-driver Dummy --disable-vsync --script res://tools/benchmarks/replay_entry.gd -- end:face,end:face,end:car,patrol
godot --display-driver x11 --windowed --resolution 960x540 --rendering-method mobile --rendering-driver vulkan --audio-driver Dummy --disable-vsync --script res://tools/benchmarks/replay_entry.gd -- patrol,end:face,end:car 0
```

## 审查范围

[逐项记录](../../review/2026-12-07.md#首绘与冷缓存复查)保留既有版本和历史测试。此次不发布安装包、快照或新游戏版本。
