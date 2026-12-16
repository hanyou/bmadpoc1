"""ticket_tree_health_check 的单元测试。在仓库根目录运行：python3 -m unittest"""

import contextlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent
MODULE = "ticket_tree_health_check"
SCRIPT = REPO_ROOT / "ticket_tree_health_check.py"

sys.path.insert(0, str(REPO_ROOT))
import ticket_tree_health_check as hc  # noqa: E402
import ticket_transition_validator as ttv  # noqa: E402

# REQ-05 的六个可构建状态，按故事文字手写；状态字面量只允许出现在测试里。
BUILDABLE = {"ready-for-dev", "in-progress", "in-review", "built", "blocked", "done"}
STATUSES = {
    "draft",
    "ready-for-dev",
    "in-progress",
    "in-review",
    "built",
    "done",
    "blocked",
    "dropped",
}

CHECK_PARSE = "解析失败"
CHECK_STATUS = "非法状态"
CHECK_DANGLING = "悬空引用"
CHECK_UNREFINED = "未细化却可构建"
CHECK_NO_RECORD = "done 缺验收记录"
CHECK_MISSING_DIR = "目录不存在"


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def story(story_id, refined, after="[]", extra=""):
    return (
        "---\n"
        f"id: {story_id}\n"
        "type: story\n"
        f'refined: {str(refined).lower()}\n'
        f"after: {after}\n"
        f"{extra}"
        "---\n\n# 故事\n"
    )


def plan(ticket, status_line, extra=""):
    return (
        "---\n"
        "title: '故事'\n"
        "type: feature\n"
        f"ticket: '{ticket}'\n"
        f"{status_line}"
        f"{extra}"
        "---\n\n## Intent\n"
    )


def make_healthy_tree(parent):
    """健康样本：tickets/ 布局，五种检查项都没有问题。"""
    tree = Path(parent) / "healthy"
    write(tree / "tickets" / "tickets.toml", "[[entry]]\nid = 1\nafter = []\ntitle = \"a\"\n\n[[entry]]\nid = 2\nafter = [1]\n\n[[entry]]\nid = 3\nafter = [\"healthy\"]\n\n[[entry]]\nid = 4\nafter = []\n\n[[entry]]\nid = 5\nafter = []\n")
    write(tree / "tickets" / "story-1.md", story(1, True))
    write(tree / "tickets" / "story-2.md", story(2, True, after="[1]", extra="parent: healthy\n"))
    write(tree / "tickets" / "story-3.md", story(3, True, after='["healthy"]'))
    write(tree / "tickets" / "story-4.md", story(4, False))
    write(tree / "tickets" / "story-5.md", story(5, False))
    write(tree / "plan-1.md", plan(1, "status: in-progress\n"))
    write(tree / "plan-2.md", plan(2, "status: done\n", extra="acceptance_record: '2026-12-15 验收通过'\n"))
    write(tree / "plan-3.md", plan(3, "status: blocked\n"))
    write(tree / "plan-5.md", plan(5, "status: draft\n"))
    return tree


def make_issue_tree(parent):
    """问题样本：根目录布局，除解析失败外每种问题各至少一条。

    预期问题（文件、故事、检查项）：
        tickets.toml 1 悬空引用（after = [7]）
        plan-3 3 非法状态（reopen）
        plan-4 4 未细化却可构建（refined: false + built）
        plan-6 6 done 缺验收记录（无 acceptance_record）
        plan-8 8 非法状态（status 缺失）
        plan-9 9 done 缺验收记录（acceptance_record 为空）
        story-3.md 3 悬空引用（parent: epic-nope）
    """
    tree = Path(parent) / "issue-tree"
    (Path(parent) / "epic-ticket-transition-validator").mkdir(parents=True, exist_ok=True)
    write(tree / "tickets.toml", "[[entry]]\nid = 1\nafter = [7]\n\n[[entry]]\nid = 2\nafter = [\"epic-ticket-transition-validator\"]\n\n[[entry]]\nid = 3\nafter = []\n\n[[entry]]\nid = 4\nafter = []\n\n[[entry]]\nid = 5\nafter = []\n\n[[entry]]\nid = 6\nafter = []\n\n[[entry]]\nid = 8\nafter = []\n\n[[entry]]\nid = 9\nafter = []\n\n[[entry]]\nid = 10\nafter = []\n")
    write(tree / "story-1.md", story(1, True))
    write(tree / "story-2.md", story(2, True, after='["epic-ticket-transition-validator"]'))
    write(tree / "story-3.md", story(3, True, extra="parent: epic-nope\n"))
    write(tree / "story-4.md", story(4, False))
    write(tree / "story-5.md", story(5, False))
    write(tree / "story-6.md", story(6, True))
    write(tree / "story-8.md", story(8, True))
    write(tree / "story-9.md", story(9, True))
    write(tree / "story-10.md", story(10, True))
    write(tree / "plan-2.md", plan(2, "status: blocked\n"))
    write(tree / "plan-3.md", plan(3, "status: reopen\n"))
    write(tree / "plan-4.md", plan(4, "status: built\n"))
    write(tree / "plan-5.md", plan(5, "status: draft\n"))
    write(tree / "plan-6.md", plan(6, "status: done\n"))
    write(tree / "plan-8.md", plan(8, ""))
    write(tree / "plan-9.md", plan(9, "status: done\n", extra="acceptance_record: ''\n"))
    write(tree / "plan-10.md", plan(10, "status: done\n", extra="acceptance_record: '2026-12-15 验收通过'\n"))
    return tree


