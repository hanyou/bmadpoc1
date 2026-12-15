---
type: epic
title: "工单状态流转校验器：判定每条流转是否合法，并让人看到结果"
invariants: ["INV-1", "INV-2"]
sources: ["epic-ticket-transition-validator/requirement-issue-1797320129067746144.md"]
companions: []
after: []
refined: true
risk: high
---

<!-- 独立史诗（单能力产品）。Requirements 由源需求派生；每个事实只在这里写一次，故事只引用 `REQ-NN` / `INV-N`。 -->

# 工单状态流转校验器

## Description

源需求（`issue-1797320129067746144`）要一个命令行小工具：输入工单流转记录，判定合法或不合法并说明违反了哪条规则，支持批量并汇总，附带单元测试，再配一个方便查看结果的 Web 界面。本史诗交付后，团队有且只有一个判定规则来源，人和 Agent 都能在推进工单前先问它一句。

本史诗范围内用到的名词：

- **流转记录**：一张工单的一次状态变更，含工单 id、原状态、新状态、操作者类型（`human` 或 `agent`）。
- **八个状态**：`draft`、`ready-for-dev`、`in-progress`、`in-review`、`built`、`done`、`blocked`、`dropped`。
- **终态**：`done` 与 `dropped`。
- **校验器**：本史诗交付的判定逻辑；命令行与 Web 界面都是它的入口。

## Outcome

推进工单的人和 Agent 在改动状态之前先得到一个可信的"合法 / 不合法"答复，违反规则时知道违反了哪一条；`done` 只能由人标记这条硬规则由工具而不只是由自觉来守住。

## Invariants

- **INV-1 — 只用标准库：** 校验器 shall 只使用 Python 标准库运行，不依赖任何第三方包。
- **INV-2 — 仓库根目录：** 校验器的代码文件与测试文件 shall 位于仓库根目录。

## Requirements

- **REQ-01 — 正常推进：** WHEN 原状态与新状态是 draft → ready-for-dev → in-progress → in-review → built → done 中相邻的两个状态，THEN 校验器 shall 判定该流转合法。
- **REQ-02 — 进入 blocked：** WHEN 原状态为 in-progress 且新状态为 blocked，THEN 校验器 shall 判定该流转合法。
- **REQ-03 — 解除 blocked：** WHEN 原状态为 blocked 且新状态为 in-progress，THEN 校验器 shall 判定该流转合法。
- **REQ-04 — 放弃：** WHEN 原状态不是终态且新状态为 dropped，THEN 校验器 shall 判定该流转合法。
- **REQ-05 — 终态不再流转：** IF 原状态为终态，THEN 校验器 shall 判定该流转不合法，并指明"终态不能再流转"。
- **REQ-06 — 未列出的流转：** IF 原状态与新状态不构成 REQ-01 至 REQ-04 所列的任一流转，THEN 校验器 shall 判定该流转不合法，并指明所违反的规则。
- **REQ-07 — Agent 标 done 被拒：** IF 新状态为 done 且操作者类型为 agent，THEN 校验器 shall 判定该流转不合法，并指明"done 只能由人标记"。
- **REQ-08 — 人标 done：** WHEN 原状态为 built、新状态为 done 且操作者类型为 human，THEN 校验器 shall 判定该流转合法。
- **REQ-09 — 不认识的输入：** IF 原状态或新状态不是八个状态之一，或操作者类型不是 human 或 agent，THEN 校验器 shall 判定该记录不合法，并指明不合法的字段。
- **REQ-10 — 批量逐条判定：** WHEN 输入包含多条流转记录，THEN 校验器 shall 对每条记录独立判定并给出每条的结果与原因。
- **REQ-11 — 批量汇总：** WHEN 批量校验结束，THEN 校验器 shall 输出汇总，包含总条数、合法条数与不合法条数。
- **REQ-12 — 单元测试覆盖：** 测试集 shall 为正常推进、跳级、终态再流转、blocked 进出、Agent 标 done 被拒五类情况各包含至少一个用例。
- **REQ-13 — Web 界面显示逐条结果：** WHEN 一条或多条流转记录经校验器判定，THEN Web 界面 shall 显示每条记录的工单 id、原状态、新状态、操作者类型、判定与所违反的规则。
- **REQ-14 — Web 界面显示汇总：** WHEN 多条流转记录的判定在 Web 界面上显示，THEN Web 界面 shall 显示总条数、合法条数与不合法条数。
- **REQ-15 — 同一判定：** IF 同一条流转记录分别经命令行与 Web 界面校验，THEN Web 界面 shall 显示与命令行相同的判定与原因。

