---
title: '健康检查报告的 JSON 输出模式'
type: feature
ticket: '2'
created: '2026-12-16'
status: built
baseline_revision: '8402508f3e29cc46819fc76d802b6b213ce4cbbd'
route: full
route_source: auto
risk: medium
review: thorough
review_source: auto
lenses_ran: [blind-hunter, edge-case-hunter, verification-gap, intent-alignment]
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-01, REQ-02, REQ-03, REQ-04, REQ-05, REQ-06, REQ-07, REQ-08, REQ-09, REQ-10, REQ-11, REQ-12, REQ-13, REQ-14, REQ-15, INV-1, INV-2

**Problem:** 健康检查只有纯文本报告，脚本和 CI 门禁无法可靠读取问题总数与明细；自己解析文本容易因口径漂移把坏树放行。

**Approach:** 给 `ticket_tree_health_check.py` 加 `--format {text,json}`，默认 `text` 且现有报告逐字不变；`json` 把同一份 `Issue` 列表渲染成只含 `total_issues`、`by_check`、`issues` 三个键的对象。检查逻辑、问题排序、退出码判定都不动。

**Decisions（来自已批准故事及其 Assumption，人工门 2026-12-16 批准继续）：**
- DEC-J1 JSON 键名为英文 snake_case；`by_check` 的键沿用现有中文检查项名称，固定列出六个（五个既有检查项加 `目录不存在`），无问题计 0。
- DEC-J2 非法 `--format` 走 argparse 错误路径：用法与错误写标准错误，退出码 2，标准输出为空。
- DEC-J3 Open question（JSON 消费方是谁、是否需要更多字段）不阻塞：按三个顶层键构建，更多字段另立故事。

## Boundaries & Constraints

**Always:** INV-1（健康检查源码中不出现任何状态字面量，包括注释；状态清单只从 `ticket_transition_validator.py` 导入）；INV-2（只用 Python 标准库）；JSON 与文本报告读取同一个 `check_tree` 结果与同一套计数；代码与测试文件位于仓库根目录。

**Never:** 改动现有纯文本报告的任何一行、问题排序和 `exit_code` 判定；改动现有 107 个测试的断言；新增检查项、自动修复、text/json 之外的格式；改动 `ticket_transition_validator.py`、`test_ticket_transition_validator.py`；编辑 `backlog/` 下任何工单文件。

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-01 | 默认文本 | 不带 `--format` | 与变更前逐字相同的纯文本报告 | 预期无错误 |
| REQ-01 | 显式文本 | `--format text` | 与不带 `--format` 的输出逐字相同 | 预期无错误 |
| REQ-02..07 | 问题样本 | `--format json` | 可被 `json.loads` 解析；顶层键恰为 `total_issues`、`by_check`、`issues`；`total_issues == len(issues)`；`by_check` 六个键均为整数且和为 `total_issues`；每条明细含字符串 `file`、`story`、`check`、`detail` | 退出码 1 |
| REQ-08 | 两种格式同口径 | 同一批树，两种格式各跑一次 | `issues` 的 (file, story, check, detail) 序列与文本明细行逐条相同；`by_check` 与文本"按检查项"行相同 | — |
| REQ-09, REQ-10 | 解析失败 + 目录不存在 | 坏 TOML 树与不存在的目录，`--format json` | 完整 JSON，含一条解析失败与一条目录不存在 | 退出码 2 |
| REQ-10 | 健康样本 | `--format json` | `total_issues` 为 0，`issues` 为空列表 | 退出码 0 |
| REQ-11, REQ-12 | 非法格式值 | `--format xml`、`--format=JSON`、`--format`（缺值） | 标准输出为空 | 标准错误含 `--format` 的用法行；退出码 2 |
| INV-1 | 单一状态来源 | 变更后的健康检查源码 | 不含状态字面量 | — |
| INV-2 | 干净环境 | `python3 -I -S` 运行 `--format json` | 正常输出 JSON | — |

