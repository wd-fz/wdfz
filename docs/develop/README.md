# 开发进度看板

[线上入口](https://wd-fz.github.io/wdfz/develop/) · [审查主表](../../review/2026-12-07.md) · [发布流程](../../.github/workflows/pages.yml)

从仓库根目录运行以下命令，浏览 /develop/。本地可沿用 Web 导出目录的 hall.jpg。Pages 先验证原 gh-pages 游戏和 Wiki，再从相同 main 提交构建看板，手动重新发布也保留看板。

```sh
GITHUB_SHA=$(git rev-parse HEAD) python3 -I docs/develop/build.py build/site/develop
python3 -m http.server --bind 127.0.0.1 --directory build/site 8080
```

1. 主表每个 R 编号保留一行，优先级和状态由构建读取。新增编号同时在 records.json 增加同名对象。两边不一致将阻止部署。保留旧历史，局部完成归未完成。
2. version 为关联验收批次，不等同首次引入版本。按实际变化更新 title、module、version、pr 数组、reply 和 criteria。links 键是中文名称，值是相对 wd-fz/wdfz 的 GitHub 路径，如 issues/123、commit/完整哈希、actions/runs/编号、releases/tag/标签或 blob/哈希/路径。无具体 Issue 时页面只提供编号检索。运行证据记录设备、提交、条件、测试结果和限制。自动化与真机分开。
3. 在 app.js 核对带日期的开发动态、发行历史回退及 CI 范围。发行页按需读取公开 API，失败时显示已核实的历史版本。所有摘要、链接与生成的 data.json 必须经过公开性检查，不收录保密信息。
4. 检查筛选组合、复制网址、详情、返回、空结果、发行离线提示及手机窄屏。main 上的本站目录、审查主表或 Pages 工作流变更触发部署。核对 Actions、页面基线和计数，确认游戏与 Wiki 不受影响。