## Story Coverage Matrix

| 故事 | 粗粒度纵向切片 | 覆盖的需求 | 约束性不变约束 | 推动的 OKR |
| --- | --- | --- | --- | --- |
| **S1** | 在命令行提交一条或多条流转记录，得到每条的判定、原因与批量汇总，并附带覆盖五类情况的单元测试 | REQ-01, REQ-02, REQ-03, REQ-04, REQ-05, REQ-06, REQ-07, REQ-08, REQ-09, REQ-10, REQ-11, REQ-12 | INV-1, INV-2 | — |
| **S2** | 人在浏览器里提交流转记录并查看每条的判定、原因与汇总 | REQ-13, REQ-14, REQ-15 | INV-1, INV-2 | — |

## Done when

- 在仓库根目录运行命令行，对记录（`built` → `done`，操作者 `agent`）输出不合法并指明"done 只能由人标记"，对（`built` → `done`，操作者 `human`）输出合法（REQ-05、REQ-07、REQ-08）。
- 一次批量校验输出每条记录的判定与原因，以及总条数、合法条数、不合法条数（REQ-10、REQ-11）。
- `python3 -m unittest` 在仓库根目录全部通过，且测试集覆盖 REQ-12 的五类情况。
- Web 界面对同一条记录显示与命令行相同的判定与原因，并显示汇总（REQ-13、REQ-14、REQ-15）。
- 代码与测试文件位于仓库根目录，运行环境不安装任何第三方包（INV-1、INV-2）。

## Boundaries

- Non-goal: 改动任何工单的实际状态或存储；本史诗只做判定并输出结果（源需求只要求"输出合法或不合法"）。
- Non-goal: 校验流转记录之外的字段（负责人、时间戳、评论等）；流转记录只有四个字段。
- Non-goal: 命令行与 Web 界面的视觉与交互设计；它们由人定下后记为 `Decision:`，本史诗不预设。

## References

- requirement — epic-ticket-transition-validator/requirement-issue-1797320129067746144.md，章节 原文

## Notes

- Assumption: 2026-12-15 合法流转是源需求逐条枚举的封闭清单；未枚举的流转一律不合法，包括状态到自身、`in-review` → `in-progress` 返工、`built` → `in-review`、`ready-for-dev` → `blocked`、`blocked` → `ready-for-dev`。
- Assumption: 2026-12-15 一条记录同时违反多条规则时，原因指明其中任一违反的规则即满足 REQ-05 至 REQ-07。
- Assumption: 2026-12-15 "未完成状态"读作终态之外的全部状态，因此从 `blocked`、`in-review`、`built` 进入 `dropped` 合法。
- Assumption: 2026-12-15 切片为两张有序故事：S1 命令行（先做，证明风险最高的路径——判定规则与 Agent 标 done 被拒），S2 Web 界面（后做，输入方式与布局未定）。
- Assumption: 2026-12-15 "代码和测试放仓库根目录"读作文件直接位于根目录，不建子目录。
- Assumption: 2026-12-15 批量汇总只含条数（REQ-11）；源需求未要求其他汇总内容。
- Open question: 源需求只禁止 Agent 标 `done`，未限制 Agent 标 `dropped`；是否也要禁止？未答复前按源需求实现（Agent 可标 `dropped`）。负责人：用户 / John（PM）。
- Open question: 源需求没有成功度量或 OKR——什么证明这个工具做成了、如何度量？负责人：用户 / John（PM）。