</frozen-after-approval>

## Code Map

- `ticket_tree_health_check.py` — 唯一要改的源文件（下列行号为基线 8402508 的行号，实现后已偏移）。
  - `Issue`（file、story、check、detail 均为 str）、`check_tree`、`exit_code`、`CHECKS`、`CHECK_MISSING_DIR`：不动，JSON 直接消费。
  - `render_report(issues, trees=())`（约 315–331 行）：其中"按检查项"的计数逻辑与 `目录不存在` 计数要抽成一个共享函数，供文本和 JSON 两种渲染共用；`render_report` 的输出字符串必须保持逐字不变。
  - `main(argv)`（约 342–352 行）：`argparse` 加 `--format`，按值选择渲染函数；`print` 一次，仍以换行结尾。
  - 模块 docstring 的"用法"与"报告为纯文本"两处说明补上 `--format`。
  - 新增 `import json`（标准库）。
- `test_ticket_tree_health_check.py` — 只追加。可复用的样本构造器：`make_healthy_tree`、`make_issue_tree`、`make_broken_tree`、`ISSUE_TREE_EXPECTED`、`run_cli(*arguments)`（子进程，返回 returncode/stdout/stderr）。新增测试类放在 `FrontmatterTests` 之前。
- `test_INV_1_source_contains_no_status_literal` 按整词在源码中搜索八个状态名（含注释）：新写的注释与帮助文字不得出现 `draft`、`done`、`blocked` 等英文单词。
- `ticket_transition_validator.py`、`test_ticket_transition_validator.py` — 只读，不要改。
- 仓库里没有 `_bmad/method/scripts/tickets.py`，`tickets.py find` 不可用；工单事实源为 `backlog/story-json-output-health-check.md` 与 `backlog/tickets.toml` 条目 2。

## Tasks & Acceptance

**Execution:**
- [x] `ticket_tree_health_check.py` — 抽出共享的按检查项计数函数并让 `render_report` 调用它（输出逐字不变）；新增 `render_json(issues)` 返回 JSON 字符串；`main` 加 `--format`（`choices=["text", "json"]`，默认 `text`）并按值渲染 — 实现 REQ-01 至 REQ-12。
- [x] `ticket_tree_health_check.py` — 模块 docstring 补充 `--format` 说明 — 让 `--help` 与源码说明和新行为一致。
- [x] `test_ticket_tree_health_check.py` — 追加 JSON 输出测试类：健康/问题/解析失败+目录不存在三类样本的结构断言；JSON 与文本明细逐条对照；退出码 0/1/2；`--format text` 与默认逐字相同；非法值三种写法退出码 2、stderr 含 `--format`、stdout 为空；`-I -S` 干净环境探针 — 实现 REQ-13、REQ-14、INV-2。

**Acceptance Criteria:**
- REQ-01: WHEN 命令行未给出 `--format` 或给出 `--format text`，THEN 标准输出 shall 与变更前同一命令的输出逐字相同。
- REQ-03: WHEN 以 `--format json` 运行，THEN 标准输出 shall 可被 `json.loads` 解析为一个只含 `total_issues`、`by_check`、`issues` 三个键的对象。
- REQ-10: WHEN 以 `--format json` 运行，THEN 退出码 shall 为与文本模式相同的 0、1 或 2。
- REQ-11: WHEN `--format` 的值非法或缺失，THEN 命令 shall 以退出码 2 结束、标准错误含用法提示、标准输出为空。
- REQ-15: WHEN 在仓库根目录运行 `python3 -m unittest`，THEN 全部单元测试 shall 通过，且运行数不少于 107。

## Implementation Notes

