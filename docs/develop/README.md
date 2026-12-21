# 开发进度看板

[线上入口](https://wd-fz.github.io/wdfz/develop/)（现跳转至 play.wd-fz.org/develop/） · [审查主表](../../review/2026-12-07.md) · [发布流程](../../.github/workflows/pages.yml) · [界面截图](../../pictures/开发看板美化/README.md)

从仓库根目录运行以下命令，浏览 /develop/。本地可沿用 Web 导出目录的 hall.jpg。Pages 先验证原 gh-pages 游戏和 Wiki，再从相同 main 提交构建看板，手动重新发布也保留看板。

```sh
GITHUB_SHA=$(git rev-parse HEAD) python3 -I docs/develop/build.py build/site/develop
python3 -m http.server --bind 127.0.0.1 --directory build/site 8080
node docs/develop/check.js http://127.0.0.1:8080/develop/ [截图目录]
```

`check.js` 需要 Playwright 与 Chromium，期望值从 data.json 计算；传入截图目录时同时保存桌面与手机截图。build.py 只发布 index.html、style.css、app.js 和生成的 data.json，检查脚本不上线。

1. 主表每个 R 编号保留一行，优先级和状态由构建读取。新增编号同时在 records.json 增加同名对象。两边不一致将阻止部署。保留旧历史，局部完成归未完成。
2. version 为关联验收批次，不等同首次引入版本。按实际变化更新 title、module、version、pr 数组、reply 和 criteria。links 键是中文名称，值是相对 wd-fz/wdfz 的 GitHub 路径，如 issues/123、commit/完整哈希、actions/runs/编号、releases/tag/标签或 blob/哈希/路径。无具体 Issue 时页面只提供编号检索。运行证据记录设备、提交、条件、测试结果和限制。自动化与真机分开。
3. 在 app.js 核对三个常量：NEWS 是带日期的开发动态（时间线，新到旧），KNOWN 是发行接口不可用时显示的已核实正式版与快照，CI 是检查范围。发行页按需读取公开 API，失败或限流时显示 KNOWN 并改为离线提示。所有摘要、链接与生成的 data.json 必须经过公开性检查，不收录保密信息。
4. 页面分进度总览、审查与整改、版本与 CI 三个分区。统计卡、整体进度条、按模块／优先级／关联版本的分布条与表格共用同一份数据；统计卡和分布条点击即筛选，筛选写入网址参数（q、version、module、status、priority）。状态色在 style.css 的 --ok、--wait、--open，改色须重新做色觉模拟校验（深色卡片上两两 ΔE ≥ 8，对比度 ≥ 3:1），状态始终配图标和文字。
5. 运行 check.js 覆盖筛选组合、网址参数、分布悬停与键盘、详情与焦点返回、分区返回、空结果、发行离线回退、数据载入失败、手机窄屏与底部弹层；再人工看一遍手机浏览器。main 上的本站目录、审查主表或 Pages 工作流变更触发部署。核对 Actions、页面基线和计数，确认游戏与 Wiki 不受影响。
