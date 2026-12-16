---
id: 1
type: story
title: "扫描工单树并报告健康问题"
okrs: []
invariants: ["INV-1", "INV-2"]
context: []
after: ["epic-ticket-transition-validator"]
refined: false
hitl: false
risk: medium
---

<!-- 独立的 backlog/ 故事：单故事能力不升格为史诗，使用本地 REQ-01.. ID。细化稿，待人批准 Requirements 与 Verification 后改 refined: true。 -->

# 扫描工单树并报告健康问题

## Description

本故事交付一个只读的工单树健康检查：人在命令行指向一个或多个工单树目录，得到每条问题所在的文件、故事和检查项，以及按检查项汇总的问题数。它先证明风险最高的路径——按现有校验器的状态定义读懂真实的 `tickets.toml` 与故事状态，并把"现有 55 个测试一个不少"钉住；自动修复工单文件留给范围外的后续决定。

## Requirements

- **REQ-01 — 解析失败：** IF 某个 `tickets.toml` 无法解析，THEN 健康检查 shall 报告该文件路径及解析错误的位置。
- **REQ-02 — 解析失败不中断：** IF 某个 `tickets.toml` 无法解析，THEN 健康检查 shall 继续检查其余工单树。
- **REQ-03 — 非法状态值：** IF 某张故事的 status 不在校验器定义的八个状态之内，THEN 健康检查 shall 报告该故事及其实际 status 值。
- **REQ-04 — 悬空依赖引用：** IF 某张故事的依赖引用指向不存在的条目、故事或史诗，THEN 健康检查 shall 报告该故事及该引用。
- **REQ-05 — 可构建状态：** 健康检查 shall 把 `ready-for-dev`、`in-progress`、`in-review`、`built`、`blocked`、`done` 视为可构建状态。
- **REQ-06 — 未细化却可构建：** IF 某张 `refined` 为 false 的故事处于可构建状态，THEN 健康检查 shall 报告该故事及其状态。
- **REQ-07 — done 缺验收记录：** IF 某张故事的状态为 done 且缺少验收记录字段，THEN 健康检查 shall 报告该故事。
- **REQ-08 — 汇总报告：** WHEN 检查结束，THEN 健康检查 shall 输出问题总数和每个检查项的问题数。
- **REQ-09 — 问题明细：** 报告中的每条问题 shall 指明所在文件、故事、检查项和说明。
- **REQ-10 — 零问题：** WHEN 被检查的工单树没有任何问题，THEN 健康检查 shall 报告问题总数为零。
- **REQ-11 — 健康样本测试：** 测试集 shall 包含一份健康的工单树样本，并断言健康检查对其报告零问题。
- **REQ-12 — 问题样本测试：** 测试集 shall 包含一份有问题的工单树样本，对 REQ-01、REQ-03、REQ-04、REQ-06、REQ-07 各覆盖至少一个问题并断言逐项报告。
- **REQ-13 — 现有测试不回归：** WHEN 在仓库根目录运行 `python3 -m unittest`，THEN 全部单元测试 shall 通过，且运行数不少于 55 个。

## Invariants & Boundaries

- **INV-1 — 单一状态来源：** 健康检查 shall 从现有校验器导入状态清单，不另行定义状态值。
- **INV-2 — 只用标准库：** 健康检查 shall 只使用 Python 标准库运行，不依赖任何第三方包。
- Must not change: 健康检查 shall 不修改任何工单文件。
- Non-goal: 自动修复工单文件（源需求第 6 项）。修复会改写规格事实源，且每项检查的修复方式未定（见 Open question）；本故事只读。
- Non-goal: 修改或扩展现有校验器 `ticket_transition_validator.py` 的判定规则；本故事只导入它的状态清单。
- Non-goal: 报告的视觉排版（终端表格、Markdown 或 JSON）；JSON 模式已由源需求 issue-1797415560625094396 定下，见 Notes 的 Decision（2026-12-16），由条目 2 承接。

## Verification

