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

按[审定原图逐项重建模](../../docs/plan/审定原图逐项重建模.md)计划，直接从 v0.7.2 图册的审定原图重建人物。每项一份配置，入口是 `build.py --item <项>`。这里先说明 R01 林澈（图册第 19 页）、R02 沈墨（第 20 页）和 R03 乔禾（第 21 页）。其余各组入口和分档接入方法见[拓展模型交付](#拓展模型交付)。

```bash
pip install numpy scipy opencv-python-headless pillow mediapipe rembg onnxruntime trimesh rtree xatlas
VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json xvfb-run -a -s "-screen 0 1600x2200x24" \
  python3 tools/remodel/approved/build.py --item r01 --pdf wdfz-0.7.2-model-comparison.pdf \
  --godot <Godot 4.7.2> --pictures <对照图目录>
python3 tools/remodel/approved/relief.py build/approved/r01/lin_r01.glb assets/characters/approved/lin.glb
godot --headless --path . --editor --import
```

- 每项的设置在 `items.py`：图册页码和原图的 SHA-256、模板、四栏在原图上的位置、身高、鞋的材质，拟合时要跳过的区域（领子和单独建模的配件），立领取色的位置，材质名前缀，以及这一项的配件模块（R01 是 `acc_r01.py`：相机和背带；R02 是 `acc_r02.py`：眼镜、斜挎包和背带；R03 是 `acc_r03.py`：马尾、圆领的领边和手表；各含几何、贴图和材质）。
- 只有部分项用到的设置，R01 都不用，见下面各步：
  - R02 用：`hair='shell'`（头发单独一层）、`hair_back_w`（背面轮廓在头发宽度上的权重）、`collar_shape`（翻领）、`polo_top`（衬衫领的高度）、`remade`（配件模块自己缓存、重跑前要删掉的文件）；
  - R02、R03 用：`side_ear`（原图侧面里耳朵的位置）；
  - R03 用：`cloth`（上衣和裤子分在模板的两个材质里）、`collar='none'`（圆领，不做外套领和衬衫领）、`skin_gr`（红上衣不算肤色）、`shoe_scale_reg`（鞋拟合时的缩放约束）、`rigid_arms`（短袖，露出的手臂保持拟合的位置）、`mirror_side`（拟合身体时 +X 一侧也取镜像的侧面栏）、`lift_neckline`（T 恤领口在两侧和背后抬到原图的领口线）、`level_hem`（T 恤下摆一圈放到原图下摆的高度）、`front_strands`（正面栏里脸旁碎发的框，烘焙时头部不取那里）。
- 输入有三样，都核对 SHA-256，不符就停：
  - 图册里该项那一页的第一张图，用 poppler 的 `pdfimages -j -f <页> -l <页>` 取出；
  - 重建前的人物模型，作模板（骨骼和动画）。为固定输入版本，脚本统一用 `git show beea420:assets/characters/<人物>.glb` 取出旧文件，也可以用 `--template` 传入；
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
   - R03 的 T 恤在模板里单独一个材质，两个材质都读进来（`cloth`）。
   - 肤色像素按红、绿、蓝的比例判定。R03 的上衣是红的，另要求绿色不低于红色的 0.6（`skin_gr`），否则 T 恤也算成皮肤：第一版 T 恤烘成了黑色，手臂取到了 T 恤的红。
   - R03 侧面的裤脚盖住鞋跟，鞋按轮廓拟合时被拉长了一半。鞋的缩放加了约束（`shoe_scale_reg`），保持接近原尺寸。
   - R03 正面栏两侧有碎发垂在脸旁，左边从太阳穴到下颌，右边贴着脖子到肩上。头发的掩码只到太阳穴，碎发算进了脸和脖子的轮廓，拟合后脸侧和脖子侧面各鼓出一片。现在两处碎发的框在拟合身体时跳过（`ignore`，与 `scalp_ignore`、`front_strands` 同一组框）。
   - R01、R02 是长袖，拟合身体时手臂回到模板的位置。R03 是短袖（`rigid_arms`）：
     - 露出的手臂保持按原图拟合的位置，否则被模板的宽裤子吞进去。
     - 右臂（+X）没有对应的侧面栏，只按正面和背面拟合时前后没有约束，比左臂靠后 8 厘米。现在右臂也按侧面栏里的手臂拟合，当作和左臂对称垂下（侧视图的轮廓从哪一侧看都一样）。
     - 拟合身体时跳过原图里手臂在前面的像素和周围 5 个像素：原图垂下的手贴着大腿，轮廓在那里连成一片，裤子会被推到手的外沿。
     - 平滑约束把相邻部件的顶点连在一起（`fit_body.graph_laplacian`）。模板的手臂贴着裤子和 T 恤两侧，手臂挪动后会把它们一起拖出去，所以手臂只和袖口以上的袖子相连。
     - 袖口挨着手臂，拟合时得到的轮廓像素少，拟合后不平。拟合后把袖口放回它所在的平面并理顺，周围 5 厘米的袖子跟着渐变（`even_hems`）。
   - 侧面栏只拍了 -X 一侧，它的轮廓只拉得动从这一侧看得见的部分。R03 的 T 恤领口在 +X 一侧正面低了约 1.4 厘米，那里的领边立了起来。
     - 现在三步拟合都让 +X 一侧也取镜像的侧面栏（`mirror_side`，同 R02 的发壳）。
     - 拟合后领口仍差约 1 厘米，再把领口按 x = 0 放成左右对称，周围 6 厘米的 T 恤跟着渐变（`even_neck`）。
   - 模板 T 恤的领口在两侧和背后比原图的低 1.5～2 厘米，原来靠领边补上，领边贴着脖子立起 2 厘米，看着像立领。现在把领口在比原图低的地方抬到原图领口线下 4 毫米，贴到脖子外 4 毫米，左右放成对称，周围 6 厘米的 T 恤跟着渐变（`lift_neckline`，`step3a.lift_neck`）。模板的脖子根部是歪的（-X 一侧往外鼓，+X 一侧往后鼓，同一高度两侧差 1～2 厘米）：抬领口之前先把脖子根部每个方向的半径往镜像方向的半径收一半（`step3a.even_neck_skin`）；放对称后皮肤露在领口外的部分由下一步切掉，缩在里面的由领边盖住。
   - 模板 T 恤的下摆拟合后前低后高：前面比原图低 2～3.5 厘米，背后高 4.5 厘米，烘焙时 T 恤和裤子互相印上对方的颜色。现在下摆一圈放到原图下摆的高度（正面取正面栏，背后取背面栏，两侧接起来），离裤子 4 毫米，周围 10 厘米的 T 恤跟着渐变（`level_hem`，`step3a.level_hem`）。
5. `step3b.py`、`smooth_step.py`：做头发，再去掉脸部变形里的高频残差。
   - R01 把头皮直接推到头发的轮廓上，不另做发壳。
   - R02 起头发单独一层（`items.py` 里 `hair='shell'`，见 `hair.py`）：头上在每个看得见它的视图里都落在头发里的三角形，复制成一层发壳，细分一次，只拟合发壳。头皮和脸保持拟合好的形状。沈墨两侧的头发盖到耳朵，把头皮推出去时连脸颊一起推出，耳前起了折痕，侧面贴图在折痕上又印出一张脸。
     - 发壳由整块三角形拼成，边缘是阶梯状的。拟合前先沿着头皮把边缘磨平（每个边缘顶点向边上相邻的两点靠拢，再放回头皮上；不含耳朵，免得边缘跳到耳朵上），里面几圈顶点跟着松弛（`hair.smooth_edge`）。
     - 发壳边缘离头皮不到 6 毫米的地方（太阳穴、刘海两角），在 1 厘米内渐薄到头皮上；其余边缘补一圈收边接回头皮。发壳离头皮太近、头皮会透出来的地方，把头皮往里收。
     - 正面和背面画的是同一个轮廓。沈墨的原图背面一侧比正面宽约 1.5 厘米，所以头发宽度只按正面拟合（`hair_back_w=0`）。
     - 拟合发壳前先把耳朵挪到原图侧面里的位置（`ears.py`）：模板的耳朵在平滑后的头上找出来，按原图耳朵的框前后、上下移动，周围几厘米的皮肤渐变跟随。
   - R03 照 R01 把头皮推到头发轮廓上，但跳过脸旁的碎发和脑后的马尾（`scalp_ignore`）；马尾单独建模，见下一步。耳朵也挪，在去掉高频残差之后（`smooth_step.py`）。
   - 一侧的耳朵在平滑后的头上可能和脸颊连成一块（R03 的模板：184 个顶点，另一侧 107 个）。两侧顶点数差得多时，多的一侧改用另一侧耳朵的镜像。
6. `step3c.py`：外套领和 polo 领单独建模，再调这一项的配件模块建配件（R01 是相机和背带，R02 是眼镜、斜挎包和背带）。
   - R01 是矮立领。R02 是翻领（`collar_shape`，`parts.fall_collar`）：从领口立起到翻折处的一圈贴着脖子，翻折后的一层盖住肩膀和胸口，前面开口；高度、外展和开口按原图三视图定。
   - 模板的胸像露在外套外面的部分，沿一条平滑的等值线切掉，跨线的三角形在边上切开（`neckcut.py`）。整块删三角形会留下锯齿，动起来从领口戳出来。
   - 领子里的脖子改用领子的蒙皮权重，并收在领子内侧 6 毫米，和领子一起动。
   - R03 是圆领（`collar='none'`），不做外套领和衬衫领，由 `acc_r03.py` 做：
     - 模板的脖子皮肤只到旧 T 恤的领口，背后比拟合后的领口高 3 厘米，中间是空的。先把脖子的边缘直着往下接到拟合后的领口里面 8 毫米（`extend_neck`）。
     - 再沿领口加一圈领边：从拟合后的领口贴着脖子到原图的领口线（`sheet_neckline`），领口抬高后只是一圈薄边。原图的领口线正面取正面栏，两侧和背后取侧面栏，背面栏的被马尾挡住。领边上沿离脖子 0.5 毫米（`CREW_GAP`）：离开 2 毫米时 -X 一侧露出一道暗缝，陷进皮肤里时上沿跟着皮肤的面片成了锯齿。
     - 马尾：在侧面栏按暗度、在背面栏按低饱和的暗色找出来，每一高度取侧面的前后范围和背面的左右范围，排成一串椭圆环；扎发处收窄，发梢收尖，贴着后颈和后背的地方往后推，至少离开 4 毫米。
     - 马尾的权重（`ponytail_weights`）：每一圈取同一高度上后脑、脖子和 T 恤后背在中线附近的平均权重，整圈一组，上下再平滑，扎发处跟头，贴着后背的一段跟胸部。整条跟头骨时，上身一摆下段就插进后背（跑步 1.8 厘米），低头时整条翘离后背。
     - 手表：沿用模板左腕上的手表网格和顶点色，按手臂拟合前后的相似变换跟着挪。
7. `step4.py`：用 xatlas 展开皮肤和衣服两张 2048 像素的贴图，再把正、背、侧、镜像侧和特写按朝向和可见性混合，投影烘焙。
   - 手用模板自己的贴图（`template_tex.py`），按原图里手的肤色调色。原图的手太小，投影出来是糊的。
   - 下巴下面的一圈脖子只取肤色像素。衣服不取原图里的肤色像素，免得原图搭在大腿上的手印到裤子上；polo 领例外，它包着脖子前面，要露出脖子的皮肤。
   - 头顶的头发用背面合成。被挡住、投影不到的地方沿表面扩散补色。
   - 单独一层的头发只取各视图里头发内部的颜色（离边缘几个像素以内的取最近的内部像素），不会混进背景的灰。
   - 耳朵（`side_ear` 的项）在正面、侧面和特写里只取肤色像素，免得耳后的头发印到耳朵上；背面照原图取，原图背面头发盖住了耳朵背面，从背后看耳朵也是头发的颜色。
   - 可见性按 3×3 个深度采样取平均；投影的边缘在 1.2 厘米内渐变到补色；UV 块的边缘先按最近的像素外扩 3 个像素，再整体补色。三处都是为了不留硬边：脖子上原来有一圈接缝。
   - polo 领放在皮肤贴图里，和脖子一样取特写，法线也沿用脖子的，所以和上面的皮肤接得上。
   - 部件可以只取各栏里的部分像素（`take`，由配件模块给出规则）：R03 的领边只取 T 恤的红色；T 恤照常不取肤色像素，但比约 5 个像素窄的肤色线条除外，那是插肩缝上的米色滚边。
     - 镜像的侧面可以另给规则（`take_mirror`）。R03 的 T 恤在那里不取滚边：右臂比侧面栏里的左臂靠后，镜像过去的滚边在右后背腋下印出一块米色斑。右侧的滚边由正面和背面给。
     - R03 的 T 恤不取原图里裤子的蓝色，裤子不取 T 恤的红色，交界处各让开几个像素（`shirt_pixels`、`trouser_pixels`）：下摆和原图仍差几毫米，交界处原来印出一道对方颜色的边。
   - R03 正面栏里脸旁碎发的框（`front_strands`），头部不取正面栏和特写，由侧面和镜像的侧面给：碎发和中间露出的背景原来在脸侧印成暗斑。
   - R03 的马尾单独一张 512 像素的贴图，只取各栏里马尾的像素。马尾在中线上，两侧看起来一样，也取镜像的侧面。
8. `acc_tex.py`：调配件模块做配件的贴图。R01 从特写里裁出相机正面、镜头和背带，做成相机和背带的小贴图。R02 的眼镜框取原图镜框的颜色；斜挎包在 `step4.py` 里单独展开一张贴图，背带取特写里拉直的一条。
9. `export_glb.py`：沿用模板的骨骼和动画，按新模型移动关节，重算逆绑定矩阵，写出 `<人物>_<项>.glb`（R01 是 `lin_r01.glb`）。
   - 材质名按游戏的接口取：`Skin` 是皮肤，开场按它找皮肤贴图；`high-poly` 是眼睛，死亡演出按它贴合眼睑；衣服叫 `<项>_casualsuit`（如 `R01_casualsuit`），带布纹法线贴图。配件的材质排在后面：R01 的相机和背带，R02 的眼镜、包和背带。
   - 眼睛是哑光的（粗糙度 1.0）。原图的眼神光已经烘在贴图里；眼球原来的粗糙度是 0.4，在侧光下又多出一道高光，特写里虹膜上成了一道灰白的条纹。
   - 写出切线。皮肤另带一张半尺寸的粗糙度贴图。放在皮肤贴图里的布料可以另定粗糙度（配件模块的 `SKIN_ATLAS_ROUGHNESS`）：R03 的领边按 T 恤的 0.92，原来按皮肤的 0.58，侧光下泛白。
   - R03 露出的手臂挪了位置，手肘、手和手指的关节按手臂的相似变换跟着挪。
   - R03 的手表沿用模板的 `CampusCloth` 材质，颜色在顶点色里；游戏按这个材质名打开顶点色（`game/presentation/world/render_materials.gd`），`capture_rebuild.gd` 拍对照图时也一样。
10. 给了 `--godot` 时：
    - `capture_rebuild.gd` 按原图各栏的位置和比例摆正交相机拍照，另拍三个透视视角；
    - 给了 `--pictures` 时，`compose.py` 再把原图和渲染并排拼成对照图。

在没有 GPU 的 Linux 容器里，从空目录跑完全程（不拍 Godot 对照图），R01、R02 各约 11 分钟，R03 约 12 分钟。以下摘要对应初次重建输出。交付时另加局部法线并写入独立目录。

- `lin_r01.glb`：SHA-256 `f204cb27ef267febf306b987424184554e7bc80703ad2be1603e3619b184b9e2`；
- `shen_r02.glb`：SHA-256 `2b675e3e04a9a06a67e4546ef41cff4982e4ff56ba74626d188c9cdedbb1f26d`；
- `qiao_r03.glb`：SHA-256 `a21267cbe904a1a13d03ff3843e235b734e3c005d139fed3cfa61d2cce0c5653`。

检查用的工具：

- `render_tex.py`：不经过 Godot，直接出一张不打光的正交预览，用来对照原图。
- `pose_check.gd`：把每段动画各取开头、中段和结尾三帧，从左前方拍全身；加 `close` 改拍头和领口的正面、四分之三和侧面，加 `hip` 改从左后方和左侧拍左胯（R02 的包挂在那里，左臂从旁边摆过），加 `back` 改从背后、左侧和左后方拍后颈（R03 的马尾），加 `wrist` 改从外侧和正面拍左腕（R03 的手表）。动起来才露出的接缝、缝隙和穿出靠它看。脚本不读项目资源，在任何含 `project.godot` 的目录下都能跑：
  `godot --path <目录> --script <绝对路径>/pose_check.gd -- <glb> <输出目录> [动作,动作|all] [close|hip|back|wrist]`
- `clearance.py`：按 GLB 自带的动画逐帧摆姿势（glTF 的线性混合蒙皮），量一个部件插进其他部件多深，以及这个部件的边被拉长、压短了多少。每段动画默认取 24 帧，部件上每个点找其他部件表面上最近的点，在表面背后就算插进去，按法线方向量深度。R03 用它量马尾和 T 恤、脖子：
  `python3 tools/remodel/approved/clearance.py qiao.glb R03Ponytail R03_casualsuit,Skin --below 1.5`
- `prop_check.gd`：把游戏挂在手骨上的手电、雨伞和手机（网格取自 `StudentAvatar._prop`，走路时的弯臂同 `_equipment`）挂上去，按站着持手电、走路持手电、打伞、拿手机四种情况，从正面和外侧拍手部近景。GLB 从任意路径读，旧模型不用换进 `assets/` 就能对照。要在游戏项目里跑：
  `godot --path . --script res://tools/remodel/approved/prop_check.gd -- <glb> <输出目录>`
- `tools/capture/capture_rebuilt_actor.gd`：在游戏里拍重建的人物。选人界面拍全身、四分之三、背面和近景，开场教室从斜前方和两侧拍座位上的坐姿（R02 的包挂在左胯，另一侧专看包和椅子），再拍教室门内持手电站着和走动。`godot --path . --script res://tools/capture/capture_rebuilt_actor.gd -- lin`，输出在 `build/previews/rebuilt/lin/`。

贴图直接取自审定原图的像素，原图的布光也一起烘了进去，没有去光照。原图只有一个侧面（人物面朝画面左侧），另一侧的贴图用它镜像。这三处与计划不同，用户已确认。

## 拓展模型交付

从仓库根目录构建。保留所有旧模型和头像。先准备 [A–Q 表面和物件](approved/surfaces/README.md)的法线，再重建各组。R01–R03 的 PDF 输入及模板见上文，其余各组按各自 README 读取构建用 PNG。

- [R04 许棠](approved/xu/README.md) · [R05 男](approved/boy/README.md) · [R05 女](approved/girl/README.md) · [R06 教师](approved/teacher/README.md)
- [X01–X09](approved/entities/README.md) · [V01–V08](approved/hands/README.md)
- `relief.py` 对 R01–R03 的皮肤、眉发及 R05 的衣物和鞋分别混入局部法线，检查位置、索引和 UV 保持一致。输入要用本次重建的原始输出。`seated.py` 由处理后的两份动态模型读取 `sit_loop`，每人生成一个共用静态表面。以下命令以各组的重建输出均已生成、Godot 4.7.2 在 PATH 中为前提。

R01–R06 的模型在进入游戏前共用一次多视角校色流程。先用 `groom.py` 调整前三名角色的耳颌过渡和沿头皮生长的发束，再拍摄七人的四个视角。每轮都从原始模型出发，将原图与前一轮实渲之间的颜色偏差投回可见三角面，沿相邻网格平滑，烘入一份共用的基础色图集。五轮后用 X09 两排的校服再校正一次男同学。校色时排除不可见表面和不稳定的轮廓边缘。验收时保留全部像素。

Godot 4.7.2 导入时保留 GLB 材质的 `extras`。把 `KHR_materials_specular` 的系数另存为 `wdfz_specular_factor`，游戏和复拍脚本都通过 `RenderMaterials.apply_character_palette` 设置反光值。没有此标记的原材质沿用旧值。下列 Bash 命令需要可用的图形显示、编译器和已构建的各组输入。原始 PNG 包须含校验清单。

```bash
set -e
REF=/path/to/wdfz-建模参考原图
work="$(mktemp -d)"
python3 -m pip install meshoptimizer==0.2.30a0
src=tools/remodel/approved
out=assets/characters/approved
raw="$work/raw"
mkdir -p "$raw" "$out"
for pair in lin:r01 shen:r02 qiao:r03; do
  name=${pair%:*}
  item=${pair#*:}
  python3 "$src/relief.py" "build/approved/$item/${name}_$item.glb" "$work/$name.glb"
done
python3 -m pip install python-fcl==0.7.0.11
python3 "$src/shen_collar.py" "$work/shen.glb" "$work/shen.glb" --verify
python3 "$src/groom.py" "$work" "$raw"
cp build/approved/r04/xu_r04.glb "$raw/xu.glb"
cp build/approved/teacher/teacher_r06.glb "$raw/teacher.glb"
for who in boy girl; do
  python3 "$src/relief.py" "build/approved/$who/class_${who}_r05.glb" "$raw/class_$who.glb"
done
python3 "$src/capture_people.py" "$work/input" --models "$raw"
feedback=()
for step in 1 2 3 4 5; do
  python3 "$src/balance_people.py" "$REF" "$raw" "$work/input" "$out" "${feedback[@]}"
  python3 "$src/capture_people.py" "$work/$step" --models "$out"
  feedback+=(--feedback "$work/$step")
done
WDFZ_NATIVE_CELLS=1 python3 "$src/entities/capture.py" "$work/X" class_boy
python3 "$src/balance_people.py" "$REF" "$raw" "$work/input" "$out" class_boy "${feedback[@]}" --lineup "$work/X/shots/class_boy-base.png"
# 用上步完成校色的模型作为输入。已精修的文件不可重复执行 shape。
actors=(lin shen qiao xu class_boy teacher)
mkdir -p "$work/sculpt"
python3 "$src/finish_people.py" shape "$out" "$work/sculpt" "${actors[@]}"
python3 "$src/capture_people.py" "$work/shape_views" "${actors[@]}" --models "$work/sculpt"
python3 "$src/finish_people.py" bake "$work/sculpt" "$out" "${actors[@]}" --frames "$work/shape_views" --originals "$REF"
PYTHONPATH="$src" python3 -c 'import sys, pathlib, shen_collar as c; c.verify_clearance(pathlib.Path(sys.argv[1]))' "$out/shen.glb"
python3 "$src/seated.py" "$out/class_boy.glb" "$out/class_girl.glb" "$out/classmates.glb"
godot --headless --path . --import
godot --headless --path . --script res://tools/remodel/approved/check_delivery.gd
```

若只重现最后一轮，先从 `3eb6804` 提取 `assets/characters/approved/` 中的模型到临时输出目录，设置上面的 `src`、`REF`、`work` 和 `out`，从 `actors=(...)` 开始。`finish_mesh.py` 在绑定姿势下变形并按局部雅可比矩阵的逆转置更新法线。`finish_people.py` 只处理所列六人，用变形后的 Godot 复拍结果校正同一人物的共用图集。女同学保持原样。共用坐姿由两份动态模型生成。要在主工程验证，请使用工程内的拓展目录作为 `out`。

需要图形设备的复拍命令如下。头像命令会写入拓展目录，追加 `--xu-only` 可单独更新许棠。教室命令将帧写到 `build/previews/approved/`。

```sh
godot --path . --script res://tools/capture/capture_student_portraits.gd -- --approved
godot --path . --script res://tools/capture/capture_approved_classroom.gd
```

核对缺件时在一次性工程副本中暂存 `assets/characters/approved/lin.glb` 及其 `.import` 到工程外，运行 `godot --headless --path . --script res://tools/remodel/approved/check_delivery.gd -- --missing-lin`，检查低档模型和头像回退。恢复两个文件并重新导入，再执行完整的交付检查。

### 对照原始 PNG 复核

在工程根目录运行。`REF` 是含 `原图校验.sha256` 及四个分组目录的原图包。`FRAMES` 使用绝对路径，检测时要求 Godot 4.7.2、有图形显示服务和读写目录权限。先按上节完成导入。

```bash
src=tools/remodel/approved
REF=/path/to/wdfz-建模参考原图
FRAMES="$(mktemp -d)"
export WDFZ_NATIVE_CELLS=1
python3 "$src/capture_people.py" "$FRAMES/R"
python3 "$src/entities/capture.py" "$FRAMES/X"
godot --path . --windowed --rendering-method forward_plus --script "res://$src/hands/studio.gd" -- "$FRAMES/V"
godot --path . --windowed --rendering-method forward_plus --script res://tools/capture/capture_reference_finishes.gd -- "$FRAMES/AQ"
godot --path . --windowed --rendering-method forward_plus --script "res://$src/surfaces/objects_preview.gd" -- "$FRAMES/AQ"
unset WDFZ_NATIVE_CELLS
python3 "$src/pixel_review.py" "$REF" "$FRAMES" "$FRAMES/review.csv"
```

`reference_views.json` 固定人物机位，包括各自的原图分栏尺寸。`entities/cells.py` 记录实体原图区域。X09 把身高对照分为两个三人组，各按自己的窗口核对。画面机位在对比之前设定。`WDFZ_NATIVE_CELLS` 只改变拍摄脚本的输出画幅和取景。复拍要求输出尺寸与原图窗口一致，摄像机、渲染驱动、光照及背景对结果均有影响。

`pixel_review.py` 读取原始 PNG 和未压缩为 JPEG 的 Godot 帧。原图窗口左上角计入，右下边界不计入。脚本逐个比较 RGB 通道，不重采样、不遮罩、不调色。任一视角存在差异，写入 CSV 后退出码为 1。结构、文件哈希或尺寸不匹配时抛出错误。独立的 [PR 66 数据表](../../pictures/审定原图逐项重建模/原图像素复核.csv) 包含每个窗口的精确范围、RGB 哈希和差异统计。

CSV 的 `different_r/g/b` 分列三个通道的不同像素数，`max_r/g/b` 为各通道最大绝对误差，`sum_absolute_rgb` 为绝对误差总和。总和除以三倍像素数即平均误差。逐像素零色差要求所有窗口的总和都等于零。X09 另用以下命令复核两排独立取景，结果与固定机位分开报告。

```bash
python3 "$src/pixel_review.py" "$REF" "$FRAMES" "$FRAMES/rows.csv" --row-check
```

单独检验导入是否稳定时，执行两次下列命令，使用不同输出目录。`inspect_imports.gd` 拆开同坐标的姿势和物件库，并在拍摄时冻结 Godot 由 `_vehicle` 后缀生成的物理节点。游戏内物理行为不受影响。

```bash
for run in first second; do
  godot --path . --windowed --rendering-method gl_compatibility --script "res://$src/inspect_imports.gd" -- "$FRAMES/$run"
done
diff -qr "$FRAMES/first" "$FRAMES/second"
```

两次导入复拍一致只能表明同环境下结果可重复，逐像素验收仍以原图为准。

### 全库 GLB 检查

`catalogue.gd` 接收两条绝对路径，分别指向每行一个相对 GLB 路径的清单和输出 CSV。主工程已导入后，在根目录执行以下命令。已停用的最高档另用临时工程检查，避免更改主工程的 `.gdignore`。

```bash
tmp="$(mktemp -d)"
git ls-files 'assets/*.glb' | grep -v '^assets/campus_q4/' > "$tmp/live.txt"
godot --headless --path . --script res://tools/remodel/approved/catalogue.gd -- "$tmp/live.txt" "$tmp/live.csv"
q="$tmp/archive"
mkdir -p "$q/assets/campus_q4/scenes" "$q/assets/campus_q4/textures"
cp assets/campus_q4/scenes/*.glb "$q/assets/campus_q4/scenes/"
cp assets/campus_q4/textures/*.png "$q/assets/campus_q4/textures/"
cp tools/remodel/approved/catalogue.gd "$q/"
printf 'config_version=5\n[application]\nconfig/name="Isolated archive"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n' > "$q/project.godot"
git ls-files 'assets/campus_q4/*.glb' > "$tmp/archive.txt"
godot --headless --path "$q" --import
godot --headless --path "$q" --script res://catalogue.gd -- "$tmp/archive.txt" "$tmp/archive.csv"
```

## v0.8.3 斜视修整与复核

使用 #90 合入后的原始资源作输入。从项目根目录运行。需要 Blender 4.3、C 编译器和含 NumPy、SciPy、Pillow、OpenCV 的 Python 环境。Blender 的 Python 也需要能导入 SciPy。不要用已处理的文件再次叠加位移。

```bash
src="$(mktemp -d)"
git archive 6883519 assets/characters/approved assets/campus/{figures,hands,props,architecture,anomalies/falling,fx} | tar -x -C "$src"
python tools/remodel/approved/rotation_fit.py "$src" .
python tools/remodel/approved/rotation_parts.py "$src" .
python tools/remodel/approved/check_rotations.py "$src" .
godot --headless --path . --import
godot --headless --path . --script res://tools/remodel/approved/check_delivery.gd
# 以下两条需要图形环境
godot --path . --script res://tools/remodel/approved/inspect_angles.gd -- "$src/faces"
godot --path . --script res://tools/remodel/approved/inspect_imports.gd -- "$src/views" --rotations
```

- 站姿依每人测量的眼高、鼻梁、耳根和颧弓位置调整。Blender 在颞部、颊部与下颌限制平滑位移，保留眼睑、发际、耳轮及 UV 边界。坐姿同学从原坐姿骨架传递位移。手部固定腕口和抓握点。实体保留原有的非人比例。
- 以实际选取的资源为准。低、标准、精细和高共用新版人物。普通道具和拓展道具分别修整，不将高档资源拷到低档。平面按键板保留原形。建筑构件只处理曲面法线，保留场景、碰撞与接口。
- 对每个文件分别比较体积、顶点和索引、材质表、内嵌纹理尺寸、动画、骨架、UV 与各三角面方向。投影宽度只用来发现大范围塌缩。检查局部凹陷时再看双侧 15°、30°、45°、60°、75° 和正侧面。脸部正交图还包括背面。转面条自 −90° 起，每 15° 一格，共 24 格。

## v0.8.3 之后的角色近景精修

用上面的 Python 建模环境、C 编译器、Blender 4.3（含 NumPy、SciPy）和 Godot 4.7.2。角色动作的三角面测距还需在建模环境中安装 `python-fcl==0.7.0.11`。命令在完整仓库根目录运行。输出会覆盖工作树中的对应 GLB，请保留源目录。每次从相同的发行版生成，脚本校验输入哈希，防止反复叠加形变。历史文件只用于离线查找耳轮等部位的拓扑对应点，不进入游戏。

```bash
src=$(mktemp -d)
mkdir -p "$src/guides"
git archive c91f44e30269bebfa2bf694db50df43236997eee assets/characters/approved \
    assets/campus/{figures,hands,props,architecture,anomalies/falling,fx} | tar -x -C "$src"
for id in lin shen qiao xu class_girl teacher; do
    git show "beea4205258baaf1241b3acf7c4378975cea4b80:assets/characters/$id.glb" > "$src/guides/$id.glb"
done
python3 tools/remodel/approved/sculpt_cast.py "$src" "$src/guides" .
python3 tools/remodel/approved/sculpt_pupils.py "$src" . --only class_boy class_girl
python3 tools/remodel/approved/sculpt_seated.py "$src" .
python3 tools/remodel/approved/sculpt_teacher.py "$src" .
python3 tools/remodel/approved/check_sculpt.py "$src" . --frames 41
godot --headless --editor --path . --import
godot --headless --path . --script res://tools/remodel/approved/check_delivery.gd
godot --path . --script res://tools/remodel/approved/inspect_angles.gd -- "$src/portraits"
```

- `portrait/` 在毫米坐标中处理侧脸，Blender 在焊接后的表面做局部约束平滑与遮蔽采样，随后恢复原 UV 接缝。皮肤与衣料的明暗沿模型表面重算。游戏不加载离线工具。
- 林澈的白衬衣两片领子和相机带需要随动作改变受力。检查程序以原骨架独立重算并限定这两处允许变化的权重，再用原有 `check_rotations.compare` 逐文件检查拓扑、文件体积及其余数据。旧版 `check_rotations.py` 单独运行只适用于原转面阶段。
- 每段动作按归一化时间均匀采样，计算相机局部坐标中两端的最近距离及外露带子到校服表面的有向距离。末端 9 排收入翻领，不计入外露部分。测距和边长变化用于发现可疑帧，仍须在 Godot 中看斜侧、低头、坐姿和转身的效果。

- 沈墨的颈部、眼镜、衣领、斜挎包、鬓角和发束均在现有网格上精修。衬衫上沿贴合颈部切面，下沿逐点跟随外套领圈。眼镜保持刚性。包体和背带两端共享腰、胸两处的受力比例，背带其余部分沿肩、背和侧腰渐变。衬衫、外套领圈、包身与背带重新计算原有权重通道，关节编号与动画数据不变。
- R02 的原始跨肩带在第 77 至 80 排两边互换，造成 8 个三角面反折。检查器先核对方向变化只能发生在第 153 至 160 号面，再对临时基线交换这四排的两端坐标，复用原三角面检查。以上编号从 0 开始。贴图分辨率、材质表、UV、索引和每份 GLB 的字节上限沿用发行版。
- `check_sculpt.py` 逐姿态测量镜框和头发、领口和颈部、带子和外套、包与手及衣裤等 16 组表面的最近距离。埋进包盖的两端单独检查固定位置和绑定，检查包体与背带净距时只量两端之外的部分。同时检查相邻带面的夹角和形变后的边长及带宽。有限的采样只代表被测动作和部位。

### 乔禾的领口、马尾与动作

- `portrait/crew.py` 将原有 64 × 5 针织领边接到颈口的 82 点和衣身的 40 点。两条折线各自对齐，接边使用相同的胸颈权重。马尾从原有 310 条发片中分出 54 条，按发圈到发梢的截面绑定。发根六圈跟随头部，之后在 36 个截面间逐渐过渡至颈、胸，避免玩家抬头时发梢折回发根。衣裤滚边、手表、鞋底、鞋带和鞋眼都在原模型与原尺寸图集中制作。
- 手表原有的两个实心端盖横穿手腕。保留表带侧面，将两端的 52 个面用在表底和倒角上。`watch.py` 重排第 56 至 299 号面，共用 341 个顶点和 392 个三角面。其余部位保留原索引。检查器单独重建手表，所有属性必须逐项相同。
- 乔禾保留原来的 23 个关节、26 段动作、每个通道的时刻与帧数。仅调整手指弯曲轴、部分动作的上臂、侧移和转身时的大腿、跑步时的踝关节，共 88 条局部旋转曲线。没有改动位移曲线或玩家移动参数。
- `check_sculpt.py` 从发行版独立重算上述曲线、手表、衣裤、发梢和皮肤的绑定。逐姿态检查 16 组表面距离及各发束根部的埋入深度，另用 Blender 排查头部、领边、马尾主体、上衣、长裤、双臂、鞋子和袜子内部的非邻接自交。发片沿主发束交叠、领口共边等设计接触不计为穿插。检查数据来自离散样本，不能覆盖所有混合动作。
- 右侧移动画在 38% 至 39.5% 时可能漏检指尖接触。即便其他动作只采 41 点，`check_sculpt.py` 也会单独采 201 点复核这段。另可运行下列命令验证过渡。先重新导入，确保导入结果来自本次构建的 GLB。

```sh
godot --headless --editor --path . --import
python3 tools/remodel/approved/check_blends.py . qiao
```

- 追加 `--take clips` 仅对 26 段源动作逐段采样 201 点。`--take transitions` 通过游戏的 `StudentAvatar.advance` 计算 130 毫秒切换、移动或坐下时的上身动作以及抬低头、左右转头，合计 7,345 个姿势。两种检查都在 Blender 中测 19 组部位。`--take fine` 以 4 或 8 毫秒间隔重查 4,706 个姿势中手臂与衣裤、手表与裤腿、裤腿自身四组的交叠。后两组计数包含半周期待机的对照姿态。无参数时依次执行三组。游戏脚本、HUD、动作播放速度和运行时开销不因这些离线检查而改变。

### 许棠的短发、服装与持物

1. 按上方命令准备发行版原件和四人的参考网格。只重建许棠时运行 `python3 tools/remodel/approved/sculpt_cast.py "$src" "$src/guides" . --only xu`。输入和输出必须分开。
2. `portrait/xu*.py` 在原网格中调整鼻唇、下颌、眼睑、耳边发梢和后脑曲面。修正发际线原先挤在同一像素的 UV，重排耳罩和头带的 UV。使用原图集重绘发丝、V 领、针织纹和裙褶，去掉肩上的耳机残影和裙子上的手掌轮廓。颈部与领口的 97 点和 64 点边界贴合同一条折线。
3. 在原有 59 个关节上重分配袖口、拇指、裙片、鞋袜等区域的权重。坐下和站起时调整已有的髋、膝、裙片和手臂关键帧。打字时双手轮流下落。保留原片段的采样时间、索引、表面数和三角面数。用 `portrait/check_xu.py` 从原件重算允许变化的通道，检查发根、睫毛、颈缝、各区域最小距离，并把课桌和蓝椅放到 0.96 倍角色的坐标系内检查四段动作。
4. `StudentAvatar` 使用游戏实际导入的动画轨道处理过渡、坐姿上半身交互和转头。许棠的手电、伞和手机按道具档位和左右手定握点。检查前重新导入，避免用旧缓存看新模型。

```sh
godot --headless --editor --path . --import
godot --headless --path . --script res://tools/remodel/approved/check_grips.gd
python3 tools/remodel/approved/check_blends.py . xu --take transitions
godot --path . --script res://tools/remodel/approved/prop_check.gd -- \
    assets/characters/approved/xu.glb "$src/xu-props" 2
```

- `check_grips.gd` 在同一名角色上切换 2、0、3、1 档，检查持物显示、握持手、道具版本、手电方向、手机正反和上下、伞杆方向及坐姿道具相对桌面的包围盒。该检查不代表任意动作中都没有穿插。
- `check_blends.py` 的许棠分支测 23 组表面，包含手与袖口、两手互碰、裙褶自交、发梢到耳机、鞋与裤袜等。缝入针织背心的袖山和共边的领口不计为两个独立的表面。持物复拍最后一项为画质档位，后面可加角色 ID 来检查临时文件名的 GLB。图中手部使用和联机相同的挂点及关节控制。

### 低档持物模型

`StudentAvatar` 的第三人称远端手电、雨伞和手机使用三个共享的单表面 ArrayMesh。模型原点与握点分开，换档可沿用同一条手电中轴和伞杆中轴。手机按机身厚度与姿态分别校准。手电筒头、伞片、八根细撑杆与弯柄在建模阶段完成，不在每帧生成网格。只有伞布与细撑杆所在的表面需双面显示。顶点颜色来自离线配色，不加载新贴图。

| 物件 | 顶点，旧 → 新 | 三角面，旧 → 新 | 表面，旧 → 新 |
| --- | ---: | ---: | ---: |
| 手电 | 106 → 92 | 144 → 140 | 1 → 1 |
| 雨伞 | 165 → 154 | 240 → 238 | 2 → 1 |
| 手机 | 24 → 24 | 12 → 12 | 1 → 1 |

从项目根目录执行。Blender 4.3.2 在建网时检查面方向、退化面及几何预算。Godot 4.7.2 把网格保存为原生资源，第三步与提交的三件资产逐字节比较。

```sh
work=$(mktemp -d)
blender --background --factory-startup --python-exit-code 1 \
    --python tools/remodel/approved/compact_gear.py -- "$work/shapes"
godot --headless --path . --script res://tools/remodel/approved/pack_gear.gd \
    -- "$work/shapes" "$work/compact"
for item in phone torch umbrella; do
    cmp "$work/compact/$item.tres" "assets/campus/hands/compact/$item.tres"
done
godot --headless --path . --script res://tools/remodel/approved/check_grips.gd
```

### 三人坐姿与持物

林澈、沈墨、乔禾共用上面的角色生成入口。只重做这三人时，可在
`sculpt_cast.py` 命令末尾加 `--only lin shen qiao`。生成后重新导入再取样。

```bash
godot --headless --editor --path . --import
godot --headless --path . --script res://tools/remodel/approved/check_grips.gd
for who in lin shen qiao; do
    for sweep in transitions starts; do
        python3 tools/remodel/approved/check_blends.py . "$who" --take "$sweep"
    done
done
```

- `grasp.py` 与 `cuffs.py` 共同调整拇指、掌根、指节与屈肘处的受力。乔禾的短袖露出前臂，左右臂单独校准，避开腕表和衣摆。`handtone.py` 在成形后用 Blender 对每个手部顶点作 96 次近距离遮蔽采样。使用原有皮肤图集，编码后检查其他有效区域的像素与本次手部修改前一致。
- `seat.py`、`stride.py` 与 `posture.py` 直接调整原有关键帧。相机带两端跟随各自下面的布料，挎包放入椅背与身体之间。四名角色的握点随持物和左右手切换。联机人物在课桌前失去行动能力时保留坐姿，收起道具。已在座位上倒下的角色进入其他人视野时也用该姿态。
- `check_posture.py` 从原件重建手臂、关节、动作和衣物折缝。两件校服的袖窿、两条裤子的裆缝原本有反折，限定原区域和面数，逐点复算折缝，并检查修整后的朝向与面积。其余表面继续用原始朝向检查。
- `transitions` 每人从导入模型记录 7,345 个姿态，检查手、衣裤、鞋袜及个人配件等。单独运行 `starts` 可在起跑和下蹲之间取 30 个起始相位、6 种速度和双向各 15 帧，另有 1 帧静止校验。低速动作在两次普通采样之间也可能发生手膝接触。
- 坐姿对照图位于 [审查证据](../../review/evidence/portrait-1216/)。每张图上排为本轮修改前，下排为导入成品。文件名以 `-sit` 结尾的图从侧面看手脚和桌椅，以 `-both` 结尾的图从斜前方看双手和持物。复拍使用校园课桌与蓝椅网格和中性照明。有限采样不覆盖每种装备、视角与联机时序。

### 同班男生

使用前面准备的 v0.8.3 原件。单独重做男生时可运行以下命令。检查命令同时验证已导出的主角，需保留其原件与参考网格。

```bash
python3 tools/remodel/approved/sculpt_pupils.py "$src" . --only class_boy
python3 tools/remodel/approved/check_sculpt.py "$src" . --frames 19
godot --headless --editor --path . --import
godot --headless --path . --script res://tools/remodel/approved/check_delivery.gd
```

- `pupils/` 在 Blender 中逐个处理头面、两只眼、十四颗牙、头发和衣物。重新展开原先压扁的耳尖，在眼睑后调整球面及虹膜朝向。368 束短发逐束校正根部、弯曲方向和尖端。校服肩部拼片和两道袖线沿原网格重新绘入 2048 图集。在整套校服的原接缝与原 UV 上调整衣领、拉链、裤腿和鞋口。
- `pupils/verify.py` 从原件重算允许改动的坐标、法线、关节权重与关键帧，复核原始索引、UV、三角面面积和局部朝向。发束的棱角按各自中心线核对。额外检查 26 段动作中 16 组表面的最小距离，坐下、坐稳、起身和打字各至少取 33 帧，逐帧检查手、校服、裤子和鞋与课桌椅的接触。有限采样无法覆盖所有过渡与视角。
- [对照图](../../review/evidence/portrait-1216/) 中 `class_boy.jpg` 为双侧每隔 15° 及背面，`class_boy-idle.jpg` 为待机五视图，`class_boy-motion.jpg` 依次为跑步、落座、坐稳和搜索。上排为发行版，下排为本次结果。多人共用的静态坐姿另行检查。

### 同班女生

准备好本节开头的原件及 `$src/guides/class_girl.glb` 后，可只重建女生。以下测距覆盖原骨架的全部 26 段片段。另用 Godot 复拍，检查模型近景和完整动作。

```bash
python3 tools/remodel/approved/sculpt_pupils.py "$src" . --only class_girl
python3 tools/remodel/approved/girl/braid_check.py assets/characters/approved/class_girl.glb --frames 9
python3 tools/remodel/approved/check_sculpt.py "$src" . --frames 21
godot --headless --editor --path . --import
godot --headless --path . --script res://tools/remodel/approved/check_delivery.gd
```

- `pupils/schoolgirl.py` 用旧网格的对应点找回耳廓、颧颊和嘴角的深度。Blender 在焊接的表面上处理侧脸、眼睑、上下唇与 13 颗牙齿。头部与领口缝合处保留各自的纹理边界，共用位置和骨骼权重。局部柔化鼻翼和耳轮的反光后，复查法线和面朝向。
- `combing.py`、`temple.py` 处理 112 段发际线、128 束主发和 84 束碎发。长辫从后脑绕过左肩，采用原图正面和特写中靠胸前的走向。背面参考中的垂直长辫与此走向有差异。由三股编发、发绳与尾部共同跟随原动画。
- 重做校服肩片、滚边、内衫、袖口破损和拉链。只给牙列、发底与主发、破袖重排 UV，在破袖处校正 32 个三角面的绕序。校验程序从发行版重算网格、纹理坐标与动画，检查面数、文件大小及 32 组部位的间距。坐下、坐稳、起身和打字另与课桌椅对照，检查原尺寸的动态人物。成排同学的独立简化模型另计。
- [对照图](../../review/evidence/portrait-1216/) 中 `class_girl.jpg` 为两侧转面和背面，`class_girl-idle.jpg` 为全身五视图，`class_girl-motion.jpg` 为跑步、落座、坐稳和搜索。上排为 v0.8.3，下排为本轮。有限采样不能排除任意动画混合、设备和帧率下的穿插。

### 教室简化坐姿

`classmates.glb` 是四个可选模型档位共用的静态资源。先按上方两节生成同班男、女生，再用这两份动态模型和 `$src` 里的 v0.8.3 静态原件重做教室坐姿。使用 Blender 4.3.2、Python 3.12、meshoptimizer 0.2.30a0 和上述人物构建依赖。请从仓库根目录运行。

```bash
srcdir=tools/remodel/approved
python3 "$srcdir/sculpt_seated.py" "$src" .
python3 "$srcdir/sculpt_seated.py" "$src" . --check
blender -b --factory-startup --python-exit-code 1 --python "$srcdir/pupils/row_desks.py"
godot --headless --editor --path . --import
godot --headless --path . --script res://tools/remodel/approved/check_delivery.gd
godot --path . --script res://tools/capture/capture_approved_classroom.gd -- --seats-only
```

- 以 `sit_loop` 为起点，按前臂和上臂原长解算肘部。根据课桌上笔记本和立书的位置调整手腕，固定袖口，分别放松十根手指。学生锚点比椅心靠后 20 毫米，差额已计入网格。座位只在水平面保留六种宽度变化，避免不同身高使鞋底、坐骨和手指偏离接触面。
- 在坐姿中简化网格，保留眼睑和唇部轮廓、发束弧线、袖口内衬和拉链，单独裁剪男生的罗纹领口和双层翻领。男、女生各用一个不透明表面及一张 2048 × 1024 图集。生成器分别限制顶点、三角面、JPEG 字节数和文件总长。按 15° 步进检查水平投影。校验模式重新生成整个文件再逐字节核对。
- Blender 复查简化后的折面、指定部件穿插、缝合的袖口和领围，并把两种坐姿按六种体型分别与桌椅网格相交测试。发根、麻花辫互绕及拉链连接等预期接合不当作穿插。另在五份场景资源目录读取教学楼一至五楼的桌上摆件，包括重复摆放的杯子、立书和烘入房间的笔纸。21 组有摆件的场景 × 两人 × 六种体型，合计 252 组。范围不含玩家后来丢弃的物品。
- [教室实拍](../../review/evidence/portrait-1216/classmates-room.jpg) · [男同学](../../review/evidence/portrait-1216/classmates-boy.jpg) · [女同学](../../review/evidence/portrait-1216/classmates-girl.jpg)。每图上排为 v0.8.3，下排为本轮。教室实拍左列看正面、右列看桌边。转面图在统一光照下依次为 −90° 到 +90°、135°、180°、−135°。

### 现实教师

R06 使用原始发行文件 `c91f44e`、`beea420` 的对应点和本仓库的 `content/fonts/campus-sc.res`。按上方近景精修步骤准备 `$src`，包括 `$src/guides/teacher.glb`。在完整项目根目录单独制作或检查教师时运行以下命令。检查会逐字节复建 GLB，请使用相同版本的 Blender 4.3.2、Godot 4.7.2 及 Python 依赖。

```bash
python3 tools/remodel/approved/sculpt_teacher.py "$src" .
python3 tools/remodel/approved/sculpt_teacher.py "$src" . --check --frames 49
godot --headless --editor --path . --import
godot --headless --path . --script res://tools/remodel/approved/check_delivery.gd
godot --path . --script res://tools/remodel/approved/inspect_angles.gd -- "$src/portraits"
```

- `faculty/` 依耳根和颧弓调整面部，贴合眼睑、镜框与鼻托。701 束头发保留根部嵌入，发梢避开皮肤和底层头发。领口 40 个连接点在头和衣服上使用一致的骨骼权重。保留 23 个关节和两段动画的采样、时序及逆绑定矩阵。
- 西装前片重排在现有图集里，去除重复顶点。皮肤、眼睛、衣服、鞋和书共用原来的 7 个表面和 6 张贴图。逐表面检查顶点和三角面数，逐张核对贴图尺寸、通道和文件体积。检查投影宽度时隐藏读本。
- `faculty/motion.py` 在 Blender 中按实际导出权重测试两段动作。检查领口、袖口、双手、裤腿、镜架、头发和书的指定表面组合。按书封下表面的三角形计算左右拇指、食指和中指的支撑间隙。手掌和书本只在朗读动作中检测，其他动作隐藏读本。有限次采样无法保证任何插值、镜头或硬件上都没有穿插。
- 游戏从动画开始信号同步读本和视线。眼睛材质在每位教师上单独设置偏移，共享原有图集。开场直接定位、入树前的课堂姿态和讲话后的恢复均由 `check_delivery.gd` 检查。书页文字使用现有中文字库离线排版，《雨过长廊》是为该道具撰写的短文。

[正侧与背面](../../review/evidence/portrait-1216/teacher.jpg) · [站姿](../../review/evidence/portrait-1216/teacher-suit.jpg) · [课堂动作](../../review/evidence/portrait-1216/teacher-reader.jpg)

### 巡察者

本轮 X01 使用 v0.8.3 已发布的独立实体。用 Blender 4.3.2、Godot 4.7.2 和上方近景精修的 Python 依赖。要核查工作树已有文件，可略过第二段的第一条命令。

```bash
src=$(mktemp -d)
git archive c91f44e30269bebfa2bf694db50df43236997eee assets/campus/figures/otherworld/approved/patroller.glb | tar -x -C "$src"
```

```bash
python3 tools/remodel/approved/sculpt_patroller.py "$src" .
godot --headless --editor --path . --import
python3 tools/remodel/approved/sculpt_patroller.py "$src" . --check --frames 65 --godot
```

- `wraith/` 按原画中的正面、侧面、背面和斜侧近景重塑了眉弓、眼睑、颧骨、耳廓和口腔。四层纱布和两条撕开的布带避让皮肤，破口可以看到唇缘和十二颗牙。发束末端及脸颊裂纹留出导入压缩余量。
- 衣摆内外分层，翻领、后摆、袖口和破边按各自的骨骼权重摆动。双手分出五指与指甲。每只皮鞋使用 27 个横截面、七段鞋带。保留原来的 23 个关节和动画时序，调整头部挂点及其逆绑定矩阵、站姿和步幅。每个表面的顶点、面数和每张内嵌图片均受原版上限约束。
- 急停时膝盖沿圆弧伸直，髋部高度按直线插值，原本会压低脚底。建模时从鞋底选出 26 个支撑点，存到 `Figure` 节点。巡察动作切换时，`patrol_footing.gd` 用双脚骨骼变换求最低点，只补偿模型子节点高度。脚部落稳后停止计算。位置同步、碰撞、巡察判断和层级选择保持原状。
- `--check` 逐字节复建文件，检查网格预算、蒙皮权重、拼缝、投影宽度和步态。Blender 检查三角形是否相交或翻折，转头覆盖巡逻、追逐、搜索、点名贴近和侧倾。`--godot` 另取引擎实际导入的 16 个表面与骨骼变换重做检查。每段动画至少取 257 次脚底高度，另按 12、15、24、30、45、60、90、120 Hz 和四种速度模拟反复起停，取 4,752 个姿态核对最低点。采样数不能代表运行帧率。上述检查不覆盖全部剧情、设备与插值组合。

[头部 16 个角度](../../review/evidence/portrait-1216/patroller.jpg) · [全身](../../review/evidence/portrait-1216/patroller-coat.jpg) · [近景](../../review/evidence/portrait-1216/patroller-close.jpg) · [步态](../../review/evidence/portrait-1216/patroller-walk.jpg)

### 车库黑影

X02 与巡察者共用离线装配和动作检查工具。源文件用 v0.8.3 的 `roam.glb`。沿用上面的 Python 环境、Blender 4.3.2 和 Godot 4.7.2。核对现有交付文件时跳过生成命令，保留导入与检查。

```bash
src=$(mktemp -d)
git archive c91f44e30269bebfa2bf694db50df43236997eee assets/campus/figures/otherworld/approved/roam.glb | tar -x -C "$src"
python3 tools/remodel/approved/sculpt_garage_shadow.py "$src" .
godot --headless --editor --path . --import
python3 tools/remodel/approved/sculpt_garage_shadow.py "$src" . --check --frames 65 --godot
```

- `hollow/` 按 X02 正面、侧面、背面和歪头近景调整眼眶、耳廓、鼻翼、颧颊和嘴角。沿原骨架安装 16 颗牙、裂缝边缘、下巴水滴和 410 束头发。眼睛和牙齿分用原图集的不同区域。切换黑脸和白脸时，白色沿下颌渐隐。难度、SAN、白脸停留时间和减少闪烁的开关照旧。
- 风衣包括卷起的内领、肩袢、袖袢、斜袋和十颗独立扣子。左侧裂口有内衬、翻边和随衣摆移动的断线。衣袖、衣身袖窿共用边界权重。手、脸两份网格的材质名称相同，取图时按材质索引区分。
- `--check` 从源文件重新生成并逐字节对照，核查每个表面和嵌入图片的预算、蒙皮接缝、法线、投影宽度及鞋底位置。Blender 逐姿势检查三角形相交和翻面。转头覆盖车库、贴脸、门口来客等姿势。`--godot` 另读实际导入的 12 个表面、23 个关节和牙齿的单独挂点，检查静立和追车前倾 5°、10°、15°。两段动画各取至少 257 次鞋底高度。动作与灯光均有采样范围，不能代替各端实机验证。

[头部 16 个角度](../../review/evidence/portrait-1216/roam.jpg) · [风衣与站姿](../../review/evidence/portrait-1216/roam-coat.jpg) · [近景](../../review/evidence/portrait-1216/roam-close.jpg) · [黑白切换](../../review/evidence/portrait-1216/roam-phase.jpg)

### 走廊黑影

X03 的参考图为《走廊黑影》。`blank/` 用毫米建模，输出沿用原 GLB 的十个表面、九张内嵌图像和两条动画。使用上文安装的 Blender 4.3.2、Godot 4.7.2 与 Python 环境。只复核现有文件时跳过生成命令。

```bash
src=$(mktemp -d)
git archive c91f44e30269bebfa2bf694db50df43236997eee assets/campus/figures/otherworld/approved/corridor.glb | tar -x -C "$src"
python3 tools/remodel/approved/sculpt_corridor_shadow.py "$src" .
godot --headless --editor --path . --import
python3 tools/remodel/approved/sculpt_corridor_shadow.py "$src" . --check --frames 65 --godot
```

- 颈根、下颌和无面轮廓使用相连的环线。额角有两处层叠翘边和八块碎片。399 束头发分组避开裂片、头皮与耳廓。角色的轻微低头直接体现在头部网格中。
- 开衫与衬衣分别保留翻边。肩部裂口沿袖窿向后延伸，松线跟随破口和袖口上的顶点。裤脚向鞋跟下垂，收边时借用踝部的运动。织纹、袖口、扣眼和裤腿的磨损共用原服装图集。
- `--check` 在待机和行走的各个采样时刻检查原头部位置，并额外模拟 12 种小角度转头、点头与侧倾的组合。额外转角仅用于检查余量。每个表面的顶点、三角面和每张图像的编码体积分别和原版比较。
- `--godot` 检查导入后的网格、法线、蒙皮、鞋底和头部挂点。以八种帧间隔、四种速度交替走停，检查 4,752 次过渡中的鞋底高度，并抽取指定帧数检查网格相交。X01、X02 和 X03 经由同一个动画播放器处理落脚，避免脚步补偿在外层剪影与内层人物重复应用。直接定位演出时间时清除上一帧的补偿。

[头部 16 个角度](../../review/evidence/portrait-1216/corridor.jpg) · [全身](../../review/evidence/portrait-1216/corridor-body.jpg) · [衣物与手部](../../review/evidence/portrait-1216/corridor-close.jpg) · [行走](../../review/evidence/portrait-1216/corridor-walk.jpg)

### 里世界教师

X04 对照《里世界教师》修整讲台上的站姿、开场转头和行走。使用上文的 Blender 4.3.2、Godot 4.7.2 和 Python 环境。只比对当前文件时跳过不带 `--check` 的生成命令。

```bash
src=$(mktemp -d)
git archive c91f44e30269bebfa2bf694db50df43236997eee assets/campus/figures/otherworld/approved/teacher.glb | tar -x -C "$src"
python3 tools/remodel/approved/sculpt_other_teacher.py "$src" .
godot --headless --editor --path . --import
python3 tools/remodel/approved/sculpt_other_teacher.py "$src" . --check --frames 65 --godot
```

- `tutor/` 保留 23 个关节、14 个表面、10 张内嵌图像和原有的两段动作。头脸雕刻围绕皱眉、鼻翼上提和一侧嘴角扯开。眼皮贴合眼球，镜框、鼻梁架、镜腿和两片镜片各有轮廓。鬓角与前额的发束避开镜腿，脸侧翘起的碎片对应底层的裂纹。
- 衣服沿用一个颜色图集和一张法线图。肩头、肘部的破口和袖口上的散线跟随边沿。领带结、衬领、翻领、四颗扣子和两只口袋都有立体结构。裤线向脚背折叠，裤腰与裆部保留共用边线和相同的蒙皮权重。
- `--check` 逐字节复建，在每个表面和图像上单独核算预算。按讲台注视、转回正面和开场转头的角度检查头脸与服装间隙。讲台左右转动上限 1.38 弧度，侧倾取两端及中间值。开场回头从正前方转至 0.7 弧度。
- `--godot` 再读取实际导入的三角面、法线、蒙皮和头部挂点。X04 也使用前述落脚修正。检查两个动作循环，以及 4,752 个走停混合样本的鞋底高度。姿势抽样无法覆盖连续时间的每一瞬间。

[头部 16 个角度](../../review/evidence/portrait-1216/tutor.jpg) · [全身](../../review/evidence/portrait-1216/tutor-body.jpg) · [近景与转头](../../review/evidence/portrait-1216/tutor-look.jpg) · [衣物与手脚](../../review/evidence/portrait-1216/tutor-close.jpg) · [行走](../../review/evidence/portrait-1216/tutor-walk.jpg)

### 里世界同学

X05 有站姿和坐姿两份文件，共用面部、校服和鞋子的设计。教室里的坐姿要配合实际课桌、两种椅子和桌面小物。复建环境同上，检查时还需要目标目录内五档教学楼场景、楼层布局和家具。只核对文件时跳过不带 `--check` 的生成命令。

```bash
src=$(mktemp -d)
git archive c91f44e30269bebfa2bf694db50df43236997eee \
  assets/campus/figures/otherworld/approved/person.glb \
  assets/campus/figures/otherworld/approved/sit.glb | tar -x -C "$src"
python3 tools/remodel/approved/sculpt_other_pupil.py "$src" .
godot --headless --editor --path . --import
python3 tools/remodel/approved/sculpt_other_pupil.py "$src" . --check --frames 65 --godot
```

- `echo/` 将视线压向一侧，保留左右眼睑、口角和咬合的不对称。额头的裂纹延伸到面颊，翘起的薄片与裂纹位置相接。发缝、湿发、发圈和低马尾各自成形。把第 11 个表面移到脸部下面的 `Ponytail` 子节点，转头时绕发圈调整方向，沿用原有材质。两份模型各有 11 个表面和 10 张内嵌图像。
- 校服在平展状态烘焙一次。站姿沿用 23 个关节及待机、行走和做操三段动作。坐姿没有骨架，按椅面、桌沿和地面的位置弯折同一套衣片。两边袖口分别贴合手腕，袖底绕开桌面的笔。两份姿势都在肩部和前胸破口处保留散线。
- `--check` 逐字节比较两份复建文件，分别检查各表面、图像、时间轴与投影宽度。Blender 检查服装、颈部与马尾在回头、抬臂、点名和演出时的间隙。静坐时按座位坐标检查书桌、两种座椅及各档教学楼内实际存在的书本、纸笔等三角面。桌面检查针对静态家具与杂物，不包含动态掉落物。
- `--godot` 再读取引擎导入的网格与骨骼变换，对照发圈位置和四种头部姿势下马尾的旋转。对三个动作各检查至少 257 个鞋底位置，另取 4,752 个走停混合样本检查脚底，再按 `--frames` 抽样检查全身。抽样无法覆盖所有连续姿势或实机画面。

[头部 16 个角度](../../review/evidence/portrait-1216/echo.jpg) · [站姿](../../review/evidence/portrait-1216/echo-body.jpg) · [近景与转头](../../review/evidence/portrait-1216/echo-look.jpg) · [坐姿](../../review/evidence/portrait-1216/echo-sit.jpg) · [桌椅](../../review/evidence/portrait-1216/echo-desk.jpg) · [做操](../../review/evidence/portrait-1216/echo-drill.jpg) · [行走](../../review/evidence/portrait-1216/echo-walk.jpg) · [侧身回望与手腕](../../review/evidence/portrait-1216/echo-arms.jpg)

### X06 围墙伏影

```bash
python3 tools/remodel/approved/sculpt_perimeter_watcher.py "$src" .
godot --headless --editor --path . --import
python3 tools/remodel/approved/sculpt_perimeter_watcher.py "$src" . --check --frames 65 --godot
```

- `ledge/` 从原始头部重算眼窝、眼睑、嘴角与颧颊，布置眉间湿发、下巴薄片与耳后碎发。夹克的条带随袖子弯曲。肘部和后摆是带内层的真实缺口，29 根散线与布边共用关节权重。衣物、手指与鞋面沿用原图集的尺寸和字节上限。
- `OtherworldFigure.at_wall` 在模型进树后确定锁骨、肩肘与腕部的位置。肘部求解后沿骨轴调整袖口旋转，保持指尖落点。`follow_wall` 保留原有异象标记的跟随与朝向。人物与支撑台保持朝向墙面，头部转向玩家。经过东墙立柱时先向外退，再回到墙沿。两段墙的间距、墙顶高度和转角取自当前室外场景，改建东墙后需要重新检查。
- `--check` 逐字节对照复建文件，并检查每张图、每个表面、骨架、动画时序、投影宽度和静动姿势。`--godot` 使用导入后的顶点和骨骼，复测待机、行走和走停混合。`ledge/survey.gd` 通过游戏中的 `AnomalyProps` 生成并推进伏影，在低墙、高台和拐角处采样。Blender 对五份室外场景的墙体和实例检查穿插，同时检查脚台、指尖和抬臂后的法线。该检查不覆盖连续时间中的每个位置，现场复拍也没有测量移动端帧率。

[转面](../../review/evidence/portrait-1216/perimeter.jpg) · [站姿](../../review/evidence/portrait-1216/perimeter-body.jpg) · [衣摆、手指和鞋](../../review/evidence/portrait-1216/perimeter-trim.jpg) · [支撑](../../review/evidence/portrait-1216/perimeter-brace.jpg) · [抓墙](../../review/evidence/portrait-1216/perimeter-grip.jpg) · [校园站立视角](../../review/evidence/portrait-1216/perimeter-campus.jpg)

### X07 窗后剪影与镜中双影

在独立的 v0.8.3 原件目录和当前工作树之间重建两份文件。环境与 X06 相同。

```bash
python3 tools/remodel/approved/sculpt_pane.py "$src" .
godot --headless --editor --path . --import
python3 tools/remodel/approved/sculpt_pane.py "$src" . --check --frames 65 --godot
```

- `pane/` 用第一份原件的颅面、发束和衣裤建立两人共用的比例。近影唇缘收紧，后影单独重排口腔和牙列。破损、衣褶和发丝离线写进现有几何与图集。两份输出分别受各自原件的表面、顶点、三角形和文件预算限制。
- `OtherworldFigure.raise_palm` 的六个关键姿势依次给出左上臂、前臂和手腕的局部旋转向量，单位为弧度。零向量表示原姿势。窗玻璃在人物局部前方 270 毫米，变更手形、人物位置或窗户厚度后需重新确定接触位置。
- `--check` 逐字节核对复建结果，采样头部、手臂、衣物与步态。`--godot` 另测导入网格及抬放过程，核对整只手至玻璃的最小距离和贴窗时的五指与掌根。镜中两人用正交相机，身后的人沿深度轴后移以避让衣物。镜面与窗外的摆位不同。

### X08 演出头脸与手部，X09 身高

使用 X07 同一套依赖，另需 xatlas 0.0.11。原件目录 `src` 为独立检出的 v0.8.3。先生成，再让 Godot 导入，最后重新生成到临时目录复核。

```bash
python3 tools/remodel/approved/sculpt_closeup.py "$src" .
godot --headless --editor --path . --import
python3 tools/remodel/approved/sculpt_closeup.py "$src" . --check --frames 65 --godot
```

- `closeup/` 共用 X07 颅面和头发。无口、裂笑、偏眼各自调整口腔、下颌和眼窝。偏头围绕颈根转动，眼球随头骨，躯干保持原位。手部补齐腕部开口，重排虎口折线、指甲和袖口。最低档演出手沿用程序几何，用相连的指节轮廓代替重叠的球。
- 检查原件和复建件的逐表面预算、权重、面积、投影和文件尺寸。复建结果逐字节比较。通过 `--godot` 实例化 HorrorKit 后采集导入网格，在 Blender 内检查普通手和多指手及三种偏斜下的张口。重复帧只检查产生相对运动的表面。最低档程序手另外用正面和斜面实渲复查。
- X09 复用 X01、X02。四个模型档位分别生成原高和拉高的实体，检查同一份网格以及三轴统一的 1.12、1.15 倍缩放。图中另放同班男生作为身高参照。

[三种表情](../../review/evidence/portrait-1216/closeup.jpg) · [转面](../../review/evidence/portrait-1216/closeup-turns.jpg) · [下颌](../../review/evidence/portrait-1216/closeup-jaw.jpg) · [手掌](../../review/evidence/portrait-1216/closeup-palm.jpg) · [侧握](../../review/evidence/portrait-1216/closeup-side.jpg) · [程序手](../../review/evidence/portrait-1216/closeup-low.jpg) · [身高](../../review/evidence/portrait-1216/closeup-height.jpg)

### 原图轮廓差异与全员转面

`approved/mismatch_marks.py` 把 R01–R06、X01–X07 的 Godot 同机位帧与审定原图窗口并排，框出两条轮廓只有一方覆盖的区域：红框为原图有而模型缺，青框为模型多出。输入为 `pdfimages -j` 取出的图册页面、`capture_people.py` 的 `R/` 帧和 `entities/capture.py`（`WDFZ_NATIVE_CELLS=1`）的 `X/shots/` 帧，输出逐窗口对照图、`marks.csv` 与 `summary.json`。它只比较轮廓，不判断颜色和五官。`approved/turnaround.gd` 拍摄全员及 X01–X07 左右各 15°–75°、正侧、正面、背面的全身与头部，以及每段动作的四个相位。命令、结果和逐项标注见 [建模与原图差异标注](../../docs/建模与原图差异标注.md)。

`entities/capture.py` 的独立工程现在一并复制 `garage_face_cycle.gd`、`patrol_footing.gd` 和 `garage_face.gdshader`；此前缺这几个文件时 `otherworld_figure.gd` 解析失败，`stage.gd` 停住直至超时。软件渲染可设 `WDFZ_STAGE_TIMEOUT`（秒）延长单次拍摄时限。

### 按差异标注修正（2026-12-19）

`approved/mismatch/` 按 [差异标注](../../docs/建模与原图差异标注.md#2026-12-19-修正结果) 修改已发布的 GLB。三个脚本都只改现有数据：顶点数、索引、UV、蒙皮、骨架和其余动作不变。每个键记录输入和输出的 SHA-256，输入不符时拒绝运行，已修正的文件直接跳过。后一个键以前一个键的输出为输入，`textures.py` 接在 `figures.py` 之后。

```bash
src=tools/remodel/approved
python3 $src/mismatch/idle_arms.py            # 待机上臂内收；8 个相位上留 3 mm，且不比原关键帧多陷入；--from REV 先恢复该版本的上臂关键帧
python3 $src/mismatch/figures.py              # 局部修形；--dry 只打印位移，--only 选键
python3 $src/mismatch/textures.py             # R01 袖口重着色；--out 写到别处预览
python3 $src/hands/fingertips.py              # 八只手远节指骨暗斑提亮
godot --headless --editor --path . --import
```

- `gltf.py`：读写访问器（同时更新 min/max）、按图层替换贴图后重新打包、骨骼世界矩阵、动作采样与蒙皮。`carry_normals` 让移动过的顶点法线跟随面的转动。
- `figures.py`：每处修形写明对应的窗口和框号，移动后检查与所贴衣物或皮肤的净空，低于阈值即失败。马尾修形用二分法取不使任何顶点净空低于 4 mm（或原有净空）的最大前收量。X01、X05、X06 收肩的尝试已删除，原因写在文件里。
- `textures.py`：在绑定空间选出三角形，栅格化到它们的 UV 上并羽化，只改被覆盖的像素。
- `hands/studio.gd`：V02a、V08a、V08b 机位按原图取景；V05f 改为从左上方看机箱侧面；V07 拍实际驾驶座舱（`CarChaseView.build_cabin` 加 `car_chase_cabin.gd` 外壳）。
- `entities/capture.py`：扒墙窗口按 `at_wall()` 后的身体位置取景。
- `turnaround.gd`：`WDFZ_TURN_QUICK=1` 只拍正面、两侧、−45° 和背面，正面播放 `idle_loop`，不拍动作，用于快速复核修形。

## 复拍人物与同班坐姿

沿用上面的 Blender 4.3.2、Godot 4.7.2、Python 3.12、meshoptimizer 0.2.30a0、python-fcl 和人物制作依赖。保留 Git 历史。构建从 63e08de 取原件、1648ff9 取连续背带样板、a31dd96 取教师手指分组，避免重复变形。在仓库根目录运行。默认重建到临时目录，逐字节对照工作树，不会覆盖文件。

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3
tool=tools/remodel/approved/refine_cast.py
python "$tool"
python "$tool" --audit-only --frames 7
python "$tool" --output "$(mktemp -d)" class_boy class_girl classmates
```

可指定单个角色。动态模型保持索引、UV、关节及动画不变，唯一局部重绑的是女生袖口破损布片。静态同学重新减面、检查桌椅与各楼层桌面物件。只执行坐姿生成时默认从工作树取两名同学。校验按每个文件及每个材质面分别限制字节、顶点和三角形预算。角色共享档位规则沿用原配置。检查范围见[本轮图册](../../pictures/建模原图精修/README.md)。

### 实际选人界面

`capture_student_portraits.gd` 通过 `cast/<角色>` 检查实际加载的模型。四个角色沿用 280 × 300 透明卡片。无参数写入共用的 approved 目录。用 `--out` 可以先复拍到临时目录，`--angles` 在五个角度输出原始 560 × 600 PNG。下列第二条 Godot 命令从最低模型档加载。卡片用 cwebp 1.5.0 无损重编码，并对照前后 RGBA 和旧文件大小。

```bash
work="$(mktemp -d)"
godot --path . --script res://tools/capture/capture_student_portraits.gd -- --approved --out "$work/cards"
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_student_portraits.gd -- --angles --out "$work/turn"
for role in lin shen qiao xu; do
  cwebp -quiet -z 9 -exact "$work/cards/$role.webp" -o "$work/$role.webp"
done
```

### 复建实体和复核墙面接触

与人物复拍使用同一环境和 Git 源版本。默认逐字节核对七份实体，带角色名时仅处理指定文件。需要单独落盘时增加 `--output /absolute/output`。接触测试读取 Godot 已导入的工作树，复建到其他目录后要先将待核对文件导入工程。

```sh
python tools/remodel/approved/refine_figures.py
python tools/remodel/approved/refine_figures.py --frames 8 patroller roam teacher perimeter
python tools/remodel/approved/refine_figures.py --frames 10 corridor person sit
godot --path . --rendering-method gl_compatibility --script res://tools/remodel/approved/entities/contact_stage.gd -- /absolute/contacts
```

第一组姿势包含五份室外模型上的东围墙检测，第二组包含课桌、两种椅子和桌面杂物。最后一条命令需要图形显示，拍摄实际坐姿和伏墙动作。

### 第一人称复拍与接触复核

在已导入的工程根目录运行。使用 python-fcl 计算真实三角面距离。桌面按摄影台的位置取 780 × 440 mm 桌板，取上沿往下 30 mm。USB、夹卡与撑桌的结果分别输出。

```sh
work="$(mktemp -d)"
git archive 63e08de assets/campus/hands/approved | tar -x -C "$work"
python tools/remodel/approved/hands/verify.py --baseline "$work/assets/campus/hands/approved"
for kind in desk grip
do
  godot --headless --path . --script "res://tools/remodel/approved/hands/${kind}_samples.gd" -- "$work/$kind.bin"
  python "tools/remodel/approved/hands/${kind}_check.py" "$work/$kind.bin"
done
WDFZ_NATIVE_CELLS=1 godot --path . --script res://tools/remodel/approved/hands/studio.gd -- "$work/render"
```

### 车灯、五档坠落物和环境转面

在同一环境安装 trimesh。按 63e08de 中的相对路径复建。默认逐字节检查，另存可加 `--output "$work/rebuilt"`。Blender 测灯区五组部件的两两相交与密封条边距。局部取景独立输出，保留广角空帧便于定位。

```bash
work="$(mktemp -d)"
python tools/remodel/approved/refine_props.py
blender -b --factory-startup -t 2 --python-exit-code 1 -P tools/remodel/approved/atelier/headlamp_check.py
godot --headless --path . --import
godot --headless --path . --script res://tools/remodel/approved/check_delivery.gd
for mode in rotations details; do
  godot --path . --rendering-method gl_compatibility --audio-driver Dummy --windowed --resolution 160x160 --script res://tools/remodel/approved/inspect_imports.gd -- "$work/$mode" "--$mode"
done
WDFZ_NATIVE_CELLS=1 godot --path . --script res://tools/remodel/approved/surfaces/objects_preview.gd -- "$work/objects" N09 N09-detail N09-low N04-detail K07-detail K08-detail
```

### 逐项复核与预算

[本轮图册](../../pictures/逐项建模复核/README.md)的上一版是 `99ef11d`。重建脚本仍从各自锁定的原件起算。工具只在离线阶段使用 Python、Blender、C 栅格器和 SciPy。`atelier/fields` 内的 20 份压缩数组以表面编号为键，每个顶点三个有符号的颜色调整量。运行时使用既有网格和 UV，不加载这些数组。`atelier/occlusion.py` 在单个网格坐标系内从十对相反方向测遮挡，只修改已有顶点颜色的 RGB 分量。

在本仓库根目录执行。需含 `v0.8.3` 及之前列出的提交对象，图形复拍另需可用显示器。`refine_*.py` 省略输出目录时会逐文件检查重建结果。

```bash
a=tools/remodel/approved
work="$(mktemp -d)"
git archive v0.8.3 assets/campus/figures/otherworld/approved | tar -xC "$work"
python "$a/refine_cast.py"
python "$a/refine_figures.py"
python "$a/refine_hands.py"
python "$a/refine_props.py"
python "$a/check_model_budgets.py" --csv "$work/budget.csv"
godot --headless --path . --import
python "$a/sculpt_pane.py" "$work" . --check --frames 65 --godot
python "$a/sculpt_closeup.py" "$work" . --check --frames 65 --godot
python "$a/refine_cast.py" --audit-only --frames 7
python "$a/refine_figures.py" --frames 8
python "$a/refine_figures.py" --frames 65 person
godot --path . --rendering-method gl_compatibility --audio-driver Dummy --windowed --script "res://$a/entities/contact_stage.gd" -- "$work/contact"
```

重新估计顶点色时，先用 `refine_cast.py --unpainted --output "$work/plainR"` 和 `refine_figures.py --unpainted --output "$work/plainX"` 生成几何体。X07 与 X08 可直接取 `99ef11d` 里的同名 GLB，X09 使用同班男生作比例基准。`refs` 是原件根目录，内含 `people`、`entities`、`materials` 和 `hands`。

```bash
for part in x07 x07b mouthless wide offset hand; do
  git show "99ef11d:assets/campus/figures/otherworld/approved/$part.glb" > "$work/plainX/$part.glb"
done
cp "$work/plainR/class_boy.glb" "$work/plainX/"
python "$a/capture_people.py" "$work/rawR" --models "$work/plainR"
WDFZ_NATIVE_CELLS=1 python "$a/entities/capture.py" "$work/rawX" --models "$work/plainX"
python "$a/fit_pigment.py" R "$refs/people" "$work/plainR" "$work/rawR" "$work/paintedR" lin shen qiao xu teacher class_boy class_girl --fields "$work/fields"
python "$a/fit_pigment.py" X "$refs/entities" "$work/plainX" "$work/rawX" "$work/paintedX" patroller roam corridor teacher person sit perimeter x07 x07b mouthless wide offset hand --fields "$work/fields"
```

数值比较使用同一版拍摄工具分别载入两套资产。不要混用修正前的斜侧机位。人物输出在 `R/角色/视角.png`，实体在 `X/shots/角色-视角.png`，手势在 `V/编号.png`。V 的拍摄须在对应版本工程中进行，这样手部控制和道具姿势也会随版本切换。

```bash
for version in before after; do
  folder="$work/$version"
  mkdir -p "$folder/models"
  if [ "$version" = before ]; then
    git archive 99ef11d assets/characters/approved assets/campus/figures/otherworld/approved | tar -xC "$folder/models"
    root="$folder/models"
  else
    root="$PWD"
  fi
  people="$root/assets/characters/approved"
  figures="$root/assets/campus/figures/otherworld/approved"
  mkdir -p "$folder/entities"
  cp "$figures"/*.glb "$people/class_boy.glb" "$folder/entities/"
  python "$a/capture_people.py" "$folder/R" --models "$people"
  WDFZ_NATIVE_CELLS=1 python "$a/entities/capture.py" "$folder/X" --models "$folder/entities"
done
# old_project 指向已导入的 99ef11d 独立检出目录
for version in before after; do
  project="$PWD"
  if [ "$version" = before ]; then project="$old_project"; fi
  WDFZ_NATIVE_CELLS=1 godot --path "$project" --audio-driver Dummy --windowed --resolution 768x512 --script "res://$a/hands/studio.gd" -- "$work/$version/V"
done
python "$a/compare_match.py" "$refs" "$work/before" "$work/after" "$work/compare.csv"
```

颜色统计不设容差。逐像素判定使用整幅 RGB。用于局部诊断的主体遮罩只从基线图和审定图估计一次。拍摄工具无法从没有某个角度的原图推导该角度的实拍颜色，故连续转面只报告取景和几何检查。

## 逐图比对与转面

[对照记录](../../pictures/正侧面逐图复核/README.md)。沿用前述制作环境，含 Python 3.12、NumPy、SciPy、Pillow、OpenCV、python-fcl、meshoptimizer 0.2.30a0、C 编译器、Blender 4.3.2、Godot 4.7.2，制作无损图册需 cwebp。保存 `e2016c7755c447356a4335ee1f2a70e15fbef880` 及较早建模提交的 Git 历史。在仓库根目录执行，`refs` 指向有 40 张审定 PNG 的原图目录。Godot 需要显示服务。换驱动或渲染路径会影响色值，固定同一环境拍两版。

```bash
a=tools/remodel/approved
work=$(mktemp -d)
python "$a/test_review_turnarounds.py"
python "$a/refine_turnarounds.py" "$refs" "$work/people" --audit --classroom --turn --frames 7
python "$a/review_panels.py" "$refs" "$work/people/before" "$work/people/frames" "$work/proofs" --groups R --turn
```

`--audit` 复查工程现物，输出原始 PNG、转面和 portraits.csv。删去它并换用空目录会从固定提交重新造型、估计三轮反照率、制作低档同桌坐姿，结果另存于输出目录下的 models。只改代码中已有顶点、UV 对应的颜色和法线，保留骨架和动画。材料拟合使用各视角相交的可见区域估计照明与色差，并在同一材质空间合成，不随视角换图。诊断时固定原图与基线的主体范围。正面和近景的整格差异数、绝对 RGB 差、轮廓交并比、主体、头部、发顶及面部误差有一项恶化就报错。

`python "$a/review_turnarounds.py" "$refs" "$before" "$after" "$work/raw.csv"` 读取两套完整摄影台输出（各含 R、X、V 和 AQ），核对 285 个视窗。参考尺寸、文件哈希和原始 RGB 坐标固定。对完整视窗逐像素比较，不应用遮罩、亮度修正或舍入容差。缺帧、错尺寸、任一格差异达到 0.5% 都返回非零。额外动作、接触测试和无对应原图的模型不能从这张表推断验收结果。

### 实体转面和两种身高参照

[分组实拍与原图](../../pictures/正侧面逐图复核/README.md)。X01–X09 每版共 40 个原生分辨率视窗。X09 含上下两排同学和两组各两张实体图。使用审定的 40 张原图所在的目录作为 `refs`。重建 R05、X05 材质还用到 `jpeglib==1.0.2` 与 libjpeg-turbo 2.1.5 的 `jpegtran`，保留默认量化表和原尺寸。人物和实体复拍均需启动 Godot，命令行里能直接找到 godot 和 blender。

```bash
a=tools/remodel/approved
work=$(mktemp -d)
godot --headless --path . --import
python "$a/refine_night.py" "$refs" "$work/figures" --audit --engine --frames 19
mkdir -p "$work/source"
for file in assets/campus/figures/otherworld/approved/*.glb
do
    git show "e2016c7755c447356a4335ee1f2a70e15fbef880:$file" > "$work/source/${file##*/}"
done
python "$a/entities/capture.py" "$work/figures/before/turn-X" --turn --models "$work/source"
python "$a/entities/capture.py" "$work/figures/frames/turn-X" --turn
python "$a/review_panels.py" "$refs" "$work/figures/before" "$work/figures/frames" "$work/proofs" --groups X --turn
```

- 删除 `--audit --engine` 并换用空目录时，脚本从固定版本生成拟合模型，放到输出目录的 `models`。导入后再用 `--audit --engine` 检验工程资产。单独复拍可用 `--roles` 传入对应的文件名（去掉扩展名）。制作 X05 坐姿要同时指定 `person sit`。
- R05 与 X09 共享同班男生。人物重建脚本在三轮材质调整后，用 X09 的两张等身照和 R05 正、侧、背面的可见部分共同估计校服色差。仅修正 16 × 16 色块的平均值，冻结近景领口与脸部所在区域，保留精细纹路。X09 复拍从游戏读这份人物资源。站立和简化坐姿仍分别保留自身的网格预算。坐姿图集在固定质量下超出字节限制时，先以 jpegtran 重排 JPEG 扫描顺序，解码并核对全部 RGB 后才能写入。男生本次从 322,908 字节减至 314,089 字节，低于 318,406 的原始上限。
- X08 眼睛按真实挂点投影。脸、衣领、湿发和眼皮分开调形，衣物和发束检查局部翻面。X07 贴窗、X06 抓墙、X05 桌椅以及步行和转头的抽样均与颜色判定分开。附加转面每版 182 帧，不作为逐像素通过证据。查看 `figures.csv` 的逐格结果。工具运行完不代表视觉验收通过。

### 手部与第三人称握持

用独立的工作树复建，避免替换开发中的模型。下方命令在该工作树的根目录执行。设置 `GUIDES` 指向审定图片根目录，需含校验清单和 40 张原图。另需 python-fcl。V01 在形体阶段读取骨骼和分割边界，贴回原有 UV 后再导入。第二步只做一次。道具按 `e2016c77` 的握点、材质槽和字节上限处理。手机、伞、手电的第三人称简化网格用上节的 Blender 命令生成。此次三件分别为 24、154、90 个顶点和 12、238、140 个三角面，每件一个表面。

```sh
tool=tools/remodel/approved
work=$(mktemp -d)
python "$tool/refine_palms.py" shape .
godot --headless --path . --import
export WDFZ_CAPTURE_DEFORMATION=1 WDFZ_NATIVE_CELLS=1
godot --path . --script "$tool/hands/studio.gd" -- "$work/palm" V01
python "$tool/refine_palms.py" finish . --guides "$GUIDES" --frames "$work/palm"
godot --headless --path . --import
godot --path . --script "$tool/hands/studio.gd" -- "$work/V" V
WDFZ_INTERACTION_STAGE=1 godot --path . --script "$tool/hands/studio.gd" -- "$work/fixed" V05
godot --headless --path . --script "$tool/hands/contact_samples.gd" -- "$work/hands.jsonl"
python "$tool/hands/contact_check.py" "$work/hands.jsonl"
for family in desk grip; do
    godot --headless --path . --script "$tool/hands/${family}_samples.gd" -- "$work/$family.bin"
    python "$tool/hands/${family}_check.py" "$work/$family.bin"
done
blender -b --factory-startup --python-exit-code 1 --python "$tool/compact_gear.py" -- "$work/shapes"
godot --headless --path . --script "$tool/pack_gear.gd" -- "$work/shapes" "$work/compact"
for item in phone torch umbrella; do
    cmp "$work/compact/$item.tres" "assets/campus/hands/compact/$item.tres"
done
godot --headless --path . --script "$tool/check_grips.gd"
godot --headless --path . --script "$tool/compact_pose.gd" -- "$work/world.jsonl"
python "$tool/compact_check.py" "$work/world.jsonl" "$work/shapes"
godot --path . --script "$tool/compact_studio.gd" -- "$work/worn"
```

- `hand_contacts.gd` 保存离线拟合的握点、指骨角度和动作，使用时按角色及左右手取用。检查脚本在 Godot 外按绑定矩阵计算变形，先用包围盒排除远处的三角形，再用 FCL 求最近表面距离。第一人称距离上限为 1.5 mm，第三人称上限为 3 mm，均保留重叠状态。乔禾左腕自带手表，查表时不再加第二块。覆盖清单和未验证范围见[图册](../../pictures/正侧面逐图复核/README.md)。
- `review_grips.py` 依次接收简化道具修改前、修改后的挂载目录、带实物的附加目录、正常 V 目录和输出目录。要隔离第三人称道具改动，复拍前版时仅将 `student_avatar.gd` 与 `assets/campus/hands/compact/` 还原为该基线，在相同的四人模型上检查。V05 计分图仍用相同的原机位，附加摆位只用于核对接触。

## 校园构件及车辆复拍

[完整图册](../../pictures/正侧面逐图复核/README.md) · [按 PR 25 项查看](../../pictures/正侧面逐图复核/清单.md)

环境同上。以下命令在工程根目录用 Bash 运行。原图根目录 `refs` 含 `materials` 等子目录。保留历史提交，`refine_campus.py` 通过 Git 读取 6db38174 的 48 份校园模型，包含已调整握点的道具。五档饮料罐、杯盖、泡沫按 d0e5d907 的原始外接尺寸适配坠落动画，同一模型的部件使用同一个变换。默认只在临时目录重建再比对。`--output` 可接空的暂存目录。整体预算与两版复拍用同一个 e2016c77 基线。材质使用十七张原图，先按原工序生成逐文件字节上限，再加入磨损、染色和表面细节。针对超限的图按材质空间缩减高频，保留原分辨率与透明度。图册中的原生像素未使用这个处理过程。

```bash
a=tools/remodel/approved
proof=pictures/正侧面逐图复核
work=$(mktemp -d)
python "$a/refine_campus.py"
python "$a/surfaces/build.py" "$refs/materials" --check
python "$a/check_model_budgets.py" --base e2016c7755c447356a4335ee1f2a70e15fbef880 --csv "$work/all-budget.csv"
for part in check_vehicle check_stage_props; do
  blender -b -t 2 --factory-startup --python-exit-code 1 -P "$a/surfaces/$part.py"
done
python "$a/verify_panels.py" "$proof"
```

最后一条读取仓库中 40 个原图对照文件和 3 个实物对照文件，在各自的原生尺寸解码 285 组窗口，复核三组图像的 RGB 摘要及误差表。退出成功代表图册与表格相符，程序单独打印达标格数。重新验收还需外部原始 PNG 和 Godot 实拍，使用 `review_turnarounds.py`，任一窗口未达到严格标准就以 1 退出。

拍摄时分别使用基线和当前模型。旧版复拍也用本轮的摄影台脚本。对照游戏材质、GLB 和过场着色器时使用对应版本的资源，保持相机与光线不变。以下把其中一版写到绝对路径 `dest`。两次结果目录分别记作 `before` 和 `after`，和前文 R、X、V 共用目录结构。

```bash
dest="$work/after"
mkdir -p "$dest/AQ" "$dest/motor"
gd=(godot --path . --windowed --display-driver x11 --audio-driver Dummy)
WDFZ_NATIVE_CELLS=1 "${gd[@]}" --resolution 432x300 --script res://tools/capture/capture_reference_finishes.gd -- "$dest/AQ"
WDFZ_NATIVE_CELLS=1 "${gd[@]}" --resolution 640x448 --script "res://$a/surfaces/objects_preview.gd" -- "$dest/AQ"
"${gd[@]}" --resolution 864x486 --script "res://$a/surfaces/vehicle_studio.gd" -- "$dest/motor" 0 1 2 3 4 cut
sweep=("${gd[@]}" --rendering-method gl_compatibility --rendering-driver opengl3 --disable-vsync --resolution 160x160 --script "res://$a/inspect_imports.gd" --)
"${sweep[@]}" "$dest/inventory" --rotations --campus
"${sweep[@]}" "$dest/inventory" --details
"${sweep[@]}" "$dest/rooms" --rotations --campus --rooms
```

三类补充记录各自保留。车辆按 0 到 4 档切换。构件每组 24 帧，单独补拍路缝、灯罩和组装后的镜子。最后一次渲染使用游戏场景材质和导入模型。教室机位由 `godot --path . --windowed --resolution 1280x800 --script res://tools/capture/capture_approved_classroom.gd` 写入 `build/previews/approved/`。两种渲染模式分开保存。默认 Forward+ 的文件在图册中带 `-forward`，另一次用 `--rendering-method gl_compatibility --rendering-driver opengl3`。补充记录均不参与逐原图计数。重新组版用 jpeglib 1.0.2 和 cwebp，保留 JPEG 原有的量化表及系数，WebP 编码后校验 RGB。

```bash
before="$work/before"
after="$work/after"
mkdir -p "$work/proof"
python "$a/review_panels.py" "$refs" "$before" "$after" "$work/proof" --groups AQ
python "$a/review_campus.py" "$before/inventory" "$after/inventory" "$after/rooms" "$before/motor" "$after/motor" "$work/proof/gallery"
python "$a/review_turnarounds.py" "$refs" "$before" "$after" "$work/proof/all-rgb.csv"
```
