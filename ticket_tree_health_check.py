#!/usr/bin/env python3
"""工单树健康检查：只读扫描一个或多个工单树目录，报告健康问题。

用法：
    ticket_tree_health_check.py [--format {text,json}] TREE [TREE ...]

工单树有两种布局，都能读：
    TREE/tickets.toml、TREE/story-*.md、TREE/plan-*.md
    TREE/tickets/tickets.toml、TREE/tickets/story-*.md、TREE/plan-*.md

故事的 status 读自计划文件 plan-*.md 的 frontmatter，没有计划的故事视为尚未开始。
报告默认为纯文本（--format text）：问题总数、五个检查项各自的问题数、逐条明细（文件、故事、检查项、说明）。
--format json 把同一份问题列表输出为一个 JSON 对象，只含 total_issues、by_check、issues 三个键。
本命令不写任何文件。

退出码：0 健康；1 发现问题；2 解析失败或目录不存在（多棵树时取最高）。
"""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys
import tomllib

from ticket_transition_validator import LEGAL_TRANSITIONS, STATUSES, TERMINAL_STATUSES

CHECK_PARSE = "解析失败"
CHECK_STATUS = "非法状态"
CHECK_DANGLING = "悬空引用"
CHECK_UNREFINED = "未细化却可构建"
CHECK_MISSING_DIR = "目录不存在"

# 状态一律取自校验器，这里只做推导，不写状态名（INV-1）。
# 可构建状态（REQ-05）= 全部状态减去两类：任何合法流转都不会进入的状态（流程的起点），
# 以及从每个非终态都能进入的终态（放弃态）。这样得到的正是 REQ-05 列出的六个成员，由测试钉住。
_enterable = {to_status for _, to_status in LEGAL_TRANSITIONS}
_never_entered = frozenset(STATUSES) - _enterable
_abandonable = {
    terminal
    for terminal in TERMINAL_STATUSES
    if all((status, terminal) in LEGAL_TRANSITIONS for status in STATUSES if status not in TERMINAL_STATUSES)
}
BUILDABLE_STATUSES = frozenset(STATUSES) - _never_entered - _abandonable

# 验收记录（REQ-07）只属于走完整个流程的那个终态：终态里去掉放弃态。
ACCEPTANCE_STATUSES = frozenset(TERMINAL_STATUSES) - _abandonable

CHECK_NO_RECORD = f"{next(iter(sorted(ACCEPTANCE_STATUSES)))} 缺验收记录"

CHECKS = (CHECK_PARSE, CHECK_STATUS, CHECK_DANGLING, CHECK_UNREFINED, CHECK_NO_RECORD)
# 这两类问题意味着输入本身无法可靠读取，退出码为 2。
INPUT_ERROR_CHECKS = frozenset({CHECK_PARSE, CHECK_MISSING_DIR})

REFERENCE_FIELDS = ("after", "parent")


@dataclass(frozen=True)
class Issue:
    """一条健康问题：所在的文件、故事（条目 id 的字符串形式，没有则用文件 stem 或 "-"）、检查项、说明。"""

    file: str
    story: str
    check: str
    detail: str


