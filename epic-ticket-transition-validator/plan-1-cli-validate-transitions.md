---
title: '用命令行校验单条与批量流转并汇总'
type: feature
ticket: '1'
created: '2026-12-15'
status: built
baseline_revision: '5b6abb0a96db2b4fe71566f76a36c6e17c3fdd81'
route: full
route_source: pinned
risk: high
review: thorough
review_source: auto
lenses_ran: [blind-hunter, edge-case-hunter, verification-gap, intent-alignment]
review_loop_iteration: 1
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-01, REQ-02, REQ-03, REQ-04, REQ-05, REQ-06, REQ-07, REQ-08, REQ-09, REQ-10, REQ-11, REQ-12, INV-1, INV-2

**Problem:** 推进工单的人和 Agent 在改动状态前没有可信的"合法 / 不合法"答复，也不知道违反了哪条规则；`done` 只能由人标记这条硬规则只靠自觉。

**Approach:** 在仓库根目录交付一个只用标准库的命令行校验器：单条记录走命令行参数，批量记录走 JSON Lines 文件；每条记录输出一行 JSON 判定（含违反的规则与原因），批量末尾输出汇总；附单元测试覆盖五类情况。

## Boundaries & Constraints

**Always:** INV-1（只用 Python 标准库，不依赖任何第三方包）；INV-2（代码文件与测试文件直接位于仓库根目录）。

**Never:** Web 界面（故事 S2，`after = [1]`，保持 unknown 门控，本期不做）；改动工单的实际状态或存储；校验流转记录四个字段之外的内容（负责人、时间戳等）；产品/UX 决策。

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-01 | 正常推进 | T-1，draft → ready-for-dev，human | 合法 | 预期无错误 |
| REQ-02 | 进入 blocked | T-3，in-progress → blocked，agent | 合法 | 预期无错误 |
| REQ-03 | 解除 blocked | T-4，blocked → in-progress，human | 合法 | 预期无错误 |
| REQ-04 | 放弃 | T-5，blocked → dropped，agent；T-6，draft → dropped，human | 两条均合法 | 预期无错误 |
| REQ-05 | 终态再流转 | T-7，done → in-progress，human；T-8，dropped → draft，human | 不合法，原因指明"终态不能再流转" | 判定为不合法，非程序错误 |
| REQ-06 | 跳级 / 未列出 | T-9，draft → in-progress；T-10，in-progress → ready-for-dev；T-11，ready-for-dev → blocked；draft → draft | 不合法，原因指明所违反的规则（不在合法流转清单） | 判定为不合法，非程序错误 |
| REQ-07 | Agent 标 done | T-12，built → done，agent | 不合法，原因指明"done 只能由人标记" | 判定为不合法，非程序错误 |
| REQ-08 | 人标 done | T-13，built → done，human | 合法 | 预期无错误 |
| REQ-09 | 不认识的原状态 | T-14，reopen → done，human | 不合法，原因指明原状态字段不合法 | 判定为不合法，非程序错误 |
| REQ-09 | 不认识的操作系统 | T-15，built → done，bot | 不合法，原因指明操作者类型字段不合法 | 判定为不合法，非程序错误 |
| REQ-09 | 不认识的新状态 | T-16，draft → reopened，human | 不合法，原因指明新状态字段不合法 | 判定为不合法，非程序错误 |
| REQ-10 | 批量逐条判定 | JSONL 依次含 T-13、T-12、T-1 | 依次三行判定：合法、不合法（带原因）、合法 | 不合法记录不中断后续记录 |
| REQ-11 | 批量汇总 | 同上三条 | 末尾一行汇总：总条数 3、合法 2、不合法 1 | 预期无错误 |
| DEC-1 | 退出码：全部合法 | 任一模式，所有记录合法 | 退出码 0 | — |
| DEC-1 | 退出码：存在不合法 | 任一模式，至少一条不合法 | 退出码 1 | — |
| DEC-1 | 退出码：输入格式错误 | 行不是 JSON 对象、缺四个字段之一、字段值不是字符串、批量文件无法读取 | 退出码 2；输出一行指明错误的 JSON；停止处理 | 退出码 2 |
| DEC-1 | 批量空行 | JSONL 中的空白行 | 跳过，不计入条数 | 预期无错误 |
| DEC-1 | 多余字段 | 记录含四个字段之外的键 | 忽略多余键，按四个字段判定 | 预期无错误 |
| INV-1 | 干净环境 | 未安装第三方包 | 导入模块后 `sys.modules` 中无第三方模块 | — |
| INV-2 | 根目录 | 仓库根目录列表 | 代码文件与测试文件直接位于根目录 | — |

