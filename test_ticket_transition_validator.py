"""ticket_transition_validator 的单元测试。在仓库根目录运行：python3 -m unittest"""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent
MODULE = "ticket_transition_validator"
SCRIPT = REPO_ROOT / "ticket_transition_validator.py"

sys.path.insert(0, str(REPO_ROOT))
import ticket_transition_validator as ttv  # noqa: E402

# 以下清单按史诗文字逐条手写，不引用被测代码的规则表，也不借用它的推导方式，
# 这样规则表里的共同误解不会被同一种写法掩盖。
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
TERMINAL = {"done", "dropped"}
ACTORS = ("human", "agent")

# 5 个相邻推进 + blocked 进出 2 个 + 6 个非终态到 dropped，共 13 对。
EXPECTED_LEGAL_PAIRS = {
    ("draft", "ready-for-dev"),
    ("ready-for-dev", "in-progress"),
    ("in-progress", "in-review"),
    ("in-review", "built"),
    ("built", "done"),
    ("in-progress", "blocked"),
    ("blocked", "in-progress"),
    ("draft", "dropped"),
    ("ready-for-dev", "dropped"),
    ("in-progress", "dropped"),
    ("in-review", "dropped"),
    ("built", "dropped"),
    ("blocked", "dropped"),
}
FORWARD_CHAIN = ("draft", "ready-for-dev", "in-progress", "in-review", "built", "done")


def expected_valid(from_status, to_status, actor):
    if (from_status, to_status) not in EXPECTED_LEGAL_PAIRS:
        return False
    return not (to_status == "done" and actor == "agent")


def run_cli(*arguments):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *arguments],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def record(from_status="draft", to_status="ready-for-dev", actor="human", ticket_id="T-1"):
    return {"ticket_id": ticket_id, "from_status": from_status, "to_status": to_status, "actor": actor}


def write_batch(testcase, text):
    handle = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8")
    handle.write(text)
    handle.close()
    testcase.addCleanup(lambda: Path(handle.name).unlink())
    return handle.name