def check_tree(path):
    """检查一棵工单树，返回按文件、故事排好序的问题列表；目录不存在时只返回一条该问题。"""
    tree = Path(path)
    if not tree.is_dir():
        detail = "该路径不是目录" if tree.exists() else "目录不存在"
        return [Issue(str(tree), "-", CHECK_MISSING_DIR, detail)]

    toml_path = tree / "tickets.toml"
    if not toml_path.is_file():
        toml_path = tree / "tickets" / "tickets.toml"
    try:
        data = tomllib.loads(toml_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        # 解码错误不是 OSError：不接住它会以 traceback 退出、退出码 1，与"有问题"混淆。
        return [Issue(str(toml_path), "-", CHECK_PARSE, f"无法读取 tickets.toml：{exc}")]
    except tomllib.TOMLDecodeError as exc:
        return [Issue(str(toml_path), "-", CHECK_PARSE, f"tickets.toml 无法解析：{exc}")]

    if "entry" not in data:
        # 表名写错（如 [[entries]]）语法上仍是合法 TOML，但没有条目就无从检查，不能按健康报告。
        return [Issue(str(toml_path), "-", CHECK_PARSE, "tickets.toml 没有 [[entry]] 表")]
    entries = data["entry"]
    if not isinstance(entries, list) or not all(isinstance(entry, dict) for entry in entries):
        return [Issue(str(toml_path), "-", CHECK_PARSE, "tickets.toml 的 [[entry]] 表结构不合法")]

    tickets_dir = tree / "tickets"
    story_paths = sorted({*tree.glob("story-*.md"), *tickets_dir.glob("story-*.md")})
    epic_paths = sorted({*tree.glob("epic-*.md"), *tickets_dir.glob("epic-*.md")})
    plan_paths = sorted(tree.glob("plan-*.md"))

    issues = []
    story_frontmatters = [(path, _read_frontmatter(path, issues)) for path in story_paths]
    plan_frontmatters = [(path, _read_frontmatter(path, issues)) for path in plan_paths]

    entry_ids = {entry["id"] for entry in entries if isinstance(entry.get("id"), int)}
    names = _known_names(tree, entry_ids, story_paths + epic_paths)
    stories_by_id = {
        str(frontmatter["id"]): frontmatter
        for _, frontmatter in story_frontmatters
        if frontmatter.get("id") is not None
    }
    plans_by_ticket = {}
    for plan_path, frontmatter in plan_frontmatters:
        if frontmatter.get("ticket") is not None:
            plans_by_ticket.setdefault(str(frontmatter["ticket"]), plan_path)
    plan_frontmatter_by_path = dict(plan_frontmatters)

    for entry in entries:
        entry_id = entry.get("id")
        story = "-" if entry_id is None else str(entry_id)
        issues.extend(_dangling_issues(str(toml_path), story, entry, entry_ids, names))
        plan_path = plans_by_ticket.get(story)
        if plan_path is None:
            # 没有计划的故事视为尚未开始，不报问题（DEC-1）。
            continue
        plan = plan_frontmatter_by_path[plan_path]
        status = plan.get("status")
        if status is None:
            issues.append(Issue(str(plan_path), story, CHECK_STATUS, "计划 frontmatter 的 status 缺失"))
            continue
        if status not in STATUSES:
            issues.append(Issue(str(plan_path), story, CHECK_STATUS, f"计划 status 为 {status!r}，不是合法状态"))
            continue
        refined = stories_by_id.get(story, {}).get("refined")
        # 只有明确的 true 算已细化：找不到故事文件、没有 refined、或写成 'false' / yes 之类
        # 非布尔值，都按未确认细化对待，宁可多报不可漏报。
        if refined is not True and status in BUILDABLE_STATUSES:
            issues.append(Issue(str(plan_path), story, CHECK_UNREFINED, f"refined 为 false，但计划状态为 {status}"))
        if status in ACCEPTANCE_STATUSES:
            record = plan.get("acceptance_record")
            if record is None:
                issues.append(Issue(str(plan_path), story, CHECK_NO_RECORD, f"计划状态为 {status}，但计划 frontmatter 缺少 acceptance_record"))
            elif not str(record).strip():
                issues.append(Issue(str(plan_path), story, CHECK_NO_RECORD, f"计划状态为 {status}，但 acceptance_record 为空"))

    for story_path, frontmatter in story_frontmatters:
        story_id = frontmatter.get("id")
        story = story_path.stem if story_id is None else str(story_id)
        issues.extend(_dangling_issues(str(story_path), story, frontmatter, entry_ids, names))

    for plan_path, frontmatter in plan_frontmatters:
        ticket = frontmatter.get("ticket")
        if ticket is not None and str(ticket) not in {str(entry_id) for entry_id in entry_ids}:
            # 计划指名的条目不存在：它的状态无从核对，不报就会让这棵树看起来健康。
            issues.append(Issue(str(plan_path), str(ticket), CHECK_DANGLING, f"计划的 ticket 引用 {ticket!r} 指向不存在的条目"))

    issues.sort(key=lambda issue: (issue.file, _story_key(issue.story)))
    return issues


def _read_frontmatter(path, issues):
    """读取并解析一个工单文件的 frontmatter；读不了时记一条解析失败并返回空字典。"""
    try:
        return parse_frontmatter(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        issues.append(Issue(str(path), path.stem, CHECK_PARSE, f"无法读取 {path.name}：{exc}"))
        return {}


def _story_key(story):
    # 条目 id 按数值排序，其余标识按字符串排序，排在数值之后。
    if story.isdigit():
        return (0, int(story), "")
    return (1, 0, story)


def _dangling_issues(file, story, holder, entry_ids, names):
    issues = []
    for field in REFERENCE_FIELDS:
        for reference in _references(holder.get(field)):
            resolved = reference in entry_ids if isinstance(reference, int) else reference in names
            if not resolved:
                issues.append(Issue(file, story, CHECK_DANGLING, f"{field} 引用 {reference!r} 指向不存在的条目、故事或史诗"))
    return issues


def _references(value):
    if isinstance(value, list):
        return [item for item in value if isinstance(item, (int, str)) and not isinstance(item, bool)]
    if isinstance(value, (int, str)) and not isinstance(value, bool):
        return [value]
    return []


def _known_names(tree, entry_ids, ticket_files):
    """字符串引用可以指向的名字：条目 id、树内故事与史诗文件的 stem、树目录名、树目录的同级名字。"""
    names = {str(entry_id) for entry_id in entry_ids}
    names.update(path.stem for path in ticket_files)
    names.add(tree.name)
    for sibling in tree.parent.iterdir():
        names.add(sibling.name)
        if sibling.is_file():
            names.add(sibling.stem)
    return names


def parse_frontmatter(text):
    """解析文件开头的 frontmatter（`key: value` 行）为字典；没有 frontmatter 时返回空字典。

    值支持引号字符串、布尔、整数、`null` / `~` 和流式列表 `[a, "b", 2]`；块式列表不支持。
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    data = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        key, _, raw = stripped.partition(":")
        data[key.strip()] = _parse_value(_strip_comment(raw).strip())
    return data


def _strip_comment(text):
    """去掉值后面未被引号包住的 `# 注释`（YAML 允许，计划模板的 status 行就带注释）。"""
    quote = None
    for index, char in enumerate(text):
        if quote is not None:
            if char == quote:
                quote = None
        elif char in ("'", '"'):
            quote = char
        elif char == "#" and (index == 0 or text[index - 1].isspace()):
            return text[:index]
    return text


_INTEGER = re.compile(r"-?\d+")


def _parse_value(raw):
    if raw[:1] in ("'", '"'):
        return _parse_quoted(raw)
    if raw[:1] == "[":
        return _parse_list(raw)
    if raw in ("true", "True"):
        return True
    if raw in ("false", "False"):
        return False
    if raw in ("null", "~", "None"):
        return None
    if _INTEGER.fullmatch(raw):
        return int(raw)
    return raw


def _parse_quoted(raw):
    quote = raw[0]
    chars = []
    index = 1
    while index < len(raw):
        char = raw[index]
        if char == "\\" and quote == '"' and index + 1 < len(raw):
            chars.append(raw[index + 1])
            index += 2
            continue
        if char == quote:
            break
        chars.append(char)
        index += 1
    return "".join(chars)


def _parse_list(raw):
    inner = raw[1:-1] if raw.endswith("]") else raw[1:]
    if not inner.strip():
        return []
    return [_parse_value(item.strip()) for item in _split_flow(inner)]


def _split_flow(text):
    items, current, quote, depth, escaped = [], [], None, 0, False
    for char in text:
        if quote is not None:
            current.append(char)
            if escaped:
                escaped = False
            elif char == "\\" and quote == '"':
                escaped = True
            elif char == quote:
                quote = None
        elif char in ("'", '"'):
            quote = char
            current.append(char)
        elif char == "[":
            depth += 1
            current.append(char)
        elif char == "]":
            depth -= 1
            current.append(char)
        elif char == "," and depth == 0:
            items.append("".join(current))
            current = []
        else:
            current.append(char)
    items.append("".join(current))
    return items


def exit_code(issues):
    if any(issue.check in INPUT_ERROR_CHECKS for issue in issues):
        return 2
    return 1 if issues else 0


def count_by_check(issues):
    """按固定顺序统计各检查项的问题数；文本和 JSON 两种报告共用这一份计数。"""
    checks = (*CHECKS, CHECK_MISSING_DIR)
    counts = {check: 0 for check in checks}
    for issue in issues:
        if issue.check in counts:
            counts[issue.check] += 1
    return counts


def render_report(issues, trees=()):
    """把问题列表渲染成纯文本报告。"""
    counts = count_by_check(issues)
    missing_dirs = counts[CHECK_MISSING_DIR]
    lines = [f"工单树健康检查：{', '.join(trees)}", f"问题总数：{len(issues)}"]
    lines.append("按检查项：" + " / ".join(f"{check} {counts[check]}" for check in CHECKS))
    if missing_dirs:
        lines.append(f"{CHECK_MISSING_DIR}：{missing_dirs}")
    lines.append("明细：")
    for number, issue in enumerate(issues, 1):
        lines.append(f"{number}. 文件={issue.file} 故事={issue.story} 检查项={issue.check} 说明={issue.detail}")
    return "\n".join(lines)


def render_json(issues):
    """把问题列表渲染成 JSON 字符串：只含 total_issues、by_check、issues 三个键。

    issues 按 check_tree 返回的顺序逐条映射，与纯文本明细同序（REQ-06、REQ-08）。
    """
    counts = count_by_check(issues)
    report = {
        "total_issues": len(issues),
        "by_check": counts,
        "issues": [
            {"file": issue.file, "story": issue.story, "check": issue.check, "detail": issue.detail}
            for issue in issues
        ],
    }
    return json.dumps(report, indent=2, ensure_ascii=False)


def _force_utf8_stdout():
    # 中文报告在任何区域设置下都要能写出。
    stream = sys.stdout
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is not None:
        reconfigure(encoding="utf-8")


def main(argv=None):
    _force_utf8_stdout()
    parser = argparse.ArgumentParser(
        prog="ticket_tree_health_check.py",
        description="只读扫描一个或多个工单树目录，报告健康问题。退出码：0 健康，1 有问题，2 解析失败或目录不存在。",
    )
    parser.add_argument("trees", nargs="+", metavar="TREE", help="工单树目录")
    parser.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="报告格式：text 为纯文本（默认），json 为只含 total_issues、by_check、issues 三个键的 JSON 对象",
    )
    args = parser.parse_args(argv)
    issues = [issue for tree in args.trees for issue in check_tree(tree)]
    if args.format == "json":
        print(render_json(issues))
    else:
        print(render_report(issues, args.trees))
    return exit_code(issues)


if __name__ == "__main__":
    sys.exit(main())
