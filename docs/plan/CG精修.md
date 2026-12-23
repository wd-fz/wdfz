# CG 精修

沿用[死亡与通关演出重设计](死亡与通关演出重设计.md)、[结局分镜](结局分镜.md)和[开场分镜](开场CG.md)。逐段查看开场、现场死亡、档案回放和各结局，保留剧情、字幕含义、触发、结算及玩家的跳过和辅助设置。演出中添加的布景与灯光只随本次过场存在，不注册碰撞、交互或存档数据。

## 第一轮画面复核

[同机位截图及条件](../../pictures/CG精修/README.md)按镜头标出回放和独立布景两种路径。

| 镜头 | 发现与处理 | 后续检查 |
| --- | --- | --- |
| 群蛾、长桌、教室 | 原先蛾翅在折叠时翻成碎片，长桌没有餐盘，坐姿头部低于桌面。用两组实例分开驱动左右翅与躯干，餐盘和课桌使用合批网格，镜头对准实际眼高。 | 复核窄视野、低档和减少动态效果时的轮廓。 |
| 通知、点名、归队 | 字幕遮挡落款，点名册纸面太暗，椅背盖住人物。调开字幕区与落款，用独立补光和书脊转轴，让椅背跟随座位方向。 | 复核不同角色、字号和现场来向。 |
| 水杯、坠楼、纸飞机 | 杯底堵住画面，楼层缺少落差参照，展开的纸片互相穿插。杯内可见课桌，窗台和逐层转头的人影掠过镜头，纸张沿折线展开。 | 按归一化时间重复采样，检查近裁面、投影和尾帧。 |
| 教室醒来、放学 | 原布景未展开校园模型中的桌椅实例。复用校园实例变换，课本落在桌面，学生由同一套关节起身，脚掌留在地面，椅子随人退开。 | 补看起身到下楼、门口到校外的衔接。 |

## 第二轮画面复核