class ValidateTests(unittest.TestCase):
    def assert_valid(self, from_status, to_status, actor, ticket_id="T-1"):
        result = ttv.validate(record(from_status, to_status, actor, ticket_id))
        self.assertIs(result["valid"], True)
        self.assertIsNone(result["violated_rule"])
        self.assertIsNone(result["reason"])
        return result

    def assert_invalid(self, from_status, to_status, actor, rule, reason_fragment, ticket_id="T-1"):
        result = ttv.validate(record(from_status, to_status, actor, ticket_id))
        self.assertIs(result["valid"], False)
        self.assertEqual(result["violated_rule"], rule)
        self.assertIn(reason_fragment, result["reason"])
        return result

    def test_REQ_01_T1_draft_to_ready_for_dev_is_valid(self):
        self.assert_valid("draft", "ready-for-dev", "human")

    def test_REQ_01_T2_agent_moves_in_review_to_built(self):
        self.assert_valid("in-review", "built", "agent")

    def test_REQ_01_every_adjacent_step_is_valid(self):
        for from_status, to_status in zip(FORWARD_CHAIN, FORWARD_CHAIN[1:]):
            with self.subTest(from_status=from_status):
                self.assert_valid(from_status, to_status, "human")

    def test_REQ_02_T3_agent_enters_blocked(self):
        self.assert_valid("in-progress", "blocked", "agent")

    def test_REQ_03_T4_human_leaves_blocked(self):
        self.assert_valid("blocked", "in-progress", "human")

    def test_REQ_04_T5_agent_drops_blocked(self):
        self.assert_valid("blocked", "dropped", "agent")

    def test_REQ_04_T6_human_drops_draft(self):
        self.assert_valid("draft", "dropped", "human")

    def test_REQ_04_and_REQ_05_drop_from_every_state(self):
        for from_status in STATUSES:
            for actor in ACTORS:
                with self.subTest(from_status=from_status, actor=actor):
                    if from_status in TERMINAL:
                        self.assert_invalid(from_status, "dropped", actor, "REQ-05", "终态不能再流转")
                    else:
                        self.assert_valid(from_status, "dropped", actor)

    def test_REQ_05_T7_done_cannot_move(self):
        self.assert_invalid("done", "in-progress", "human", "REQ-05", "终态不能再流转")

    def test_REQ_05_T8_dropped_cannot_move(self):
        self.assert_invalid("dropped", "draft", "human", "REQ-05", "终态不能再流转")

    def test_REQ_05_terminal_state_rejected_before_agent_rule(self):
        self.assert_invalid("done", "done", "agent", "REQ-05", "终态不能再流转")

    def test_REQ_06_T9_draft_skips_to_in_progress(self):
        self.assert_invalid("draft", "in-progress", "human", "REQ-06", "合法流转清单")

    def test_REQ_06_T10_in_progress_back_to_ready_for_dev(self):
        self.assert_invalid("in-progress", "ready-for-dev", "human", "REQ-06", "合法流转清单")

    def test_REQ_06_T11_ready_for_dev_to_blocked(self):
        self.assert_invalid("ready-for-dev", "blocked", "human", "REQ-06", "合法流转清单")

    def test_REQ_06_state_to_itself(self):
        for status in STATUSES:
            with self.subTest(status=status):
                rule, fragment = ("REQ-05", "终态不能再流转") if status in TERMINAL else ("REQ-06", "合法流转清单")
                self.assert_invalid(status, status, "human", rule, fragment)

    def test_REQ_06_reason_names_the_broken_rule(self):
        result = self.assert_invalid("draft", "in-progress", "human", "REQ-06", "合法流转清单")
        self.assertIn("draft", result["reason"])
        self.assertIn("in-progress", result["reason"])

    def test_REQ_09_values_are_case_sensitive_and_not_trimmed(self):
        for value in ("Human", " draft", ""):
            with self.subTest(value=value):
                self.assert_invalid(value, "done", "human", "REQ-09", "原状态字段不合法")

    def test_REQ_06_unlisted_transitions_from_epic_assumptions(self):
        cases = [
            ("in-review", "in-progress"),
            ("built", "in-review"),
            ("blocked", "ready-for-dev"),
            ("in-progress", "done"),
        ]
        for from_status, to_status in cases:
            with self.subTest(from_status=from_status, to_status=to_status):
                self.assert_invalid(from_status, to_status, "human", "REQ-06", "合法流转清单")

    def test_REQ_07_T12_agent_cannot_mark_done(self):
        self.assert_invalid("built", "done", "agent", "REQ-07", "done 只能由人标记")

    def test_REQ_07_agent_rule_only_fires_for_an_otherwise_legal_transition(self):
        # draft → done 不在清单里，由人操作同样不合法，所以报的是 REQ-06 而不是 REQ-07。
        self.assert_invalid("draft", "done", "agent", "REQ-06", "合法流转清单")

    def test_REQ_07_every_legal_path_to_done_is_closed_to_agents(self):
        self.assert_invalid("built", "done", "agent", "REQ-07", "done 只能由人标记")

    def test_REQ_08_T13_human_marks_done(self):
        self.assert_valid("built", "done", "human")

    def test_REQ_09_T14_unknown_from_status(self):
        self.assert_invalid("reopen", "done", "human", "REQ-09", "原状态字段不合法")

    def test_REQ_09_T15_unknown_actor(self):
        self.assert_invalid("built", "done", "bot", "REQ-09", "操作者类型字段不合法")

    def test_REQ_09_T16_unknown_to_status(self):
        self.assert_invalid("draft", "reopened", "human", "REQ-09", "新状态字段不合法")

    def test_output_echoes_the_four_fields(self):
        result = ttv.validate(record("draft", "ready-for-dev", "human", "T-42"))
        self.assertEqual(
            result,
            {
                "ticket_id": "T-42",
                "from_status": "draft",
                "to_status": "ready-for-dev",
                "actor": "human",
                "valid": True,
                "violated_rule": None,
                "reason": None,
            },
        )

    def test_handwritten_list_has_25_valid_cells(self):
        # 5 个相邻推进 + 2 个 blocked 进出 + 6 个到 dropped，其中 built→done 对 agent 不合法。
        cells = [
            (f, t, a)
            for f in STATUSES
            for t in STATUSES
            for a in ACTORS
            if expected_valid(f, t, a)
        ]
        self.assertEqual(len(EXPECTED_LEGAL_PAIRS), 13)
        self.assertEqual(len(cells), 25)

    def test_all_128_combinations_match_handwritten_list(self):
        for from_status in STATUSES:
            for to_status in STATUSES:
                for actor in ACTORS:
                    with self.subTest(from_status=from_status, to_status=to_status, actor=actor):
                        result = ttv.validate(record(from_status, to_status, actor))
                        self.assertIs(result["valid"], expected_valid(from_status, to_status, actor))
                        self.assertEqual(result["valid"], result["violated_rule"] is None)
                        self.assertEqual(result["valid"], result["reason"] is None)


