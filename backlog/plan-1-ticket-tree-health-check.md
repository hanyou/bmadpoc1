---
title: '扫描工单树并报告健康问题'
type: feature
ticket: '1'
created: '2026-12-15'
status: built
baseline_revision: '3b91038d402f87fff3144d7255ed6bdc24769392'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-01, REQ-02, REQ-03, REQ-04, REQ-05, REQ-06, REQ-07, REQ-08, REQ-09, REQ-10, REQ-11, REQ-12, REQ-13, INV-1, INV-2

**Problem:** 工单树（`tickets.toml`、故事文件、`plan-*.md`）由人和 Agent 共同维护，状态值写错、依赖指向不存在的条目、未细化的故事被推进、done 的故事没有验收记录，这些至今没人系统检查。

**Approach:** 在仓库根目录交付一个只用标准库的只读命令行：对一个或多个工单树目录运行，按五个检查项逐条报告问题（文件、故事、检查项、说明），末尾给问题总数与按检查项的计数；退出码沿用现有校验器的 0/1/2 约定。状态清单从现有校验器导入。

**Decisions（2026-12-15 人工门答复，plan-approval/decision.md）：**
- DEC-1 故事的 status 读自计划文件 `plan-*.md` 的 frontmatter `status`；计划通过 frontmatter `ticket`（条目 id 的字符串形式）对应到 `tickets.toml` 条目。没有计划的故事视为尚未开始（按 `draft` 对待），不报问题。
- DEC-2 done 故事的验收记录字段为计划文件 frontmatter 的 `acceptance_record`；缺失或为空（空串、引号空串、`null`、`~`）即报问题。
- DEC-3 报告为纯文本：问题总数、每个检查项的问题数、每条问题一行，依次写明文件、故事、检查项、说明。不做 HTML、彩色终端、Markdown 表格。
- DEC-4 自动修复工单文件不在本故事内；命令行不写任何文件。
- DEC-5 退出码：健康 0；有问题 1；解析失败或目录不存在 2。解析失败或目录不存在不中断其余工单树的检查（REQ-02），退出码在全部检查结束后按 2 > 1 > 0 取最高。
- DEC-7 `blocked` 是可构建状态（REQ-05 已含）。

## Boundaries & Constraints

**Always:** INV-1（健康检查从现有校验器 `ticket_transition_validator.py` 导入状态清单，不另行定义状态值；健康检查源码中不出现状态字面量）；INV-2（只用 Python 标准库，不依赖任何第三方包；Python 3.11+，`tomllib`）；健康检查不修改任何工单文件；代码文件与测试文件直接位于仓库根目录（史诗 INV-2 的布局惯例）。

**Never:** 自动修复工单文件（DEC-4）；修改或扩展现有校验器 `ticket_transition_validator.py` 的判定规则或 `test_ticket_transition_validator.py`；编辑工单树中的任何文件（工单变更由 Sofia 落盘）；HTML / 彩色终端 / JSON 报告；产品与 UX 决策。

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-01 | tickets.toml 语法错误 | 一个树的 `tickets.toml` 含非法 TOML | 一条问题：文件为该 `tickets.toml` 路径，说明含解析器给出的出错行列 | 记为问题，退出码 2 |
| REQ-02 | 解析失败不中断 | 两个树，第一个 `tickets.toml` 无法解析 | 第二个树的检查结果照常出现 | 退出码 2 |
| REQ-03 | 非法状态值 | 计划 frontmatter `status: reopen` | 一条问题指明该故事与 `reopen` | 退出码 1 |
| REQ-03 | blocked 合法 | 计划 `status: blocked` | 不因状态被报告 | 预期无错误 |
| REQ-03 | status 缺失 | 计划 frontmatter 无 `status` | 一条问题，说明实际值为"缺失" | 退出码 1 |
| REQ-04 | 条目悬空引用 | 条目 `after = [7]`，同级没有 id 7 | 一条问题指明该故事与引用 `7` | 退出码 1 |
| REQ-04 | 字符串引用存在 | 条目 `after = ["epic-ticket-transition-validator"]`，目录存在 | 该引用不被报告 | 预期无错误 |
| REQ-04 | 故事文件悬空引用 | 故事 frontmatter `parent: epic-nope` | 一条问题，文件为该故事文件 | 退出码 1 |
| REQ-05, REQ-06 | 未细化却可构建 | 故事 `refined: false`，计划 `status: built` | 一条问题指明该故事与 `built` | 退出码 1 |
| REQ-05, REQ-06 | 未细化且未开始 | 故事 `refined: false`，计划 `status: draft` | 不因此被报告 | 预期无错误 |
| REQ-07 | done 缺验收记录 | 计划 `status: done`，无 `acceptance_record` 或为空 | 一条问题指明该故事 | 退出码 1 |
| REQ-07 | done 有验收记录 | 计划 `status: done`，`acceptance_record: '2026-12-15 验收通过'` | 不被报告 | 预期无错误 |
| REQ-08, REQ-09 | 汇总与明细 | 上述问题样本 | 问题总数等于明细条数；五个检查项各有计数；每条明细含文件、故事、检查项、说明 | — |
| REQ-10 | 零问题 | 健康样本 | 报告问题总数 0，退出码 0 | 预期无错误 |
| DEC-5 | 目录不存在 | 参数指向不存在的目录 | 一条问题指明该路径，继续检查其余树 | 退出码 2 |
| DEC-5 | 退出码组合 | 一个树解析失败、另一个树有状态问题 | 两类问题都出现 | 退出码 2 |
| INV-1 | 单一状态来源 | 健康检查源码 | 不含任何状态字面量；可构建状态由校验器导出 | — |
| INV-2 | 干净环境 | 未安装第三方包 | 导入并运行只加载标准库模块 | — |