- 2026-12-16：节点任务书说明故事已由人工门批准（plan-approval/decision.md），计划写入后直接实现，未在 Checkpoint 1 二次等待。工单文件 `backlog/story-json-output-health-check.md` 仍是 `refined: false`（Sofia 原说明待人改 true）；构建者不改工单，已在 amelia-summary.md 转交 Sofia / 人工。
- 实现由一个无上下文的子智能体按本计划完成；构建者对照 diff 核实并补删了测试里一行重复断言。
- 新增 `count_by_check(issues)`、`render_json(issues)`；`main` 以 `choices=["text", "json"]` 接受 `--format`。`Issue`、`check_tree`、`exit_code`、`CHECKS` 未动。
- 新增测试类 `JsonOutputTests`（12 个用例，纯追加）；`python3 -m unittest` 119 个通过（107 + 12）。
- 计划验证命令的更正：`python3 -I -S ticket_tree_health_check.py ...` 在基线 8402508 上同样失败——`-I` 不把脚本目录加入 `sys.path`，第 25 行从同目录的校验器导入即 `ModuleNotFoundError`，与本次改动无关。不在脚本里加 `sys.path` 注入（超出范围且抵消隔离意图）；该命令改为不带 `-I` 的 `-S` 写法，`-I -S` 的隔离由 `test_INV_2_json_runs_without_site_packages` 以现有 INV-2 测试的方式（调用方把仓库根目录放入 `sys.path` 后调用 `hc.main`）覆盖。
- 对真实 `backlog` 树的文本报告比变更前多一行：本计划文件的存在让故事 2 被如实报告为"未细化却可构建"（故事 `refined: false`、计划状态可构建）。这是数据变化而非代码变化：用基线脚本与新脚本检查同一棵树，输出逐字相同。

## Plan Change Log

- MR（feature/requirement-3-20261216-1006 → main）：`gh pr create` 因 `gh` 未登录、环境无 API 令牌而未能执行（未借用 git 凭据助手的令牌）。打开 MR 的一次性链接：<https://github.com/hanyou/bmadpoc1/compare/main...feature/requirement-3-20261216-1006?expand=1>（标题与正文见 amelia-summary.md）。远端分支已推送：`refs/heads/feature/requirement-3-20261216-1006` = `44845fe`（代码提交），其上再加本记录提交。注意该分支相对 `main` 还包含未合入的 `feature/requirement-2` 内容（健康检查本体）；若 requirement-2 先合入，本 MR 的差异只剩本次提交。
- 第 1 轮评审（无回环）：按发现 #4、#5、#9、#11、#18 修正计划的 Verification（sh 可用、失败即报错、7 组树前后对照、JSON 结构断言）与 Design Notes（字段语义、示例自洽、检查项名来源、行号说明）。冻结块未改。

## Review Triage Log

### 第 1 轮（thorough：blind-hunter、edge-case-hunter、verification-gap、intent-alignment；baseline 8402508）

判定计数：medium 0 / low 2（已补丁）/ false 17 / maybe-false 0。verification-gap 透镜报告零缺口。无 intent_gap、无 bad_plan，未触发回环；2 项代码补丁（同一根因）、4 项计划非冻结节修正，其余驳回。评审回环 0 轮（上限 3 轮，节点任务书）。