[围栏、玻璃与低画质对照](../../pictures/CG精修/README.md#第二轮--围栏)取自合并 #103 后的回放。镜头接入同一条演出时间轴，按时间位置采样，重复回放无需积累上一个画面的状态。

| 镜头 | 发现与处理 | 验收边界 |
| --- | --- | --- |
| 围栏的缝 | 头和衣领错位，栏杆不随动作变形。沿行走骨架的实际头位延伸颈部，贴合下颌，中央两根栏杆局部弯折。尾镜沿用变形后的同一份铁栏网格。 | 检查入场、弯折、倒转、贴近、静帧和反向采样。临时栏杆不带物理碰撞，不改场景围墙。 |
| 窗边 | 倒影原先站在玻璃外，尾镜像一块悬空的板。现场角色留在原位，另一路相机只取角色图层。倒影手腕由两段手臂关节带动，手印取自触窗点，尾镜从外侧看回原室内。 | 退出时归还视野遮罩、人物图层和眼部材质。反拍沿用原有碰撞和视线检测，若无安全机位保留黑场。 |
| 镜子 | 原先镜框空着，人物从镜前走近。新镜面只显示本次所选角色、瓷砖和门，掌心贴上后出现细裂纹，视野越过镜面，人物整理衣领、转身离开。 | 单个子视口随镜头销毁。低档窗面为 256 × 256，镜面为 320 × 400。关闭镜头晃动时改用平移，关闭扭曲时不偏移采样。 |

## 第三轮画面复核

[回放及独立预览对照](../../pictures/CG精修/README.md#第三轮--笑声)取自同一台机器。旧画面以 `5b878c9` 为准，改动限于演出和复核工具。

| 镜头 | 发现与处理 | 验收边界 |
| --- | --- | --- |
| 笑出了声 | 原来从第一帧起就有人正对镜头。现在先露出空走廊，按真实墙面分布四张浮雕，声音跟随接话的位置。原有眼睑、笑口和牙齿贴在连续曲面上，近景随笑声开合。 | 回放加载后重测现场。检查四张脸共用网格、顶点索引、声源、倒拖和最后只剩一张脸。 |
| 路过的人 | 原路人面对镜头，背景和脸部层次接近。现在背对镜头，先转头，肩膀停住，转过后再接近。发梢和脸缘跟随头部关节。 | 检查转头前后肩膀不动，脸缘保留纵深，贴近时不穿过镜头。 |
| 正门 | 原来的几块出口牌被横梁挡住。换成可打开的门板、带灯的岗亭、路面和重复的校门。第一人称行进沿现有视线演出，不挪动玩家。 | 门卫摇头时门廊先近后远。关闭扭曲后只向前走。走过的门停止绘制，余下三扇门共享网格，闸杆停平。 |
| 墙外的墙 | 原先手臂悬空、手印浮在一块白板上。现在前臂到手掌用连续蒙皮，双手撑住墙顶，指节随每次攀爬伸长。合拢时保留能看见现场的缝，最后换到砖墙手印。 | 对五次发力，逐手核对拇指抵墙、指腹净空、指尖间距和倒拖。关闭镜头运动时固定墙顶角度，尾镜按原有碰撞和视线规则选取机位。 |
| 窗边与镜子 | 独立预览有空框、手掌脱离镜面的问题。复用现场倒影和玻璃，窗外配窗台、窗帘与课桌，镜前配洗手台与瓷砖。退步、整衣和离开之间按姿势插值。 | 保留当局角色和原有行走片段。独立布景只在 `DeathCG.begin()` 路径创建，现场和档案沿用自身地图。 |

## 第四轮画面复核

[同一时刻的画面](../../pictures/CG精修/README.md#第四轮--电梯)以 `1dcff7e` 为基线。电梯和宿舍的站位修正只影响档案。实况沿用玩家所在场景，临时道具没有碰撞体，退出时一并释放。

| 镜头 | 发现与处理 | 验收边界 |
| --- | --- | --- |
| 没关上的门 | 原门板悬在连廊口。回放现在从电梯门框法线向走廊取景。两扇钢门合到掌宽，四指抓住门边，身体弯腰通过门楣。反拍时再合门、再打开，楼层灯和轿厢按钮读取同一楼层。 | 检查指腹与门边距离、腕部与袖口的接合处、同楼层指示和空轿厢。反拍仍需通过相机净空与视线检查。 |
| 门外有你的名字 | 原名牌与两块门板分离。换成单扇寝室木门，门锁和名牌随门轻动。鞋尖截断门底透光，当前角色的名字从浅灰逐渐描黑。 | 用[原始时间数据](../../tests/suites/rules_dlc.gd)同时核对旧参考和新演出的 141 帧俯仰、升降、鞋影、遮罩、笔迹长度与位置。固定镜头时改由道具取景。 |
| 雪地里多了一个 | 近景能看到色块，独立预览误用校服。沿用原有双层雪团，在演出实例上压出眼窝和唇边，加入颗粒、煤痕、无足迹雪堆与逐渐成枝的霜纹。 | 雪粒与雾气按演出时间定位。检查固定镜头下的初始构图和单侧眼窝近景。场内模型、出现规则和存档不变。 |
| 声音与倒拖 | 精确跳到节拍时，单精度的节拍值可能略高于播放时间。现在按同一容差选择并记住已播放区间。访客的头部与腕部在骨架内计算，避免上一帧的世界位置参与下一帧。 | 倒拖后检查变换、声音事件次数和退出还原。声音测试使用 Dummy 驱动，仍需实机监听。 |

## 第五轮画面复核

[车库与公路的画面](../../pictures/CG精修/README.md#第五轮--驾驶相机)以 `de9c4ba` 为基线。驾驶员在独立路面上，步行角色留在校园。原来的死亡演出跟随步行相机，实况有时只能看到字幕。现在实况沿用死亡前的驾驶视角、车速表和道路。档案只记录死因，用固定路段重建对应的车内视角。

| 镜头 | 发现与处理 | 验收边界 |
| --- | --- | --- |
| 车道中间 | 按声音事件走三步，黑影的脚留在原地。第三步落地后，脊柱和胸骨带动头颈俯下，远处车灯亮起后熄灭。 | 检查近墙限位、三次脚步和俯身低音。倒带、跳过后检查借用角色的骨骼、面部材质、可见性和灯光层。 |
| 后座与追上 | 小视口独立绘制后座。车库镜头里手指收紧校服，道路镜头里手掌从后窗滑下，留下印迹，侧门随后打开。 | 五指末节分别测量到肩部曲面的距离。车外收尾取现场停车位，车身和相邻车位沿用原变换。 |
| 追车与护栏 | 雨水、扫痕和裂口贴合原挡风玻璃的三角面。追车时方向盘先消失，护栏镜头保留方向盘和警示灯。 | 在车窗曲面取样，检查雨刷、裂纹、车内手部、指针和时钟。减少闪光时让警示灯缓慢亮起，保持低亮度直到镜头淡出。 |
| 回校 | 岔路原有的封闭校门属于公路合批，演出期间切换到单独的校门引道。路灯逐对亮起，前窗通过门楼，后视镜里闸杆落下。 | 检查前后视角只出现一座校门，教学楼始终留在前方。结束和取消时检查公路显隐、相机、仪表、驾驶手和后视镜复原。 |

## 第六轮画面复核

[后勤间与暴雨的前后对照](../../pictures/CG精修/README.md#第六轮--后勤间)以 `baedde2` 为基线。两段的实况和档案保留原地点。独立预览中的荧光灯、课桌和雨窗只用于复查布景。

| 镜头 | 看哪里 | 如何复核 |
| --- | --- | --- |
| 桶口 | 从桶口看见原后勤间的天花板。盖子绕固定轴下落，薄膜随第一声敲击和后两次敲击分别起伏。纸角夹在盖边，扣紧后仍能从外侧看见。 | 逐帧检查转轴、角度和三处声源。4.78 秒尚有间隙，4.8 秒与卡扣声同时闭合。反拍复用现有桶，镜头沿六条候选路径检查净空。 |
| 固定视角 | 向前的视线本来会穿过桶口看到桶的外立面。固定视角在入镜时从同一位置拍一次房顶，主相机保持原朝向。 | 对照 [横屏固定视角](../../pictures/CG精修/README.md#第六轮--横屏固定视角)。房顶视口低画质为 272 × 272，其他画质为 480 × 480。 |
| 暴雨 | 镜头上的水珠滑落。地面水波和水下区域共用一排顶点，雨丝在波面处截断。气泡接近水面时收缩，最后一次呼气从近处上浮。 | 水位在原声表的下潜点过零，倒拖时恢复雨丝和水珠。教室预览中，练习本和笔袋的位置、倾角与各自下方的波面一致。 |
| 最后一滴 | 落水声在音频开头，反拍在声音前 0.134 秒开始。水滴在 5.2 秒接触地面，水花落回水面，波纹推开树影。 | 从水边沿反射方向拍一次真实场景，低画质为 176 × 176，其他画质为 352 × 352。近地取景受阻时改用原有候选机位，全部受阻则沿用黑场。 |

实况取帧会在专用目录新建测试档。第一天课间到达后勤间或花园后，先让游戏刷新地点、提示和光照。后勤间走原路线操作，花园从淋雨累计值 8.99 开始跨过判定点。脚本检查了演出中的视口归属和结束时的镜头还原。它只覆盖指定片段，未完整游玩这一日。

## 第七轮画面复核

[操场队列与独立方阵](../../pictures/CG精修/README.md#第七轮--操场队列)沿用 6.4 秒的声表。回放与实况共用现场镜头。独立预览保留原先的四排方阵。

| 镜头 | 看哪里 | 如何复核 |
| --- | --- | --- |
| 操场 | 两排学生错开站位，前排有一个粉笔叉。六人从画面左侧依次俯身。前排右边一人稍慢，袖章随上臂移动。 | 在场内和场边各取一组。球场面层高于碰撞面，在六人脚下和空位分别量取可见表面高度。布环截面取自校服上臂，近景看上下两条包边。 |
| 口令 | 最初三声踏步在 1.1、1.66、2.06 秒。两条齐步录音从开头起约每半秒一次落脚。 | 以原有的 `death.follow` 为起点，检查支撑脚、另一侧膝盖、两只脚归位和后续半秒落脚。六人在 4.216 秒落脚后停住，转头看向镜头，只有前景的手还在举起。双手使用当局角色的袖口、臂长与手势。 |
| 空位 | 影子的手臂先伸向粉笔线。向前取景时用球体检测相机可走的距离，最多前进 1.075 米。反拍复用同一组六人，所选角色出现在粉笔叉上。 | 反拍在原视线附近检查路径、视线和相机净空。若现场容不下整排，则保留近景并按原规则收黑。演出前后的临时隐藏状态、视角和视野角要一致。 |
| 出列 | 独立预览用校园跑道、标线和教学楼窗格。前排学生旋身走近。 | 检查每次迈步时两段腿骨的长度、支撑脚世界坐标以及倒拖后的膝盖。减少镜头运动时按设置缩短前移距离。 |

实况脚本从新测试档的课间进入场内，预置这一次事件并从累计值 3.59 跨过判定点。脚本在进入、演出中和退出后核对场上原有的六名学生。它没有验证自然抽取的概率或完整一局。

## 第八轮画面复核

[实验楼、横屏、独立教室和实况](../../pictures/CG精修/README.md#第八轮--实验楼粉笔圈)沿用原有六秒声表。旧回放站在实验桌旁，地面图形被遮住。新回放从过道看向窗户，现场则沿用玩家所在的房间。

| 镜头 | 看哪里 | 如何复核 |
| --- | --- | --- |
| 补线 | 粉笔自己描过圆弧，停一下，再补完最后一截。 | 第一段刮擦约半秒，1.55 秒落脚时补齐。核对粉笔尖、声源和落灰。固定镜头或停在圈内时改画视线前方的圆弧，低画质把灰屑上限从 56 降至 18。 |
| 合拢 | 五人从地砖上迈步。火苗倒向玩家，学生绕过蜡烛。 | 从现场图形量取圈心、半径与方向。用圆柱体检查桌椅余量，用球体检查镜头前移路径。轮廓由当局角色的脚踝间距和头部高度确定。关节采样检查支撑脚、接地和火苗朝向。 |
| 低头与俯拍 | 中间一人侧身，鞋尖让出画中人形。第一人称的鞋与俯拍的第六人来自同一件校服。四支蜡烛留在原来的位置，最后粉笔断成两截。 | 俯拍保留原场地、学生和地面。固定视野角时检查整圈入画及上下方向。档案首帧按可见地面落位，碰撞就绪后再核对画幅并允许前移。按进度倒拖，检查断笔复原、落脚位置与临时人物状态。现场过窄时只在镜头前方演出，无安全机位则收黑。 |
| 独立布景 | 原教室的桌椅沿墙排布，白线落在对应的地板表面。 | 独立地板和实际校园的地板顶面不同。分别检查线条可见、鞋底接地和粉笔灰运动。 |

实况脚本在新测试档里预置课间的本次事件。先用同一个现场检查四个站位及退出还原，再踩入游戏画出的圈，将累计值设为 1.39 秒后走一次常规判定。该流程没有测量随机抽取概率。

## 第九轮画面复核

[天台、横屏、独立预览和实况](../../pictures/CG精修/README.md#第九轮--天台的另一头)按同一个 6.2 秒时间轴取样。回放把人物放在教学楼六楼的楼梯口前，实况沿用触发时的楼层、相机和视角。原事件人物暂时隐藏，退出时还原。

| 镜头 | 看哪里 | 如何复核 |
| --- | --- | --- |
| 走近 | 起步错半拍，随后鞋底与脚步声对齐。玩家跟上一步，对方停在 0.6 米外。 | 在档案首帧和物理空间就绪后分别记录站位。支撑脚保持不动，普通镜头向前 0.343 米，关闭镜头运动时保持原位。 |
| 掌心 | 两只手同时举起，拇指之间透出一阵暖光。减闪时放缓到约半秒。 | 四套服装分别检查每只手的五组指节和指腹。按骨骼权重还原指尖表面，再量它与接触平面的距离。戴表的手、袖口和指甲在反拍后仍能对应。 |
| 互换 | 闭眼前从自己的位置看对方，睁眼时改从对方的位置看自己。 | 分镜要求在一秒内掉转 180°，同时镜头运动上限为每秒 90°。这里在第 4 秒闭眼遮满画面时切到反方向。打开固定镜头时也保留两个机位，无滚转。 |
| 离去 | 人物先转头和肩，再绕落脚点转身，第三声脚步落在门合上之前。门锁和脚步各自定位。 | 开始时若面对楼梯，人物绕开反拍机位。门会挡住来人时，保留现场通道，等固定镜头再拍门扇。空间不足时把近景收进原视野的净空范围。 |
| 关门 | 门把先压下，宽门扇开向楼梯内。闭门器、铰链和门底光带随门转动，门锁合上后有一次小回弹。 | 最后一秒沿用固定的楼梯口。检查到机位和焦点的通路、镜头外缘与墙面间隙。无可用机位时沿用原收黑，不在楼顶另立一扇门。 |

[慢眨眼近景](../../pictures/CG精修/README.md#第九轮--慢眨眼)复用本局角色。模型已有眨眼表情时优先使用。当前四套模型只在替身上生成局部闭眼姿态，保留眼镜、衣物、骨骼权重及远近各档网格。第二个相同角色共用网格，眨眼进度分别采样。原角色资源不变。[取帧脚本](../../tools/capture/capture_death_double.gd)在独立预览中把脸部姿态和镜头时间分开，前五张按睁眼、半闭、闭眼、侧面闭眼、侧面半闭排列，另外两张记录掌心相触和分开。

现场脚本在新测试档里预置课间和天台事件。先在同一层尝试六个站位和两种镜头设置，再把玩家移近已出现的分身，由日常判定进入演出。检查结束时原人物、相机和视野角是否复原。该流程未覆盖自然随机抽取。

同时回看了第八轮的实验楼。原低头和抬头在中段超过每秒 90°。修订后从 0.600 至 1.545 秒向上看，从 4.026 至 5.021 秒低头，保留动作中点和声音时间。两次转动都先加速，再匀速，最后减速。回归测试每 0.01 秒检查一次俯仰角。

## 第十轮画面复核

[在自己的课桌上醒来](../../pictures/CG精修/README.md#第十轮--从讲台到自己的座位)保留 26 秒完整回放和 11 秒交卷后演出。回放会从后排推向讲台，再从窗边切到答卷。实际交卷时已经看过自己的答卷，演出从座位侧面开始。两条路径都以当前角色、座位和镜头设置为准。

| 镜头 | 画面和声音 | 检查方法 |
| --- | --- | --- |
| 讲台、窗边 | 老师托着书读到一半，抬头停了一拍。纸声从左侧传到另一排，窗外的哨声在右边，最后一张纸落在面前。光里的粉尘放慢，在落笔前停住。 | 对照老师手里的书与头部动作。逐帧跳到窗边、落笔和收笔，比较同一粒粉尘的位置。 |
| 签名 | 右手按笔顺写下本局姓名，换笔画时提笔。每笔按实际接触长度生成纸面的摩擦声，笔尖悬空时静音。卷面保留姓名横线末端的缺口。 | 四名角色都从笔尖位置计算墨迹长度。倒拖时从撑桌动作恢复十五个指节。纸面的阴影随手腕、握点、笔尖一起移动。减闪会降低纸面亮度，延长切入和切出。 |
| 趴桌 | 一只手先横过桌沿，脸落在衣袖上，睫毛随眼睛合拢。有书包时，另一只手留在腿上。 | 四套校服分别对照有包和空桌。侧面镜头沿结局抬头的高度曲线反向移动 0.8 秒，跟着头部降低视线。固定镜头保留角色动作，放低注视点，给下方字幕留出空间。 |
| 醒来 | 黑场中切换师生和光线。醒来前留出 0.4 秒，随后听见呼吸与电流声。手从名字旁边松开。同班同学一起转脸，身体和椅子留在原处。 | 从手掌间看点名签和下方的复写联。核对别班同学没有转脸。固定机位切换前压暗桌面，减少与黑板的明暗差。 |
| 交还控制 | 镜头回到玩家实际的坐姿、俯仰、视野与近裁面。按键快进保留醒来一段。 | 用[考场取帧](../../tools/capture/capture_opening.gd)完成签名、答题、交卷、确认和收起成绩页。在演出期间核对校内时间与速通准备状态，恢复控制后检查速通已运行，再取一帧游戏画面。 |

[四个座位的测试](../../tests/suites/classroom_motion.gd)还覆盖了带偏移的场景、原本隐藏的老师、正常结束和提前快进。[档案测试](../../tests/suites/archive.gd)保留旧标记与已选人物两种回放。演出不生成考题，不改答卷。测量镜头时按每秒 25 帧和 60 帧分别排除硬切点，趴桌段最大转速均低于每秒 70°。

## 第十一轮画面复核

[三种天气的分镜](../../pictures/CG精修/README.md#第十一轮--三种天气)分别从教学楼前、东侧路面和平台边开始。保留每次演出的原时长、短版选段和现场判定。

| 回放 | 画面与声音 | 复核重点 |
| --- | --- | --- |
| 雪停在袖口，5 秒 | 抬起右手，两次握紧又松开。飞雪落在当事人的袖口和衣袖，接触后随前臂骨一起移动。 | 检查四套衣袖。教学楼前保留地上的积雪，暂时隐藏空气中原有的飞雪。退场、跳过都要恢复原来的显隐与位置。 |
| 白气，4.9 秒 | 双手一前一后托起，短暂分开，再次捂住。三口气的声音逐次减弱，每次呼气的峰值比声音起点晚约 0.55 秒。最后一口白气在手落下后仍往上飘。 | 区分干冷路面和雪地。检查指尖间距、第三口气停留的时间和回拖后的姿势。 |
| 雾里的另一个人，5.6 秒 | 视线从脚下回到来人的脸。五次落脚声来自鞋子所在的位置。每一步都由着地脚支撑，抬眼后人影再隐入雾里。 | 检查脚底与铺地、实际可退距离、角色外观和镜头归位。镜头移动设为 100% 且场地开阔时，来者停在玩家原来的位置。固定机位时，来者停在前方。 |

[天气专项检查](../../tests/suites/death_weather.gd)在真实室外碰撞地图上复用四名角色，覆盖 100%、0%、40% 和 70% 的镜头移动设置、1.8 秒短版、来回拖动、提前结束、背后或面前有墙及大幅低头。地面不平或退路受阻时保留原视点，隐藏脚下的印迹。独立布景另铺地面，避免视角高度改变时鞋子悬空。

现场测试只在[采样脚本](../../tools/capture/capture_death_onsite.gd)设置当天的天气。冷天让暴露时长接近判定线，雾天让理智接近耗尽，再由正常校园逻辑推进。每段取判定前、演出中和镜头复位共 13 帧。减闪模式另按 0.1 秒间隔检查全屏线性亮度，三段最大平均绝对差依次为 0.0084、0.0124、0.0177，雪人复测为 0.0245。上述结果来自软件渲染，仍需验证自然游玩、真机性能和耳机听感。

## 第十二轮画面复核

[六次醒来](../../pictures/CG精修/README.md#第十二轮--六次醒来)都回到开场伏案的座位。用 0.3 秒黑场隔开两个世界，再用 0.8 秒抬起视线。同一支蓝笔仍在手边，翻开的语文书上留着本局学生的字迹。椅子、课本和人物有各自的声源，拖动进度不会反复播放同一个声音。

| 演出 | 抬眼后看到的细节 | 如何复核 |
| --- | --- | --- |
| 白名单 | 名字下多了一道横线 | 对照开场四套手写笔画。其他五本书没有这条线 |
| 闸门 | 掌心搭着桌沿，手指慢慢贴到木面 | 取成功离校后的尾声，保留档案里原有的驾驶片头 |
| 门 | 同学站在门口，看过来、招手、喊名字，自己答「到」 | 门口的人随当前角色变化。切换角色后复核手腕、嘴形和姓名 |
| 网安仙人 | 手指还压在书页上，隔壁拖了一下椅子 | 指影跟着手落在纸上，检查蓝笔和手指的间距 |
| 放学 | 讲台上方的秒针从 41 秒走到 43 秒 | 两声轻响相隔一秒，针尖到位略微回弹 |
| 外国语学生 | 老师抬起眼，从点名册念到自己的名字 | 点名册两边各跟一只手，嘴形、眨眼和眼镜互不干扰 |

两段点名沿用现有呼唤音效，姓名由字幕表达，尚无逐人配音。开启减闪时，门口、点名和挂钟的切镜会略微压暗。《门》在实验室的亮光先退到黑场，再切回课桌。关闭镜头移动时没有额外晃动，镜头视场角保持不变。

[醒来专项检查](../../tests/suites/ending_wake.gd)覆盖四名学生的手和两种接触面、点名和眨眼、镜头回拖、字幕和时序。在两种后处理路径上，受伤、夜视、天气与信号干扰在白天教室里暂时消失。退场时读取当前状态，包括演出中更新过的数值。

结算卡取教室演出的第 2.50 秒。正常播放在字幕消失至淡出前固定此姿势。[独立取景](../../game/presentation/cinematics/reality_wake.gd)沿用教室场景、镜头、日间调色和光源，只绘制一次教室层，宽度上限 960 像素。暂停菜单和转场遮罩不会进入底图，临时视口随演出释放。直接跳过时，先在屏幕外提交骨骼、文字和灯光，再在第二帧拍摄同一姿势。两帧都不交换显示缓冲，不推进演出或补播声音。每次绘制后复核相机和场景，取消或其他相机接管时放弃旧画面。[结算底图](../../pictures/CG精修/README.md#第十二轮--结算底图)的对照图用 JPEG 展示，原始比对读取无损图。

使用[取帧工具](../../tools/capture/capture_wake.gd)直接进入各段最后三秒。第一条输出到 `build/previews/wake/lin/`，第二条输出到 `build/previews/wake/xu-compact/`。参数 `--only=portal` 可只查《门》。分镜文件名的数字是从该段开始算的百分之一秒。另存正常结束和跳过两种底图，打印两图间的像素误差。这组复核使用独立布景，未跑完六条游戏路线。

```sh
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_wake.gd
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_wake.gd -- --compact --character=xu
```

## 第十三轮画面复核

[《白名单》分镜](../../pictures/CG精修/README.md#第十三轮--白名单)在同一处西小门开始。沿用 14 秒和原有通关条件。普通通行与档案回放均从现场固定读卡器定位。先隐藏固定件，借位显示有姓名和状态的读卡器。交还时恢复原先的可见性，校园碰撞始终保留。

| 时段 | 看到和听到的变化 | 可复核的细节 |
| --- | --- | --- |
| 0 至 2 秒 | 红灯和「核验中」一起出现。1.26 秒响一声，绿灯和「请通行」同时亮起，两片翼板向通行方向收拢 | 倒回红灯再拖过绿灯，核验音只响一次。已经核验过的纸质凭证直接显示「已核验」 |
| 2 至 4.5 秒 | 三次脚步，校内底噪消失。两辆车相向经过，骑车的同学从店前穿过，车铃响了两下 | 校门外依次有文具店、图文印刷店、书店、早点铺和花店。车轮转角按路程算。骑车人双手贴住车把，脚随曲柄交替踩下 |
| 4.5 至 9.5 秒 | 先看过街道和门柱，再看到门里站满人。人停在门内，头略微歪向不同方向，街声换成风声 | 教学楼正面是敞廊，7.264 至 8.821 秒切到同一栋楼朝操场的窗面。五层各十四扇窗，帘子后各有一道人影。切回门口时接上后退的位置 |
| 9.5 至 11 秒 | 视点停下，风停，雾从门内涌出，远处的人先消失 | 镜头不再移动。关闭摇晃时，保留走路和转身的位移，去掉脚步晃动。档案也读取玩家设定的百分比 |
| 11 至 14 秒 | 回到开场的座位，听见旁边有人翻页。名字下面多了一道线 | [结局卡](../../pictures/CG精修/README.md#第十三轮--西门全程)保留书和笔迹。醒来、跳过、取消和导演节点离场都交还现场道具 |

[走位与动作测试](../../tests/suites/west_gate_cut.gd)按 120 Hz 检查步行和停步，也检查一整圈脚踏运动、回放倒退、读卡器归还和声音停止。另取四档摇晃强度、五套室外网格复核。扣掉玩家半径和翼板厚度余量后，最窄处距翼板约 18 厘米、距石墙约 23 厘米。低档横屏测试关闭畸变和镜头晃动，开启减闪。两版录制按 30 帧取样，把画面缩至 32 × 18，逐点计算线性亮度绝对差再取平均。间隔 0.1 秒的最大值分别为普通版 0.160、减闪版 0.136。这个数字只描述这两次录制，仍需实机检查局部闪光和转身舒适度。

[六个教室结尾](../../game/presentation/cinematics/wake_models.gd)共用短期预读。西门的骑车同学和教室内的同学可复用同一份模型。其余资源在切到教室前五秒内逐个读取。保留各自的骨架和姿势，跳过或退出时收回未完成的读取并释放引用。网页和无窗口运行沿用同步加载。

以下命令在独立存档中进入真实校园，定位到西门，直接触发结局并检查交接。输出目录为 `build/previews/endings/`，每次 20 张图。它不检查自然达成结局的全部前置条件。

```sh
godot --path . --resolution 1280x720 --rendering-method gl_compatibility --script res://tools/capture/capture_endings.gd
godot --path . --resolution 844x390 --rendering-method gl_compatibility --script res://tools/capture/capture_endings.gd -- --compact --character=xu
```

## 第十四轮画面复核

《闸门》仍由 10 秒片头、玩家驾驶和成功驶出后的 9 秒尾声组成。档案沿用原有的片头记录。两段影片的时间分别从零起算。[同时间对照](../../pictures/CG精修/README.md#第十四轮--闸门)包含 26 组画面，另附 15 张横屏实况。

| 段落与秒数 | 画面与声音 | 复核方法 |
| --- | --- | --- |
| 片头 0 至 3.6 | 车内两面镜子映出停车位置后方的车库。车灯闪两次后常亮，减闪时改成一次渐亮。人影只在 1.10 秒起的四分之一秒内出现 | 检查 16 个停车位旁的通道、两束车灯照射范围、车内外的相对朝向。在全黑时切到室外，倒回去不再触发第二次场景切换 |
| 片头 3.6 至 10 | 北门打开，追影越过门槛跑向路口。街边店铺和树木掠过镜头，脚步按两名追影落脚的时刻和位置响起 | 记录六块门板的变换，在退出时逐项核对。每 0.01 秒检查十二人的脚底与地面的接触。两档各取 4,999 次支撑脚采样，脚尖最大滑移约 0.002 毫米，脚跟与脚尖均未穿过门槛 |
| 驾驶 | 片头结束后切换到原公路相机。转向、路线、事件和结算按原流程处理 | 在独立存档中准备车钥匙和目标车辆。选择点火，检查片头期间行驶距离不变，随后由集成测试的驾驶输入通过各个岔路 |
| 尾声 0 至 4 | 越过最后一个路口，色彩恢复，脚步消失。雨刷往返一次，镜中教学楼和门内的人越来越小，随后响起鸟声 | 两面镜子共用独立的小场景，后视镜视角固定，按车辆位移改变远近。雨刷关节沿挡风玻璃的曲面移动，复核去程、回程和停靠位置 |
| 尾声 4 至 9 | 低头后轮缘和辐条逐渐消失，双手还握着。引擎停下，掌心贴上课桌，结局卡保留教室画面 | 记录双手姿势，在淡出期间按 31 个时刻复查。检查静音、关闭环境声、跳过、取消和回放倒退时的相机、音轨与镜面释放 |

[取帧脚本](../../tools/capture/capture_endings_car.gd)每次输出 25 张图。准备车位和驾驶输入只发生在测试工具中。实体键盘和触屏手感、耳机方位、移动设备帧时间和自然取得钥匙的完整游玩仍需另验。演出专项见[北门测试](../../tests/suites/north_gate_cut.gd)。

```sh
godot --path . --resolution 1280x720 --rendering-method gl_compatibility --script res://tools/capture/capture_endings_car.gd
godot --path . --resolution 844x390 --rendering-method gl_compatibility --script res://tools/capture/capture_endings_car.gd -- --compact --character=xu
```

本轮收尾后，开场、现场与回放演出、结局共用的教室段落及两处校门的逐轮记录留在本页。已核对的内容与尚缺的实机证据分别记入[审查回复](../../review/2026-12-07.md#cg-polish-14)。

## 档案逐项精修

基于 `dbe56a96`，沿 [档案入口](../../game/app/archive_flow.gd) 从目录核对死亡、前兆、演出、规则重看和结算。检查档案以外的现场及独立布景。保持故事、触发、档案记录和可操作时段。没有新增事件、成绩、成就、积分或路线。

[九档结算对照](../../pictures/档案精修/README.md#九档结算)取自实际 [GradeScreen](../../game/presentation/ui/grade_screen.gd)。黑板的笔道、纸面水迹、档案扣线、三种批注、两种嘉奖边饰、校门外的树和屋顶分别依赖原动画进度。原有字级、揭晓音效及 1.1 秒时长不变。小窗口按插图本身裁切。窗口下运行 [archive_art.test_marks](../../tests/suites/archive_art.gd)，核对音效次数、取消、各自定格和减弱动效。Linux 软件渲染 Compatibility 窗口通过 54 项。

### 开场和结局复核

[分镜对照](../../pictures/档案精修/README.md#开场与结局)与 [PR #127](https://github.com/wd-fz/wdfz/pull/127) 同步。开场补全黑板托盘与试卷纸面，北门复用街道、关卡和后视镜，西门补核验装置。实验台的电量、导轨与悬浮物跟随时间轴。停机由近到远，接待证在双方同时握住以后才换手。放学楼梯改用校园通行折线，镜头可看清平台转弯。对照截图取自档案，行走、递接、断电和倒拖另由 [回放测试](../../tests/suites/archive_art.gd)检查。

### 传送门装置与穿越

[连续取帧](../../pictures/档案精修/README.md#穿过传送门)覆盖普通视野与宽屏减弱动效。开门时能看见导轨、齿圈、支架、铆钉和导线。门内外共用以门框为原点的透视投影。设备位置沿用实际实验台坐标，镜头在第 9.63 秒左右跨过门面，连续经过弧形导轨、纸页和窗格投影。只在抵达后短暂合眼，保留原有回头、醒转、字幕和跳过时点。

[实验室实拍工具](../../tools/capture/capture_portal_device.gd)和[连续校园测试](../../tests/suites/continuous_campus.gd)分别检查常态设备与拍摄路径。[档案回放](../../tests/suites/archive_art.gd)核对倒拖后摄像机和纸页姿态，出门、取消与倒拖都恢复近裁面和显示层。

[实验室现场](../../pictures/档案精修/README.md#实验室现场)还原待机、图纸备妥与开门。待机时保留金属层次，琥珀色灯沿外缘分布，门打开后换成内圈的冷光。[14 秒回放](../../pictures/档案精修/穿过传送门.mp4)以 60 帧每秒采样。真实帧时需另测。

[跨过门沿](../../pictures/档案精修/README.md#跨过门沿)时保持涡流中心闭合。用视点越过门面后的距离驱动出口形态和光轨亮度，避免切换显示层时教室突然出现。检查 4∶3 和 21∶9 的画面边角以及倒拖后的开度与光轨。

Forward+ 低档 844 × 390 从实验室进入过场，拍到醒转后取消，装置和玩家相机正确恢复。另在第 10.78 秒从档案提前退出。取帧工具若在后台读取教室模型时立即结束进程，会留下一个待清理的引用。让 [SceneWarmup](../../game/presentation/cinematics/scene_warmup.gd) 完成已有请求后，通道、投影网格和线圈的弱引用全部失效，退出时无对象泄漏警告。旧版及本版的 Forward+ 详细日志均有同一条 BLUR_TAPS 名称提示。

### 现场与独立布景

已将主线更新到 [3e666cc5](https://github.com/wd-fz/wdfz/commit/3e666cc517548053730c7b3fe0bf5aff410ee97f) 的分帧准备流程。保留首轮取图基线和相同进度，按场景核对档案重看、现场入口和独立演出，前兆沿用对应演出的开头。没有调整事件条件、可操作驾驶、配音、存档、档案解锁、图鉴、成就、积分或速通路线。无新增玩法条目。

| 检查位置 | 修改与读图 |
| --- | --- |
| [现场回放](../../pictures/档案精修/README.md#现场回放) | 线缆、门窗五金、镜内后座和车玻璃按各自的物体坐标布置。检查车内手部和来人、敲门时的活扣、落雪随袖口翻转。 |
| [独立布景](../../pictures/档案精修/README.md#独立布景) | 近处的蛾有前后翅、眼斑和触须。桌面延长时餐具保留大小。教室背签避开转头后的下巴。门扇各带一组传感器。 |
| [低画质宽屏](../../pictures/档案精修/README.md#低画质宽屏) | 关闭晃动，减弱闪光，检查纸面与字幕是否重叠、蛾翼是否翻面、手臂是否遮住窗内的人。 |
| 几何与退出 | [现场](../../tests/suites/death_in_place.gd)、[独立布景](../../tests/suites/death_redesign.gd)与[档案](../../tests/suites/archive.gd)检查临时节点有有效网格且隶属当前演出。[验收断言](../../tests/suites/archive_art.gd)核对新布景没有碰撞体。实验室沿用原交互位置，穿门使用独立相机。 |

Linux、Godot 4.7.2、llvmpipe。Compatibility 960 × 540 及低档 844 × 390，实验室 1280 × 720。穿越另查 Vulkan Mobile 844 × 390。结局、连续校园、现场、天气、独立布景及档案联合复测通过 7,690 项检查。这些结果仅覆盖定时采样和脚本驱动的路线。自然长局、真机视野及 GPU 帧时仍待验证。

## 复核方式

使用 Godot 4.7.2，先导入项目。横屏回放的编号取当前档案顺序，脚本默认覆盖全部死亡条目和独立敲门条目。自选取帧比例为 0 到 1 的小数，画质设置取 0 到 4。用 `--character=lin`、`qiao`、`shen` 或 `xu` 固定演出角色，省略该参数时按条目轮换。`--size=960x540` 指定输出分辨率，`--steady` 关闭晃动、镜头动态和扭曲，`--reduced` 选择减少闪光。省略自选比例时，桌面输出五帧，`--mobile` 或 `--reduced` 单取 72% 帧。图像输出在 `build/previews/death-direction/`。

```sh
python tools/check.py --static-only
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_direction.gd -- --only=1,2,6,7,11,16,17,18,19,20,28,35 --quality=1
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_death_direction.gd -- --only=17,18 --samples=.25,.48,.64,.72,.80 --mobile --reduced
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_death_direction.gd -- --only=19,20 --character=lin --quality=0 --samples=.49,.66,.817 --mobile --reduced
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_direction.gd -- --only=21,24 --size=960x540 --quality=2 --samples=.22,.32,.45,.55,.74,.83
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_direction.gd -- --only=22,23 --size=960x540 --quality=2 --samples=.025,.057,.22,.51,.641,.844,.90
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_death_direction.gd -- --only=22,23 --quality=0 --steady --mobile --reduced --samples=.519,.628,.895
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_direction.gd -- --only=14,19,20,21,22,23,24 --quality=0 --verify-flash
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_direction.gd -- --only=9,35,36 --quality=2 --size=960x540 --character=xu --samples=.012,.083,.149,.219,.285,.342,.397,.464,.52,.572,.629,.686,.71,.748,.776,.812,.852,.88,.922,.97
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_death_direction.gd -- --only=9,35,36 --quality=0 --mobile --steady --reduced --character=qiao --samples=.149,.342,.464,.629,.776,.97
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_direction.gd -- --only=9,35,36 --quality=0 --verify-flash
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_direction.gd -- --only=3,4,5,32,33,34 --quality=2 --size=960x540 --samples=.02,.11,.18,.24,.31,.37,.42,.48,.54,.59,.65,.69,.74,.78,.82,.86,.90,.94,.98
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_death_direction.gd -- --only=3,4,5,32,33,34 --quality=0 --mobile --steady --reduced --character=qiao --samples=.11,.37,.54,.65,.74,.82,.9,.94
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_direction.gd -- --only=3,4,5,32,33,34 --quality=0 --verify-flash
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_direction.gd -- --only=8,10 --quality=2 --size=960x540 --samples=.02,.11,.18,.24,.31,.37,.42,.48,.54,.59,.65,.69,.74,.78,.82,.86,.90,.94,.98
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_death_direction.gd -- --only=8,10 --quality=0 --mobile --steady --reduced --character=qiao --samples=.11,.24,.37,.48,.57,.64,.715,.79,.84,.88,.92,.965
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_direction.gd -- --only=8,10 --quality=0 --verify-flash
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_onsite.gd -- --site=trash
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_onsite.gd -- --site=drown
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_direction.gd -- --only=12 --quality=2 --size=960x540 --samples=.02,.11,.18,.24,.31,.37,.42,.48,.54,.59,.65,.69,.74,.78,.82,.86,.90,.94,.98
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_death_direction.gd -- --only=12 --quality=0 --mobile --steady --reduced --character=qiao --samples=.11,.24,.37,.48,.57,.64,.715,.79,.84,.88,.92,.965
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_direction.gd -- --only=12 --quality=0 --verify-flash
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_onsite.gd -- --site=follow
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_direction.gd -- --only=13 --quality=2 --size=960x540 --samples=.02,.11,.18,.24,.31,.37,.42,.48,.54,.59,.65,.69,.74,.78,.82,.86,.90,.94,.98
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_death_direction.gd -- --only=13 --quality=0 --mobile --steady --reduced --character=qiao --samples=.11,.24,.37,.48,.57,.64,.715,.79,.84,.88,.92,.965
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_direction.gd -- --only=13 --quality=0 --verify-flash
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_onsite.gd -- --site=ring
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_direction.gd -- --only=15 --quality=2 --size=960x540 --character=shen --samples=.02,.11,.18,.24,.31,.37,.42,.48,.54,.59,.65,.69,.74,.78,.82,.86,.90,.94,.98
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_death_direction.gd -- --only=15 --quality=0 --mobile --steady --reduced --character=qiao --samples=.11,.24,.37,.48,.57,.64,.715,.79,.84,.88,.92,.965
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_direction.gd -- --only=13,15 --quality=0 --verify-flash
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_onsite.gd -- --site=twin
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_death_direction.gd -- --only=29,30,31 --quality=2 --size=960x540 --character=shen --samples=.04,.09,.133,.195,.254,.314,.38,.469,.506,.555,.61,.673,.74,.791,.858,.92,.982
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_death_direction.gd -- --only=29,30,31 --quality=0 --mobile --steady --reduced --character=xu --samples=.168,.327,.485,.566,.686,.77,.875
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_death_direction.gd -- --only=29,30,31,35 --quality=0 --verify-flash
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_death_onsite.gd -- --site=snow_weather
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_death_onsite.gd -- --site=frost_weather
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_death_onsite.gd -- --site=fog_weather
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_double.gd
```

驾驶实况用隔离存档将车放到判定点前，由一次驾驶输入触发。输出在 `build/previews/death-onsite/`，分别检查出事前、演出中九个进度和结算时的相机归属。这个步骤没有经过完整驾驶路线。

```sh
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_onsite.gd -- --drive=drive_crash
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_onsite.gd -- --drive=drive_caught
godot --path . --rendering-method mobile --script res://tools/capture/capture_death_onsite.gd -- --drive=drive_return_school
```

开场取帧使用独立存档。第一条进入完整镜头，第二条从答题开始，第三条检查横屏低档、固定镜头与减闪。输出在 `build/previews/opening/`。

```sh
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_opening.gd -- --character=lin
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_opening.gd -- --exam --character=shen
godot --path . --rendering-method gl_compatibility --script res://tools/capture/capture_opening.gd -- --exam --compact --character=xu
```

自动检查见 [现场几何与还原](../../tests/suites/death_in_place.gd)、[回放起点和取景](../../tests/suites/death_direction.gd)和[起身、书本与切镜](../../tests/suites/presentation.gd)。软件渲染取帧用于核对遮挡、姿态和文字。自然触发、真实 GPU 帧时间、耳机听感、移动端触控与完整路线另行记录，见 [R-010 和 R-012](../../review/2026-12-07.md)。
