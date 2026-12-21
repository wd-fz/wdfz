# 开发进度看板

[线上入口](https://wd-fz.github.io/wdfz/develop/)（现跳转至 play.wd-fz.org/develop/） · [审查主表](../../review/2026-12-07.md) · [发布流程](../../.github/workflows/pages.yml) · 界面截图：[美化](../../pictures/开发看板美化/README.md)、[动效与交互](../../pictures/开发看板动效与交互/README.md)

从仓库根目录运行以下命令，浏览 /develop/。本地可沿用 Web 导出目录的 hall.jpg。Pages 先验证原 gh-pages 游戏和 Wiki，再从相同 main 提交构建看板，手动重新发布也保留看板。

```sh
GITHUB_SHA=$(git rev-parse HEAD) python3 -I docs/develop/build.py build/site/develop
python3 -m http.server --bind 127.0.0.1 --directory build/site 8080
node docs/develop/check.js http://127.0.0.1:8080/develop/ [截图目录]
```

`check.js` 需要 Playwright 与 Chromium，期望值从 data.json 计算，每步等动画结束再断言；传入截图目录时同时保存桌面与手机截图。Chromium 整页截图会关闭触控模拟，所以触屏页面用加高视口截整页。build.py 只发布 index.html、style.css、app.js 和生成的 data.json，检查脚本不上线。

1. 主表每个 R 编号保留一行，优先级和状态由构建读取。新增编号同时在 records.json 增加同名对象。两边不一致将阻止部署。保留旧历史，局部完成归未完成。
2. version 为关联验收批次，不等同首次引入版本。按实际变化更新 title、module、version、pr 数组、reply 和 criteria。links 键是中文名称，值是相对 wd-fz/wdfz 的 GitHub 路径，如 issues/123、commit/完整哈希、actions/runs/编号、releases/tag/标签或 blob/哈希/路径。无具体 Issue 时页面只提供编号检索。运行证据记录设备、提交、条件、测试结果和限制。自动化与真机分开。
3. 在 app.js 核对三个常量：NEWS 是带日期的开发动态（时间线，新到旧），KNOWN 是发行接口不可用时显示的已核实正式版与快照，CI 是检查范围。发行页按需读取公开 API，失败或限流时显示 KNOWN 并改为离线提示。所有摘要、链接与生成的 data.json 必须经过公开性检查，不收录保密信息。
4. 页面分进度总览、审查与整改、版本与 CI 三个分区。统计卡、整体进度条、按模块／优先级／关联版本的分布条与表格共用同一份数据；统计卡和分布条点击即筛选。表格列头可排序，首次点击用该列常用方向（优先级高在前、版本新在前），再点反向；手机改用排序下拉框。已选条件以标签列出、可逐个移除，“清除筛选”后在原处提供撤销。筛选、排序和打开的事项都写入网址参数：q、version、module、status、priority、sort（反向加 `-`，如 `-version`）、item。详情桌面为右侧抽屉，手机为底部弹层，可按住把手下拉关闭；上一项／下一项沿打开时的列表走：总览为当前筛选与排序后的表格，审查页为展开分组中的卡片。状态色在 style.css 的 --ok、--wait、--open，改色须重新做色觉模拟校验（深色卡片上两两 ΔE ≥ 8，对比度 ≥ 3:1），状态始终配图标和文字。
5. 动效约定：缓动统一用 style.css 的 --ease、--ease-in、--spring；动画优先用 transform、translate、scale、opacity、clip-path，少动尺寸；分组收拢用 grid-template-rows 的 0fr／1fr。入场只在首次载入播放一次，页面上不留常驻循环动画。分区隐藏再显示时样式动画会从头播放，所以入场动画挂在 first 类上、载入后移除；新出现元素的一次性弹出（筛选标签、撤销提示、空结果、搜索清除按钮）挂在 pop 类上，播完或被中断即移除。脚本动画先判断 `reduced()`，样式表里减少动态效果时一律关闭动画与过渡（含遮罩）。弹窗关闭统一走 `dismiss()`，先播离场动画再关闭；分区切换用视图过渡并按分区顺序决定位移方向，不支持时退回为新分区淡入滑入。
6. 快捷键：/ 搜索，1／2／3 切换分区，j／k 或 ↓／↑ 在行和卡片间移动，Enter 打开详情，详情内 ←／→ 切换，Esc 关闭或清除搜索词，? 打开说明。在输入框、下拉框里输入、按着修饰键、输入法组字或有弹窗打开时不响应；触屏不显示快捷键按钮和 / 提示。新增快捷键时同步更新 index.html 里的说明弹窗和对应元素的 aria-keyshortcuts。
7. 运行 check.js（83 项）覆盖：入场结束后无常驻动画、回到总览不重播入场；筛选组合、网址参数与还原；分布悬停与键盘；列头排序、筛选标签、清除与撤销、搜索高亮与结果播报、继续输入时空结果不闪动；详情抽屉的上一项／下一项、末项提示、复制链接、浏览器前进后退、深链接与焦点返回；审查分组折叠；快捷键与说明弹窗；分区返回与回到顶部；空结果、发行离线回退、数据载入失败；减少动态效果；手机窄屏、排序下拉、底部弹层与下拉关闭。再人工看一遍手机浏览器。main 上的本站目录、审查主表或 Pages 工作流变更触发部署。核对 Actions、页面基线和计数，确认游戏与 Wiki 不受影响。
