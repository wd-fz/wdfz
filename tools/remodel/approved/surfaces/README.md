# A–Q 材质与场景物件

## 从审定图片重烘

从仓库根目录运行。下列 `MATERIALS` 指向仅供构建使用的 `materials` 目录。需要 17 张审定 PNG，文件名和 SHA-256 见 `tools/remodel/reference_image_regions.json`。本次使用 Python 3.12.14、NumPy 2.3.5、Pillow 13.0.0、OpenCV 4.11.0、Blender 4.3.2 和 Godot 4.7.2。

```bash
MATERIALS=/path/to/materials
TOOL=tools/remodel/approved/surfaces
python "$TOOL/build.py" "$MATERIALS"
blender -b -t 2 --factory-startup --python-exit-code 1 -P "$TOOL/objects.py"
python "$TOOL/check.py"
python "$TOOL/build.py" "$MATERIALS" --check
```

- `build.py --only A01 B07 K` 可选单项或整张，仍需传入图片目录。默认按 A01 至 Q09 全量构建。先在独立目录中烘焙，逐文件原子替换有变化的结果。`--check` 只比较本次重烘与工作树中的字节。
- `patches.py` 在 1200 × 800 标尺上记录每格的取样边界，构建时按原分辨率换算。四边形的四角必须都在自己一格，按透视关系展开取样。每格都从自己的审定图读取，不依赖补图。B07 单独取自左下格。
- `stock.py` 按实际尺寸给砖和铺板排缝，单块独立选取局部纹理，按像素覆盖率保留窄缝，分别处理面层反光、凹槽与穿过多块砖的水痕。29 项大面以较大跨度组织纹理或混合局部样本。有限跨度的纹理仍会周期性重复。
- 其余表面按编号分离明暗、局部色、印痕或透明度。细节层保留划痕、凹凸和磨损，反光件削弱原图中的灯管倒影。使用现有 `reference_surfaces.csv` 的物理尺度和基色校准值，沿用 `reference_surface_patterns.py` 的材质工艺和 `reference_finishes.py` 的 Godot 资源格式。
- `build.py` 在注册区域内剔除遮挡和高光，取亮度第 42 至 78 百分位之间像素的均色，多处取样时再取各区域的中位色。以目录基色约束偏色及暗部，金属与透明表面收紧亮度修正范围。窗帘 G09 另取两处避开窗边反光的暗褶。反光漆按黄色条带估计亮度。部分自发光与透明材料保留高光并降低底色，沿用游戏中的透明度和点亮条件。
- `objects.py` 从米制截面和轮廓重新生成物件，复用 `reference_prop_details.py` 和 `blender_reference_props.py` 的造型、倒角和导出函数。纸页按折痕建立正面、背面和侧边，绕开凸印线。锁扣、手机、瓶罐、车轮等另建零件。不同位置使用自绘 UV、按实际尺度的局部投影或完整的一次印刷。保留原游戏网格名称、原点和旧材质槽。
- `fittings.py` 增加卡片压封边、信封折边和封条、仪表台出风口拨片、脚垫卷边和液面气泡。方向盘皮革沿圆周展开，横幅折边与布面共用一幅完整的 UV，供游戏动态写入文字。
- `small_fittings.py` 为三套物件逐个添加局部截面、倒角和 UV。纸角回折到封口，仪表台增加刻度、包边和通风格栅，方向盘保留原有转向原点。部分共用基材的物件只调整 UV。L07 雨环沿 24 段圆周设六圈顶点，起伏由波峰高度变化形成，单表面 240 个三角形。
- `check.py` 核对 153 个资源声明与 431 张贴图的对应、透明度和法线，检查三套 GLB 的网格槽、坐标范围及折页、纸飞机、封套的边界闭合。校验横幅 UV 的范围、三角形朝向和总面积。三库共 60 个网格，142655 个三角形。与基础库比较，学校用品、固定设施、车辆三个库的包围盒分量最大变化依次为 0.730、0.540、0.680 毫米。

## 游戏接入

- 主场景、邻室预览和预烘焙外景沿用 `CampusWorld` → `SceneMaterials.apply` → `ReferenceFinishes`。原有楼体、场景家具和植被继续使用已有网格的分区、实体叶片与局部坐标。各画质读取新底色，材质细节档位决定是否读取 147 张法线、112 张 ORM 和 19 张近景底色。
- `CampusData.EXTENDED_MODELS` 将可用的扩展模型指向 `assets/campus/props/approved`。`SchoolObjectModels` 根据游戏画质选择模型并按 `Finish_编号` 绑定材质，基础库仍用作回退。菜单、时钟等继续使用原有着色器输入和灯光开关。
- H、I 的微表面通过 `../relief.py`、`../xu/headset.py`、`../teacher/spectacles.py` 与 `../hands/build.py` 在构建人物、手部时写入指定的 UV 区域。`inject.py` 按遮罩叠加切线空间法线，不改人物原有底色。O01、O02 由 `../entities/core.py` 在构建时使用。O03 由 `HorrorKit` 读取。更改这些微表面后，须另行重建对应人物文件。

## 对照图

以下命令需要图形显示设备。先拍全部材质试样，再拍按实际跨度截取的砖缝近景和 27 个物件视角。后者会覆盖 11 个同名试样。合成脚本使用 Noto Sans CJK 字体，输出到 `pictures/审定原图逐项重建模/A-Q`。

```bash
export WDFZ_NATIVE_CELLS=1
CAPTURE="$(mktemp -d)"
godot --headless --path . --import
godot --path . --rendering-driver vulkan --rendering-method forward_plus --windowed --resolution 432x300 --script res://tools/capture/capture_reference_finishes.gd -- "$CAPTURE"
godot --path . --rendering-driver vulkan --rendering-method forward_plus --windowed --resolution 640x448 --script "res://$TOOL/objects_preview.gd" -- "$CAPTURE"
python "$TOOL/compare.py" "$MATERIALS" "$CAPTURE"
```

启用 `WDFZ_NATIVE_CELLS` 时每帧直接按审定分格的 512 × 341 或 512 × 342 像素渲染。逐像素核对使用 Godot 输出的原生 PNG，JPEG 仅供并排查看。

A.jpg 至 Q.jpg 左边是完整原图分格，右边是斜光下的材质试样。透明或印痕样本使用衬条或承印板。模型-01 至 03 使用三维物件库，在同一灯光环境中拍摄。此次在独立 Godot 工程加载同一批资源和游戏材质绑定函数。照片的暗部和遮挡区域只能据现有局部纹理重建，无法完全恢复现场照明。这组图用于检查建模和表面细节，游戏实际机位、动态反射和移动端表现需另外验证。
