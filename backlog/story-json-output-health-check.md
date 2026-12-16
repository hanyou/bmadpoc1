---
id: 2
type: story
title: "健康检查报告的 JSON 输出模式"
okrs: []
invariants: ["INV-1", "INV-2"]
context: []
after: [1]
refined: false
hitl: false
risk: medium
---

<!-- 独立的 backlog/ 故事：单故事能力不升格为史诗，使用本地 REQ-01.. ID。细化稿，待人批准 Requirements 与 Verification 后改 refined: true。 -->

# 健康检查报告的 JSON 输出模式

## Description

本故事给已交付的工单树健康检查加一个 `--format json` 开关：机器可读的消费方（脚本、CI 门禁）得到问题总数、按检查项计数和逐条明细，而默认的纯文本报告一字不改。它先证明风险最高的路径——同一个有问题或解析失败的工单树，JSON 与文本报出同一批问题、退出码同为 2，这样接了 JSON 的自动化不会因为口径漂移把坏树放行。

## Requirements

- **REQ-01 — 默认仍是文本：** WHEN 命令行未给出 `--format`，THEN 健康检查 shall 按现有纯文本格式输出报告。
- **REQ-02 — JSON 模式：** WHEN 命令行给出 `--format json`，THEN 健康检查 shall 向标准输出写出一个 JSON 对象。
- **REQ-03 — 顶层只有三个键：** JSON 对象 shall 只含 `total_issues`、`by_check`、`issues` 三个键。
- **REQ-04 — 问题总数：** `total_issues` shall 为等于问题明细条数的整数。
- **REQ-05 — 按检查项计数：** `by_check` shall 以现有检查项名称为键，给出每个检查项的问题整数计数（无问题的检查项计 0）。
- **REQ-06 — 问题明细：** `issues` shall 为按文本报告顺序排列的问题数组。
- **REQ-07 — 明细字段：** `issues` 的每个元素 shall 是含字符串 `file`、`story`、`check`、`detail` 的对象。
- **REQ-08 — 与文本报告同口径：** WHEN 对同一组工单树分别以两种格式运行，THEN JSON 的问题总数、按检查项计数与明细 shall 与文本报告相同。
- **REQ-09 — 解析失败与目录不存在仍输出：** IF 任一工单树解析失败或目录不存在，THEN JSON 模式 shall 照常输出完整 JSON 对象。
- **REQ-10 — 退出码不变：** JSON 模式 shall 按与文本模式相同的规则返回退出码：健康 0、有问题 1、解析失败或目录不存在 2。
- **REQ-11 — 非法格式值：** IF `--format` 的值既不是 `text` 也不是 `json`，THEN 健康检查 shall 以退出码 2 结束，并向标准错误写出用法提示。
- **REQ-12 — 非法格式不输出 JSON：** IF `--format` 的值非法，THEN 标准输出 shall 不含 JSON 对象。
- **REQ-13 — 结构测试：** 测试集 shall 对健康样本、问题样本与解析失败样本各断言三个顶层键、字段类型及与文本报告一致。
- **REQ-14 — 退出码测试：** 测试集 shall 断言 JSON 模式下退出码 0、1、2 各一例，以及非法 `--format` 的退出码 2。
- **REQ-15 — 现有测试不回归：** WHEN 在仓库根目录运行 `python3 -m unittest`，THEN 全部单元测试 shall 通过，且运行数不少于 107。

## Invariants & Boundaries

- 约束性不变约束：`INV-1`（单一状态来源——健康检查从现有校验器导入状态清单，不另行定义状态值）
- 约束性不变约束：`INV-2`（只用标准库——不依赖任何第三方包）
- Must not change: 现有纯文本报告的每一行、问题排序与 `exit_code` 判定。
- Must not change: 现有 107 个测试的断言；新测试追加在仓库根目录的测试文件中。
- Not required: JSON 的缩进与键顺序；消费方必须按 JSON 解析读取，不得依赖排版。
- Non-goal: 新增检查项、自动修复、text 与 json 之外的格式（CSV、HTML 等）。

## Verification