</frozen-after-approval>

## Code Map

- `epic-ticket-transition-validator/` — 工单树（史诗、`tickets.toml`、S1 故事）；只读，不改。
- 仓库中尚无任何 Python 代码；`ticket_transition_validator.py`、`test_ticket_transition_validator.py` 均为新建，直接位于仓库根目录。
- 判定规则只写在史诗 `epic-ticket-transition-validator/epic-ticket-transition-validator.md` 的 REQ-01 至 REQ-09 与 Notes 的 Assumption（封闭清单；从任何非终态进入 dropped 合法；多规则同时违反时指出任一即可）。

## Tasks & Acceptance

**Execution:**
- [x] `ticket_transition_validator.py` — 新建：规则表（八个状态、终态、合法流转清单）、`validate(record)`、批量读取 JSONL、`argparse` 命令行（单条参数 / 批量文件）、逐行 JSON 输出、汇总、退出码 0/1/2 — 实现 REQ-01 至 REQ-11、DEC-1。
- [x] `test_ticket_transition_validator.py` — 新建 unittest：T-1 至 T-16 单条判定；8×8×2 共 128 种组合对照手写的合法流转清单；单条与批量命令行（子进程，含退出码 0/1/2 与格式错误）；INV-1、INV-2 检查 — 实现 REQ-12。
- [x] `transition-matrix.md` — 新建：128 种组合的预期判定表（由校验器的 `matrix` 子命令生成，供人对照史诗逐格核对）— 支撑故事 Notes 的 Extra check。
- [x] `.gitignore` — 新建：忽略运行测试产生的 `__pycache__/`，避免把缓存当作交付物提交。

**Acceptance Criteria:**
- REQ-01: WHEN 对（T-1，draft，ready-for-dev，human）运行单条校验，THEN 命令行 shall 输出一行 JSON，其 `valid` 为 true。
- REQ-07: WHEN 对（T-1，built，done，agent）运行单条校验，THEN 命令行 shall 输出 `valid` 为 false，且原因含"done 只能由人标记"。
- REQ-08: WHEN 对（T-1，built，done，human）运行单条校验，THEN 命令行 shall 输出 `valid` 为 true。
- REQ-09: WHEN 原状态、新状态或操作者类型不是允许的值，THEN 判定 shall 为不合法且原因指明不合法的字段。
- REQ-10: WHEN 批量文件含多条记录，THEN 命令行 shall 对每条记录输出一行判定，不合法的带原因。
- REQ-11: WHEN 批量校验结束，THEN 命令行 shall 输出含总条数、合法条数、不合法条数的汇总。
- REQ-12: WHEN 在仓库根目录运行 `python3 -m unittest`，THEN 全部单元测试 shall 通过，且五类情况各至少一个用例。
- INV-1: WHEN 在未安装第三方包的环境运行校验器与测试，THEN 二者 shall 正常运行且只导入标准库模块。
- INV-2: WHEN 列出仓库根目录，THEN 校验器代码文件与测试文件 shall 直接位于其中。

## Implementation Notes