class ParseRecordTests(unittest.TestCase):
    def test_extra_keys_are_ignored(self):
        data = dict(record(), owner="zhang", timestamp="2026-12-15T00:00:00Z")
        self.assertEqual(ttv.parse_record(data, 1), record())

    def test_missing_field_is_a_format_error(self):
        data = record()
        del data["actor"]
        with self.assertRaises(ttv.FormatError) as caught:
            ttv.parse_record(data, 7)
        self.assertEqual(caught.exception.line, 7)
        self.assertIn("actor", str(caught.exception))

    def test_non_string_value_is_a_format_error(self):
        with self.assertRaises(ttv.FormatError):
            ttv.parse_record(record(actor="human") | {"ticket_id": 1}, 1)

    def test_lone_surrogate_value_is_a_format_error(self):
        # json.loads 接受 "\ud800"，但该字符串无法按 UTF-8 写出。
        data = json.loads('{"ticket_id": "T-\\ud800", "from_status": "draft", "to_status": "done", "actor": "human"}')
        with self.assertRaises(ttv.FormatError) as caught:
            ttv.parse_record(data, 4)
        self.assertEqual(caught.exception.line, 4)
        self.assertIn("ticket_id", str(caught.exception))
        self.assertIn("代理", str(caught.exception))

    def test_non_object_is_a_format_error(self):
        for data in ([record()], "text", None, 3):
            with self.subTest(data=data), self.assertRaises(ttv.FormatError):
                ttv.parse_record(data, 1)


class ValidateCommandTests(unittest.TestCase):
    def test_valid_single_record_exits_0_without_summary(self):
        completed = run_cli("validate", "--ticket-id", "T-1", "--from", "draft", "--to", "ready-for-dev", "--actor", "human")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        lines = completed.stdout.splitlines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0])["valid"], True)
        self.assertEqual(completed.stderr, "")

    def test_agent_done_exits_1_with_reason(self):
        completed = run_cli("validate", "--ticket-id", "T-1", "--from", "built", "--to", "done", "--actor", "agent")
        self.assertEqual(completed.returncode, 1)
        payload = json.loads(completed.stdout)
        self.assertIs(payload["valid"], False)
        self.assertEqual(payload["violated_rule"], "REQ-07")
        self.assertIn("done 只能由人标记", payload["reason"])

    def test_human_done_exits_0(self):
        completed = run_cli("validate", "--ticket-id", "T-1", "--from", "built", "--to", "done", "--actor", "human")
        self.assertEqual(completed.returncode, 0)
        self.assertIs(json.loads(completed.stdout)["valid"], True)

    def test_unknown_value_exits_1_not_2(self):
        completed = run_cli("validate", "--ticket-id", "T-14", "--from", "reopen", "--to", "done", "--actor", "human")
        self.assertEqual(completed.returncode, 1)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["violated_rule"], "REQ-09")
        self.assertIn("原状态字段不合法", payload["reason"])

    def test_missing_argument_exits_2_with_error_json(self):
        completed = run_cli("validate", "--ticket-id", "T-1", "--from", "built", "--to", "done")
        self.assertEqual(completed.returncode, 2)
        payload = json.loads(completed.stdout)
        self.assertIn("error", payload)
        self.assertIsNone(payload["line"])

    def test_no_subcommand_exits_2_with_error_json(self):
        completed = run_cli()
        self.assertEqual(completed.returncode, 2)
        self.assertIn("error", json.loads(completed.stdout))