| 用例 / ID | 输入 / 条件 | 预期可观察输出 | 检查方法 |
| --- | --- | --- | --- |
| REQ-01 | 健康样本，不带 `--format` | 标准输出与变更前逐字相同 | 单元测试 + 命令行 diff |
| REQ-02, REQ-03, REQ-04 | 问题样本，`--format json` | 标准输出可被 `json.loads` 解析，顶层键恰为三个，`total_issues` 等于 `issues` 长度 | 单元测试 |
| REQ-05 | 问题样本，`--format json` | `by_check` 的六个键均为整数，`目录不存在` 为 0，其余计数与文本汇总行相同 | 单元测试 |
| REQ-06, REQ-07, REQ-08 | 问题样本，两种格式各跑一次 | `issues` 的 (file, story, check, detail) 序列与文本明细逐条相同 | 单元测试 |
| REQ-09, REQ-10 | 解析失败样本与不存在目录，`--format json` | 完整 JSON，含一条解析失败与一条目录不存在；退出码 2 | 单元测试 |
| REQ-10 | 健康样本，`--format json` | `total_issues` 为 0，`issues` 为空数组；退出码 0 | 单元测试 |
| REQ-10 | 问题样本，`--format json` | 退出码 1 | 单元测试 |
| REQ-11, REQ-12 | `--format xml`、`--format=JSON` | 退出码 2，标准错误含 `--format` 用法行，标准输出为空 | 单元测试 |
| REQ-13, REQ-14 | 测试用例清单 | 三类样本各有结构断言；退出码 0/1/2/2 各有用例 | 人工对照清单 |
| REQ-15 | 仓库根目录 `python3 -m unittest` | 全部通过，`Ran N tests` 中 N ≥ 107 | 命令行 |
| INV-1 | 源码检索八个状态字面量 | 仍只出现在现有校验器与测试中 | 现有 `test_INV_1_*` 测试 |
| INV-2 | 未安装第三方包的 Python 环境 | `--format json` 正常运行 | 现有 `test_INV_2_*` 测试 |

Verify: 在仓库根目录运行 `python3 ticket_tree_health_check.py epic-ticket-transition-validator --format json | python3 -m json.tool`，输出可解析且每条问题都能在对应工单文件中人工找到依据；去掉 `--format json` 的输出与变更前逐字相同；`--format xml` 退出码 2 且给出用法提示；`python3 -m unittest` 全部通过且运行数不少于 107。

## References

- requirement — backlog/requirement-issue-1797415560625094396.md，章节 原文
- 前置故事 — backlog/story-ticket-tree-health-check.md，章节 Requirements、Invariants & Boundaries（INV-1、INV-2 与检查项名称的出处）
- 现有报告 — ticket_tree_health_check.py，章节 `render_report`、`main`（默认文本口径）
- 校验器 — ticket_transition_validator.py，章节 `STATUSES`

## Notes

- Assumption: 2026-12-16 JSON 键名用英文 snake_case（`total_issues`、`by_check`、`issues`、`file`、`story`、`check`、`detail`），检查项名称沿用现有中文标签（`解析失败` 等），不另造英文检查项 ID。用户否决时在开工前改写 REQ-03、REQ-05、REQ-07。
- Assumption: 2026-12-16 `by_check` 固定列出全部六个检查项（五个既有检查项加 `目录不存在`），没有问题的检查项计 0，方便消费方直接取键。
- Assumption: 2026-12-16 非法 `--format` 走现有参数解析器的错误路径：用法与错误提示写标准错误，退出码 2；标准输出不输出 JSON。
- Assumption: 2026-12-16 源需求的"107 个测试"按当前分支的 55 + 52 个用例计；新测试只追加，不改动现有断言。
- Assumption: 2026-12-16 前置为 backlog 条目 1（健康检查本体）：它在 `origin/feature/requirement-2-20261215-0958` 上已构建但尚未合入 main，本工作分支自 main 创建后合入该分支取得它。
- Open question: JSON 的消费方是谁？是否需要英文检查项 ID、被检查目录列表或退出码字段？未答复前按上述三个顶层键构建；若消费方需要更多字段，另立故事。负责人：用户 / John（PM）。
- 风险理由：medium——JSON 口径若与文本不一致，接了它的自动化门禁会放行坏树；但默认文本输出与检查逻辑不变，影响面限于选用 json 的消费方。