</frozen-after-approval>

## Code Map

- `ticket_transition_validator.py` — 只读。导入 `STATUSES`、`TERMINAL_STATUSES`、`LEGAL_TRANSITIONS`。不要改。
- `test_ticket_transition_validator.py` — 只读。55 个用例；`python3 -m unittest` 从仓库根目录按 `test*.py` 发现测试。其 INV-2 测试只要求既有两文件在根目录，新增根目录 `.py` 不受影响。INV-1 探针写法可借鉴（子进程比较 `sys.modules`）。
- 工单树两种布局，都要能读：`epic-ticket-transition-validator/`（`tickets/tickets.toml`、`tickets/story-*.md`、`plan-*.md` 在树根）与 `backlog/`（`tickets.toml`、`story-*.md`、`plan-*.md` 都在树根）。
- 真实数据形状：条目 `id` 为整数，`after` 为整数或字符串列表；故事 frontmatter `id`、`refined`、`after`、`parent`；计划 frontmatter `ticket: '1'`（字符串）、`status`。
- `tomllib.TOMLDecodeError` 的消息在 3.11 自带 `(at line N, column M)`，直接放进说明即可。

## Tasks & Acceptance

**Execution:**
- [x] `ticket_tree_health_check.py` — 新建：`Issue`（文件、故事、检查项、说明）、`check_tree(path)`、`render_report(issues)`、`main(argv)`；五个检查项 + 目录不存在；`argparse` 接受一个或多个树目录；退出码 0/1/2 — 实现 REQ-01 至 REQ-10、DEC-1、DEC-3、DEC-5。
- [x] `test_ticket_tree_health_check.py` — 新建 unittest：在临时目录构造健康样本与问题样本各一份（覆盖矩阵每一行）；命令行子进程测试退出码 0/1/2；INV-1 源码无状态字面量 + 可构建状态恰为六个；INV-2 子进程标准库探针 — 实现 REQ-11、REQ-12、REQ-13。

**Acceptance Criteria:**
- REQ-01: WHEN 某个 `tickets.toml` 无法解析，THEN 命令行 shall 报告一条问题，其文件为该路径，说明含出错行号。
- REQ-03: WHEN 某故事的 status 不在八个状态之内或缺失，THEN 命令行 shall 报告该故事及其实际 status 值。
- REQ-08: WHEN 检查结束，THEN 命令行 shall 输出问题总数和五个检查项各自的问题数。
- REQ-09: 报告中的每条问题 shall 依次写明文件、故事、检查项和说明。
- REQ-13: WHEN 在仓库根目录运行 `python3 -m unittest`，THEN 全部单元测试 shall 通过，且运行数不少于 55。

## Implementation Notes