class BatchCommandTests(unittest.TestCase):
    T13 = '{"ticket_id":"T-13","from_status":"built","to_status":"done","actor":"human"}'
    T12 = '{"ticket_id":"T-12","from_status":"built","to_status":"done","actor":"agent"}'
    T1 = '{"ticket_id":"T-1","from_status":"draft","to_status":"ready-for-dev","actor":"human"}'

    def run_batch(self, text):
        path = write_batch(self, text)
        completed = run_cli("batch", path)
        return completed, [json.loads(line) for line in completed.stdout.splitlines()]

    def test_REQ_10_REQ_11_each_record_then_summary(self):
        completed, lines = self.run_batch("\n".join([self.T13, self.T12, self.T1]) + "\n")
        self.assertEqual(completed.returncode, 1, completed.stderr)
        self.assertEqual(len(lines), 4)
        self.assertEqual([line["ticket_id"] for line in lines[:3]], ["T-13", "T-12", "T-1"])
        self.assertEqual([line["valid"] for line in lines[:3]], [True, False, True])
        self.assertIn("done 只能由人标记", lines[1]["reason"])
        self.assertEqual(lines[3], {"summary": True, "total": 3, "valid": 2, "invalid": 1})

    def test_all_valid_exits_0(self):
        completed, lines = self.run_batch(self.T13 + "\n" + self.T1 + "\n")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(lines[-1], {"summary": True, "total": 2, "valid": 2, "invalid": 0})

    def test_blank_lines_skipped(self):
        completed, lines = self.run_batch("\n" + self.T1 + "\n   \n\t\n" + self.T1 + "\n\n")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(lines[-1]["total"], 2)

    def test_extra_keys_ignored(self):
        completed, lines = self.run_batch('{"ticket_id":"T-1","from_status":"draft","to_status":"dropped","actor":"agent","owner":"li","x":{"y":1}}\n')
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIs(lines[0]["valid"], True)

    def test_empty_file_exits_0_with_zero_summary(self):
        completed, lines = self.run_batch("")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(lines, [{"summary": True, "total": 0, "valid": 0, "invalid": 0}])

    def test_not_json_exits_2_and_stops(self):
        completed, lines = self.run_batch("not json\n" + self.T1 + "\n")
        self.assertEqual(completed.returncode, 2)
        self.assertEqual(lines, [{"error": lines[0]["error"], "line": 1}])
        self.assertIn("error", lines[0])

    def test_json_array_line_exits_2(self):
        completed, lines = self.run_batch("[1, 2]\n")
        self.assertEqual(completed.returncode, 2)
        self.assertEqual(lines[0]["line"], 1)
        self.assertIn("JSON 对象", lines[0]["error"])

    def test_missing_field_exits_2_with_line_number(self):
        text = self.T1 + "\n\n" + '{"ticket_id":"T-9","from_status":"draft","to_status":"in-progress"}\n' + self.T1 + "\n"
        completed, lines = self.run_batch(text)
        self.assertEqual(completed.returncode, 2)
        # 前一条已输出判定，错误行指明第 3 行，之后的记录不再处理，也没有汇总。
        self.assertEqual(lines[0]["ticket_id"], "T-1")
        self.assertEqual(lines[1]["line"], 3)
        self.assertIn("actor", lines[1]["error"])
        self.assertEqual(len(lines), 2)

    def test_non_string_field_exits_2(self):
        completed, lines = self.run_batch('{"ticket_id":1,"from_status":"draft","to_status":"ready-for-dev","actor":"human"}\n')
        self.assertEqual(completed.returncode, 2)
        self.assertEqual(lines[0]["line"], 1)
        self.assertIn("ticket_id", lines[0]["error"])

    def test_unreadable_file_exits_2_with_null_line(self):
        completed = run_cli("batch", str(REPO_ROOT / "no-such-file.jsonl"))
        self.assertEqual(completed.returncode, 2)
        lines = completed.stdout.splitlines()
        self.assertEqual(len(lines), 1)
        payload = json.loads(lines[0])
        self.assertIn("error", payload)
        self.assertIsNone(payload["line"])

    def test_non_utf8_file_exits_2_with_null_line(self):
        handle = tempfile.NamedTemporaryFile("wb", suffix=".jsonl", delete=False)
        handle.write(b'{"ticket_id": "\xff", "from_status": "draft", "to_status": "done", "actor": "human"}\n')
        handle.close()
        self.addCleanup(lambda: Path(handle.name).unlink())
        completed = run_cli("batch", handle.name)
        self.assertEqual(completed.returncode, 2)
        self.assertEqual(completed.stderr, "")
        lines = completed.stdout.splitlines()
        self.assertEqual(len(lines), 1)
        payload = json.loads(lines[0])
        self.assertIn("无法读取", payload["error"])
        self.assertIsNone(payload["line"])

    def test_lone_surrogate_line_exits_2_without_traceback(self):
        completed, lines = self.run_batch('{"ticket_id": "T-\\ud800", "from_status": "draft", "to_status": "done", "actor": "human"}\n')
        self.assertEqual(completed.returncode, 2)
        self.assertEqual(completed.stderr, "")
        self.assertEqual(lines, [{"error": lines[0]["error"], "line": 1}])
        self.assertIn("代理", lines[0]["error"])