| 用例 / ID | 输入 / 条件 | 预期可观察输出 | 检查方法 |
| --- | --- | --- | --- |
| REQ-01 | 一份 `tickets.toml` 含非法 TOML 语法 | 一条问题指明该文件路径与出错行 | 单元测试 |
| REQ-02 | 两个工单树，其中一个 `tickets.toml` 无法解析 | 另一个工单树的检查结果照常出现 | 单元测试 |
| REQ-03 | 一张故事的 status 为 `reopen` | 一条问题指明该故事与 `reopen` | 单元测试 |
| REQ-03 | 一张故事的 status 为 `blocked` | 该故事不因状态被报告 | 单元测试 |
| REQ-04 | 一条目 `after = [7]`，而同级没有 id 7 | 一条问题指明该故事与引用 `7` | 单元测试 |
| REQ-04 | 一条目 `after = ["epic-ticket-transition-validator"]`，目录存在 | 该引用不被报告 | 单元测试 |
| REQ-05, REQ-06 | 一张故事 `refined: false`，状态 `built` | 一条问题指明该故事与 `built` | 单元测试 |
| REQ-05, REQ-06 | 一张故事 `refined: false`，状态 `draft` | 该故事不因此被报告 | 单元测试 |
| REQ-07 | 一张故事状态 `done`，缺少验收记录字段 | 一条问题指明该故事 | 单元测试 |
| REQ-08, REQ-09 | 上述问题样本 | 问题总数等于明细条数，每个检查项各有计数，每条明细含文件、故事、检查项、说明 | 单元测试 |
| REQ-10, REQ-11 | 健康样本工单树 | 问题总数 0 | 单元测试 + 命令行 |
| REQ-12 | 测试集用例清单 | 五个检查项各至少一个问题用例 | 人工对照清单 |
| REQ-13 | 仓库根目录 `python3 -m unittest` | 全部通过，`Ran N tests` 中 N ≥ 55 | 命令行 |
| INV-1 | 源码检索 `draft`、`dropped` 等状态字面量 | 只出现在现有校验器中，健康检查代码不重复定义 | 人工检查 |
| INV-2 | 未安装第三方包的 Python 环境 | 健康检查与测试均正常运行 | 干净环境运行 |

Verify: 在仓库根目录运行构建者交付的运行命令检查真实的 `epic-ticket-transition-validator/` 目录，报告的每条问题都能在对应工单文件中人工找到依据；对健康样本运行同一命令，看到问题总数 0；`python3 -m unittest` 全部通过且运行数不少于 55。

## References

- requirement — backlog/requirement-issue-1797328684733985824.md，章节 原文
- validator — ticket_transition_validator.py，章节 `STATUSES`（当前只在分支 `feature/requirement-1-20261215-0736`，尚未合入 main）
- 工单树样本 — epic-ticket-transition-validator/tickets/tickets.toml（同上分支；条目没有 status 键，status 在 plan-1-cli-validate-transitions.md 的 frontmatter）

## Notes

- Assumption: 2026-12-15 故事的 status 读自计划文件 `plan-*.md` frontmatter 的 `status`，而不是 `tickets.toml`（源需求写的是 tickets.toml 里的 status，与现有工单树不符）；未确认前不开始，见条目的 `unknown`。
- Assumption: 2026-12-15 `blocked` 读作可构建状态，因为它只能从 in-progress 进入；因此 `refined: false` 且 `blocked` 的故事报问题（REQ-05）。
- Assumption: 2026-12-15 "悬空引用"读作 `tickets.toml` 条目的 `after` 与故事文件 frontmatter 的 `after`、`parent` 中指向不存在对象的引用。
- Assumption: 2026-12-15 自动修复（源需求第 6 项）切到本故事之外：它改写规格事实源，且 done 缺验收记录无法由程序补全；待用户决定后另立故事。用户确认后改记为带日期的 Decision。
- Assumption: 2026-12-15 源需求的"55 个测试"按当前分支 `test_ticket_transition_validator.py` 的 55 个用例计。
- Assumption: 2026-12-15 运行环境为 Python 3.11+（标准库 `tomllib` 自 3.11 起提供）；当前构建环境为 Python 3.11.2。
- Open question: done 故事的"验收记录"是哪个字段、写在哪个文件里？现有工单树没有这样的字段；未答复前 REQ-07 无法构建，条目保持 `unknown` 门控。负责人：用户 / John（PM）。
- Decision: 2026-12-16 报告呈现格式由源需求 issue-1797415560625094396（平台工作项）定下：现有纯文本报告保持不变，另加 `--format json` 结构化输出，落在 backlog/story-json-output-health-check.md（条目 2）；本故事（条目 1）的 Non-goal 仍然成立，文本报告不再另做排版决定。
- Open question: 自动修复是否要做？若要做，各检查项的修复规则（删悬空引用、退回 draft、补空验收字段……）与备份/预览方式是什么？负责人：用户 / John（PM）。
- 预期发现：按分支 `feature/requirement-1-20261215-0736` 的现状，真实工单树里的 S1 故事为 `refined: false` 而计划状态为 `built`，REQ-06 会报告它；是否把该故事改为 `refined: true` 由人决定（构建者交接已提出），不在本故事内改动。
