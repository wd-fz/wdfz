# V01–V08

在仓库根目录运行。输入目录保留审定的八张 1536 × 1024 PNG，程序先校验 SHA-256。依赖 Python 3.11 以上、NumPy、SciPy、Pillow、OpenCV，拼对照图还需要 DejaVu Sans。生成文件仅包含几何、绑定和逐面取样后的材质。原图、独立摄制工程和中间缓存保存在工程外。

```bash
src=tools/remodel/approved/hands
python "$src/build.py" "$V_SHEETS"
python "$src/verify.py"
godot --path . --headless --import
python -m pip install python-fcl==0.7.0.11
mkdir -p "$V_SHOTS"
godot --headless --path . --script "$src/grip_samples.gd" -- "$V_SHOTS/grip.bin"
python "$src/grip_check.py" "$V_SHOTS/grip.bin"
godot --path . --windowed --resolution 768x512 --script "$src/studio.gd" -- "$V_SHOTS"
python "$src/compare.py" "$V_SHEETS" "$V_SHOTS"
```

- `V_SHEETS`、`V_SHOTS` 均为绝对目录，前者放原图，后者接收 37 帧实渲。拍摄需要有显示服务。可选在 `$V_SHOTS` 后加单个编号，例如 `V03`，只拍该组。
- `build.py --only` 可指定一个角色 ID 或 `objects`。默认写入 `assets/campus/hands/approved/`，`--output` 可另指定空目录。`verify.py --output` 可以检查该目录。
- `palm.py` 按 V01 的腕线、掌垫和各指关节配准四套手。HM08 原始手部拓扑来自默认档手模，合并接缝后重建前臂，细分并按分指可见宽度修正指围。重新划分掌背两个 UV 区域，用 V01 配准掌面，V08 配准手背，V04、V05、V07 对应区域补形和取样。肤色蒙版去掉背景，大尺度明暗减弱。单视图不可见处作邻域延伸，左右手共享镜像信息。法线叠加 H05 细纹。甲面逐指沿末节局部法线投到皮肤，继承对应末节绑定。
- `clothing.py` 以 V01 的四套袖型放置束口、折边和扣子。V03、V07 织带与底布重新投影，袖口法线叠加 I06 纹理。表的佩戴侧沿用游戏左腕。V01 第三栏原图掌面方向相反，拍摄时保留游戏实际佩戴方向。
- `objects.py` 和 `forms.py` 按原图重建 19 个独立道具或开合状态。V02 包含灯筒、按钮、双发光面、弯柄和伞骨。V03 以透视校正后的纸面投到有折痕的双层网格。V04 盒盖和开口分离。V05 和 V06 保留动作中的插接点、捏取点和分拆状态。V07 使用驾驶系统原方向盘挂点。V08 手腕绕握持轴旋转，保留手电光轴和中心，行走与疾跑之间渐变。
- `verify.py` 核对新旧 18 骨骼层级、逆绑定、12 组握姿采样、蒙皮权重、索引、法线、三角形面积、包围盒和手持道具名称。`studio.gd` 调用实际 `HandsView` 和 `SchoolObjectModels`。对照帧使用中性背景与局部机位，主要核对第一人称手及手持物。脱手物体、支撑表面、门柜、键盘等由关卡管理；独立实渲未装入整张关卡，实景碰撞与全流程仍需主工程检查。

## 持物接触复核

`HandsView` 对拓展手部单独修正插 U 盘、递卡的手腕和手指方向。以道具为局部坐标系，沿用游戏插接轨迹。左手撑伞时，右手按镜像方向捏卡。卡片厚 0.76 毫米。袖口增加折边和压线，腕表保留一层可读表盘。

`grip_samples.gd` 为四人各取右手插 U 盘、左手递卡及右手递卡三种动作。在每段动作的 0 至 1 区间等距取 11 帧，导出相对于物件的骨骼变换，并检查道具中心和两个轴外点的轨迹。`grip_check.py` 对导入前的网格应用这些变换，在三角面上测量指腹、其他手部、指甲与袖口到物件的距离。此次 132 个姿势都没有相交，捏持的两指各距物件约 0.214–0.245 毫米。采样没有覆盖帧间、场景插槽或未测试的动作。
