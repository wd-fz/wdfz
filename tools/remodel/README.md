# 人形重建工具

把旧版（`wd-fz/wd-fz.github.io@0bf508a`）`model/figure.js` 的人形重新生成成一整张连续的曲面。旧版用六十多个椭球、圆台和倒角块拼一个人；逐块生成网格时接缝生硬。这里用同一批基本体（位置、半径都不改）做有向距离场的平滑并集，再取等值面。

```bash
pip install numpy scikit-image fast-simplification playwright
python3 tools/remodel/capture_primitives.py --old <旧仓库检出目录>   # 生成 primitives/figure_*.json（已入库，一般不用重跑）
python3 tools/remodel/remodel.py                                    # 写 assets/campus/figures/*.glb 与 patrol/patrol_figure.glb
python3 tools/remodel/dress.py                                      # 写 assets/campus/figures/dressed/*.glb（死亡演出用的穿衣人形）
godot --headless --path . --import
```

- `capture.js`／`capture_primitives.py`：在旧版页面里调用它自己的 `figGeo()`，只旁听 `Kit` 的基本体调用（`rod`、`blob`、`bevel`、`cyl`、`box`）并记下参数；旧版代码不改。为了走到基本体这条路，调用期间跳过模型包里的 `fig_*`。
- `remodel.py`：
  - 距离场：圆台按「圆头锥」、椭球、倒角块、圆柱各自的距离函数；平滑并集的融合半径按基本体的粗细取——四肢和手指（圆台）几乎不融，躯干、关节这些团块融得开，胸、腰、下摆连成一体。
  - 平滑并集在重叠处会鼓出最多 k／4，团块先收回这么多（不超过自身最小半径的四分之一），膝盖不会比大腿粗。
  - **无脸**：头上的眉骨、鼻子、耳朵三样小椭球不参加（用户选择「圆润无脸人形」）；头骨、头发的体积、下巴保留。
  - 3 毫米体素 marching cubes → 减到约 1 万三角面 → 法线取距离场梯度 → 顶点色烘一层凹处的暗（腋下、指缝、下巴底）。
  - 巡察者：老师体型 ×1.12、近黑色，外套和帽子沿用原模型里的第二个网格。
- 输出时会打印新旧包围盒（身高、肩宽、前后厚度）对照。Godot 导入器为网格生成 LOD，各画质档用已有的 LOD 阈值。

运行时不依赖这些 Python 包；只有重新生成模型的人需要。

## 校园材质贴图

将审阅通过的原图档案和三张多视角透明底图交给贴图生成器。`reference_image_regions.json` 记录 A01–Q09 的源图裁切坐标与 SHA-256 校验值。生成器需要 NumPy 和 Pillow。

```bash
python3 tools/remodel/reference_finishes.py --references /path/to/approved-references --approved-views /path/to/approved-views --variation-sheets /path/to/variation-sheets
godot --headless --path . --import
```

可用 `--only A01 N02` 重做指定材质。多视角图从表面内部取样，避开门锁、仪表刻度和透明边缘。连续铺设的墙面、地板和家具材质从照片取色和表面细纹，砖缝和板缝在相同尺度上生成颜色与法线，光影由游戏灯光渲染。完整参考图留在原图档案，游戏使用 `assets/campus/finishes/maps/` 下的贴图。

`--variation-sheets` 指向原图档案的「材质变体」文件夹，包含 `grass.png`、`paving.png`、`brick-and-wood.png`、`asphalt-and-soil.png` 和 `plaster.png`。铺装的每块砖独立取样，连续表面使用带有随机取样位置的渐变混合。烘焙使用固定种子，便于按同一批原图复现。

平面窗户剪影单独保留 `assets/campus/figures/window_shadow.glb`：它是 `59ea7bb` 的原 `person.glb`，用于保持投影轮廓与原参考样本一致。重建脚本不会覆盖该文件；普通与怪异立体人物仍使用六种新网格。四名主角的左右手由 `first_person_hands.py` 和 `blender_hand_surface.py` 生成，带有腕骨和分节的手指骨骼。

## 穿衣人形（`dress.py`）

