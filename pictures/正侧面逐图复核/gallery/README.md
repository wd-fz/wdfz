# 车辆和校园构件转面

[回到全册](../README.md) · [PR 25 项](../清单.md) · [教室实拍](#教室里的实际摆位) · [238 组转面位置](turn.csv) · [85 组场景材质位置](room.csv)

## 车辆

[0 档](car-0.webp) · [1 档](car-1.webp) · [2 档](car-2.webp) · [3 档](car-3.webp) · [4 档](car-4.webp) · [过场材质](cinematic.webp) · [方向盘和收音机](../V07.webp)

每档一张图，每两行一组，上为改前，下为改后。由左到右依次看 0°、15°、30°，45°、60°、75°，90°、135°、180°，225°、270°、315°，最后是车灯、轮毂和车尾。过场图只放当前版，由上至下为 0 到 4 档，每行正斜面和侧面。展台使用游戏中同一辆车，0、1 档调用基础库简化车，2–4 档调用精细库整车。另按文件检查两库中的两种车身。

## 构件

按文件里的节点分组。每个对象从 −90° 起向右每格增加 15°，第 7、13、19 格对应 0°、90° 和 180°。每行 24 张，各帧 160 × 160。名称按图片从上到下排列。宽图请打开原文件放大。两次采样均保存 JPEG 原始压缩系数，只辅助检查视角、轮廓、材质调用及装配，不参加原图判定。

转面共 232 组，每组两行，依次为基线和本轮。全景的 5,568 个角度中有 48 个只拍到背景。路缝和灯罩分布范围大，侧向镜片很薄。保留原机位，另有[六组局部补拍](turn-27.jpg)共 144 个角度，包含两套庭院各一处路缝和一盏灯的灯罩，以及两套带边框的镜子。场景材质复拍在 15 个文件上调用游戏的 SceneMaterials.apply，只有当前一行。共 85 组、2,040 张，其中 42 个全景角度只有背景。两类空帧单独披露。

### 两版构件

| 图片 | 组数 | 依次查看 |
| --- | ---: | --- |
| [01 庭院与绿化](turn-01.jpg) | 9 | NorthDriveJoint · Planting1 · Planting2 · Planting3 · Planting4 · TeachingForecourt · TerracottaInsets · WalkwayLampHoods · adminTrim |
| [02 庭院和楼体边饰](turn-02.jpg) | 9 | bad2 · bad3 · canteenTrim · court2 · courtA · courtB · courtC · courtEast · dormNTrim |
| [03 宿舍与教学楼边饰](turn-03.jpg) | 3 | dormSTrim · labTrim · teachTrim |
| [04 简化庭院与绿化](turn-04.jpg) | 9 | NorthDriveJoint · Planting1 · Planting2 · Planting3 · Planting4 · TeachingForecourt · TerracottaInsets · WalkwayLampHoods · adminTrim |
| [05 简化庭院和楼体边饰](turn-05.jpg) | 9 | bad2 · bad3 · canteenTrim · court2 · courtA · courtB · courtC · courtEast · dormNTrim |
| [06 简化宿舍与教学楼边饰](turn-06.jpg) | 3 | dormSTrim · labTrim · teachTrim |
| [07 课桌与家具](turn-07.jpg) | 9 | BlueChair · Bunk · CanteenTable · ChemistryBench · CleaningStation · Desk · Extractor · LanguageChair · PhysicsBench |
| [08 餐台与电脑桌](turn-08.jpg) | 2 | ServingBay · Workstation |
| [09 连廊](turn-09.jpg) | 3 | CeilingLights · Frame · Paving |
| [10 橙色之路](turn-10.jpg) | 3 | CeilingLights · Frame · Paving |
| [11 树皮 1](turn-11.jpg) | 9 | Bark inst101 · Bark inst104 · Bark inst107 · Bark inst110 · Bark inst113 · Bark inst116 · Bark inst119 · Bark inst122 · Bark inst125 |
| [12 树皮 2](turn-12.jpg) | 8 | Bark inst128 · Bark inst131 · Bark inst134 · Bark inst137 · Bark inst89 · Bark inst92 · Bark inst95 · Bark inst98 |
| [13 异象与特效](turn-13.jpg) | 7 | bell · bigface · hand · head · lantern · neckhead · smile |
| [14 办公家具与门窗](turn-14.jpg) | 9 | chair_office · desk_computer · locker_bank_4 · server_console · server_rack · speaker_box · teacher_computer · terminal_controls · window_in_150 |
| [15 基础版车辆与内饰](turn-15.jpg) | 4 | dashboard · driver_rim · sedan · sedan_low |
| [16 基础版校园固定设施](turn-16.jpg) | 9 | anniversary_cloth · clock_cover · clock_face · concrete_fracture · mirror_frame · mirror_glass · paper_sample · paper_sample_notch · rain_ripple |
| [17 基础版试剂液面](turn-17.jpg) | 1 | reagent_meniscus |
| [18 基础版钥匙与资料](turn-18.jpg) | 9 | archivekey · atlas · battery · bottle · broadcastfuse · broadcastkey · brolly · cabinet_latch · campus_print |
| [19 基础版饮料与信封](turn-19.jpg) | 9 | can · card · chalk · coat · coil · coin · compass · elixir · envelope |
| [20 基础版护具与仪器](turn-20.jpg) | 9 | goggles · hw · key · leave · lens · map · medkit · memo · metronome |
| [21 基础版文具与手机](turn-21.jpg) | 9 | notebook · notice1 · notice2 · notice3 · notice4 · notice_fake · paper · pen · phone |
| [22 基础版药片与试剂瓶](turn-22.jpg) | 9 | pill · roomkey · seal · small_knife · snack · top · torch · usb · vial |
| [23 基础版手表](turn-23.jpg) | 1 | watch |
| [24 坠落物 0–2 档](turn-24.jpg) | 9 | q0-cola · q0-cup · q0-foam · q0-lid · q1-cola · q1-cup · q1-foam · q1-lid · q2-cola |
| [25 坠落物 2–4 档](turn-25.jpg) | 9 | q2-cup · q2-foam · q2-lid · q3-cola · q3-cup · q3-foam · q3-lid · q4-cola · q4-cup |
| [26 坠落物 4 档](turn-26.jpg) | 2 | q4-foam · q4-lid |
| [27 补拍路缝、灯罩与镜片](turn-27.jpg) | 6 | courtyard-NorthDriveJoint · courtyard-WalkwayLampHoods · courtyard_low-NorthDriveJoint · courtyard_low-WalkwayLampHoods · props-approved-mirror · props-mirror |
| [28 精细版车辆与内饰](turn-28.jpg) | 4 | dashboard · driver_rim · sedan · sedan_low |
| [29 精细版校园固定设施](turn-29.jpg) | 9 | anniversary_cloth · clock_cover · clock_face · concrete_fracture · mirror_frame · mirror_glass · paper_sample · paper_sample_notch · rain_ripple |
| [30 精细版试剂液面](turn-30.jpg) | 1 | reagent_meniscus |
| [31 精细版钥匙与资料](turn-31.jpg) | 9 | archivekey · atlas · battery · bottle · broadcastfuse · broadcastkey · brolly · cabinet_latch · campus_print |
| [32 精细版饮料与信封](turn-32.jpg) | 9 | can · card · chalk · coat · coil · coin · compass · elixir · envelope |
| [33 精细版护具与仪器](turn-33.jpg) | 9 | goggles · hw · key · leave · lens · map · medkit · memo · metronome |
| [34 精细版文具与手机](turn-34.jpg) | 9 | notebook · notice1 · notice2 · notice3 · notice4 · notice_fake · paper · pen · phone |
| [35 精细版药片与试剂瓶](turn-35.jpg) | 9 | pill · roomkey · seal · small_knife · snack · top · torch · usb · vial |
| [36 精细版手表](turn-36.jpg) | 1 | watch |

### 应用场景材质

| 图片 | 组数 | 依次查看 |
| --- | ---: | --- |
| [01 庭院及绿化](room-01.jpg) | 18 | NorthDriveJoint · Planting1 · Planting2 · Planting3 · Planting4 · TeachingForecourt · TerracottaInsets · WalkwayLampHoods · adminTrim · bad2 · bad3 · canteenTrim · court2 · courtA · courtB · courtC · courtEast · dormNTrim |
| [02 教学楼与宿舍边饰](room-02.jpg) | 3 | dormSTrim · labTrim · teachTrim |
| [03 简化庭院及绿化](room-03.jpg) | 18 | NorthDriveJoint · Planting1 · Planting2 · Planting3 · Planting4 · TeachingForecourt · TerracottaInsets · WalkwayLampHoods · adminTrim · bad2 · bad3 · canteenTrim · court2 · courtA · courtB · courtC · courtEast · dormNTrim |
| [04 简化楼体边饰](room-04.jpg) | 3 | dormSTrim · labTrim · teachTrim |
| [05 课桌与家具](room-05.jpg) | 11 | BlueChair · Bunk · CanteenTable · ChemistryBench · CleaningStation · Desk · Extractor · LanguageChair · PhysicsBench · ServingBay · Workstation |
| [06 连廊](room-06.jpg) | 3 | CeilingLights · Frame · Paving |
| [07 橙色之路](room-07.jpg) | 3 | CeilingLights · Frame · Paving |
| [08 树皮](room-08.jpg) | 17 | Bark inst101 · Bark inst104 · Bark inst107 · Bark inst110 · Bark inst113 · Bark inst116 · Bark inst119 · Bark inst122 · Bark inst125 · Bark inst128 · Bark inst131 · Bark inst134 · Bark inst137 · Bark inst89 · Bark inst92 · Bark inst95 · Bark inst98 |
| [09 办公家具与门窗](room-09.jpg) | 9 | chair_office · desk_computer · locker_bank_4 · server_console · server_rack · speaker_box · teacher_computer · terminal_controls · window_in_150 |

## 教室里的实际摆位

教室固定在教学楼一楼，采用第 2 档、相同相机、灯位、动作时间和 1280 × 800 画面。左列为 Compatibility，右列为 Forward+，均由 Linux 软件渲染。这里对比渲染模式，两列都使用本轮资源。落座画面是坐姿动画的一帧，手指并非在整段动作中一直贴桌。门口近景中学生持有亮着的手电。未计入 285 格。

| 机位 | 兼容模式 | Forward+ |
| --- | --- | --- |
| 同排座位 | [查看](R05-row.jpg) | [查看](R05-row-forward.jpg) |
| 课桌侧面 | [查看](R05-desk.jpg) | [查看](R05-desk-forward.jpg) |
| 同学坐姿一 | [查看](R05-sit0.jpg) | [查看](R05-sit0-forward.jpg) |
| 同学坐姿二 | [查看](R05-sit1.jpg) | [查看](R05-sit1-forward.jpg) |
| 林澈落座 | [查看](lin-seat.jpg) | [查看](lin-seat-forward.jpg) |
| 沈墨落座 | [查看](shen-seat.jpg) | [查看](shen-seat-forward.jpg) |
| 乔禾落座 | [查看](qiao-seat.jpg) | [查看](qiao-seat-forward.jpg) |
| 许棠落座 | [查看](xu-seat.jpg) | [查看](xu-seat-forward.jpg) |
| 许棠下摆 | [查看](xu-lap.jpg) | [查看](xu-lap-forward.jpg) |
| 许棠起身 | [查看](xu-rise.jpg) | [查看](xu-rise-forward.jpg) |
| 教师朗读 | [查看](R06-book.jpg) | [查看](R06-book-forward.jpg) |
| 教师侧面 | [查看](R06-profile.jpg) | [查看](R06-profile-forward.jpg) |
| 许棠门口 | [查看](xu-door.jpg) | [查看](xu-door-forward.jpg) |
| 男同学门口 | [查看](class_boy-door.jpg) | [查看](class_boy-door-forward.jpg) |
| 女同学门口 | [查看](class_girl-door.jpg) | [查看](class_girl-door-forward.jpg) |
| 教师门口 | [查看](teacher-door.jpg) | [查看](teacher-door-forward.jpg) |
