# R06 教师

从图册第 26 页对应的四栏审定原图构建。输入是 1536 × 1024 的 `R06-现实教师.png`，校验值见 `config.py`。脚本从 `beea420` 取角色模板，也可以用 `--template` 传入该版本的 `assets/characters/teacher.glb`。

## 构建与拍照

在仓库根目录执行。需要 Linux、Python 3.12、C 编译器、Git、NumPy、SciPy、Pillow、OpenCV、MediaPipe、trimesh、rtree 和 xatlas。使用与 R05 相同的环境。构建依赖上级目录的共用工具、`boy/` 的拟合和导出工具，以及 `surfaces/inject.py` 和 I04、I07 法线贴图。

```bash
python tools/remodel/approved/teacher/build_teacher.py \
  "$SHEETS/people/R06-现实教师.png" \
  --work build/approved/teacher \
  --model "$MODEL_DIR/face_landmarker.task" \
  --godot "$(command -v godot)" \
  --pictures pictures/审定原图逐项重建模/R06
```

省略 `--model` 会自动下载并校验指定版本的 MediaPipe 模型。省略 `--godot` 只构建和检查 GLB。拍照使用 Godot 4.7.2 的 Forward+ 渲染器，需要 Vulkan 和图形显示，虚拟显示可用 `xvfb-run -a -s "-screen 0 1860x2140x24"`。已完成构建时，可加 `--start validate` 单独复核并拍照。若多项同时构建，可将 `APPROVED_BAKE_LOCK` 设为同一锁文件路径，串行执行高内存的贴图烘焙阶段。

工作目录中生成 `teacher_r06.glb`、`checks.json`，以及拍照时的 `shots/`。仓库内精细模型位于 `assets/characters/approved/teacher.glb`。脚本不会改动游戏内模型。

## 从四栏原图到三维模型

- 按原图勾出正、侧、背与特写的轮廓和发区，用面部特写及全身正面定位五官，单独拟合西服、裤装、鞋面与鞋底。镜框位置按特写描线，先从投影颜色里去掉框线，再构建金属边、镜桥、鼻托、弯曲镜腿和透明镜片。
- 头发有独立发壳和 701 束沿发壳曲面排列的短发。调整颧弓、耳缘和下颌，修整镜腿与鬓角的间距。脖子与衣领之间补入连接两圈边界的三角面。皮肤和服装分别烘焙为 2048 × 2048 图集，裤装与皮鞋的法线细节限于各自的 UV 区域。手部沿用模板纹理并按原图匹配肤色。
- 四栏原图未画书。保留原来读书时的打开姿态与配色，按两手距离制作书脊、封面、纸块、弧面书页及示意行文。先在 `read_loop` 中对齐左右指尖，再逆算双手骨骼混合后的绑定坐标。书是独立的 `ReadingBook` 网格，沿用游戏的显隐机制。
- `validate.py` 核对原 23 根骨骼、读书和讲课两段动画的全部通道及采样，检查法线、权重和下标。轮廓交并比同时报告整幅与去掉单独拟合区域后的结果。接触距离在 25 帧上分别取每只手顶点至其上方封底的最小竖直间距，单位为毫米。该检查不覆盖任意三角形之间的全部碰撞。

## 图像检查

01 的上排是审定原图，下排是与各栏相机对齐的 Godot 正交渲染。02、03 检查两侧及斜前方。04 按行展示读书动作的 0%、25%、50%、75%、90%、99%，05 展示讲课动作的 0%、50%、99%。这些画面在独立场景拍摄，光照与游戏现场有区别。