死亡演出与档案布景的近景人物用的「穿衣」版本：身体仍是上面同一批基本体的平滑并集，衣服是叠在外面的距离场——每件衣服取它覆盖的那几块身体基本体，向外加一层布料厚度，再在衣服结束的地方切开。切口（下摆、袖口、立领离开脖子的一圈、拉链）就是让衣服读起来像衣服的东西，所以保持干净。

- person、sit：校服运动服——立领拉链外套、袖子外侧一道条纹、长裤（站姿裤子外侧也有条纹）、球鞋。
- teacher：敞开成 V 字的外套、里面的衬衫和领带、长裤、皮鞋。
- roam：盖过膝盖的长外套（从胯部垂下的裙摆罩住两腿）、翻起的高领、长裤、鞋。

每件衣服是 GLB 里单独的网格，名字是 `dressed_<kind>_<衣物>`（skin、jacket、trim、zip、trousers、shoes、shirt），游戏按衣物分别给材质（`DeathShots._fig_cloth`）。各衣物之间的分界沿距离场的交界线把三角形切开（不是整块三角形归类），所以边缘不呈锯齿。2 毫米体素、每种约 2 万三角面；无脸的头作为 skin 保留（死亡演出在脖子上换成 `HorrorKit` 的头）。身高、站位与原人形相同（`tests/suites/remodel.gd` 的 `test_dressed` 对照包围盒）。

这组死亡演出衣物供死亡镜头使用。开场的主角、老师和同班同学由 `student_cast.py` 生成。老师使用独立骨架模型，同班同学共用两种烘焙坐姿。

## 四名可选学生

`student_model.py` 按 16–17 岁的人体比例生成林澈、乔禾、沈墨和许棠，先把皮肤、眼睛、头发与校服贴合到各自的身体，再将四人绑定到游戏里的动作骨架。`student_blender.py` 用 Blender 形态键拟合每人的脸部。`student_groom.py` 与发束生成器在头皮上建立个人发型。校服图案和领口在 `student_uniforms.py`，社团配件在 `student_gear.py`。每个 GLB 自带贴图，许棠的百褶裙使用 36 根独立的裙片控制骨。[美术来源与许可](../../third_party/makehuman/README.md)

`student_rig.py` 读取每个人的锁骨、肩、肘、腕、髋、膝和踝关节点。整个人体使用同一长度单位，摆回自然站姿时保留各自的骨段长度，并以实际鞋底对齐地面。坐下时按本人的大腿和小腿长度计算骨盆下降距离。校服的拼色、相机带和挎包带都贴合各自的衣片。[同机位体型对照](../../pictures/合作角色/四人体型前后对照.webp)

在仓库根目录运行以下命令。人物生成需要可在命令行调用的 Blender、NumPy 和 Pillow。传入 `--blend-dir build/student-projects` 可保留七人的完整骨架、材质和正侧脸形态键工程。头像拍摄使用 Godot 的有窗口渲染。首次生成会把校验过的原始资源缓存在 `build/student-art/`。可传入 `--base /path/to/hm08.obj` 和 `--asset-pack /path/to/makehuman_system_assets_cc0.zip` 复用本地资源。

```bash
python3 tools/remodel/student_cast.py
godot --headless --path . --editor --import
godot --path . --script res://tools/capture/capture_student_portraits.gd
```

## 里世界人物与字迹

运行 `python3 tools/remodel/otherworld.py` 可重建 `assets/campus/figures/otherworld/` 里的 X01–X09 实体。Python 使用 NumPy、SciPy、Pillow 和选角工具的 CC0 人体、权重与服装源文件生成基础网格，再调用 Blender 4.3 及以上版本精修并输出游戏使用的 GLB。`--base` 可指定同一缓存目录中的 `hm08.obj`。

运行 `python3 tools/remodel/otherworld.py --blend-dir build/otherworld-projects patroller roam` 可单独重建巡察者和车库黑影，另存包含骨架、蒙皮及独立材质的可编辑 Blender 工程。打开工程中的 `Editable spline guides` 集合可调整绷带散线、碎发或皮肤裂边的贝塞尔曲线。已有基础网格时，`otherworld_blender.py` 文件开头列有单独运行精修的命令。