| # | 来源 | 位置 | 判定 | 路线 | 证据与动作 |
| --- | --- | --- | --- | --- | --- |
| 1 | blind-hunter | 计划 AC 只覆盖 REQ-01/03/10/11/15 | false | 驳回 | 仅指计划、未指名代码缺陷。矩阵每一行都有对应测试且已在 119 个用例中运行通过（见下方矩阵审计）；REQ-13/14 的"用例清单"即 `JsonOutputTests` 12 个用例。 |
| 2 | blind-hunter、verification-gap、intent-alignment | 冻结矩阵 INV-2 行写 `python3 -I -S` | false | 驳回（转人工知悉） | 已在基线 8402508 实际运行：`-I` 不把脚本目录加入 `sys.path`，基线脚本同样 `ModuleNotFoundError`，与本次改动无关。故事的 INV-2 验证口径是"未安装第三方包的环境下 `--format json` 正常运行，现有 `test_INV_2_*` 测试"：`json` 是模块顶层导入，现有 INV-2 模块探针已覆盖；`-S` 探针在引入第三方导入时会失败。矩阵行的字面命令是计划撰写时的转写错误，冻结块只有人能改——在 amelia-summary.md 提请人工在 done 门确认。 |
| 3 | blind-hunter、intent-alignment | REQ-01"与变更前逐字相同"无自动化前后对照 | low | 驳回 | 现有 107 个测试原样钉住文本报告的标题行、按检查项整行、`目录不存在：N` 行、行数与明细正则，且断言未改；计划 Verification 的前后对照脚本已在 7 组树上通过（基线脚本 vs 新脚本逐字相同）。再内嵌一份旧 `render_report` 只增加维护负担。 |
| 4 | blind-hunter | 计划 Verification 首条命令依赖 bash 进程替换、失败不报错、只比一棵树 | low | patch（计划） | 属实（本环境默认 sh）。已重写为 sh 可用的 Python 对照脚本，覆盖健康/问题/真实 backlog/不存在目录/多树共 7 组，任一不同即断言失败。 |
| 5 | blind-hunter | 计划 JSON 验证命令只证明可解析 | low | patch（计划） | 属实。已改为断言三个顶层键、`total_issues == len(issues) == sum(by_check)`、六个检查项。 |
| 6 | blind-hunter、edge-case-hunter | `count_by_check` 对六项之外的 check 静默跳过，`by_check` 之和可能不等于 `total_issues` | false | 驳回 | 已核对源码：全部 13 处 `Issue(...)` 构造的 `check` 都取自六个常量，未知 check 在程序中不可达。 |
| 7 | edge-case-hunter | 文件名含代理字符时 `ensure_ascii=False` 使 print 抛 `UnicodeEncodeError` | false | 驳回 | 已构造含 `\udcff` 文件名的树实际运行：文本与 JSON 两种模式都正常结束（退出码 0）。即便出现，文本报告同样写出该路径，不是本变更造成。 |
| 8 | blind-hunter | `by_check` 键名随校验器状态名变化，耦合未记录 | false | 驳回 | 这正是 DEC-J1 / INV-1 的选择：检查项名沿用现有中文标签且不手写状态词。已在 Design Notes 补一句说明。 |
| 9 | blind-hunter | `story` / `file` 语义（占位符 `-`、相对/绝对路径）未写进计划 | low | patch（计划） | 属实且对 JSON 消费方有用。已在 Design Notes 写明字段语义与 JSON 不含树列表。 |
| 10 | blind-hunter | 测试钉住了故事声明"不作要求"的缩进、键序、`ensure_ascii` | low | 驳回 | 故事是"不要求"而非"禁止"；这些是本计划 Design Notes 做出的设计决定，测试钉住自己的设计不是缺陷，`list(report) == [...]` 同时承担 REQ-03"恰为三个键"的断言。 |
| 11 | blind-hunter | Design Notes 示例 JSON 自相矛盾 | low | patch（计划） | 属实（示例总数与明细条数不符）。已换成真实输出（`/nonexistent-dir`）的示例。 |
| 12 | blind-hunter、intent-alignment、verification-gap | 新增 `backlog/plan-2-*.md` 与 Never"编辑 backlog/ 下任何工单文件"相抵触，并让 backlog 树多报一条 | false | 驳回（转人工知悉） | Never 指工单文件（`tickets.toml`、`story-*.md`、`requirement-*.md`），本运行未改它们；计划文件是 bmad-build 的产物，与故事 1 的 `backlog/plan-1-*.md` 同一做法。多出的一条是工具如实报告"故事 2 `refined: false` 而计划可构建"——这是工单数据的真实状态，退出码在变更前后同为 1（已实际运行基线脚本核对）。需人把故事 2 的 `refined` 置 true（转交 Sofia），已在 amelia-summary.md 写明。 |
| 13 | blind-hunter | 测试名中 REQ 编号与故事 1 撞名 | low | 驳回 | 只影响按名字检索的开发者；两个故事各自的需求编号本就重叠，测试类名 `JsonOutputTests` 已区分。 |
| 14 | blind-hunter | JSON 模式缺"路径是文件"与 `no-toml` 样本的用例 | low | 驳回 | 两种情形产生的也是 `Issue`，与已覆盖的解析失败/目录不存在走同一条映射；REQ-13 要求的三类样本已各有断言。 |
| 15 | blind-hunter | `--for json` 这类前缀缩写被 argparse 接受，未决策 | low | 驳回 | argparse 的默认行为，REQ-11 / DEC-J2 只约束值非法的情形；意图没有要求关闭缩写。 |
| 16 | blind-hunter | `(*CHECKS, CHECK_MISSING_DIR)` 在 `count_by_check` 与 `render_json` 各拼一次 | low | patch | 属实。补丁：`render_json` 直接使用 `count_by_check` 返回的六项字典，拼接只保留一处。 |
| 17 | blind-hunter | `main` 的 `else` 分支对未知值回退文本 | false | 驳回 | `choices` 已保证 `args.format` 只有两个值，未知值不可达。 |
| 18 | blind-hunter | Code Map 行号为实现后的偏移 | false | 驳回（计划文字） | 行标本就是基线行号；已加注"基线 8402508 的行号"。 |
| 19 | verification-gap | JSON 路径运行期加载的模块是否全为标准库未被逐项检查 | false | 驳回 | 透镜自报零缺口。`json` 是顶层导入，现有 `test_INV_2_imports_only_stdlib_modules` 的模块差集探针覆盖它；`-S` 子测试在引入 site-packages 依赖时失败。 |
| 20 | intent-alignment | 描述性分叉：backlog 新增计划文件、REQ-01 自动化只比"新对新"、INV-2 命令改写 | false | 驳回 | 与 #12、#3、#2 同根因，不重复处理；代码对 REQ-02..12、DEC-J1..J3、INV-1 的实现被判定为符合。 |