- 2026-12-15：节点任务书说明故事已由人工门批准，计划写入后直接实现，未在 Checkpoint 1 二次等待。前置条件（人工答复第 6 点）已先完成：`feature/requirement-1-20261215-0736` 以 `--allow-unrelated-histories` 合入本分支（合并提交 `3b91038`，两分支无共同祖先），`baseline_revision` 取合并后的 HEAD。
- 实现由一个无上下文的子智能体按本计划完成（两个新根目录文件）；评审补丁由构建者直接应用（实现子智能体在前台运行、无法重新投入）。
- 实现者自行决定并保留的行为：`render_report(issues, trees=())` 多一个 `trees` 参数（标题行列出树名，健康树无法从问题列表推出）；"目录不存在"的计数只在出现时单独一行，"按检查项"一行固定五项；同一 `ticket` 有多份计划时取文件名排序的第一份；问题以文件路径为主键排序。
- 评审补丁改变的行为：读不了（OSError / 非 UTF-8）的 `tickets.toml`、故事文件、计划文件都记为"解析失败"并继续其余检查（退出码 2），不再以 traceback 退出；`tickets.toml` 没有 `[[entry]]` 表（如表名写成 `[[entries]]`）记为解析失败；计划的 `ticket` 指向不存在的条目记为"悬空引用"；frontmatter 值后面未被引号包住的 `# 注释` 被忽略；`refined` 只有明确的 `true` 算已细化。
- 转交 Sofia（不改工单，人工答复第 7 点已批准）：S1 故事 `epic-ticket-transition-validator/tickets/story-cli-validate-transitions.md` 的 `refined` 改为 `true`，其 Notes 的相关条目改记为带日期的 Decision；本故事 `backlog/story-ticket-tree-health-check.md` 同样仍是 `refined: false`、条目仍带 `unknown` 门控，需按批准结果更新，并把 Notes 里的 Assumption / Open question 改记为 Decision（status 读计划文件、`acceptance_record`、纯文本报告、自动修复范围外、退出码 0/1/2、blocked 可构建）。在此之前，对真实工单树运行本工具会如实报告这两条"未细化却可构建"。

## Plan Change Log

- MR（feature/requirement-2-20261215-0958 → main）：`gh pr create` 因 `gh` 未授权、环境无 API 令牌而未能执行（未借用 git 凭据助手的令牌）。打开 MR 的一次性链接：<https://github.com/hanyou/bmadpoc1/compare/main...feature/requirement-2-20261215-0958?expand=1>（标题与正文见 amelia-summary.md）。远端分支已推送：`refs/heads/feature/requirement-2-20261215-0958` = `9d04a31`，`refs/heads/main` = `7f15979`。
## Review Triage Log

### 第 1 轮（quick；baseline 3b91038）

判定计数：medium 4 / low 6 / false 0。无 intent_gap、无 bad_plan；9 项打补丁（8 项代码、1 项计划文字），1 项驳回。

| # | 来源 | 位置 | 判定 | 路线 | 证据与动作 |
| --- | --- | --- | --- | --- | --- |
| 1 | quick | `ticket_tree_health_check.py` 读取 `tickets.toml` | medium | patch | 已验证：`UnicodeDecodeError` 是 `ValueError` 子类，`except OSError` 接不住；非 UTF-8 文件以 traceback 退出、退出码 1，与"有问题"混淆。补丁：同时捕获 `UnicodeDecodeError`，记为解析失败。 |
| 2 | quick | `_read` 读取故事 / 计划文件 | medium | patch | 已实际运行：含 `\xff` 的故事文件使整次运行 traceback、退出码 1，后续树不检查。补丁：`_read_frontmatter` 读不了时记一条解析失败并继续。 |
| 3 | quick | 条目循环反查计划，`ticket` 无条目的计划被静默跳过 | medium | patch | 已验证：`plan-9.md`（`status: reopen`）在 `tickets.toml` 无 id 9 时零报告、退出码 0。补丁：这类计划记为"悬空引用"（计划的 ticket 引用指向不存在的条目）。 |
| 4 | quick | 测试 `plan-10.md` 的 ticket 无条目，REQ-07 正向用例空转 | low | patch | 已验证：与 #3 同一根由。补丁：问题样本补 `id = 10` 条目与 `story-10.md`，使用例真实覆盖。 |
| 5 | quick | `data.get("entry", [])`：表名写错按健康报告 | low | patch | 已验证：`[[entries]]` 语法合法，得到问题总数 0、退出码 0。补丁：没有 `entry` 键记为解析失败。 |
| 6 | quick | 运行时解释器写 `__pycache__/` | low | 驳回 | 不是工单文件写入；`.gitignore` 已忽略，与运行现有测试套件的行为相同；阻止它需要 `sys.dont_write_bytecode` 之类的样板，超出直接更正。 |
| 7 | quick | `refined: 'false'` 被当作已细化 | low | patch | 已验证：去引号后为非空字符串，`not refined` 为假。补丁：只有明确的 `true` 算已细化，其他一律按未细化（保守）。 |
| 8 | quick | 用例名"没有 refined"实际测的是"没有故事文件" | low | patch | 补丁：保留该用例并改名准确，另补"故事文件无 refined 键"用例。 |
| 9 | quick | 计划 Verification 第 2 条写 in-progress，与计划自身状态不符 | low | patch | 计划状态随构建推进变化。补丁：预期文字改为"计划状态为本计划当时的可构建状态"。 |
| 10 | 构建者 | frontmatter 值后的 `# 注释` 未剥离 | medium | patch | 已实际运行：`status: built # draft | ...`（计划模板原样）被报为非法状态 `'built # draft | ...'`。补丁：`_strip_comment` 去掉引号外的尾随注释；补用例。 |