- 2026-12-15：实现由一个无上下文的子智能体按本计划完成（3 个新文件），评审补丁由构建者直接应用。
- 计划 `## Verification` 第 2 条命令原文误写 `--agent agent`，已更正为 `--actor agent`（Verification 不在冻结块内）。
- 实现者自行决定并保留的行为：命令行参数错误同样输出 `error` JSON、退出码 2（argparse 用法提示仍出现在 stderr）；`matrix` 子命令退出码恒为 0；空批量文件输出 total 0 的汇总并退出 0；多个字段值同时不合法时只报第一个（原状态 → 新状态 → 操作者）；输出固定 UTF-8。
- INV-1 探针只检查"导入并运行校验器"新加载的模块：解释器启动时已加载的 `__main__`、`sitecustomize` 不在 `sys.stdlib_module_names` 中，按字面检查全部 `sys.modules` 会误报。
- 评审补丁改变的行为：判定顺序改为 REQ-09 → REQ-05 → REQ-06 → REQ-07（REQ-07 只对本身合法的 `built → done` 触发）；字段值含孤立代理字符判为格式错误（退出码 2）；UTF-8 固定移入 `main()`。
- 转交 Sofia（不改工单）：S1 故事文件 frontmatter 仍为 `refined: false`，而人工门已批准其 Requirements 与 Verification，按 Sofia 交接说明应改为 `true`；故事 Notes 的两条 Open question（输入/输出格式、退出码）已由人工答复，可改记为 `Decision:`。

## Plan Change Log

- MR（feature/requirement-1-20261215-0736 → main）：`gh pr create` 因 `gh` 未授权、环境无 API 令牌而未能执行（未借用 git 凭据助手的令牌）。打开 MR 的一次性链接：<https://github.com/hanyou/bmadpoc1/compare/main...feature/requirement-1-20261215-0736?expand=1>（标题与正文见 amelia-summary.md）。远端分支已推送：`refs/heads/feature/requirement-1-20261215-0736` = `d9391e7`，`refs/heads/main` = `7f15979`。
## Review Triage Log

### 第 1 轮（thorough：blind-hunter、edge-case-hunter、verification-gap、intent-alignment；baseline 5b6abb0）

判定计数：high 0 / medium 0 / low 21 / false 4 / maybe-false 0。无 intent_gap、无 bad_plan；低判定且修复为直接更正的 14 项打补丁，其余驳回。