矩阵审计：REQ-01 默认/显式文本 → `test_REQ_01_format_text_is_identical_to_default` + Verification 前后对照脚本；REQ-02..07 → `test_REQ_02_REQ_07_issue_tree_json_structure`；REQ-08 → `test_REQ_08_json_issues_match_text_details_one_by_one`；REQ-09/10 解析失败+目录不存在 → `test_REQ_09_broken_and_missing_directory_json`；REQ-10 健康 → `test_REQ_10_healthy_tree_json_is_empty`；退出码 → `test_REQ_10_json_exit_codes_match_text_mode`；REQ-11/12 → `test_REQ_11_REQ_12_invalid_format_values_exit_2`（含 `--format` 缺值）；INV-1 → 现有 `test_INV_1_source_contains_no_status_literal`；INV-2 → `test_INV_2_json_runs_without_site_packages`。全部在 `python3 -m unittest`（119 个）中运行通过。

补丁结果：`python3 -m unittest` 119 个全部通过；`## Verification` 全部命令重跑并符合预期。


## Design Notes

- 计数单一来源：现在 `render_report` 里"按检查项"一行只数 `CHECKS` 的五项，`目录不存在` 单独一行。抽出 `count_by_check(issues)` 返回按 `(*CHECKS, CHECK_MISSING_DIR)` 顺序排列的六个计数；文本渲染仍只用前五个拼"按检查项"行、用第六个拼 `目录不存在：N` 行，字符串不变。
- JSON 形状（`indent=2`、`ensure_ascii=False`，便于人读和 `json.tool` 校验；stdout 已由 `_force_utf8_stdout` 强制 UTF-8）。例：对 `/nonexistent-dir --format json` 的输出：
  ```json
  {
    "total_issues": 1,
    "by_check": {"解析失败": 0, "非法状态": 0, "悬空引用": 0, "未细化却可构建": 0, "done 缺验收记录": 0, "目录不存在": 1},
    "issues": [
      {"file": "/nonexistent-dir", "story": "-", "check": "目录不存在", "detail": "目录不存在"}
    ]
  }
  ```
  注意 `done 缺验收记录` 是运行时由校验器拼出的检查项名（随校验器的状态名变化，与文本报告的检查项名同源），源码中不得手写该状态词。
