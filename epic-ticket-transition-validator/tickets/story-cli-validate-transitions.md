---
id: 1
type: story
title: "用命令行校验单条与批量流转并汇总"
parent: epic-ticket-transition-validator
covers: ["REQ-01", "REQ-02", "REQ-03", "REQ-04", "REQ-05", "REQ-06", "REQ-07", "REQ-08", "REQ-09", "REQ-10", "REQ-11", "REQ-12"]
okrs: []
invariants: ["INV-1", "INV-2"]
context: []
after: []
refined: false
hitl: false
risk: high
---

<!-- 细化后的故事：命令行是史诗判定规则的第一个入口；规则本身只在史诗里写一次，这里按 `REQ-NN` 引用。 -->

# 用命令行校验单条与批量流转并汇总

## Description

本故事交付史诗的第一个入口：在命令行提交流转记录，得到每条的判定与违反的规则，批量时另给汇总。它先证明风险最高的路径——判定规则与"Agent 标 done 必须被拒绝"，并让单元测试把这五类情况钉住；Web 界面留给下一张故事。

## Requirements

- **REQ-01…REQ-09 — 单条判定：** WHEN 命令行收到一条含工单 id、原状态、新状态、操作者类型的流转记录，THEN 命令行 shall 按史诗 REQ-01 至 REQ-09 输出该记录合法或不合法，不合法时输出所违反的规则或字段。
- **REQ-10 — 批量逐条判定：** WHEN 命令行收到多条流转记录，THEN 命令行 shall 对每条记录独立输出判定，不合法时输出原因。
- **REQ-11 — 批量汇总：** WHEN 批量校验结束，THEN 命令行 shall 输出总条数、合法条数与不合法条数。
- **REQ-12 — 单元测试覆盖：** 测试集 shall 为正常推进、跳级、终态再流转、blocked 进出、Agent 标 done 被拒五类情况各包含至少一个用例。
- **REQ-12 — 测试可运行：** WHEN 在仓库根目录运行 `python3 -m unittest`，THEN 全部单元测试 shall 通过。

## Invariants & Boundaries

- 约束性不变约束：`INV-1`（只用标准库）
- 约束性不变约束：`INV-2`（仓库根目录）
- Non-goal: Web 界面（史诗故事 S2，`after = [1]`）。
- Non-goal: 改动工单的实际状态或存储；命令行只输出判定。

## Verification

| 用例 / ID | 输入 / 条件 | 预期可观察输出 | 检查方法 |
| --- | --- | --- | --- |
| REQ-01 | T-1，draft → ready-for-dev，human | 合法 | 单元测试 + 命令行 |
| REQ-01 | T-2，in-review → built，agent | 合法 | 单元测试 |
| REQ-02 | T-3，in-progress → blocked，agent | 合法 | 单元测试 |
| REQ-03 | T-4，blocked → in-progress，human | 合法 | 单元测试 |
| REQ-04 | T-5，blocked → dropped，agent | 合法 | 单元测试 |
| REQ-04 | T-6，draft → dropped，human | 合法 | 单元测试 |
| REQ-05 | T-7，done → in-progress，human | 不合法，原因指明终态不能再流转 | 单元测试 |
| REQ-05 | T-8，dropped → draft，human | 不合法，原因指明终态不能再流转 | 单元测试 |
| REQ-06 | T-9，draft → in-progress，human | 不合法，原因指明所违反的规则（跳级） | 单元测试 |
| REQ-06 | T-10，in-progress → ready-for-dev，human | 不合法，原因指明所违反的规则 | 单元测试 |
| REQ-06 | T-11，ready-for-dev → blocked，human | 不合法，原因指明所违反的规则 | 单元测试 |
| REQ-07 | T-12，built → done，agent | 不合法，原因指明 done 只能由人标记 | 单元测试 + 命令行 |
| REQ-08 | T-13，built → done，human | 合法 | 单元测试 + 命令行 |
| REQ-09 | T-14，reopen → done，human | 不合法，原因指明原状态字段不合法 | 单元测试 |
| REQ-09 | T-15，built → done，bot | 不合法，原因指明操作者类型字段不合法 | 单元测试 |
| REQ-10 | 批量：T-13、T-12、T-1 三条记录 | 三条判定依次为合法、不合法、合法，不合法的一条带原因 | 命令行 |
| REQ-11 | 同上批量输入 | 汇总：总条数 3、合法 2、不合法 1 | 命令行 |
| REQ-12 | 测试集用例清单 | 五类情况各至少一个用例，且全部通过 | 人工对照清单 + `python3 -m unittest` |
| INV-1 | 未安装第三方包的 Python 环境 | 测试与命令行均正常运行 | 干净环境运行 |
| INV-2 | 仓库根目录列表 | 代码文件与测试文件直接位于根目录 | 人工检查目录 |

Verify: 在仓库根目录运行构建者交付的运行命令，对（T-1，built，done，agent）得到不合法及"done 只能由人标记"，对（T-1，built，done，human）得到合法；对含三条记录的批量输入得到三条判定和汇总；`python3 -m unittest` 全部通过。

## References

- parent — epic-ticket-transition-validator/epic-ticket-transition-validator.md，章节 Requirements
- requirement — epic-ticket-transition-validator/requirement-issue-1797320129067746144.md，章节 原文

## Notes

- Open question: 命令行的输入格式（单条的命令形式、批量文件格式）与输出格式（人读文本或 JSON）未定；属 CLI 交互设计，建议在新对话中找 John（PM）或 Sally（UX）。未定前构建者将自行选择格式。
- Open question: 命令行在存在不合法记录时的退出码约定未定；同上。
- Assumption: 2026-12-15 运行环境为 Python 3；最低版本未定，当前构建环境为 Python 3.11.2。
- Extra check (high risk): 接受本故事前，由一个人对照史诗 REQ-01 至 REQ-09 逐格核对 8 个原状态 × 8 个新状态 × 2 种操作者共 128 种组合的预期判定表，再把它作为测试的预期值。