| # | 透镜 | 位置 | 判定 | 路线 | 证据与动作 |
| --- | --- | --- | --- | --- | --- |
| 1 | blind-hunter | `transition-matrix.md` 无防漂移测试 | low | patch | 文件由 `matrix` 生成，规则改动后忘记重生成测试仍全绿；该表是故事 Notes 的人工核对依据。补一条"文件内容 == 文件头 + matrix 输出"的测试。 |
| 2 | blind-hunter | `test_matrix_prints_128_rows…` 只核对前 4 列 | low | patch | 违反规则、原因两列无断言；补"合法行两列为空、不合法行非空"的断言。 |
| 3 | blind-hunter | `_emit` 注释与实现不符 | low | patch | 已验证：`reconfigure` 只在 `__main__` 块，`_emit` 本身只 `print`；作为库调用 `main()` 时非 UTF-8 区域下中文原因可能抛错。把 UTF-8 固定移入 `main()` 并改准注释。 |
| 4 | blind-hunter | argparse 错误为英文；`--help` 为纯文本 | low | 驳回 | 语言不一致属表面问题，翻译 argparse 消息超出直接更正；`--help` 是用户主动请求的帮助，不属于判定/错误输出契约，无坏结果。 |
| 5 | blind-hunter + verification-gap | 非 UTF-8 批量文件的解码错误路径无测试；错误行号丢失 | low | patch | 已验证代码：`UnicodeDecodeError` 走 `line: null`、退出码 2，符合矩阵"批量文件无法读取"一行；缺的只是测试。补一条二进制写入非法字节的用例。行号定位需改为按字节读取，超出最小修复，保持 `line: null`。 |
| 6 | blind-hunter + intent-alignment | REQ-07 先于 REQ-06：`draft → done`（agent）报"done 只能由人标记" | low | patch | 已验证：`draft→done agent` 返回 REQ-07，而同一流转由人操作也不合法，原因有误导。史诗 Assumption 允许任取，但对人工核对表不利；把 REQ-06 判定移到 REQ-07 之前，使 REQ-07 只在流转本身合法时触发，同步调整测试并重生成矩阵。 |
| 7 | blind-hunter + edge-case-hunter + verification-gap | `sys.stdlib_module_names` 需 3.10+；`assertIn("argparse")` 耦合实现 | low | patch | 当前环境 3.11（故事 Assumption），旧版本下 INV-1 测试会 `AttributeError` 而非明确跳过。加 `skipUnless(hasattr(sys, "stdlib_module_names"))`。`assertIn("argparse")` 保留：它防止探针空集导致断言空真。 |
| 8 | blind-hunter + intent-alignment | 测试的"手写清单"与实现同构（zip 链 + 集合运算） | low | patch | 注释声称手写，但推导表达式与实现相同；改为直接写出 13 个二元组字面量。 |
| 9 | blind-hunter | 大小写 / 空白值无测试 | low | patch | 已验证：`"Human"`、`" draft"`、`""` 均判 REQ-09（大小写敏感、不裁剪）。补子测试钉住该决定。 |
| 10 | blind-hunter | 批量边界未测：CRLF、BOM、目录路径、单行多个 JSON | low | 驳回 | 已实际运行：CRLF 退出 0 计 2 条；BOM 第 1 行非合法 JSON 退出 2；目录路径退出 2；单行两个 JSON 退出 2（Extra data）。行为均符合 DEC-1，日常几乎不会遇到。 |
| 11 | blind-hunter | `test_REQ_04_every_non_terminal_state_may_be_dropped` 名不副实 | low | patch | 该用例同时断言终态到 dropped 为 REQ-05；改名为同时点明 REQ-04 与 REQ-05。 |
| 12 | blind-hunter | `write_batch` 清理未容错 | low | 驳回 | 清理失败只会在临时文件已被外部删除时发生，日常不会遇到。 |
| 13 | blind-hunter | `.gitignore` 条目偏窄 | low | 驳回 | 当前仓库只产生 `__pycache__/`；其余条目属投机性配置。 |
| 14 | edge-case-hunter | 字段值为孤立代理转义（如 `"\ud800"`）时输出崩溃 | low | patch | 已验证：`json.dumps(...).encode("utf-8")` 对该值抛 `UnicodeEncodeError`，真实终端下会输出 traceback、退出码 1，与"不合法"混淆。在 `parse_record` 中把含孤立代理的值判为格式错误（退出码 2），补批量用例。 |
| 15 | edge-case-hunter | 下游关闭管道时 `BrokenPipeError` | low | 驳回 | 需要重定向到 devnull 的样板代码，超出直接更正；`| head` 场景不在本工具用法内。 |
| 16 | edge-case-hunter | `main` 未捕获 FormatError 之外的异常 | low | 驳回 | 未预料的异常应以 traceback 暴露，而不是伪装成"输入格式错误"；本环境未展示可到达的此类输入。 |
| 17 | edge-case-hunter（claim） | 计划称测试覆盖 T-1 至 T-16，缺 T-2 具名用例 | low | patch | 已验证：T-2（in-review → built，agent）判定合法，但没有以它命名的用例；故事验证表要求 T-2 走单元测试。补一条 T-2 用例。 |
| 18 | edge-case-hunter（claim，低置信） | 单条命令行的格式错误只由缺参数触发 | false | 驳回 | 单条模式的四个值都来自 argparse 字符串参数，`parse_record` 的非字符串/非对象分支在命令行上不可达；缺参数（退出码 2）已有测试。 |
| 19 | verification-gap | INV-1 探针只看导入时加载的模块 | low（gap） | patch | 函数内延迟导入第三方包时探针看不到。探针改为在子进程里跑完 `main(["matrix"])` 及合法、不合法两次 `main([...])` 后再比较。 |
| 20 | verification-gap + intent-alignment | INV-2 测试只断言"与测试文件同目录"，且要求根目录恰好只有两个 `.py` | low（gap） | patch | 前者：文件一起被移到子目录时测试仍通过；后者：以后在根目录加任何 `.py` 都会失败，意图只要求存在。改为断言 `REPO_ROOT` 下存在 `.git` 且两个文件都在 `*.py` 列表中。 |
| 21 | intent-alignment | `matrix` 子命令与 `transition-matrix.md` 是意图之外的表面 | low | 驳回 | 故事 Notes 的 Extra check 要求一张 128 种组合的预期判定表供人逐格核对，该文件是它的载体；它不是面向用户的产品界面，不涉及 UX 决策。 |
| 22 | intent-alignment | 空批量文件退出 0；Agent 可标 dropped | false | 驳回 | 空文件既无不合法也无格式错误，按 DEC-1 退出 0 是唯一一致读法；Agent 标 dropped 按史诗 Open question 的默认（源需求未限制）实现，已在史诗记录。 |
| 23 | intent-alignment | REQ-06 的原因未被测试演练（自身到自身用例片段为空串） | low | patch | 已验证：`test_REQ_06_state_to_itself` 传入空片段，等于不检查原因。改为断言真实原因片段。 |
| 24 | intent-alignment | REQ-05、REQ-06 只在函数层测试，未经命令行 | false | 驳回 | 故事验证表对 REQ-05、REQ-06 的检查方法只写"单元测试"；验收条款也只对 REQ-01/07/08/09 要求命令行。 |
| 25 | verification-gap（其他） | 判定顺序只固定了"05 先于 07""07 先于 06" | false | 驳回 | 史诗 Assumption 允许同时违反多规则时任取其一，顺序未完全钉住不构成坏结果。 |