巡察者原身高 1.83 米，车库黑影原身高 1.80 米。游戏将两者的整套骨架、面部和衣物分别等比放大 1.12 和 1.15 倍。同学有可行走、做操的站姿和静态烘焙的坐姿。演出头部有独立下颌，还可以挂接衣领和肩部。演出手部用连续皮肤网格跟随指关节。裂纹、磨损、绷带和织物材质由生成器烘焙。

运行 `python3 tools/remodel/anomaly_prints.py` 生成值日黑板、晚自习点名册、字形图集和地面人影。依赖 NumPy、Pillow 和 Noto Sans CJK Regular 字体集，`--font` 可指定该字体集的位置。游戏根据异象记录的时刻、经过秒数与当前角色，在场景里写字和划名。

## 审定原图重建（`approved/`）

按[审定原图逐项重建模](../../docs/plan/审定原图逐项重建模.md)计划，直接从 v0.7.2 图册的审定原图重建人物。每项一份配置，入口是 `build.py --item <项>`。目前完成 R01 林澈（图册第 19 页）和 R02 沈墨（第 20 页），都已换进游戏，即 `assets/characters/lin.glb` 和 `shen.glb`。

```bash
pip install numpy scipy opencv-python-headless pillow mediapipe rembg onnxruntime trimesh rtree xatlas
VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json xvfb-run -a -s "-screen 0 1600x2200x24" \
  python3 tools/remodel/approved/build.py --item r01 --pdf wdfz-0.7.2-model-comparison.pdf \
  --godot <Godot 4.7.2> --pictures <对照图目录>
cp build/approved/r01/lin_r01.glb assets/characters/lin.glb
godot --headless --path . --editor --import
```

- 每项的设置在 `items.py`：图册页码和原图的 SHA-256、模板、四栏在原图上的位置、身高、鞋的材质，拟合时要跳过的区域（领子和单独建模的配件），立领取色的位置，材质名前缀，以及这一项的配件模块（R01 是 `acc_r01.py`：相机和背带；R02 是 `acc_r02.py`：眼镜、斜挎包和背带；各含几何、贴图和材质）。
- 只有部分项用到的设置：`hair='shell'`（头发单独一层）、`hair_back_w`（背面轮廓在头发宽度上的权重）、`side_ear`（原图侧面里耳朵的位置）、`collar_shape`（翻领）、`polo_top`（衬衫领的高度）、`remade`（配件模块自己缓存、重跑前要删掉的文件）。R01 都不用，R02 都用，见下面各步。
- 输入有三样，都核对 SHA-256，不符就停：
  - 图册里该项那一页的第一张图，用 poppler 的 `pdfimages -j -f <页> -l <页>` 取出；
  - 重建前的人物模型，作模板（骨骼和动画）。换进游戏后仓库里的文件就是新模型了，所以脚本统一用 `git show beea420:assets/characters/<人物>.glb` 取出旧文件，也可以用 `--template` 传入；
  - MediaPipe 的人脸关键点模型，首次运行时下载。
- 中间结果和输出写在 `build/approved/<项>/`，不入库。`--from-step <脚本名>` 从某一步接着跑。在有显示器的机器上不需要 `xvfb-run` 和 `VK_ICD_FILENAMES`。
  - 有的配件模块会自己缓存文件：R02 的 `acc_r02.py` 存下抹掉镜框的各栏图；`step3c.py` 建好镜框后，存下镜框在正面、侧面的投影，以及沿投影再抹一遍的图。
  - 这些文件在 `items.py` 的 `remade` 里登记在产生它们的那一步下。从这一步或更早的步骤重跑时，`build.py` 先删掉它们。
  - 不删的话，`step3c.py` 之前的步骤会读到上一轮的镜框投影，重跑的结果就和从空目录跑的不一样。R02 第一次核对复现时就差在这里：发壳一侧差了约 1 厘米。
- 测试过的版本：mediapipe 1.3.0、rembg 2.0.89、onnxruntime 1.29.0、trimesh 5.2.2、xatlas 0.0.11、OpenCV 5.1、SciPy 1.18。