补丁结果：`python3 -m unittest` 107 个用例全部通过（原有 55 + 新增 52）；`## Verification` 全部命令重跑并符合预期；源码检索状态字面量在健康检查代码中零命中。

## Design Notes

- 检查项名称（报告与计数用，顺序固定）：解析失败、非法状态、悬空引用、未细化却可构建、done 缺验收记录；另有输入错误类"目录不存在"。
- 树内文件发现：`tickets.toml` 取 `<树>/tickets.toml`，不存在则取 `<树>/tickets/tickets.toml`；两者都没有、读不了、没有 `[[entry]]` 表都按解析失败报告。故事文件取 `<树>/story-*.md` 与 `<树>/tickets/story-*.md`；计划取 `<树>/plan-*.md`；读不了的 `.md` 文件记为解析失败，其余文件照常检查。
- 引用解析：整数引用对应本树条目 id；字符串引用对应以下名字之一——条目 id 的字符串、树内故事/史诗文件的 stem、树目录名、树目录父目录下的同级文件与目录名。`tickets.toml` 条目的 `after`/`parent`、故事 frontmatter 的 `after`/`parent`，以及计划 frontmatter 的 `ticket` 都检查。
- 可构建状态（REQ-05）由校验器导出而不写状态字面量（INV-1）。可构建 = 全部状态减去两类：任何合法流转都不会进入的状态（链的起点），以及从每个非终态都能进入的终态（放弃态）。实现：`enterable = {to for _, to in LEGAL_TRANSITIONS}`；`never_entered = frozenset(STATUSES) - enterable`；`abandonable = {t for t in TERMINAL_STATUSES if all((s, t) in LEGAL_TRANSITIONS for s in STATUSES if s not in TERMINAL_STATUSES)}`；`BUILDABLE_STATUSES = frozenset(STATUSES) - never_entered - abandonable`。验收记录所属状态 = 终态减去放弃态。测试钉住两者恰为 REQ-05 的六个成员与 REQ-07 的那一个（字面量只允许出现在测试里）。
- `refined` 读自故事文件 frontmatter；只有明确的 `true` 算已细化——条目找不到故事文件、frontmatter 无 `refined`、或写成 `'false'` / `yes` 之类非布尔值，都按未细化对待（保守：未确认细化）。
- frontmatter 用一个最小的行式解析器（`key: value`，支持引号、布尔、`[a, "b"]` 流式列表、引号外的尾随 `# 注释`）；不引入 yaml。块式列表（`- x` 换行）不支持，仓库内 frontmatter 全部为流式。
- 报告样式（DEC-3）示例：
  ```
  工单树健康检查：epic-ticket-transition-validator, backlog
  问题总数：2
  按检查项：解析失败 0 / 非法状态 0 / 悬空引用 0 / 未细化却可构建 2 / done 缺验收记录 0
  明细：
  1. 文件=epic-ticket-transition-validator/plan-1-cli-validate-transitions.md 故事=1 检查项=未细化却可构建 说明=refined 为 false，但计划状态为 built
  ```
- 问题顺序：按命令行给出的树顺序，再按文件路径、故事排序（条目 id 按数值），保证输出稳定。

## Verification

**Commands:**
- `python3 -m unittest` -- expected: 全部通过（OK），`Ran N tests` 中 N ≥ 55
- `python3 ticket_tree_health_check.py epic-ticket-transition-validator backlog; echo $?` -- expected: 报告列出 2 条"未细化却可构建"（S1 计划状态 built、backlog 故事 1 的计划状态为本计划当时的可构建状态，两者故事文件 `refined: false`），其余检查项 0，退出码 1；每条都能在对应文件里找到依据
- `python3 ticket_tree_health_check.py /nonexistent-dir; echo $?` -- expected: 一条"目录不存在"，问题总数 1，退出码 2
- `python3 -c "import tempfile, test_ticket_tree_health_check as t; print(t.make_healthy_tree(tempfile.mkdtemp()))" | xargs python3 ticket_tree_health_check.py; echo $?` -- expected: 问题总数 0，退出码 0
- `grep -nE "(^|[^A-Za-z0-9_-])(draft|ready-for-dev|in-progress|in-review|built|done|blocked|dropped)([^A-Za-z0-9_-]|$)" ticket_tree_health_check.py` -- expected: 零命中（INV-1 人工检查的命令形式）