MATRIX_HEADER = """# 工单状态流转判定表

本文件由 `python3 ticket_transition_validator.py matrix` 生成（128 种组合：8 个原状态 × 8 个新状态 × 2 种操作者），判定来自校验器自身的规则，需人工对照史诗 `epic-ticket-transition-validator/epic-ticket-transition-validator.md` 逐格核对；规则变更后请重新生成，不要手工编辑。

"""


class MatrixCommandTests(unittest.TestCase):
    def test_matrix_prints_128_rows_matching_handwritten_list(self):
        completed = run_cli("matrix")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        lines = completed.stdout.splitlines()
        self.assertTrue(lines[0].startswith("| 原状态 |"))
        self.assertTrue(lines[1].startswith("| ---"))
        rows = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines[2:]]
        self.assertEqual(len(rows), 128)
        expected = [
            (f, t, a, "合法" if expected_valid(f, t, a) else "不合法")
            for f in STATUSES
            for t in STATUSES
            for a in ACTORS
        ]
        self.assertEqual([tuple(row[:4]) for row in rows], expected)
        for row in rows:
            with self.subTest(row=row[:4]):
                self.assertEqual(len(row), 6)
                if row[3] == "合法":
                    self.assertEqual(row[4:], ["", ""])
                else:
                    self.assertRegex(row[4], r"^REQ-0[5-9]$")
                    self.assertTrue(row[5])

    def test_committed_matrix_file_matches_matrix_output(self):
        # 已提交的判定表是人工核对史诗的依据，必须与当前规则一致，不能悄悄过期。
        committed = (REPO_ROOT / "transition-matrix.md").read_text(encoding="utf-8")
        self.assertTrue(committed.startswith(MATRIX_HEADER))
        self.assertEqual(committed[len(MATRIX_HEADER):], run_cli("matrix").stdout)


class InvariantTests(unittest.TestCase):
    @unittest.skipUnless(hasattr(sys, "stdlib_module_names"), "needs Python 3.10+")
    def test_INV_1_imports_only_stdlib_modules(self):
        # 只检查"导入并运行校验器"这一动作新加载的模块：__main__ 是探针脚本本身，
        # 其余事先已加载的模块（如解释器启动时由 site 加载的钩子）与被测模块无关。
        # 除了 import，还跑一遍各个子命令，这样函数内的延迟导入也会被发现。
        code = (
            "import contextlib, io, json, sys\n"
            "top = lambda: {m for m in sys.modules if '.' not in m}\n"
            "before = top()\n"
            "import ticket_transition_validator as ttv\n"
            "for argv in ([\"matrix\"], [\"validate\", \"--ticket-id\", \"T-1\", \"--from\", \"built\", \"--to\", \"done\", \"--actor\", \"human\"],"
            " [\"validate\", \"--ticket-id\", \"T-1\", \"--from\", \"built\", \"--to\", \"done\", \"--actor\", \"agent\"]):\n"
            "    with contextlib.redirect_stdout(io.StringIO()):\n"
            "        ttv.main(argv)\n"
            "loaded = sorted(top() - before - {'ticket_transition_validator'})\n"
            "print(json.dumps(loaded))\n"
        )
        completed = subprocess.run(
            [sys.executable, "-c", code],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        imported = json.loads(completed.stdout)
        self.assertIn("argparse", imported)
        third_party = [name for name in imported if name not in sys.stdlib_module_names]
        self.assertEqual(third_party, [])

    def test_INV_2_code_and_test_files_are_directly_in_repo_root(self):
        # 测试文件所在的目录必须就是仓库根目录，否则"两个文件在一起"并不能证明它们在根目录。
        self.assertTrue((REPO_ROOT / ".git").exists(), f"{REPO_ROOT} 不是仓库根目录")
        root_py = {path.name for path in REPO_ROOT.glob("*.py")}
        self.assertIn(SCRIPT.name, root_py)
        self.assertIn("test_ticket_transition_validator.py", root_py)


if __name__ == "__main__":
    unittest.main()
