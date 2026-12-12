# R05 女同学

在仓库根目录执行。Python 依赖见 [人物重建说明](../../README.md)，另需 C 编译器、Godot 4.7.2 和用于间距测量的 `python-fcl==0.7.0.11`。提供审定 PNG，脚本自动读取 `beea420` 中的站姿模板、下载并核对 MediaPipe 人脸模型。离线时可加 `--template <旧版GLB>` 和 `--model <face_landmarker.task>`。

```sh
python3 tools/remodel/approved/girl/pipeline.py /path/to/people/R05-班级同学.png
python3 tools/remodel/approved/girl/braid_check.py build/approved/girl/class_girl_r05.glb
xvfb-run -a -s "-screen 0 1600x1600x24" python3 tools/remodel/approved/girl/capture.py
```

输出的 `build/approved/girl/class_girl_r05.glb` 是添加共用材质细节、生成坐姿前的站姿源模型。检查图在 `pictures/审定原图逐项重建模/R05-girl/`。如已有图形桌面，可直接运行最后一行中的 Python 命令。使用本机缓存重拼对照图可传 `--compose-only`。

- 取原图下半幅四栏，等比放大两倍供定位。轮廓来自 `outlines.py` 的手描路径，侧面缺失的一侧作镜像拟合。几何、贴图共用男同学目录与上级目录的处理步骤。
- 正视图将发辫搭至胸前，侧视和背视图均垂在颈后。按正面与特写建一条从左肩垂到胸前的三股发辫，衣面先补去遮挡再烘焙。左袖破口用独立的衬布和翘边表现。
- 侧视图仅一条膝线清晰。给两膝使用相同的高度和前后位置，防止落座时单侧鞋底下沉。构建末尾检查绑定、动画键值、三视图轮廓和鞋底高度。
- `braid_check.py` 每段动画均匀采样 24 帧，以变形后的三角面测量发辫与皮肤、校服、内衬及滚边的最近距离。排除绑定姿势高于 1.552 米的发根。26 段共 624 帧的最小间距约 4.349 毫米。采样之间的姿势不在本项覆盖范围内。
- 发缝两侧加渐细散发和编发起伏，调整耳下、颏部、颈部和鞋背。内衫加针织领边，收进校服。对照最终着色请在[多视角校色](../../README.md#拓展模型交付)后用成品重拍。三视图手描轮廓交并比分别为 0.9488、0.9231、0.9325。原图四栏的辫子位置矛盾，轮廓和逐像素差异见[复核记录](../../../../pictures/审定原图逐项重建模/README.md)。
