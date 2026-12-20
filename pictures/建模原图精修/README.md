# 里世界 · 原图复核

三列从左至右为审定图、修改前的 Godot 渲染、本轮 Godot 渲染。两次使用相同机位和灯光。前一版为 `63e08de`，所有对照图片仅用于评审。

## 人物

| 参考图 | 三列复拍 | 双侧 15°、30°、45°、60°、75° 及正侧背面 |
| --- | --- | --- |
| 林澈、沈墨 | [R01、R02](R01-R02.jpg) | [主角转面](angles-1.jpg) |
| 乔禾、许棠 | [R03、R04](R03-R04.jpg) | [主角转面](angles-1.jpg) |
| 同班男生、女生 | [R05](R05.jpg) | [同学及教师转面](angles-2.jpg) |
| 现实教师 | [R06](R06.jpg) | [同学及教师转面](angles-2.jpg) |

[具体改动及局限](../../docs/建模与原图差异标注.md) · [生成及检查方法](../../tools/remodel/README.md#复拍人物与同班坐姿)

### 轮廓交并比

使用 `mismatch_marks.py` 的原图窗口和掩膜函数，每一格按修改前渲染初始化 GrabCut，随机种子 17。前后共用这同一张参考掩膜。下表保留所有窗口，包括没有改善的格子。光照、阴影、表情和颜色不能用轮廓重合度代替。

| 编号 | 取景 | 修改前 | 本轮 |
| --- | --- | ---: | ---: |
| R01 | lin-front | 0.93843 | 0.93843 |
| R01 | lin-side | 0.92087 | 0.92102 |
| R01 | lin-back | 0.91300 | 0.91300 |
| R01 | lin-close | 0.93767 | 0.93769 |
| R02 | shen-front | 0.88806 | 0.88826 |
| R02 | shen-side | 0.77287 | 0.77294 |
| R02 | shen-back | 0.84618 | 0.84601 |
| R02 | shen-close | 0.96208 | 0.95786 |
| R03 | qiao-front | 0.91011 | 0.91013 |
| R03 | qiao-side | 0.94276 | 0.94285 |
| R03 | qiao-back | 0.93719 | 0.93719 |
| R03 | qiao-close | 0.96278 | 0.96278 |
| R04 | xu-front | 0.95090 | 0.95064 |
| R04 | xu-side | 0.85125 | 0.85663 |
| R04 | xu-back | 0.91275 | 0.91369 |
| R04 | xu-close | 0.93615 | 0.94293 |
| R06 | teacher-front | 0.92353 | 0.92362 |
| R06 | teacher-side | 0.94226 | 0.94226 |
| R06 | teacher-back | 0.91295 | 0.91310 |
| R06 | teacher-close | 0.97061 | 0.97082 |
| R05 | class_boy-front | 0.87410 | 0.87652 |
| R05 | class_boy-side | 0.88982 | 0.89263 |
| R05 | class_boy-back | 0.87379 | 0.87471 |
| R05 | class_boy-close | 0.96848 | 0.97518 |
| R05 | class_girl-front | 0.87885 | 0.87875 |
| R05 | class_girl-side | 0.88640 | 0.88621 |
| R05 | class_girl-back | 0.91444 | 0.91452 |
| R05 | class_girl-close | 0.95057 | 0.95196 |

## 实体

[巡察者、车库和走廊黑影](X01-X03.jpg) · [教师和同学](X04-X05.jpg) · [坐姿、围墙伏影及场景接触](X05-X06.jpg)

前三列保留原机位。X06 的原机位裁掉手指，第三张下方另附完整围墙复拍。X07 沿用先前的[贴窗](../../review/evidence/portrait-1216/pane-window.jpg)与[镜面](../../review/evidence/portrait-1216/pane-mirror.jpg)记录。下表按人物段的固定参考掩膜测量，同一张图包含的墙、桌等背景会影响结果。

| 编号 | 取景 | 修改前 | 本轮 |
| --- | --- | ---: | ---: |
| X01 | patroller-front | 0.87844 | 0.88532 |
| X01 | patroller-side | 0.85392 | 0.85184 |
| X01 | patroller-back | 0.89843 | 0.90440 |
| X01 | patroller-angled | 0.88154 | 0.89150 |
| X02 | roam-front | 0.86215 | 0.86167 |
| X02 | roam-side | 0.82943 | 0.82784 |
| X02 | roam-back | 0.83569 | 0.83575 |
| X02 | roam-angled | 0.94140 | 0.94288 |
| X03 | corridor-front | 0.78524 | 0.78956 |
| X03 | corridor-side | 0.78413 | 0.78500 |
| X03 | corridor-back | 0.80388 | 0.80426 |
| X03 | corridor-angled | 0.83952 | 0.84369 |
| X04 | teacher-front | 0.83804 | 0.85141 |
| X04 | teacher-side | 0.75228 | 0.75190 |
| X04 | teacher-back | 0.80869 | 0.81846 |
| X04 | teacher-angled | 0.92287 | 0.91076 |
| X05 | person-front | 0.79924 | 0.79972 |
| X05 | sit-side | 0.60131 | 0.60217 |
| X05 | person-back | 0.83626 | 0.83842 |
| X05 | person-angled | 0.95267 | 0.95088 |
| X06 | perimeter-front | 0.82576 | 0.83035 |
| X06 | perimeter-wall | 0.59139 | 0.50941 |
| X06 | perimeter-back | 0.79020 | 0.79717 |
| X06 | perimeter-angled | 0.85520 | 0.85048 |
