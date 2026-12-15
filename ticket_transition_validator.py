#!/usr/bin/env python3
"""工单状态流转校验器：判定一条或多条流转记录是否合法。

用法：
    ticket_transition_validator.py validate --ticket-id ID --from S --to S --actor A
    ticket_transition_validator.py batch RECORDS.jsonl
    ticket_transition_validator.py matrix
"""

import argparse
import json
import sys

STATUSES = (
    "draft",
    "ready-for-dev",
    "in-progress",
    "in-review",
    "built",
    "done",
    "blocked",
    "dropped",
)
TERMINAL_STATUSES = frozenset({"done", "dropped"})
ACTORS = ("human", "agent")

_FORWARD_CHAIN = ("draft", "ready-for-dev", "in-progress", "in-review", "built", "done")
LEGAL_TRANSITIONS = frozenset(
    set(zip(_FORWARD_CHAIN, _FORWARD_CHAIN[1:]))
    | {("in-progress", "blocked"), ("blocked", "in-progress")}
    # 终态之外的每个状态都可以放弃（REQ-04）。
    | {(status, "dropped") for status in STATUSES if status not in TERMINAL_STATUSES}
)

FIELD_NAMES = ("ticket_id", "from_status", "to_status", "actor")


class FormatError(Exception):
    """输入不是一条格式正确的流转记录。line 为 None 表示错误无法定位到某一行。"""

    def __init__(self, message, line):
        super().__init__(message)
        self.line = line


def validate(record):
    """判定一条格式正确的流转记录，返回判定字典。

    记录同时违反多条规则时只报一条（史诗 Assumption 允许任取其一），顺序为：
    字段值（REQ-09）→ 原状态为终态（REQ-05）→ 未列出（REQ-06）→ agent 标 done（REQ-07）。
    REQ-07 放在 REQ-06 之后，是为了让它只对本身合法的流转（built → done）触发：
    否则像 draft → done 这样的跳级流转会报"done 只能由人标记"，而它由人操作同样不合法。
    """
    result = {
        "ticket_id": record["ticket_id"],
        "from_status": record["from_status"],
        "to_status": record["to_status"],
        "actor": record["actor"],
        "valid": False,
        "violated_rule": None,
        "reason": None,
    }
    from_status = record["from_status"]
    to_status = record["to_status"]
    actor = record["actor"]

    if from_status not in STATUSES:
        return _reject(result, "REQ-09", f"原状态字段不合法：'{from_status}' 不是八个状态之一")
    if to_status not in STATUSES:
        return _reject(result, "REQ-09", f"新状态字段不合法：'{to_status}' 不是八个状态之一")
    if actor not in ACTORS:
        return _reject(result, "REQ-09", f"操作者类型字段不合法：'{actor}' 不是 human 或 agent")
    if from_status in TERMINAL_STATUSES:
        return _reject(result, "REQ-05", "终态不能再流转")
    if (from_status, to_status) not in LEGAL_TRANSITIONS:
        return _reject(result, "REQ-06", f"'{from_status}' → '{to_status}' 不在合法流转清单")
    if to_status == "done" and actor == "agent":
        return _reject(result, "REQ-07", "done 只能由人标记")
    result["valid"] = True
    return result


def _reject(result, rule, reason):
    result["violated_rule"] = rule
    result["reason"] = reason
    return result


def parse_record(data, line):
    """把一个已解析的 JSON 值转成只含四个字段的流转记录；多余键忽略。"""
    if not isinstance(data, dict):
        raise FormatError("记录不是 JSON 对象", line)
    record = {}
    for name in FIELD_NAMES:
        if name not in data:
            raise FormatError(f"记录缺少字段 '{name}'", line)
        if not isinstance(data[name], str):
            raise FormatError(f"字段 '{name}' 的值不是字符串", line)
        if any("\ud800" <= char <= "\udfff" for char in data[name]):
            # json.loads 接受孤立代理转义，但这样的字符串无法按 UTF-8 写出；
            # 当作格式错误（退出码 2），而不是让输出阶段崩溃并被误读为"不合法"。
            raise FormatError(f"字段 '{name}' 含无法编码的代理字符", line)
        record[name] = data[name]
    return record


def iter_records(path):
    """逐行读取 JSON Lines 文件；空白行跳过，不计入条数。"""
    try:
        with open(path, encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, 1):
                if not line.strip():
                    continue
                try:
                    data = json.loads(line)
                except ValueError as exc:
                    raise FormatError(f"第 {line_number} 行不是合法 JSON：{exc}", line_number) from exc
                yield parse_record(data, line_number)
    except (OSError, UnicodeDecodeError) as exc:
        raise FormatError(f"无法读取批量文件 '{path}'：{exc}", None) from exc


def _emit(payload):
    print(json.dumps(payload, ensure_ascii=False))


def _force_utf8_stdout():
    # 中文原因在任何区域设置下都要能写出；编码在 main() 入口固定一次，
    # 这样无论作为脚本还是作为库调用 main()，输出行为都一致。
    stream = sys.stdout
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is not None:
        reconfigure(encoding="utf-8")


def run_validate(args):
    record = parse_record(vars(args), None)
    result = validate(record)
    _emit(result)
    return 0 if result["valid"] else 1


def run_batch(args):
    total = valid = 0
    for record in iter_records(args.file):
        result = validate(record)
        _emit(result)
        total += 1
        valid += result["valid"]
    _emit({"summary": True, "total": total, "valid": valid, "invalid": total - valid})
    return 1 if total > valid else 0


def run_matrix(args):
    columns = ("原状态", "新状态", "操作者", "判定", "违反规则", "原因")
    print("| " + " | ".join(columns) + " |")
    print("|" + " --- |" * len(columns))
    for from_status in STATUSES:
        for to_status in STATUSES:
            for actor in ACTORS:
                result = validate(
                    {"ticket_id": "-", "from_status": from_status, "to_status": to_status, "actor": actor}
                )
                cells = (
                    from_status,
                    to_status,
                    actor,
                    "合法" if result["valid"] else "不合法",
                    result["violated_rule"] or "",
                    result["reason"] or "",
                )
                print("| " + " | ".join(cells) + " |")
    return 0


class _JsonArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        # 命令行参数错误与批量格式错误走同一出口：一行 error JSON、退出码 2。
        raise FormatError(message, None)


def build_parser():
    parser = _JsonArgumentParser(prog="ticket_transition_validator.py", description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    single = subparsers.add_parser("validate", help="校验一条流转记录")
    single.add_argument("--ticket-id", required=True)
    single.add_argument("--from", dest="from_status", required=True)
    single.add_argument("--to", dest="to_status", required=True)
    single.add_argument("--actor", required=True)
    single.set_defaults(func=run_validate)

    batch = subparsers.add_parser("batch", help="校验一个 JSON Lines 文件")
    batch.add_argument("file")
    batch.set_defaults(func=run_batch)

    matrix = subparsers.add_parser("matrix", help="打印 128 种组合的判定表")
    matrix.set_defaults(func=run_matrix)
    return parser


def main(argv=None):
    _force_utf8_stdout()
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
        return args.func(args)
    except FormatError as exc:
        _emit({"error": str(exc), "line": exc.line})
        return 2


if __name__ == "__main__":
    sys.exit(main())
