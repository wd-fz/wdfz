# 跨楼与档案首帧复查

2026-12-23 · [主线基线 3e666cc5](https://github.com/wd-fz/wdfz/commit/3e666cc517548053730c7b3fe0bf5aff410ee97f) · [PR #128](https://github.com/wd-fz/wdfz/pull/128) · [首批实现](https://github.com/wd-fz/wdfz/commit/754209cbb2ff1ceed7f10ee27524e3c4a8c120f3) · [检查](https://github.com/wd-fz/wdfz/pull/128/checks) · [上轮采样](cinematic-performance.md#冷缓存首段仍超时)

## 跨楼

[入校队列](../../game/presentation/world/campus/campus_resident.gd)先处理出生点、门外可见区域与连廊。有余量时再按顺序准备行政楼一楼、地下车库和实验楼二楼。在独立的 96 × 54 视口中用目标区域的灯光、材质和入口视角绘制。临时视口沿用主窗口的 3D 缩放、抗锯齿和多重采样配置，防止移动渲染器选择不同的渲染通道。若首绘产生专用管线，再绘制一帧。完成后把同一份模型挂到原有碰撞区域上。临时视口不生成玩家，不复制场景，也不接管主相机。

这三个区域沿用普通区域的可见性与数量上限。移动流式模式最多在入校时使用三个非永久名额，留出一个给临时跨区。收到内存压力时放弃额外任务，保留当前位置和必须加载的区域。切档或退出后丢弃过期模型。普通移动时不补做离屏绘制。

标牌和观察点也使用预先绘制的对象。车库还需要地面痕迹、角色骨骼和独立的牙齿材质。预绘时只创建固定痕迹。进场时再读取当前存档产生的痕迹。先在独立视口绘制角色，不启动车库逻辑。交给未激活的车库后继续隐藏，直到模拟给出真实位置。取消、回收和进入时分别检查角色生命周期。正在游玩的车库保留已有角色与表情进度。

### 采样纠错与失败记录

[旧基线](cinematic-performance.md#冷缓存首段仍超时)在空缓存首次去行政楼时用了 30.244 秒，最长一帧 22.223 秒。早期试验只等到下一个逻辑帧，若模型已经就绪，脚本可能在真正绘制前就切到下一间房。这些偏小的用时不纳入结果。修订后的[采样器](../../tools/benchmarks/campus_load.gd)对有窗口测试等待目标区域绘制完成，确认模型在树中可见、碰撞对象不变、当前区域正确。[校验脚本](../../tools/benchmarks/campus_load.py)会拒收按旧口径生成的有窗口记录。

一次复用缓存的诊断在地下车库仍用时 36.327 秒，其中切换逻辑仅用 93 毫秒，模型已就绪，专用管线计数增加 9。该次诊断使用多进程软件渲染，窗口争用过鼠标，曾在计时路段前暂停进程。它只用来定位问题。

在不同的空缓存目录中做了两次中间版本复查。只预绘建筑时，地下车库首帧用时 43.084 秒，其中场景切换 50 毫秒。预绘视口改为匹配主窗口的缩放与抗锯齿，并等待专用管线切换后，行政楼仍有一次 45.643 秒的首帧，其中场景切换 579 毫秒。两次均按失败记录。之后补齐车库角色、痕迹和各入口道具。

## 档案馆

- [档案列表](../../game/app/archive_flow.gd)对停留 250 毫秒的已解锁按钮预读一个场景文件。换项时等待前一份后台读取完成。取消、关闭列表或收到内存警告时释放预读，正式点击仍重新检查解锁。网页和无窗口模式不做悬停预读。
- 准备时先隐藏菜单与列表，释放全景。使用原有加载层，支持立即返回。首帧用实际相机、灯光、演员和场景绘制。若引擎的专用管线编译计数增长，再覆盖下一次绘制。全程保留正常渲染循环。
- [演出时钟](../../game/presentation/cinematics/archive_stage.gd)在首帧绘制期间暂停，跳过按钮隐藏。切换到可见画面时不把等待时间交给导演。每段重播的独立混音器暂存起始音效与现场声音，开演后只触发一次，取消时清空。
- 新增[从列表点击开始的采样器](../../tools/benchmarks/replay_entry.gd)，分别记录点击到可见、准备最长帧、遮罩下的绘制以及连续五个可见帧。提前绘制仍需时间，阅读文件、编译着色器和显存上传不能仅靠首个可见帧的数字衡量。

### 首次重播与总等待

在流畅档直接播放巡查者片段的初测中，原主线首个可见帧 170.560 秒，点击到可见 212.683 秒。加入首绘等待后，首个可见帧 5.164 秒，点击到可见 345.917 秒，其中遮罩下的实际绘制 294.379 秒。两次使用独立的空缓存，并发任务数和 CPU 负载不同。开头不再丢失演出时间，但这项测试没有显示点击后的总等待缩短。渲染驱动占用主线程时，返回操作也必须等下一轮事件处理。

## 复测方法

Godot 4.7.2，Linux X11，Vulkan Mobile，Mesa llvmpipe，960 × 540。使用打包流程临时生成的四档外景。校园脚本每轮使用新的用户、配置、缓存目录，新局冷启动后在同一目录另启进程继续游戏。每次执行 23 次去程和 22 次回程，保留 30 秒门槛。脚本完成每段都会输出 `ROUTE LEG` 记录，后续出现超时也保留已完成路段的数据。档案测试在每组开始前重新创建上述三个目录，以同一进程内再次点播区别热缓存。软件渲染与其他回归可能争用 CPU。这里没有独立显卡、Android 或 iOS 真机数据。

```sh
python tools/check.py --static-only
python tools/lan_manifest.py --check
python tools/benchmarks/campus_load.py --route --display x11 --renderer mobile --quality 0 --resolution 960x540 --samples 5 --timeout 1400
godot --display-driver x11 --windowed --resolution 960x540 --rendering-method mobile --rendering-driver vulkan --audio-driver Dummy --disable-vsync --script res://tools/benchmarks/replay_entry.gd -- end:face,end:face,end:car,patrol
godot --display-driver x11 --windowed --resolution 960x540 --rendering-method mobile --rendering-driver vulkan --audio-driver Dummy --disable-vsync --script res://tools/benchmarks/replay_entry.gd -- patrol,end:face,end:car 0
```

## 审查范围

[逐项记录](../../review/2026-12-07.md#首绘与冷缓存复查)保留既有版本和历史测试。此次不发布安装包、快照或新游戏版本。