- 明细字段语义与文本报告完全相同（REQ-08）：`file` 是按命令行给出的路径拼出的字符串（相对或绝对随调用方式而定）；`story` 是条目 id 的字符串形式，条目级问题找不到 id 或文件级问题（`tickets.toml` 解析失败、目录不存在）时为占位符 `"-"`，故事文件自身的问题用文件 stem。JSON 不输出被检查的树列表（文本报告首行有）；需要它的消费方自己知道传了哪些参数，若要更多字段另立故事（DEC-J3）。
- 非法值交给 argparse 的 `choices`（DEC-J2）：它自带 usage + `invalid choice` 到 stderr、退出码 2，不需要自写错误分支；`--format` 缺值同样由 argparse 报错。
- 顺序：`issues` 直接按 `check_tree` 返回的顺序映射，与文本明细同序（REQ-06、REQ-08）。

## Verification

**Commands**（在仓库根目录、`sh` 下逐条运行；任一条非零退出或未打印 `OK` 即为未完成）：
- `python3 -m unittest` -- expected: 全部通过（OK），`Ran N tests` 中 N ≥ 107（实现后为 119）
- `git show 8402508:ticket_tree_health_check.py > /tmp/hc_old.py && python3 - <<'PY'` ... （见下方脚本） -- expected: 最后一行打印 `OK`：用基线脚本与新脚本检查同一组树（健康树、问题树 `epic-ticket-transition-validator`、真实 `backlog`、`/nonexistent-dir` 及多树组合），文本输出逐字相同；`--format text` 与默认输出逐字相同。`PYTHONPATH=.` 只为让放在 `/tmp` 的基线脚本能导入同仓库的校验器模块。
  ```python
  import os, subprocess, sys, tempfile
  sys.path.insert(0, os.getcwd())
  import test_ticket_tree_health_check as t
  tmp = tempfile.mkdtemp()
  trees = [str(t.make_healthy_tree(tmp)), str(t.make_issue_tree(tmp)), "epic-ticket-transition-validator", "backlog", "/nonexistent-dir"]
  cases = [[x] for x in trees] + [trees[:3], [trees[2], trees[4], trees[1]]]
  env = dict(os.environ, PYTHONPATH=os.getcwd())
  for case in cases:
      old = subprocess.run([sys.executable, "/tmp/hc_old.py", *case], env=env, capture_output=True)
      new = subprocess.run([sys.executable, "ticket_tree_health_check.py", *case], capture_output=True)
      text = subprocess.run([sys.executable, "ticket_tree_health_check.py", *case, "--format", "text"], capture_output=True)
      assert old.stdout == new.stdout == text.stdout and old.returncode == new.returncode == text.returncode, case
  print("OK")
  ```
- `python3 ticket_tree_health_check.py epic-ticket-transition-validator backlog --format json | python3 -c "import json,sys; r=json.load(sys.stdin); assert list(r)==['total_issues','by_check','issues']; assert r['total_issues']==len(r['issues'])==sum(r['by_check'].values()); assert len(r['by_check'])==6; print('OK', r['total_issues'], r['by_check'])"` -- expected: 打印 `OK` 及问题总数、按检查项计数；每条问题的 `file` 能在仓库中找到对应文件（人工抽查）
- `python3 ticket_tree_health_check.py epic-ticket-transition-validator backlog --format json >/dev/null; echo $?` -- expected: `1`
- `python3 ticket_tree_health_check.py /nonexistent-dir --format json; echo $?` -- expected: 一条目录不存在的完整 JSON，退出码 2
- `python3 ticket_tree_health_check.py --format xml backlog; echo "rc=$?"` -- expected: stderr 含 `--format` 用法行，stdout 为空，`rc=2`
- `python3 -S ticket_tree_health_check.py epic-ticket-transition-validator --format json | head -3` -- expected: JSON 开头几行（INV-2，不加载 site-packages；不能加 `-I`，它会让脚本找不到同目录的校验器模块，见 Implementation Notes）
- `grep -nE "(^|[^A-Za-z0-9_-])(draft|ready-for-dev|in-progress|in-review|built|done|blocked|dropped)([^A-Za-z0-9_-]|$)" ticket_tree_health_check.py` -- expected: 零命中（INV-1）