补丁结果：14 项补丁由构建者直接应用（实现子智能体在前台运行、无法重新投入）；补丁后 `python3 -m unittest` 55 个用例全部通过，`## Verification` 全部命令重跑并符合预期；`transition-matrix.md` 已按新判定顺序重新生成（REQ-07 只出现在 `built → done`（agent）一行）。

## Design Notes

- 规则判定顺序（评审补丁后）：先查字段值（REQ-09）→ 原状态为终态（REQ-05）→ 流转不在封闭清单（REQ-06）→ 新状态为 done 且操作者为 agent（REQ-07）。一条记录只报一个原因（史诗 Assumption：任一违反规则即可）；REQ-07 排在 REQ-06 之后，使它只对本身合法的 `built → done` 触发，不把跳级流转误报成"done 只能由人标记"。
- 每条输出的 JSON 字段：`ticket_id`、`from_status`、`to_status`、`actor`、`valid`、`violated_rule`（如 `REQ-07`，合法时为 null）、`reason`（中文人读原因，合法时为 null）。汇总行：`summary`、`total`、`valid`、`invalid`。
- 单条模式：`python3 ticket_transition_validator.py validate --ticket-id T-1 --from built --to done --actor agent`；批量模式：`python3 ticket_transition_validator.py batch RECORDS.jsonl`。单条模式不输出汇总行。
- 格式错误输出：`{"error": "<说明>", "line": <行号或 null>}`，写入标准输出，退出码 2。
- 128 种组合测试的预期值用测试文件内手写的合法流转清单（5 个相邻推进 + blocked 进出 + 6 个非终态到 dropped，再叠加"agent 不得标 done"），不调用被测代码的规则表，避免同源。
- 人工答复（2026-12-15 人工门）：批量输入为 JSON Lines；单条走命令行参数；输出每条一行 JSON 加末尾汇总；退出码 0/1/2；S2 本期不做。

## Verification

**Commands:**
- `python3 -m unittest` -- expected: 全部通过（OK）
- `python3 ticket_transition_validator.py validate --ticket-id T-1 --from built --to done --actor agent; echo $?` -- expected: `valid` 为 false、原因含"done 只能由人标记"，退出码 1
- `python3 ticket_transition_validator.py validate --ticket-id T-1 --from built --to done --actor human; echo $?` -- expected: `valid` 为 true，退出码 0
- `printf '%s\n' '{"ticket_id":"T-1","from_status":"built","to_status":"done","actor":"human"}' '{"ticket_id":"T-1","from_status":"built","to_status":"done","actor":"agent"}' '{"ticket_id":"T-1","from_status":"draft","to_status":"ready-for-dev","actor":"human"}' > /tmp/s1-batch.jsonl && python3 ticket_transition_validator.py batch /tmp/s1-batch.jsonl; echo $?` -- expected: 三行判定（合法、不合法、合法）加汇总 total 3 / valid 2 / invalid 1，退出码 1
- `printf 'not json\n' > /tmp/s1-bad.jsonl && python3 ticket_transition_validator.py batch /tmp/s1-bad.jsonl; echo $?` -- expected: 一行 `error`，退出码 2
- `ls *.py` -- expected: 两个 .py 文件直接位于仓库根目录