各步做的事：

1. `seg.py`：用两个抠像模型抠出正、侧、背和特写四栏。
2. `register.py`：按头顶和鞋底把三视图换算到米制坐标，身高沿用游戏原值。
3. `facelm.py`、`template_face.py`、`step1_face.py`：找出原图和模板的人脸关键点，按特写把模板的脸变形过去。
4. `step2_body.py`、`step2c.py`、`step3a.py`：按三视图轮廓拟合身体和衣服，鞋按刚体和仿射变换拟合。平滑约束加在总位移上，所以衣摆和袖口不起皱。
5. `step3b.py`、`smooth_step.py`：做头发，再去掉脸部变形里的高频残差。
   - R01 把头皮直接推到头发的轮廓上，不另做发壳。
   - R02 起头发单独一层（`items.py` 里 `hair='shell'`，见 `hair.py`）：头上在每个看得见它的视图里都落在头发里的三角形，复制成一层发壳，细分一次，只拟合发壳。头皮和脸保持拟合好的形状。沈墨两侧的头发盖到耳朵，把头皮推出去时连脸颊一起推出，耳前起了折痕，侧面贴图在折痕上又印出一张脸。
     - 发壳由整块三角形拼成，边缘是阶梯状的。拟合前先沿着头皮把边缘磨平（每个边缘顶点向边上相邻的两点靠拢，再放回头皮上；不含耳朵，免得边缘跳到耳朵上），里面几圈顶点跟着松弛（`hair.smooth_edge`）。
     - 发壳边缘离头皮不到 6 毫米的地方（太阳穴、刘海两角），在 1 厘米内渐薄到头皮上；其余边缘补一圈收边接回头皮。发壳离头皮太近、头皮会透出来的地方，把头皮往里收。
     - 正面和背面画的是同一个轮廓。沈墨的原图背面一侧比正面宽约 1.5 厘米，所以头发宽度只按正面拟合（`hair_back_w=0`）。
     - 拟合发壳前先把耳朵挪到原图侧面里的位置（`ears.py`）：模板的耳朵在平滑后的头上找出来，按原图耳朵的框前后、上下移动，周围几厘米的皮肤渐变跟随。
6. `step3c.py`：外套领和 polo 领单独建模，再调这一项的配件模块建配件（R01 是相机和背带，R02 是眼镜、斜挎包和背带）。
   - R01 是矮立领。R02 是翻领（`collar_shape`，`parts.fall_collar`）：从领口立起到翻折处的一圈贴着脖子，翻折后的一层盖住肩膀和胸口，前面开口；高度、外展和开口按原图三视图定。
   - 模板的胸像露在外套外面的部分，沿一条平滑的等值线切掉，跨线的三角形在边上切开（`neckcut.py`）。整块删三角形会留下锯齿，动起来从领口戳出来。
   - 领子里的脖子改用领子的蒙皮权重，并收在领子内侧 6 毫米，和领子一起动。
7. `step4.py`：用 xatlas 展开皮肤和衣服两张 2048 像素的贴图，再把正、背、侧、镜像侧和特写按朝向和可见性混合，投影烘焙。
   - 手用模板自己的贴图（`template_tex.py`），按原图里手的肤色调色。原图的手太小，投影出来是糊的。
   - 下巴下面的一圈脖子只取肤色像素。衣服不取原图里的肤色像素，免得原图搭在大腿上的手印到裤子上；polo 领例外，它包着脖子前面，要露出脖子的皮肤。
   - 头顶的头发用背面合成。被挡住、投影不到的地方沿表面扩散补色。
   - 单独一层的头发只取各视图里头发内部的颜色（离边缘几个像素以内的取最近的内部像素），不会混进背景的灰。
   - 耳朵（`side_ear` 的项）在正面、侧面和特写里只取肤色像素，免得耳后的头发印到耳朵上；背面照原图取，原图背面头发盖住了耳朵背面，从背后看耳朵也是头发的颜色。
   - 可见性按 3×3 个深度采样取平均；投影的边缘在 1.2 厘米内渐变到补色；UV 块的边缘先按最近的像素外扩 3 个像素，再整体补色。三处都是为了不留硬边：脖子上原来有一圈接缝。
   - polo 领放在皮肤贴图里，和脖子一样取特写，法线也沿用脖子的，所以和上面的皮肤接得上。