## Code Review

### 2026-12-16

REVIEW 节点（bmad-code-review thorough，无人值守，fixes=handoff）：0 个 decision-needed、4 个 patch、3 个 defer、12 个被拒绝；high 0、medium 0，无阻断问题。baseline `8402508f3e29cc46819fc76d802b6b213ce4cbbd` → 被评审 commit `5804ab0b20f667f0e100028edcd8847e059a94e6`（代码提交 `44845fedce5333a179c0fdb5688d6b985bfa983a`）。透镜：blind-hunter、edge-case-hunter、verification-gap（零缺口）、intent-alignment。本次评审未修改代码；验证探针在仓库根目录实际运行，结果见 amelia-summary.md 评审一节。

- [ ] [Review][Patch] 第 1 轮 triage 头部计数与表不符 [backlog/plan-2-json-output-health-check.md:100] — 表内 20 行实为 low 10 / false 10（low：#3、4、5、9、10、11、13、14、15、16），代码补丁只有 #16 一项；头部"low 2 / false 17""2 项代码补丁"应改为此数。
- [ ] [Review][Patch] 退出码说明未覆盖参数用法错误 [ticket_tree_health_check.py:16、:370] — docstring 的"退出码"与 argparse `description` 仍只写"2 解析失败或目录不存在"；非法或缺失 `--format` 同样返回 2 且 stdout 为空（REQ-11/12 的既定行为），说明里补一句。
- [ ] [Review][Patch] Design Notes 示例不是真实排版 [backlog/plan-2-json-output-health-check.md:133-141] — 示例把 `by_check`、明细各写成一行；`python3 ticket_tree_health_check.py /nonexistent-dir --format json` 实际按 `indent=2` 逐键分行，换成真实输出。
- [ ] [Review][Patch] Plan Change Log 的 MR 范围说明漏掉 requirement-1 内容 [backlog/plan-2-json-output-health-check.md:93] — `git diff --stat origin/main...HEAD` 为 18 个文件 2865 行，除健康检查本体外还含 `ticket_transition_validator.py`、其测试、`transition-matrix.md` 与史诗目录；只写"还包含 requirement-2 内容"会让人低估 MR 范围。
- [x] [Review][Defer] 冻结矩阵 INV-2 行命令不可执行 [backlog/plan-2-json-output-health-check.md:51] — deferred: `python3 -I -S …` 在基线与当前都 `ModuleNotFoundError`（`-I` 不把脚本目录加入 `sys.path`），冻结块只有人能改；INV-2 本身成立（`-S` 探针与模块差集测试通过）。
- [x] [Review][Defer] 被报告路径含代理字符时 print 抛 UnicodeEncodeError [ticket_tree_health_check.py:382] — deferred: 基线既有，文本模式在基线脚本上同样 traceback、rc=1；不是本变更造成。
- [x] [Review][Defer] 故事 `refined: false` 与计划 `built` 使 backlog 树多报一条"未细化却可构建" [backlog/story-json-output-health-check.md:9] — deferred: 修复是编辑工单文件，转交 Sofia / 人工（人工门已批准，但 `refined` 未置 true；`tickets.toml` 条目 2 的 `refine = true` 与之不一致）。