ISSUE_TREE_EXPECTED = [
    ("plan-3.md", "3", CHECK_STATUS),
    ("plan-4.md", "4", CHECK_UNREFINED),
    ("plan-6.md", "6", CHECK_NO_RECORD),
    ("plan-8.md", "8", CHECK_STATUS),
    ("plan-9.md", "9", CHECK_NO_RECORD),
    ("story-3.md", "3", CHECK_DANGLING),
    ("tickets.toml", "1", CHECK_DANGLING),
]


def make_broken_tree(parent):
    """tickets.toml 含非法 TOML 的样本。"""
    tree = Path(parent) / "broken"
    write(tree / "tickets.toml", "[[entry]\nid = 1\n")
    write(tree / "plan-1.md", plan(1, "status: reopen\n"))
    return tree


def make_missing_toml_tree(parent):
    tree = Path(parent) / "no-toml"
    write(tree / "plan-1.md", plan(1, "status: draft\n"))
    return tree


def run_cli(*arguments):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *arguments],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def summary(issues):
    return {(Path(issue.file).name, issue.story, issue.check) for issue in issues}


class SampleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_REQ_10_REQ_11_healthy_tree_has_zero_issues(self):
        self.assertEqual(hc.check_tree(make_healthy_tree(self.tmp.name)), [])

    def test_REQ_12_issue_tree_reports_exactly_the_expected_issues(self):
        issues = hc.check_tree(make_issue_tree(self.tmp.name))
        self.assertEqual(
            [(Path(issue.file).name, issue.story, issue.check) for issue in issues],
            ISSUE_TREE_EXPECTED,
        )

    def test_issue_tree_covers_every_check_at_least_once(self):
        self.assertEqual({check for _, _, check in ISSUE_TREE_EXPECTED}, {CHECK_STATUS, CHECK_DANGLING, CHECK_UNREFINED, CHECK_NO_RECORD})

    def test_REQ_01_broken_toml_reports_file_and_line(self):
        issues = hc.check_tree(make_broken_tree(self.tmp.name))
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].check, CHECK_PARSE)
        self.assertEqual(Path(issues[0].file), Path(self.tmp.name) / "broken" / "tickets.toml")
        self.assertIn("line 1", issues[0].detail)

    def test_missing_toml_is_a_parse_failure(self):
        issues = hc.check_tree(make_missing_toml_tree(self.tmp.name))
        self.assertEqual([issue.check for issue in issues], [CHECK_PARSE])
        self.assertTrue(issues[0].file.endswith("no-toml/tickets/tickets.toml"))

    def test_REQ_03_blocked_is_not_reported(self):
        issues = hc.check_tree(make_issue_tree(self.tmp.name))
        self.assertEqual([issue for issue in issues if issue.story == "2"], [])

    def test_REQ_03_status_missing_says_missing(self):
        issue = next(i for i in hc.check_tree(make_issue_tree(self.tmp.name)) if i.story == "8")
        self.assertEqual(issue.check, CHECK_STATUS)
        self.assertIn("缺失", issue.detail)

    def test_REQ_03_unknown_status_names_story_and_value(self):
        issue = next(i for i in hc.check_tree(make_issue_tree(self.tmp.name)) if i.story == "3" and i.check == CHECK_STATUS)
        self.assertEqual(Path(issue.file).name, "plan-3.md")
        self.assertIn("reopen", issue.detail)

    def test_REQ_04_dangling_integer_reference(self):
        issue = next(i for i in hc.check_tree(make_issue_tree(self.tmp.name)) if Path(i.file).name == "tickets.toml")
        self.assertEqual((issue.story, issue.check), ("1", CHECK_DANGLING))
        self.assertIn("7", issue.detail)

    def test_REQ_04_existing_string_reference_is_not_reported(self):
        issues = hc.check_tree(make_issue_tree(self.tmp.name))
        self.assertEqual([issue for issue in issues if issue.story == "2"], [])

    def test_REQ_04_dangling_story_parent_names_story_file(self):
        issue = next(i for i in hc.check_tree(make_issue_tree(self.tmp.name)) if Path(i.file).name == "story-3.md")
        self.assertEqual((issue.story, issue.check), ("3", CHECK_DANGLING))
        self.assertIn("epic-nope", issue.detail)

    def test_REQ_05_REQ_06_unrefined_but_buildable(self):
        issue = next(i for i in hc.check_tree(make_issue_tree(self.tmp.name)) if i.story == "4")
        self.assertEqual(issue.check, CHECK_UNREFINED)
        self.assertIn("built", issue.detail)

    def test_REQ_05_REQ_06_unrefined_and_not_started(self):
        issues = hc.check_tree(make_issue_tree(self.tmp.name))
        self.assertEqual([issue for issue in issues if issue.story == "5"], [])

    def test_REQ_06_entry_without_story_file_counts_as_unrefined(self):
        tree = Path(self.tmp.name) / "no-refined"
        write(tree / "tickets.toml", "[[entry]]\nid = 1\nafter = []\n")
        write(tree / "plan-1.md", plan(1, "status: in-review\n"))
        issues = hc.check_tree(tree)
        self.assertEqual([(i.story, i.check) for i in issues], [("1", CHECK_UNREFINED)])

    def test_REQ_06_story_file_lacking_refined_key_counts_as_unrefined(self):
        tree = Path(self.tmp.name) / "no-refined-key"
        write(tree / "tickets.toml", "[[entry]]\nid = 1\nafter = []\n")
        write(tree / "story-1.md", "---\nid: 1\ntype: story\n---\n\n# 故事\n")
        write(tree / "plan-1.md", plan(1, "status: in-review\n"))
        issues = hc.check_tree(tree)
        self.assertEqual([(i.story, i.check) for i in issues], [("1", CHECK_UNREFINED)])

    def test_REQ_06_quoted_false_is_not_treated_as_refined(self):
        tree = Path(self.tmp.name) / "quoted-false"
        write(tree / "tickets.toml", "[[entry]]\nid = 1\nafter = []\n")
        write(tree / "story-1.md", "---\nid: 1\nrefined: 'false'\n---\n")
        write(tree / "plan-1.md", plan(1, "status: built\n"))
        self.assertEqual([i.check for i in hc.check_tree(tree)], [CHECK_UNREFINED])

    def test_REQ_06_every_buildable_status_is_reported_when_unrefined(self):
        for index, status in enumerate(sorted(BUILDABLE)):
            with self.subTest(status=status):
                tree = Path(self.tmp.name) / f"unrefined-{index}"
                write(tree / "tickets.toml", "[[entry]]\nid = 1\nafter = []\n")
                write(tree / "story-1.md", story(1, False))
                write(tree / "plan-1.md", plan(1, f"status: {status}\n", extra="acceptance_record: '通过'\n"))
                issues = [i for i in hc.check_tree(tree) if i.check == CHECK_UNREFINED]
                self.assertEqual(len(issues), 1, status)

    def test_REQ_07_done_with_acceptance_record_is_not_reported(self):
        issues = hc.check_tree(make_issue_tree(self.tmp.name))
        self.assertEqual([issue for issue in issues if issue.story == "10"], [])

    def test_REQ_07_empty_acceptance_record_variants(self):
        for index, record in enumerate(["''", '""', "null", "~", "  "]):
            with self.subTest(record=record):
                tree = Path(self.tmp.name) / f"record-{index}"
                write(tree / "tickets.toml", "[[entry]]\nid = 1\nafter = []\n")
                write(tree / "story-1.md", story(1, True))
                write(tree / "plan-1.md", plan(1, "status: done\n", extra=f"acceptance_record: {record}\n"))
                issues = hc.check_tree(tree)
                self.assertEqual([i.check for i in issues], [CHECK_NO_RECORD])

    def test_story_without_plan_is_not_reported(self):
        issues = hc.check_tree(make_healthy_tree(self.tmp.name))
        self.assertEqual([issue for issue in issues if issue.story == "4"], [])

    def test_REQ_04_plan_whose_ticket_has_no_entry_is_a_dangling_reference(self):
        tree = Path(self.tmp.name) / "orphan-plan"
        write(tree / "tickets.toml", "[[entry]]\nid = 1\nafter = []\n")
        write(tree / "plan-9.md", plan(9, "status: reopen\n"))
        issues = hc.check_tree(tree)
        self.assertEqual([(i.story, i.check) for i in issues], [("9", CHECK_DANGLING)])
        self.assertIn("'9'", issues[0].detail)

    def test_REQ_01_wrong_entry_table_name_is_a_parse_failure(self):
        tree = Path(self.tmp.name) / "wrong-table"
        write(tree / "tickets.toml", "[[entries]]\nid = 1\nafter = []\n")
        issues = hc.check_tree(tree)
        self.assertEqual([i.check for i in issues], [CHECK_PARSE])
        self.assertIn("[[entry]]", issues[0].detail)
        self.assertEqual(hc.exit_code(issues), 2)

    def test_REQ_01_non_utf8_toml_is_a_parse_failure(self):
        tree = Path(self.tmp.name) / "bad-encoding-toml"
        (tree / "tickets").mkdir(parents=True)
        (tree / "tickets" / "tickets.toml").write_bytes(b"[[entry]]\nid = 1\ntitle = \"\xff\"\n")
        issues = hc.check_tree(tree)
        self.assertEqual([i.check for i in issues], [CHECK_PARSE])
        self.assertEqual(hc.exit_code(issues), 2)

    def test_non_utf8_story_file_is_a_parse_failure_and_the_rest_is_still_checked(self):
        tree = Path(self.tmp.name) / "bad-encoding-story"
        write(tree / "tickets.toml", "[[entry]]\nid = 1\nafter = []\n\n[[entry]]\nid = 2\nafter = []\n")
        (tree / "story-1.md").write_bytes(b"---\nid: 1\nrefined: true\n---\n\xff")
        write(tree / "story-2.md", story(2, True))
        write(tree / "plan-2.md", plan(2, "status: reopen\n"))
        issues = hc.check_tree(tree)
        self.assertEqual([(Path(i.file).name, i.check) for i in issues], [("plan-2.md", CHECK_STATUS), ("story-1.md", CHECK_PARSE)])
        self.assertEqual(hc.exit_code(issues), 2)

    def test_REQ_03_trailing_comment_on_status_is_ignored(self):
        tree = Path(self.tmp.name) / "trailing-comment"
        write(tree / "tickets.toml", "[[entry]]\nid = 1\nafter = []\n")
        write(tree / "story-1.md", story(1, True, after='["trailing-comment"] # 同级目录\n'))
        write(tree / "plan-1.md", plan(1, "status: built # draft | ready-for-dev | ...\n"))
        self.assertEqual(hc.check_tree(tree), [])


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.issue_tree = make_issue_tree(self.tmp.name)
        self.healthy_tree = make_healthy_tree(self.tmp.name)

    def test_REQ_08_REQ_09_summary_matches_details(self):
        issues = hc.check_tree(self.issue_tree)
        report = hc.render_report(issues, [str(self.issue_tree)])
        lines = report.splitlines()
        self.assertEqual(lines[0], f"工单树健康检查：{self.issue_tree}")
        self.assertEqual(lines[1], f"问题总数：{len(ISSUE_TREE_EXPECTED)}")
        self.assertEqual(
            lines[2],
            "按检查项：解析失败 0 / 非法状态 2 / 悬空引用 2 / 未细化却可构建 1 / done 缺验收记录 2",
        )
        self.assertEqual(lines[3], "明细：")
        self.assertEqual(len(lines), 4 + len(ISSUE_TREE_EXPECTED))
        self.assertEqual(hc.exit_code(issues), 1)

    def test_REQ_09_each_line_lists_file_story_check_detail_in_order(self):
        report = hc.render_report(hc.check_tree(self.issue_tree), ["tree"])
        detail_lines = report.splitlines()[4:]
        for number, line in enumerate(detail_lines, 1):
            with self.subTest(line=line):
                self.assertRegex(line, rf"^{number}\. 文件=.+ 故事=.+ 检查项=.+ 说明=.+$")
        self.assertIn("检查项=未细化却可构建 说明=refined 为 false，但计划状态为 built", report)

    def test_REQ_10_healthy_report_has_zero_total(self):
        report = hc.render_report(hc.check_tree(self.healthy_tree), ["tree"])
        self.assertIn("\n问题总数：0\n", report)
        self.assertTrue(report.endswith("done 缺验收记录 0\n明细："), report)

    def test_check_names_are_fixed(self):
        self.assertEqual(hc.CHECKS, (CHECK_PARSE, CHECK_STATUS, CHECK_DANGLING, CHECK_UNREFINED, CHECK_NO_RECORD))

    def test_issue_order_is_stable(self):
        first = hc.check_tree(self.issue_tree)
        second = hc.check_tree(self.issue_tree)
        self.assertEqual(first, second)
        self.assertEqual([(i.file, i.story) for i in first], sorted((i.file, i.story) for i in first))

    def test_issue_order_sorts_numeric_ids_numerically(self):
        tree = Path(self.tmp.name) / "order"
        write(tree / "tickets.toml", "[[entry]]\nid = 10\nafter = [99]\n\n[[entry]]\nid = 2\nafter = [99]\n")
        self.assertEqual([i.story for i in hc.check_tree(tree)], ["2", "10"])


class CommandLineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.healthy = str(make_healthy_tree(self.tmp.name))
        self.issue = str(make_issue_tree(self.tmp.name))
        self.broken = str(make_broken_tree(self.tmp.name))

    def run_cli(self, *trees):
        completed = run_cli(*trees)
        self.assertEqual(completed.stderr, "")
        return completed

    def test_REQ_10_healthy_tree_exits_0(self):
        completed = self.run_cli(self.healthy)
        self.assertEqual(completed.returncode, 0, completed.stdout)
        self.assertIn("问题总数：0", completed.stdout)
        self.assertEqual(completed.stdout.count(" 检查项="), 0)

    def test_issue_tree_exits_1(self):
        completed = self.run_cli(self.issue)
        self.assertEqual(completed.returncode, 1, completed.stdout)
        self.assertIn(f"问题总数：{len(ISSUE_TREE_EXPECTED)}", completed.stdout)
        self.assertEqual(completed.stdout.count(" 检查项="), len(ISSUE_TREE_EXPECTED))

    def test_REQ_01_broken_tree_exits_2(self):
        completed = self.run_cli(self.broken)
        self.assertEqual(completed.returncode, 2, completed.stdout)
        self.assertEqual(completed.stdout.count(" 检查项="), 1)
        self.assertIn("解析失败 1 /", completed.stdout)
        self.assertIn("line 1", completed.stdout)

    def test_REQ_02_parse_failure_does_not_stop_other_trees(self):
        completed = self.run_cli(self.broken, self.issue)
        self.assertEqual(completed.returncode, 2)
        self.assertEqual(completed.stdout.count(" 检查项="), 1 + len(ISSUE_TREE_EXPECTED))
        self.assertIn("非法状态 2", completed.stdout)

    def test_trees_are_reported_in_command_line_order(self):
        completed = self.run_cli(self.issue, self.healthy, self.broken)
        detail = [line for line in completed.stdout.splitlines() if " 检查项=" in line]
        self.assertTrue(detail[0].startswith("1. 文件=" + self.issue))
        self.assertTrue(detail[-1].startswith(f"{len(ISSUE_TREE_EXPECTED) + 1}. 文件=" + self.broken))
        self.assertEqual(completed.returncode, 2)

    def test_DEC_5_missing_directory_is_one_issue_and_exit_2(self):
        missing = str(Path(self.tmp.name) / "nonexistent-dir")
        completed = self.run_cli(missing)
        self.assertEqual(completed.returncode, 2)
        self.assertIn("问题总数：1", completed.stdout)
        self.assertIn(f"文件={missing} 故事=- 检查项=目录不存在 说明=目录不存在", completed.stdout)
        self.assertIn("目录不存在：1", completed.stdout)

    def test_DEC_5_missing_directory_does_not_stop_other_trees(self):
        missing = str(Path(self.tmp.name) / "nonexistent-dir")
        completed = self.run_cli(missing, self.issue)
        self.assertEqual(completed.returncode, 2)
        self.assertEqual(completed.stdout.count(" 检查项="), 1 + len(ISSUE_TREE_EXPECTED))
        self.assertIn("非法状态 2", completed.stdout)

    def test_DEC_5_exit_code_combinations(self):
        self.assertEqual(self.run_cli(self.healthy).returncode, 0)
        self.assertEqual(self.run_cli(self.healthy, self.healthy).returncode, 0)
        self.assertEqual(self.run_cli(self.healthy, self.issue).returncode, 1)
        self.assertEqual(self.run_cli(self.issue, self.broken).returncode, 2)
        self.assertEqual(self.run_cli(self.broken, self.issue).returncode, 2)

    def test_file_instead_of_directory(self):
        completed = self.run_cli(str(SCRIPT))
        self.assertEqual(completed.returncode, 2)
        self.assertIn("检查项=目录不存在 说明=该路径不是目录", completed.stdout)

    def test_main_returns_exit_code_in_process(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(hc.main([self.healthy, self.issue, self.broken]), 2)
        self.assertEqual(output.getvalue().count(" 检查项="), 1 + len(ISSUE_TREE_EXPECTED))


class JsonOutputTests(unittest.TestCase):
    """--format json：与纯文本报告读取同一份问题列表和同一套计数。"""

    JSON_CHECKS = (CHECK_PARSE, CHECK_STATUS, CHECK_DANGLING, CHECK_UNREFINED, CHECK_NO_RECORD, CHECK_MISSING_DIR)
    ISSUE_KEYS = {"file", "story", "check", "detail"}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.healthy = str(make_healthy_tree(self.tmp.name))
        self.issue = str(make_issue_tree(self.tmp.name))
        self.broken = str(make_broken_tree(self.tmp.name))
        self.missing = str(Path(self.tmp.name) / "nonexistent-dir")

    def run_json(self, *trees):
        completed = run_cli(*trees, "--format", "json")
        self.assertEqual(completed.stderr, "")
        self.assertTrue(completed.stdout.endswith("}\n"), completed.stdout)
        return completed, json.loads(completed.stdout)

    def assert_report_shape(self, report):
        self.assertEqual(list(report), ["total_issues", "by_check", "issues"])
        self.assertIs(type(report["total_issues"]), int)
        self.assertEqual(list(report["by_check"]), list(self.JSON_CHECKS))
        for count in report["by_check"].values():
            self.assertIs(type(count), int)
        self.assertEqual(sum(report["by_check"].values()), report["total_issues"])
        self.assertEqual(report["total_issues"], len(report["issues"]))
        for entry in report["issues"]:
            self.assertEqual(set(entry), self.ISSUE_KEYS)
            for key in self.ISSUE_KEYS:
                self.assertIs(type(entry[key]), str, entry)

    @staticmethod
    def text_details(stdout):
        details = []
        for line in stdout.splitlines():
            match = re.fullmatch(r"\d+\. 文件=(.+?) 故事=(.+?) 检查项=(.+?) 说明=(.+)", line)
            if match:
                details.append(match.groups())
        return details

    def test_REQ_10_healthy_tree_json_is_empty(self):
        completed, report = self.run_json(self.healthy)
        self.assert_report_shape(report)
        self.assertEqual(completed.returncode, 0)
        self.assertEqual(report["total_issues"], 0)
        self.assertEqual(report["issues"], [])
        self.assertEqual(report["by_check"], dict.fromkeys(self.JSON_CHECKS, 0))

    def test_REQ_02_REQ_07_issue_tree_json_structure(self):
        completed, report = self.run_json(self.issue)
        self.assert_report_shape(report)
        self.assertEqual(completed.returncode, 1)
        self.assertEqual(report["total_issues"], len(ISSUE_TREE_EXPECTED))
        self.assertEqual(
            [(Path(entry["file"]).name, entry["story"], entry["check"]) for entry in report["issues"]],
            ISSUE_TREE_EXPECTED,
        )
        self.assertEqual(report["by_check"][CHECK_MISSING_DIR], 0)
        self.assertEqual(report["by_check"][CHECK_UNREFINED], 1)
        self.assertEqual(report["by_check"][CHECK_DANGLING], 2)

    def test_REQ_09_broken_and_missing_directory_json(self):
        completed, report = self.run_json(self.broken, self.missing)
        self.assert_report_shape(report)
        self.assertEqual(completed.returncode, 2)
        self.assertEqual(report["total_issues"], 2)
        # 多棵树按命令行顺序各报各的，不跨树重排：解析失败在前，目录不存在在后。
        self.assertEqual([entry["check"] for entry in report["issues"]], [CHECK_PARSE, CHECK_MISSING_DIR])
        self.assertEqual(report["by_check"][CHECK_PARSE], 1)
        self.assertEqual(report["by_check"][CHECK_MISSING_DIR], 1)
        self.assertEqual(report["issues"][1]["file"], self.missing)
        self.assertEqual(report["issues"][1]["detail"], "目录不存在")

    def test_REQ_08_json_issues_match_text_details_one_by_one(self):
        for trees in ((self.healthy,), (self.issue,), (self.broken,), (self.issue, self.broken, self.missing)):
            with self.subTest(trees=trees):
                text = run_cli(*trees)
                _, report = self.run_json(*trees)
                expected = [(entry["file"], entry["story"], entry["check"], entry["detail"]) for entry in report["issues"]]
                self.assertEqual(expected, self.text_details(text.stdout))
                self.assertEqual(report["total_issues"], len(expected))
                self.assertEqual(report["by_check"], self.text_counts(text.stdout))

    def text_counts(self, stdout):
        counts = dict.fromkeys(self.JSON_CHECKS, 0)
        for line in stdout.splitlines():
            if line.startswith("按检查项："):
                for item in line[len("按检查项："):].split(" / "):
                    name, count = item.rsplit(" ", 1)
                    counts[name] = int(count)
            elif line.startswith(CHECK_MISSING_DIR + "："):
                counts[CHECK_MISSING_DIR] = int(line.rsplit("：", 1)[1])
        return counts

    def test_REQ_10_json_exit_codes_match_text_mode(self):
        cases = ((self.healthy,), (self.issue,), (self.broken,), (self.missing,), (self.issue, self.broken, self.missing))
        codes = []
        for trees in cases:
            with self.subTest(trees=trees):
                text = run_cli(*trees)
                completed, _ = self.run_json(*trees)
                self.assertEqual(completed.returncode, text.returncode)
                codes.append(completed.returncode)
        self.assertEqual(codes, [0, 1, 2, 2, 2])

    def test_REQ_01_format_text_is_identical_to_default(self):
        for trees in ((self.healthy,), (self.issue,), (self.broken,), (self.missing,), (self.issue, self.healthy, self.broken)):
            with self.subTest(trees=trees):
                default = run_cli(*trees)
                explicit = run_cli(*trees, "--format", "text")
                self.assertEqual(explicit.stdout, default.stdout)
                self.assertEqual(explicit.returncode, default.returncode)
                self.assertEqual(explicit.stderr, "")
                self.assertNotIn('"total_issues"', explicit.stdout)

    def test_REQ_11_REQ_12_invalid_format_values_exit_2(self):
        for arguments in (["--format", "xml"], ["--format=JSON"], ["--format"], ["--format", ""], ["--format=Text", self.issue]):
            with self.subTest(arguments=arguments):
                completed = run_cli(self.issue, *arguments)
                self.assertEqual(completed.returncode, 2)
                self.assertEqual(completed.stdout, "")
                self.assertIn("--format", completed.stderr)
                self.assertIn("usage: ticket_tree_health_check.py", completed.stderr)

    def test_format_flag_is_accepted_before_the_trees(self):
        completed, report = self.run_json(self.healthy)
        reordered = run_cli("--format", "json", self.healthy)
        self.assertEqual(reordered.stdout, completed.stdout)
        self.assertEqual(reordered.returncode, 0)
        self.assertEqual(report["total_issues"], 0)

    def test_help_mentions_the_format_flag(self):
        completed = run_cli("--help")
        self.assertEqual(completed.returncode, 0)
        self.assertIn("--format {text,json}", completed.stdout)
        self.assertIn("--format", hc.__doc__)

    def test_INV_2_json_runs_without_site_packages(self):
        # 与 test_INV_2_imports_only_stdlib_modules 同样的隔离方式：-I 不把脚本目录放进 sys.path，
        # 所以由调用方显式指定仓库根目录；-S 不加载 site-packages。
        code = (
            "import sys\n"
            "sys.path.insert(0, sys.argv[1])\n"
            "import ticket_tree_health_check as hc\n"
            "sys.exit(hc.main(sys.argv[2:]))\n"
        )
        commands = (
            [sys.executable, "-I", "-S", "-c", code, str(REPO_ROOT)],
            [sys.executable, "-S", str(SCRIPT)],
        )
        for command in commands:
            with self.subTest(command=command[:4]):
                completed = subprocess.run(
                    [*command, self.issue, "--format", "json"],
                    cwd=REPO_ROOT,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                )
                self.assertEqual(completed.stderr, "")
                self.assertEqual(completed.returncode, 1)
                self.assert_report_shape(json.loads(completed.stdout))

    def test_main_prints_json_once_with_trailing_newline(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(hc.main([self.issue, "--format", "json"]), 1)
        self.assertEqual(output.getvalue(), hc.render_json(hc.check_tree(self.issue)) + "\n")

    def test_render_json_keeps_chinese_unescaped(self):
        rendered = hc.render_json(hc.check_tree(self.issue))
        self.assertNotIn("\\u", rendered)
        self.assertEqual(json.loads(rendered)["issues"][0]["check"], CHECK_STATUS)


class FrontmatterTests(unittest.TestCase):
    def test_no_frontmatter(self):
        self.assertEqual(hc.parse_frontmatter("# 标题\n"), {})
        self.assertEqual(hc.parse_frontmatter(""), {})

    def test_scalar_types(self):
        text = "---\nid: 1\nrefined: false\nokrs: []\na: ~\nb: null\nc: true\nd: \"x: y\"\ne: 'plain'\n---\nbody\n"
        data = hc.parse_frontmatter(text)
        self.assertEqual(data["id"], 1)
        self.assertIs(data["refined"], False)
        self.assertIs(data["c"], True)
        self.assertIsNone(data["a"])
        self.assertIsNone(data["b"])
        self.assertEqual(data["okrs"], [])
        self.assertEqual(data["d"], "x: y")
        self.assertEqual(data["e"], "plain")

    def test_flow_list(self):
        data = hc.parse_frontmatter('---\nafter: [1, "epic-x", \'y\']\nempty: [ ]\n---\n')
        self.assertEqual(data["after"], [1, "epic-x", "y"])
        self.assertEqual(data["empty"], [])

    def test_body_is_not_parsed(self):
        data = hc.parse_frontmatter("---\nid: 1\n---\n\nstatus: reopen\n")
        self.assertEqual(data, {"id": 1})

    def test_dangling_references_in_story_after_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / "tree"
            write(tree / "tickets.toml", "[[entry]]\nid = 1\nafter = []\n")
            write(tree / "story-1.md", story(1, True, after="[1, 5]"))
            issues = hc.check_tree(tree)
            self.assertEqual(len(issues), 1)
            self.assertTrue(issues[0].file.endswith("story-1.md"))
            self.assertIn("引用 5 ", issues[0].detail)


class InvariantTests(unittest.TestCase):
    def test_INV_1_source_contains_no_status_literal(self):
        # 状态字面量（包括注释里的）在健康检查源码中不允许出现：按整词匹配，
        # 这样 ready-for-dev 不会被 in-progress 之类的片段误判，也不会漏掉注释。
        source = SCRIPT.read_text(encoding="utf-8")
        for status in ttv.STATUSES:
            with self.subTest(status=status):
                self.assertIsNone(
                    re.search(r"(?<![A-Za-z0-9_-])" + re.escape(status) + r"(?![A-Za-z0-9_-])", source)
                )

    def test_INV_1_buildable_statuses_are_exactly_the_six_of_REQ_05(self):
        self.assertEqual(hc.BUILDABLE_STATUSES, BUILDABLE)
        self.assertEqual(len(hc.BUILDABLE_STATUSES), 6)
        self.assertTrue(hc.BUILDABLE_STATUSES <= set(ttv.STATUSES))
        self.assertEqual(hc.ACCEPTANCE_STATUSES, {"done"})

    def test_INV_1_status_list_is_the_validators(self):
        self.assertEqual(set(ttv.STATUSES), STATUSES)
        self.assertEqual(len(ttv.STATUSES), 8)

    @unittest.skipUnless(hasattr(sys, "stdlib_module_names"), "needs Python 3.10+")
    def test_INV_2_imports_only_stdlib_modules(self):
        # 只检查"导入并运行健康检查"这一动作新加载的模块；除 import 外还跑一遍 main，
        # 这样函数内的延迟导入也会被发现。-S 不加载 site-packages，接近未安装第三方包的环境。
        with tempfile.TemporaryDirectory() as tmp:
            healthy = make_healthy_tree(tmp)
            broken = make_broken_tree(tmp)
            code = (
                "import contextlib, io, json, sys\n"
                "sys.path.insert(0, sys.argv[1])\n"
                "top = lambda: {m for m in sys.modules if '.' not in m}\n"
                "before = top()\n"
                "import ticket_tree_health_check as hc\n"
                "with contextlib.redirect_stdout(io.StringIO()):\n"
                "    hc.main(sys.argv[2:])\n"
                # 校验器是本仓库的模块（状态清单的来源），不是第三方包。
                "loaded = sorted(top() - before - {'ticket_tree_health_check', 'ticket_transition_validator'})\n"
                "print(json.dumps(loaded))\n"
            )
            completed = subprocess.run(
                [sys.executable, "-I", "-S", "-c", code, str(REPO_ROOT), str(healthy), str(broken), "/nonexistent-dir"],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        imported = json.loads(completed.stdout)
        self.assertIn("tomllib", imported)
        self.assertIn("argparse", imported)
        third_party = [name for name in imported if name not in sys.stdlib_module_names]
        self.assertEqual(third_party, [])

    def test_check_does_not_write_ticket_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = make_issue_tree(tmp)
            before = {path: path.read_bytes() for path in sorted(tree.rglob("*")) if path.is_file()}
            hc.check_tree(tree)
            after = {path: path.read_bytes() for path in sorted(tree.rglob("*")) if path.is_file()}
            self.assertEqual(before, after)

    def test_INV_2_code_and_test_files_are_directly_in_repo_root(self):
        self.assertTrue((REPO_ROOT / ".git").exists(), f"{REPO_ROOT} 不是仓库根目录")
        root_py = {path.name for path in REPO_ROOT.glob("*.py")}
        self.assertIn(SCRIPT.name, root_py)
        self.assertIn("test_ticket_tree_health_check.py", root_py)


if __name__ == "__main__":
    unittest.main()