8. `acc_tex.py`：调配件模块做配件的贴图。R01 从特写里裁出相机正面、镜头和背带，做成相机和背带的小贴图。R02 的眼镜框取原图镜框的颜色；斜挎包在 `step4.py` 里单独展开一张贴图，背带取特写里拉直的一条。
9. `export_glb.py`：沿用模板的骨骼和动画，按新模型移动关节，重算逆绑定矩阵，写出 `<人物>_<项>.glb`（R01 是 `lin_r01.glb`）。
   - 材质名按游戏的接口取：`Skin` 是皮肤，开场按它找皮肤贴图；`high-poly` 是眼睛，死亡演出按它贴合眼睑；衣服叫 `<项>_casualsuit`（如 `R01_casualsuit`），带布纹法线贴图。配件的材质排在后面：R01 的相机和背带，R02 的眼镜、包和背带。
   - 眼睛是哑光的（粗糙度 1.0）。原图的眼神光已经烘在贴图里；眼球原来的粗糙度是 0.4，在侧光下又多出一道高光，特写里虹膜上成了一道灰白的条纹。
   - 写出切线。皮肤另带一张半尺寸的粗糙度贴图。
10. 给了 `--godot` 时：
    - `capture_rebuild.gd` 按原图各栏的位置和比例摆正交相机拍照，另拍三个透视视角；
    - 给了 `--pictures` 时，`compose.py` 再把原图和渲染并排拼成对照图。

在没有 GPU 的 Linux 容器里，从空目录跑完全程（不拍 Godot 对照图），R01 约 10 分钟，R02 约 11 分钟。按上面的依赖版本，生成的模型与仓库里换进游戏的文件逐字节相同：

- `lin_r01.glb`：SHA-256 `f204cb27ef267febf306b987424184554e7bc80703ad2be1603e3619b184b9e2`，即 `assets/characters/lin.glb`；
- `shen_r02.glb`：SHA-256 `2b675e3e04a9a06a67e4546ef41cff4982e4ff56ba74626d188c9cdedbb1f26d`，即 `assets/characters/shen.glb`。

检查用的工具：

- `render_tex.py`：不经过 Godot，直接出一张不打光的正交预览，用来对照原图。
- `pose_check.gd`：把每段动画各取开头、中段和结尾三帧，从左前方拍全身；加 `close` 改拍头和领口的正面、四分之三和侧面，加 `hip` 改从左后方和左侧拍左胯（R02 的包挂在那里，左臂从旁边摆过）。动起来才露出的接缝、缝隙和穿出靠它看。脚本不读项目资源，在任何含 `project.godot` 的目录下都能跑：
  `godot --path <目录> --script <绝对路径>/pose_check.gd -- <glb> <输出目录> [动作,动作|all] [close|hip]`
- `prop_check.gd`：把游戏挂在手骨上的手电、雨伞和手机（网格取自 `StudentAvatar._prop`，走路时的弯臂同 `_equipment`）挂上去，按站着持手电、走路持手电、打伞、拿手机四种情况，从正面和外侧拍手部近景。GLB 从任意路径读，旧模型不用换进 `assets/` 就能对照。要在游戏项目里跑：
  `godot --path . --script res://tools/remodel/approved/prop_check.gd -- <glb> <输出目录>`
- `tools/capture/capture_rebuilt_actor.gd`：在游戏里拍重建的人物。选人界面拍全身、四分之三、背面和近景，开场教室从斜前方和两侧拍座位上的坐姿（R02 的包挂在左胯，另一侧专看包和椅子），再拍教室门内持手电站着和走动。`godot --path . --script res://tools/capture/capture_rebuilt_actor.gd -- lin`，输出在 `build/previews/rebuilt/lin/`。

贴图直接取自审定原图的像素，原图的布光也一起烘了进去，没有去光照。原图只有一个侧面（人物面朝画面左侧），另一侧的贴图用它镜像。这三处与计划不同，用户已确认。