Rejected:
- REQ-01 新旧逐字对照只在一次性脚本、不在测试集 — 故事要求"单元测试 + 命令行 diff"，两者都有；本次重跑 7 组树基线脚本与新脚本输出、退出码全部相同；把旧渲染器复制进测试只增加维护负担。
- 冻结矩阵缺 REQ-13/14/15 行 — 位于人工持有的冻结块；三项由故事 Verification 表与 119 个用例覆盖。
- `count_by_check` 静默丢弃未知检查项 — 13 处 `Issue` 构造的 check 全部取自六个常量，未知值不可达；守卫为基线既有写法。
- `--for json` 等前缀缩写被接受 — argparse 默认行为，REQ-11 只约束值非法；值非法时仍退出码 2。
- `render_json` 手写四字段映射 — 正是 REQ-07"恰好四个字符串字段"的落实。
- Verification 管道命令不能以退出码判失败 — 每条命令写明期望输出；本次探针逐项显式捕获 rc 与 stdout 字节数。
- REQ-08 测试 oracle 脆弱、转义路径零覆盖 — 正则与文本渲染器自身格式一致；文本格式的歧义为基线既有。
- INV-2 新测试未证明 site-packages 未加载 — `-S` 即不加载；`import json` 由现有模块差集探针覆盖。
- 计划记录的远端分支头已过时 — 原文"= 44845fe，其上再加本记录提交"与 origin 引用 `5804ab0` 一致。
- 分支 / 计划 / 条目命名不一致 — 由平台与 PO 决定，不构成缺陷。
- 测试钉住键序、结尾换行、不含 `\u` — 故事是"不要求"而非"禁止"；`list(report) == [...]` 同时承担 REQ-03。
- 意图之外的小幅测试扩展 — 透镜自述无害且不与任何需求冲突。

### 给编码智能体的修复说明（handoff）

基线：`8402508f3e29cc46819fc76d802b6b213ce4cbbd`。被评审 commit：`5804ab0b20f667f0e100028edcd8847e059a94e6`。以下四项均为 low、非阻断；本次评审未修改代码，也未应用任何补丁。

1. `ticket_tree_health_check.py` 第 16 行（docstring）与第 370 行（argparse `description`）：退出码说明只列"2 解析失败或目录不存在"。运行 `python3 ticket_tree_health_check.py backlog --format xml; echo "rc=$?"` 得 rc=2、stdout 0 字节，说明参数用法错误同样返回 2。修复后两处说明应写明：参数用法错误（含非法或缺失 `--format`）也返回 2，此时标准输出为空、用法提示在标准错误。检查：`python3 -m unittest` 119 个通过（`test_help_mentions_the_format_flag` 只断言含 `--format {text,json}`），`grep -n "退出码" ticket_tree_health_check.py` 能看到补充的说明；注意不得写入任何状态字面量（INV-1）。
2. `backlog/plan-2-json-output-health-check.md` 第 100 行：把"low 2（已补丁）/ false 17""2 项代码补丁"改为与表一致的"low 10 / false 10"，代码补丁 1 项（#16），计划非冻结节修正 5 项（#4、#5、#9、#11、#16 中除 #16 外为计划修正；#18 为驳回）。检查：对表内判定列计数得 low 10、false 10。
3. 同文件 Design Notes 示例（约第 133–141 行）：用 `python3 ticket_tree_health_check.py /nonexistent-dir --format json` 的真实输出替换压缩写法。检查：示例可被 `json.loads` 解析且与命令输出解析结果相等。
4. 同文件 Plan Change Log 的 MR 一行（约第 93 行）：补充该分支相对 `main` 还包含 requirement-1 的内容（校验器、其测试、转移矩阵、史诗目录）。检查：`git diff --stat origin/main...HEAD` 为 18 个文件。

未解决、不需要编码智能体处理：三条 defer（冻结矩阵 INV-2 行待人在 done 门确认；代理字符路径为基线既有；故事 `refined` 标志待 Sofia / 人工处理）。
