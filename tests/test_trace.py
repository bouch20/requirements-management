"""scripts/trace.py の単体テスト（標準ライブラリの unittest のみ）。

実行: python3 -m unittest discover -s tests -v

各テストクラスは、詳細設計（DD）に対応する単体テストの記録（UT）から参照される。
  TestParse → DD-001、TestCheck → DD-002、TestSync → DD-003、TestProgress → DD-004、
  TestViewerData → DD-005、TestSaveItem → DD-007、TestServer → DD-008
"""
import contextlib
import http.client
import importlib.util
import io
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path

# 標準ライブラリの trace モジュールと名前が衝突するため、パスを指定して読み込む
_SPEC = importlib.util.spec_from_file_location("req_trace", Path(__file__).resolve().parent.parent / "scripts" / "trace.py")
T = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(T)

OKF = {"候補": "draft", "整理済": "stable", "承認": "stable", "実装済": "stable", "検証済": "stable", "取り下げ": "deprecated"}


def quiet(fn, *a, **k):
    """標準出力・標準エラーを捨てて実行し、(戻り値, 標準出力, 標準エラー) を返す。"""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        r = fn(*a, **k)
    return r, out.getvalue(), err.getvalue()


def item(typ, title, status, extra=(), rationale=True, body="## 内容\n\nテスト用。"):
    lines = [f"type: {typ}", f"title: {title}", f"status: {OKF[status]}", f"x-rm-status: {status}",
             "x-rm-owner: tester", "x-rm-created: 2026-12-15", "x-rm-version: 1"]
    if rationale:
        lines.append("x-rm-rationale: r")
    lines += list(extra)
    return "---\n" + "\n".join(lines) + "\n---\n\n" + body + "\n"


FILES = {
    "index.md": '---\nokf_version: "0.3"\ntitle: t\n---\n\n# t\n',
    "wishes/WISH-001.md": item("要望記録", "要望", "整理済", ["x-rm-held: 2026-12-01", "x-rm-from: x"], rationale=False,
                              body="## 要望\n\n1. 一つ目\n2. 二つ目"),
    "goals/GOAL-001.md": item("目的", "目的", "候補"),
    "requirements/REQ-001.md": item("要求", "要求", "候補", ["x-rm-kind: 業務", "x-rm-source: ヒアリング", "x-rm-priority: Must",
                                                          "x-rm-derives_from: [GOAL-001]", "x-rm-sources: [WISH-001#2]", "x-rm-related: []"]),
    "specifications/SPEC-001.md": item("要件", "要件", "候補", ["x-rm-kind: システム", "x-rm-priority: Must", "x-rm-verification: テスト",
                                                              "x-rm-satisfies: [REQ-001]", "x-rm-related: []"]),
    "basic-designs/BD-001.md": item("基本設計", "基本設計", "候補", ["x-rm-kind: アーキテクチャ", "x-rm-realizes: [SPEC-001]", "x-rm-related: []"]),
    "detailed-designs/DD-001.md": item("詳細設計", "詳細設計", "候補", ["x-rm-refines: [BD-001]", "x-rm-related: []"]),
    "code/CODE-001.md": item("コード", "コード", "実装済", ["x-rm-path: src/a.py", "x-rm-symbols: [foo]", "x-rm-implements: [DD-001]", "x-rm-related: []"]),
    "system-tests/ST-001.md": item("システムテスト", "システムテスト", "候補", ["x-rm-verifies: [SPEC-001]", "x-rm-related: []"]),
    "acceptance-tests/AT-001.md": item("受入テスト", "受入テスト", "候補", ["x-rm-verifies: [REQ-001]", "x-rm-related: []"]),
}


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.repo = Path(self._tmp.name)
        (self.repo / ".git").mkdir()
        (self.repo / "src").mkdir()
        (self.repo / "src" / "a.py").write_text("def foo():\n    return 1\n", encoding="utf-8")
        self.root = self.repo / "knowledge"
        for rel, text in FILES.items():
            self.write(rel, text)
        quiet(T.sync, self.root)

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def read(self, rel):
        return (self.root / rel).read_text(encoding="utf-8")

    def edit(self, rel, old, new, sync=True):
        text = self.read(rel)
        self.assertIn(old, text, f"{rel} に {old!r} がない")
        (self.root / rel).write_text(text.replace(old, new, 1), encoding="utf-8")
        if sync:
            quiet(T.sync, self.root)

    def errors(self):
        return T.collect_errors(self.root)

    def assertErrorContains(self, fragment):
        errs = self.errors()
        self.assertTrue(any(fragment in e for e in errs), f"{fragment!r} を含むエラーがない: {errs}")


class TestParse(Base):
    """DD-001 記録の読み込みと解析"""

    def test_parse_reads_scalars_and_lists(self):
        meta, head, body = T.parse(self.root / "requirements/REQ-001.md")
        self.assertEqual(meta["type"], "要求")
        self.assertEqual(meta["x-rm-derives_from"], ["GOAL-001"])
        self.assertEqual(meta["x-rm-sources"], ["WISH-001#2"])
        self.assertEqual(meta["x-rm-related"], [])
        self.assertTrue(head.startswith("---\n") and head.endswith("---\n"))
        self.assertIn("## 内容", body)

    def test_parse_ignores_blank_lines_and_comments(self):
        p = self.write("goals/GOAL-009.md", "---\n# コメント\n\ntype: 目的\ntitle: a\n---\n本文\n")
        meta, _, _ = T.parse(p)
        self.assertEqual(meta, {"type": "目的", "title": "a"})

    def test_parse_fails_on_line_without_colon(self):
        p = self.write("goals/GOAL-009.md", "---\ntype 目的\n---\n本文\n")
        self.assertEqual(T.parse(p), (None, None, None))

    def test_parse_fails_without_frontmatter(self):
        p = self.write("goals/GOAL-009.md", "本文だけ\n")
        self.assertEqual(T.parse(p), (None, None, None))

    def test_load_uses_file_name_as_id_and_collects_numbered_items(self):
        items, errors = T.load(self.root)
        self.assertEqual(errors, [])
        self.assertIn("REQ-001", items)
        self.assertEqual(items["REQ-001"]["_prefix"], "REQ")
        self.assertEqual(items["WISH-001"]["_numbers"], {"1", "2"})
        self.assertNotIn("index", items)

    def test_load_reports_unparsable_file_and_keeps_others(self):
        self.write("goals/GOAL-009.md", "本文だけ\n")
        items, errors = T.load(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("GOAL-009.md", errors[0])
        self.assertIn("GOAL-001", items)

    def test_split_body_separates_generated_block(self):
        _, _, body = T.parse(self.root / "requirements/REQ-001.md")
        text, block = T.split_body(body)
        self.assertNotIn("trace:begin", text)
        self.assertTrue(block.startswith("<!-- trace:begin"))
        self.assertTrue(block.endswith("<!-- trace:end -->"))

    def test_split_body_without_block(self):
        text, block = T.split_body("\n## 見出し\n\n本文\n")
        self.assertEqual(block, "")
        self.assertIn("本文", text)


class TestCheck(Base):
    """DD-002 検証規則"""

    def test_duplicate_id_reports_both_paths_even_when_the_valid_file_is_loaded_last(self):
        original = self.root / "goals/GOAL-001.md"
        misplaced = self.write("wishes/GOAL-001.md", self.read("goals/GOAL-001.md"))
        code, _, err = quiet(T.check, self.root)
        self.assertEqual(code, 1)
        self.assertIn("ID GOAL-001 が重複", err)
        self.assertIn(str(original), err)
        self.assertIn(str(misplaced), err)
        self.assertEqual(quiet(T.sync, self.root)[0], 1)

    def test_link_keys_are_restricted_to_the_record_kind(self):
        rel = "specifications/SPEC-001.md"
        self.edit(rel, "x-rm-related: []", "x-rm-related: []\nx-rm-verifies: [GOAL-001]\n"
                  "x-rm-sources: [WISH-001#2]\nx-rm-affects: [REQ-001]")
        for key in ("verifies", "sources", "affects"):
            with self.subTest(key=key):
                self.assertErrorContains(f"x-rm-{key} は SPEC- のリンクには使えない")
        self.assertNotIn("検証する対象:", self.read(rel))
        self.assertNotIn("影響を受ける項目:", self.read(rel))

    def test_valid_bundle_has_no_errors(self):
        self.assertEqual(self.errors(), [])

    def test_missing_index_is_error(self):
        (self.root / "index.md").unlink()
        self.assertErrorContains("index.md が必要")

    def test_wrong_okf_version_is_error(self):
        self.write("index.md", '---\nokf_version: "0.2"\n---\n')
        self.assertErrorContains("okf_version")

    def test_type_must_match_kind(self):
        self.edit("requirements/REQ-001.md", "type: 要求", "type: 要件")
        self.assertErrorContains("type は '要求' にする")

    def test_id_must_not_be_in_frontmatter(self):
        self.edit("requirements/REQ-001.md", "type: 要求\n", "type: 要求\nid: REQ-001\n")
        self.assertErrorContains("id は frontmatter に書かない")

    def test_unsafe_yaml_value_is_error(self):
        self.edit("requirements/REQ-001.md", "title: 要求", "title: a: b")
        self.assertErrorContains("': ' や ' #'")

    def test_file_name_must_follow_id_format(self):
        self.write("goals/goal-x.md", item("目的", "x", "候補"))
        self.assertErrorContains("GOAL-NNN.md")

    def test_required_item_missing_is_error(self):
        self.edit("requirements/REQ-001.md", "x-rm-owner: tester\n", "x-rm-owner: \n")
        self.assertErrorContains("必須項目 x-rm-owner")

    def test_wish_does_not_require_rationale(self):
        self.assertEqual(self.errors(), [])

    def test_status_must_be_allowed_for_kind(self):
        self.edit("requirements/REQ-001.md", "x-rm-status: 候補", "x-rm-status: 整理済")
        self.assertErrorContains("は ['")

    def test_okf_status_must_match(self):
        self.edit("requirements/REQ-001.md", "status: draft", "status: stable")
        self.assertErrorContains("status は 'draft' にする")

    def test_priority_date_and_version_formats(self):
        self.edit("requirements/REQ-001.md", "x-rm-priority: Must", "x-rm-priority: High")
        self.edit("requirements/REQ-001.md", "x-rm-created: 2026-12-15", "x-rm-created: 15/12/2026")
        self.edit("requirements/REQ-001.md", "x-rm-version: 1", "x-rm-version: one")
        for fragment in ("x-rm-priority", "x-rm-created は YYYY-MM-DD", "x-rm-version は整数"):
            self.assertErrorContains(fragment)

    def test_dangling_reference_is_error(self):
        self.edit("requirements/REQ-001.md", "x-rm-derives_from: [GOAL-001]", "x-rm-derives_from: [GOAL-099]")
        self.assertErrorContains("GOAL-099 が存在しない")

    def test_link_must_not_skip_a_level(self):
        # システムテストは要件を、受入テストは要求を指す。1 段飛ばしてどちらも指せない
        self.edit("system-tests/ST-001.md", "x-rm-verifies: [SPEC-001]", "x-rm-verifies: [BD-001]")
        self.assertErrorContains("x-rm-verifies は SPEC- を参照する")
        self.edit("acceptance-tests/AT-001.md", "x-rm-verifies: [REQ-001]", "x-rm-verifies: [SPEC-001]")
        self.assertErrorContains("x-rm-verifies は REQ- を参照する")

    def test_code_must_point_to_detailed_design_not_basic_design(self):
        self.edit("code/CODE-001.md", "x-rm-implements: [DD-001]", "x-rm-implements: [BD-001]")
        self.assertErrorContains("x-rm-implements は DD- を参照する")

    def test_related_must_be_same_kind(self):
        self.edit("specifications/SPEC-001.md", "x-rm-related: []", "x-rm-related: [BD-001]")
        self.assertErrorContains("x-rm-related は同じ種別")

    def test_related_to_same_kind_is_allowed(self):
        self.write("specifications/SPEC-002.md", item("要件", "要件2", "候補", ["x-rm-kind: システム", "x-rm-priority: Must",
                   "x-rm-verification: テスト", "x-rm-satisfies: [REQ-001]", "x-rm-related: [SPEC-001]"]))
        quiet(T.sync, self.root)
        self.assertEqual(self.errors(), [])

    def test_sources_must_point_to_wish(self):
        self.edit("requirements/REQ-001.md", "x-rm-sources: [WISH-001#2]", "x-rm-sources: [SPEC-001]")
        self.assertErrorContains("sources は WISH-")

    def test_wish_anchor_must_exist_in_body(self):
        self.edit("requirements/REQ-001.md", "WISH-001#2", "WISH-001#9")
        self.assertErrorContains("番号付き項目 9.")

    def test_required_link_is_needed_unless_withdrawn(self):
        self.edit("specifications/SPEC-001.md", "x-rm-satisfies: [REQ-001]", "x-rm-satisfies: []")
        self.assertErrorContains("x-rm-satisfies が 1 件以上必要")
        self.edit("specifications/SPEC-001.md", "x-rm-status: 候補", "x-rm-status: 取り下げ")
        self.edit("specifications/SPEC-001.md", "status: draft", "status: deprecated")
        self.assertFalse(any("x-rm-satisfies が 1 件以上必要" in e for e in self.errors()))

    def test_code_path_must_exist(self):
        self.edit("code/CODE-001.md", "x-rm-path: src/a.py", "x-rm-path: src/none.py")
        self.assertErrorContains("src/none.py が存在しない")

    def test_integration_test_path_and_symbols_are_checked_when_given(self):
        # 結合テストの path / symbols は任意。書かれていれば、コード・単体テストと同じく実在を検査する
        self.write("integration-tests/IT-001.md", item("結合テスト", "結合", "候補", ["x-rm-path: src/a.py", "x-rm-symbols: [foo]",
                   "x-rm-verifies: [BD-001]", "x-rm-related: []"]))
        quiet(T.sync, self.root)
        self.assertEqual(self.errors(), [])
        self.edit("integration-tests/IT-001.md", "x-rm-symbols: [foo]", "x-rm-symbols: [nothing]")
        self.assertErrorContains("'nothing' が src/a.py に見つからない")

    def test_code_symbol_must_exist_in_file(self):
        self.edit("code/CODE-001.md", "x-rm-symbols: [foo]", "x-rm-symbols: [foo, bar]")
        self.assertErrorContains("'bar' が src/a.py に見つからない")

    def test_stale_link_block_is_error_until_sync(self):
        self.edit("requirements/REQ-001.md", "x-rm-derives_from: [GOAL-001]", "x-rm-derives_from: [GOAL-001, GOAL-002]", sync=False)
        self.write("goals/GOAL-002.md", item("目的", "目的2", "候補"))
        self.assertErrorContains("本文の「関連」リンクが frontmatter と一致しない")
        quiet(T.sync, self.root)
        self.assertEqual(self.errors(), [])

    def test_organized_wish_must_be_cited_by_a_requirement(self):
        self.edit("requirements/REQ-001.md", "x-rm-sources: [WISH-001#2]", "x-rm-sources: []")
        self.assertErrorContains("整理済だが、どの要求の x-rm-sources からも参照されていない")

    def test_check_returns_nonzero_exit_code_on_error(self):
        self.assertEqual(quiet(T.check, self.root)[0], 0)
        (self.root / "index.md").unlink()
        code, _, err = quiet(T.check, self.root)
        self.assertEqual(code, 1)
        self.assertIn("index.md", err)

    def test_code_check_is_skipped_outside_a_git_repository(self):
        import shutil
        outside = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, outside, True)
        shutil.copytree(self.root, outside / "knowledge")
        self.edit("code/CODE-001.md", "x-rm-path: src/a.py", "x-rm-path: src/none.py", sync=False)
        shutil.copy(self.root / "code/CODE-001.md", outside / "knowledge/code/CODE-001.md")
        self.assertIsNone(T.find_repo_root(outside / "knowledge"))
        self.assertFalse(any("が存在しない" in e for e in T.collect_errors(outside / "knowledge")))


class TestSync(Base):
    """DD-003 関連リンクの同期"""

    def test_sync_generates_markdown_links_with_relative_paths(self):
        text = self.read("requirements/REQ-001.md")
        self.assertIn("- 上位の目的: [GOAL-001 目的](../goals/GOAL-001.md)", text)
        self.assertIn("- 要望の出典: [WISH-001#2 要望](../wishes/WISH-001.md)", text)
        self.assertIn("<!-- trace:end -->", text)

    def test_link_labels_follow_the_defined_order(self):
        self.edit("specifications/SPEC-001.md", "x-rm-related: []", "x-rm-related: [SPEC-002]", sync=False)
        self.write("specifications/SPEC-002.md", item("要件", "要件2", "候補", ["x-rm-kind: システム", "x-rm-priority: Must",
                   "x-rm-verification: テスト", "x-rm-satisfies: [REQ-001]", "x-rm-related: []"]))
        quiet(T.sync, self.root)
        text = self.read("specifications/SPEC-001.md")
        self.assertLess(text.index("実現する要求"), text.index("- 関連"))

    def test_sync_is_idempotent(self):
        before = self.read("requirements/REQ-001.md")
        _, out, _ = quiet(T.sync, self.root)
        self.assertIn("0 件を更新", out)
        self.assertEqual(self.read("requirements/REQ-001.md"), before)

    def test_sync_updates_only_changed_blocks(self):
        self.write("goals/GOAL-002.md", item("目的", "目的2", "候補"))
        self.edit("requirements/REQ-001.md", "x-rm-derives_from: [GOAL-001]", "x-rm-derives_from: [GOAL-001, GOAL-002]", sync=False)
        _, out, _ = quiet(T.sync, self.root)
        self.assertIn("1 件を更新", out)
        self.assertIn("GOAL-002.md", self.read("requirements/REQ-001.md"))

    def test_sync_preserves_a_marker_example_and_the_following_prose(self):
        rel = "requirements/REQ-001.md"
        example = f"```html\n{T.BLOCK_BEGIN}\n```\n\nここは手書きの本文。  \n\n"
        self.edit(rel, T.BLOCK_BEGIN, example + T.BLOCK_BEGIN, sync=False)
        self.edit("goals/GOAL-001.md", "title: 目的", "title: 更新した目的", sync=False)
        self.assertEqual(quiet(T.sync, self.root)[0], 0)
        self.assertIn(example, self.read(rel))
        self.assertIn("GOAL-001 更新した目的", self.read(rel))
        self.assertEqual(self.errors(), [])
        self.assertIn("0 件を更新", quiet(T.sync, self.root)[1])

    def test_item_without_links_has_no_block(self):
        self.assertNotIn("trace:begin", self.read("goals/GOAL-001.md"))

    def test_unknown_references_are_not_emitted(self):
        items, _ = T.load(self.root)
        items["REQ-001"]["x-rm-derives_from"] = ["GOAL-001", "GOAL-404"]
        block = T.expected_block(items["REQ-001"], items)
        self.assertIn("GOAL-001", block)
        self.assertNotIn("GOAL-404", block)

    def test_text_outside_block_is_preserved(self):
        self.edit("requirements/REQ-001.md", "テスト用。", "テスト用。\n\n追記した文章。", sync=False)
        quiet(T.sync, self.root)
        self.assertIn("追記した文章。", self.read("requirements/REQ-001.md"))


class TestProgress(Base):
    """DD-004 トレース行・実装状況・V 字の充足の算出"""

    def test_roll_rules(self):
        self.assertEqual(T._roll([]), "未実装")
        self.assertEqual(T._roll(["実装済", "実装済"]), "実装済")
        self.assertEqual(T._roll(["未実装", "未実装"]), "未実装")
        self.assertEqual(T._roll(["実装済", "一部"]), "一部")
        self.assertEqual(T._roll(["実装済", "未実装"]), "一部")
        self.assertEqual(T._roll(["一部"]), "一部")

    def test_trace_rows_follow_the_v_model(self):
        items, _ = T.load(self.root)
        rows = T.trace_rows(items)
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual((r["g"], r["r"], r["s"]), ("GOAL-001", "REQ-001", "SPEC-001"))
        self.assertEqual((r["bd"], r["dd"], r["code"]), (["BD-001"], ["DD-001"], ["CODE-001"]))
        self.assertEqual((r["cr"], r["ut"], r["it"], r["st"], r["at"]), ([], [], [], ["ST-001"], ["AT-001"]))

    def test_trace_rows_keep_requirement_without_specification(self):
        self.write("requirements/REQ-002.md", item("要求", "要求2", "候補", ["x-rm-kind: 業務", "x-rm-source: x", "x-rm-priority: Must",
                   "x-rm-derives_from: [GOAL-001]", "x-rm-related: []"]))
        items, _ = T.load(self.root)
        row = next(r for r in T.trace_rows(items) if r["r"] == "REQ-002")
        self.assertIsNone(row["s"])
        self.assertEqual(row["bd"], [])

    def test_implementation_rolls_up_from_code_to_specification(self):
        items, _ = T.load(self.root)
        self.assertEqual(T.progress(items)["specs"]["SPEC-001"]["impl"], "実装済")
        self.edit("code/CODE-001.md", "x-rm-status: 実装済", "x-rm-status: 一部")
        self.edit("code/CODE-001.md", "status: stable", "status: draft")
        items, _ = T.load(self.root)
        sp = T.progress(items)["specs"]["SPEC-001"]
        self.assertEqual((sp["impl"], sp["bd_state"]["BD-001"], sp["dd_state"]["DD-001"]), ("一部", "一部", "一部"))

    def test_design_without_code_is_not_implemented(self):
        (self.root / "code/CODE-001.md").unlink()
        items, _ = T.load(self.root)
        self.assertEqual(T.progress(items)["specs"]["SPEC-001"]["impl"], "未実装")

    def test_withdrawn_code_is_excluded(self):
        self.edit("code/CODE-001.md", "x-rm-status: 実装済", "x-rm-status: 取り下げ")
        items, _ = T.load(self.root)
        self.assertEqual(T.progress(items)["specs"]["SPEC-001"]["impl"], "未実装")

    def test_verification_states(self):
        items, _ = T.load(self.root)
        pr = T.progress(items)
        self.assertEqual(pr["specs"]["SPEC-001"]["verif"], {"cr": "なし", "ut": "なし", "it": "なし", "st": "未検証"})
        self.assertEqual(pr["reqs"]["REQ-001"]["at"], "未検証")
        for rel in ("system-tests/ST-001.md", "acceptance-tests/AT-001.md"):
            self.edit(rel, "x-rm-status: 候補", "x-rm-status: 検証済")
            self.edit(rel, "status: draft", "status: stable")
        items, _ = T.load(self.root)
        pr = T.progress(items)
        self.assertEqual(pr["specs"]["SPEC-001"]["verif"]["st"], "検証済")
        self.assertEqual(pr["reqs"]["REQ-001"]["at"], "検証済")

    def test_verification_needs_every_target_to_be_covered(self):
        # 詳細設計が 2 件あり、単体テストが 1 件だけなら、検証済ではなく未検証
        self.write("detailed-designs/DD-002.md", item("詳細設計", "詳細設計2", "候補", ["x-rm-refines: [BD-001]", "x-rm-related: []"]))
        self.write("unit-tests/UT-001.md", item("単体テスト", "単体", "検証済", ["x-rm-path: src/a.py", "x-rm-symbols: [foo]",
                   "x-rm-verifies: [DD-001]", "x-rm-related: []"]))
        quiet(T.sync, self.root)
        items, _ = T.load(self.root)
        self.assertEqual(T.progress(items)["specs"]["SPEC-001"]["verif"]["ut"], "未検証")

    def test_requirement_summary_counts(self):
        items, _ = T.load(self.root)
        info = T.progress(items)["reqs"]["REQ-001"]
        self.assertEqual(info["impl"], {"実装済": 1, "一部": 0, "未実装": 0})
        self.assertEqual(info["st"], {"検証済": 0, "未検証": 1, "なし": 0})
        self.assertEqual(info["at"], "未検証")

    def test_vmodel_counts_adjacent_coverage(self):
        items, _ = T.load(self.root)
        vm = T.vmodel(items)
        self.assertEqual({l["prefix"]: l["count"] for l in vm["levels"]},
                         {"REQ": 1, "SPEC": 1, "BD": 1, "DD": 1, "CODE": 1, "CR": 0, "UT": 0, "IT": 0, "ST": 1, "AT": 1})
        pair = {(p["child"], p["parent"]): (p["covered"], p["total"]) for p in vm["pairs"]}
        self.assertEqual(pair[("SPEC", "REQ")], (1, 1))
        self.assertEqual(pair[("BD", "SPEC")], (1, 1))
        self.assertEqual(pair[("CR", "CODE")], (0, 1))
        self.assertEqual(pair[("UT", "DD")], (0, 1))
        self.assertEqual(pair[("ST", "SPEC")], (1, 1))
        self.assertEqual(pair[("AT", "REQ")], (1, 1))


class TestViewerData(Base):
    """DD-005 ビューアのデータ形式と HTML の出力"""

    def test_viewer_data_shape(self):
        d = T.viewer_data(self.root)
        self.assertEqual(set(d), {"items", "edges", "rows", "statuses", "progress", "vmodel"})
        ids = {i["id"] for i in d["items"]}
        self.assertEqual(ids, {"WISH-001", "GOAL-001", "REQ-001", "SPEC-001", "BD-001", "DD-001", "CODE-001", "ST-001", "AT-001"})
        req = next(i for i in d["items"] if i["id"] == "REQ-001")
        self.assertEqual(req["type"], "要求")
        self.assertEqual(req["fields"]["priority"], "Must")
        self.assertNotIn("trace:begin", req["body"])
        self.assertEqual(req["path"], "requirements/REQ-001.md")

    def test_trace_edges_go_from_parent_to_child(self):
        edges = {(e["s"], e["t"]) for e in T.viewer_data(self.root)["edges"] if e["kind"] == "trace"}
        self.assertEqual(edges, {("GOAL-001", "REQ-001"), ("WISH-001", "REQ-001"), ("REQ-001", "SPEC-001"), ("SPEC-001", "BD-001"),
                                 ("BD-001", "DD-001"), ("DD-001", "CODE-001"), ("SPEC-001", "ST-001"), ("REQ-001", "AT-001")})

    def test_source_edge_keeps_the_anchored_reference(self):
        e = next(e for e in T.viewer_data(self.root)["edges"] if e["s"] == "WISH-001")
        self.assertEqual(e["ref"], "WISH-001#2")

    def test_auxiliary_edges_for_related_and_affects(self):
        self.write("changes/CHG-001.md", item("変更", "変更", "候補", ["x-rm-level: 実現手段・要件", "x-rm-reason: 学習", "x-rm-affects: [SPEC-001]"]))
        quiet(T.sync, self.root)
        aux = [(e["s"], e["t"], e["kind"]) for e in T.viewer_data(self.root)["edges"] if e["kind"] != "trace"]
        self.assertIn(("CHG-001", "SPEC-001", "affects"), aux)

    def test_status_choices_per_kind(self):
        st = T.viewer_data(self.root)["statuses"]
        self.assertEqual(st["WISH"], ["候補", "整理済"])
        self.assertEqual(st["CODE"], ["未実装", "一部", "実装済", "取り下げ"])
        self.assertEqual(st["REQ"], ["候補", "承認", "実装中", "検証済", "取り下げ"])

    def test_inconsistent_bundle_is_refused(self):
        self.edit("requirements/REQ-001.md", "type: 要求\n", "type: 要求\n\n")  # 空行は無視される
        self.write("goals/GOAL-009.md", "本文だけ\n")
        with self.assertRaises(ValueError):
            T.viewer_data(self.root)

    def test_render_html_embeds_json_and_replaces_placeholders(self):
        html = T.render_html(self.root, editable=False)
        self.assertNotIn("__DATA__", html)
        self.assertNotIn("__EDITABLE__", html)
        self.assertIn("const EDITABLE = false;", html)
        self.assertIn("const EDITABLE = true;", T.render_html(self.root, editable=True))
        payload = html.split('<script id="data" type="application/json">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(len(json.loads(payload)["items"]), 9)

    def test_render_html_escapes_script_end_tag_in_body(self):
        self.edit("goals/GOAL-001.md", "テスト用。", "テスト用。</script><b>x</b>")
        html = T.render_html(self.root, editable=False)
        payload = html.split('<script id="data" type="application/json">', 1)[1].split('</script>\n<script>', 1)[0]
        self.assertNotIn("</script>", payload)
        body = next(i for i in json.loads(payload)["items"] if i["id"] == "GOAL-001")["body"]
        self.assertIn("</script>", body)

    def test_build_writes_file_and_returns_zero(self):
        out = self.repo / "site" / "index.html"
        code, _, _ = quiet(T.build, self.root, out)
        self.assertEqual(code, 0)
        self.assertTrue(out.exists())

    def test_build_fails_without_writing_when_bundle_is_inconsistent(self):
        self.write("goals/GOAL-009.md", "本文だけ\n")
        out = self.repo / "site" / "index.html"
        code, _, err = quiet(T.build, self.root, out)
        self.assertEqual(code, 1)
        self.assertFalse(out.exists())
        self.assertIn("GOAL-009.md", err)


class TestSaveItem(Base):
    """DD-007 保存処理"""

    def test_atomic_write_leaves_no_temp_file_on_failure_and_keeps_the_mode(self):
        # 再レビューの指摘 C: 置き換えに失敗しても一時ファイルを残さない。元の権限を引き継ぐ
        from unittest import mock
        path = self.root / "requirements" / "REQ-001.md"
        os.chmod(path, 0o640)
        T._write_atomic(path, "x\n")
        self.assertEqual(path.stat().st_mode & 0o777, 0o640)
        with mock.patch.object(T.os, "replace", side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                T._write_atomic(path, "y\n")
        self.assertEqual(path.read_text(encoding="utf-8"), "x\n")
        self.assertEqual([p.name for p in path.parent.iterdir() if p.name.endswith(".tmp")], [])

    def test_status_change_updates_both_status_fields_and_keeps_version(self):
        ok, errs = T.save_item(self.root, "REQ-001", status="承認")
        self.assertEqual((ok, errs), (True, []))
        text = self.read("requirements/REQ-001.md")
        self.assertIn("x-rm-status: 承認", text)
        self.assertIn("status: stable", text)
        self.assertIn("x-rm-version: 1", text)
        self.assertEqual(self.errors(), [])

    def test_code_status_maps_to_okf_status(self):
        ok, _ = T.save_item(self.root, "CODE-001", status="一部")
        self.assertTrue(ok)
        text = self.read("code/CODE-001.md")
        self.assertIn("x-rm-status: 一部", text)
        self.assertIn("\nstatus: draft", text)

    def test_body_change_increments_version_and_keeps_generated_block(self):
        ok, errs = T.save_item(self.root, "REQ-001", body="## 要求文\n\n書き換えた。")
        self.assertEqual((ok, errs), (True, []))
        text = self.read("requirements/REQ-001.md")
        self.assertIn("書き換えた。", text)
        self.assertIn("x-rm-version: 2", text)
        self.assertIn("- 上位の目的: [GOAL-001 目的]", text)
        self.assertEqual(self.errors(), [])

    def test_body_change_increments_version_with_the_same_whitespace_as_the_parser(self):
        rel = "requirements/REQ-001.md"
        for line in ("x-rm-version:\t1", "x-rm-version : 1  "):
            with self.subTest(line=line):
                self.write(rel, FILES[rel].replace("x-rm-version: 1", line))
                quiet(T.sync, self.root)
                self.assertEqual(self.errors(), [])
                self.assertEqual(T.save_item(self.root, "REQ-001", body="更新した本文。"), (True, []))
                meta, _, _ = T.parse(self.root / rel)
                self.assertEqual(meta["x-rm-version"], "2")
                self.assertIn(line.replace("1", "2") + "\n", self.read(rel))

    def test_body_revision_still_matches_after_status_and_generated_link_updates(self):
        item_id = "REQ-001"
        data = T.viewer_data(self.root, editable=True)
        revision = next(i["body_revision"] for i in data["items"] if i["id"] == item_id)
        self.assertEqual(T.save_item(self.root, item_id, status="承認"), (True, []))
        self.edit("goals/GOAL-001.md", "title: 目的", "title: 更新した目的")
        self.assertEqual(T.save_item(self.root, item_id, body="更新した本文。", expected_revision=revision), (True, []))
        text = self.read("requirements/REQ-001.md")
        self.assertIn("x-rm-status: 承認", text)
        self.assertIn("GOAL-001 更新した目的", text)
        self.assertIn("更新した本文。", text)
        self.assertEqual(self.errors(), [])

    def test_saving_same_body_does_not_change_the_file(self):
        before = self.read("requirements/REQ-001.md")
        items, _ = T.load(self.root)
        _, _, body = T.parse(items["REQ-001"]["_path"])
        text, _ = T.split_body(body)
        ok, _ = T.save_item(self.root, "REQ-001", body=text)
        self.assertTrue(ok)
        self.assertEqual(self.read("requirements/REQ-001.md"), before)

    def test_status_and_body_can_be_saved_together(self):
        ok, _ = T.save_item(self.root, "SPEC-001", status="承認", body="## 要件文\n\n変更。")
        self.assertTrue(ok)
        text = self.read("specifications/SPEC-001.md")
        self.assertIn("x-rm-status: 承認", text)
        self.assertIn("x-rm-version: 2", text)

    def test_status_not_allowed_for_kind_is_rejected_without_change(self):
        before = self.read("requirements/REQ-001.md")
        ok, errs = T.save_item(self.root, "REQ-001", status="整理済")
        self.assertFalse(ok)
        self.assertIn("この種別では使えない", errs[0])
        self.assertEqual(self.read("requirements/REQ-001.md"), before)

    def test_generated_block_markers_in_body_are_rejected(self):
        for marker in ("<!-- trace:begin -->", "<!-- trace:end -->"):
            ok, errs = T.save_item(self.root, "REQ-001", body="x " + marker)
            self.assertFalse(ok)
            self.assertIn("trace:begin", errs[0])

    def test_unknown_id_and_empty_request_are_rejected(self):
        self.assertFalse(T.save_item(self.root, "REQ-404", status="承認")[0])
        ok, errs = T.save_item(self.root, "REQ-001")
        self.assertFalse(ok)
        self.assertIn("変更する内容がない", errs[0])

    def test_change_that_creates_a_new_error_is_reverted(self):
        # どの要求からも参照されていない要望記録を「整理済」にすると、新たな不整合が生じる
        self.write("wishes/WISH-002.md", item("要望記録", "未参照", "候補", ["x-rm-held: 2026-12-01", "x-rm-from: x"], rationale=False))
        quiet(T.sync, self.root)
        before = self.read("wishes/WISH-002.md")
        ok, errs = T.save_item(self.root, "WISH-002", status="整理済")
        self.assertFalse(ok)
        self.assertTrue(any("整理済だが" in e for e in errs))
        self.assertEqual(self.read("wishes/WISH-002.md"), before)

    def test_existing_errors_do_not_block_an_unrelated_valid_change(self):
        self.edit("goals/GOAL-001.md", "x-rm-owner: tester\n", "x-rm-owner: \n")  # もともと存在する不整合
        self.assertTrue(self.errors())
        ok, errs = T.save_item(self.root, "REQ-001", status="承認")
        self.assertEqual((ok, errs), (True, []))

    def test_load_error_blocks_saving(self):
        self.write("goals/GOAL-009.md", "本文だけ\n")
        ok, errs = T.save_item(self.root, "REQ-001", status="承認")
        self.assertFalse(ok)
        self.assertIn("GOAL-009.md", errs[0])


class TestAudit(Base):
    def report(self):
        return T.viewer_data(self.root)["progress"]["audit"]

    def action(self, id_, kind, **values):
        current = next(i for i in T.viewer_data(self.root, True)["items"] if i["id"] == id_)
        return T.save_item(self.root, id_, action={"kind": kind, "revision": current["record_revision"], **values})

    def verify(self, result="合格"):
        digest = self.report()["checks"]["ST-001"]["hash"]
        self.assertEqual(self.action("ST-001", "verify", value=result, hash=digest, evidence="run-123"), (True, []))

    def test_orphans_propagate_to_tests_and_block_withdrawal(self):
        self.assertFalse(T.save_item(self.root, "GOAL-001", status="取り下げ")[0])
        self.edit("goals/GOAL-001.md", "x-rm-status: 候補", "x-rm-status: 取り下げ")
        self.assertErrorContains("REQ-001: 孤立")
        self.assertIn("ST-001", self.report()["orphans"])

    def test_one_live_parent_suffices(self):
        self.write("goals/GOAL-002.md", item("目的", "別の目的", "候補"))
        self.edit("requirements/REQ-001.md", "[GOAL-001]", "[GOAL-001, GOAL-002]")
        self.assertTrue(T.save_item(self.root, "GOAL-001", status="取り下げ")[0])
        self.assertEqual(self.report()["orphans"], [])

    def test_python_rejects_rename_comment_and_call(self):
        src = self.repo / "src/a.py"
        src.write_text("def foo_v2(): pass  # foo\nfoo()\n")
        self.assertErrorContains("'foo' が src/a.py に見つからない")
        src.write_text("class A:\n    async def foo(self): pass\n")
        self.assertEqual(self.errors(), [])
        src.write_text("def foo(")
        self.assertErrorContains("構文エラー")

    def test_exclusion_requires_reason_and_approver_expires_on_edit(self):
        self.assertFalse(self.action("DD-001", "exclude", target="UT", value="手動")[0])
        self.assertFalse(self.action("DD-001", "exclude", target="ST", value="手動", approver="担当")[0])
        self.assertTrue(self.action("DD-001", "exclude", target="UT", value="手動", approver="担当")[0])
        self.assertIn("担当", self.report()["excluded"]["DD-001"]["UT"])
        self.assertNotIn("DD-001", self.report()["gaps"])
        self.assertEqual(T.progress(T.load(self.root)[0])["specs"]["SPEC-001"]["verif"]["ut"], "対象外")
        self.assertTrue(T.save_item(self.root, "DD-001", body="新しい設計")[0])
        self.assertIn("UT", self.report()["gaps"]["DD-001"])

    def test_revoke_exclusion(self):
        self.assertTrue(self.action("CODE-001", "exclude", target="CR", value="例外", approver="担当")[0])
        self.assertTrue(self.action("CODE-001", "exclude", target="CR")[0])
        self.assertNotIn("x-rm-exempt", self.read("code/CODE-001.md"))
        self.assertIn("CR", self.report()["gaps"]["CODE-001"])

    def test_impact_reaches_shared_tests_and_keeps_direct_separate(self):
        self.write("specifications/SPEC-002.md", FILES["specifications/SPEC-001.md"])
        self.write("system-tests/ST-002.md", FILES["system-tests/ST-001.md"].replace("SPEC-001", "SPEC-002"))
        self.write("changes/CHG-001.md", item("変更", "変更", "承認", [
            "x-rm-level: 要求・業務モデル", "x-rm-reason: 学習", "x-rm-affects: [SPEC-001]"]))
        self.edit("basic-designs/BD-001.md", "[SPEC-001]", "[SPEC-001, SPEC-002]")
        a = self.report()
        self.assertIn("ST-002", a["shared"]["CHG-001"])
        self.assertNotIn("SPEC-001", a["impact"]["CHG-001"])
        self.assertIn("CODE-001", a["impact"]["CHG-001"])
        self.assertTrue(self.action("CHG-001", "impact", target="ST-002", value="影響なし")[0])
        self.assertEqual(self.report()["impact"]["CHG-001"]["ST-002"], "影響なし")
        self.assertFalse(self.action("CHG-001", "impact", target="GOAL-001", value="影響あり")[0])

    def test_verification_detects_source_and_design_edits(self):
        state = lambda: self.report()["checks"]["ST-001"]["state"]
        self.verify()
        self.assertEqual(state(), "検証済")
        self.assertIn("DD-001@1", self.read("system-tests/ST-001.md"))
        (self.repo / "src/a.py").write_text("def foo(): return 2")
        self.assertEqual(state(), "再検証必要")
        self.assertEqual(T.progress(T.load(self.root)[0])["specs"]["SPEC-001"]["verif"]["st"], "未検証")
        self.verify()
        self.assertTrue(T.save_item(self.root, "DD-001", body="更新")[0])
        self.assertEqual(state(), "再検証必要")
        self.verify("不合格")
        self.assertEqual(state(), "不合格")

    def test_legacy_evidence_is_unknown_and_stale_action_rejected(self):
        self.assertTrue(T.save_item(self.root, "ST-001", status="検証済")[0])
        check = self.report()["checks"]["ST-001"]
        self.assertEqual(check["state"], "証跡未登録")
        for evidence in ("", "改行\nx-rm-owner:bad"):
            self.assertFalse(self.action("ST-001", "verify", hash=check["hash"], value="合格", evidence=evidence)[0])
        self.assertTrue(T.save_item(self.root, "SPEC-001", body="更新")[0])
        self.assertFalse(self.action("ST-001", "verify", hash=check["hash"], value="合格", evidence="run-1")[0])



class TestServer(Base):
    """DD-008 ローカルサーバ"""

    def setUp(self):
        super().setUp()
        self.server = T.make_server(self.root, 0)
        # 実装が壊れて処理が止まったときに、後片付けで待ち続けずテストの失敗として報告させる
        self.server.daemon_threads = True
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self._stop)

    def _stop(self):
        self.server.shutdown()
        self.server.server_close()

    def request(self, method, path, body=None, headers=None, host=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        h = {"Host": host or f"127.0.0.1:{self.port}"}
        h.update(headers or {})
        try:
            conn.request(method, path, body=body, headers=h)
            res = conn.getresponse()
            return res.status, res.read().decode("utf-8")
        finally:
            conn.close()

    def save(self, payload, **k):
        return self.request("POST", "/api/save", json.dumps(payload), {"Content-Type": "application/json"}, **k)

    def test_page_is_answered_with_500_text_when_the_viewer_cannot_be_built(self):
        # 同梱ライブラリが読めないなど、想定外の例外でも、接続を切らずに理由を返す（切れると、呼び出し側が理由を知れない）
        from unittest import mock
        with mock.patch.object(T, "MERMAID_JS", self.repo / "no-such-library.js"):
            status, text = self.request("GET", "/")
        self.assertEqual(status, 500)
        self.assertIn("ビューアを生成できませんでした", text)
        self.assertIn("FileNotFoundError", text)

    def test_internal_error_after_a_request_is_answered_with_500_json(self):
        # 再レビューの指摘 B: 保存後のデータ生成や書き込みで例外が出ても、応答なしで接続を切らず、理由を JSON で返す
        from unittest import mock
        with mock.patch.object(T, "viewer_data", side_effect=RuntimeError("boom")):
            status, text = self.save({"id": "REQ-001", "status": "承認"})
        self.assertEqual(status, 500)
        res = json.loads(text)
        self.assertFalse(res["ok"])
        self.assertIn("RuntimeError", res["errors"][0])

    def test_write_permission_error_is_answered_with_500_json(self):
        from unittest import mock
        with mock.patch.object(T, "_write_atomic", side_effect=PermissionError("denied")):
            status, text = self.save({"id": "REQ-001", "status": "承認"})
        self.assertEqual(status, 500)
        self.assertIn("PermissionError", json.loads(text)["errors"][0])

    def test_listens_on_loopback_only(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")

    def test_get_root_returns_editable_viewer(self):
        status, body = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("const EDITABLE = true;", body)
        self.assertEqual(self.request("GET", "/index.html")[0], 200)

    def test_unknown_paths_are_404(self):
        self.assertEqual(self.request("GET", "/etc/passwd")[0], 404)
        self.assertEqual(self.request("POST", "/api/other", "{}")[0], 404)

    def test_foreign_host_header_is_forbidden(self):
        self.assertEqual(self.request("GET", "/", host="evil.example")[0], 403)
        self.assertEqual(self.save({"id": "REQ-001", "status": "承認"}, host="evil.example")[0], 403)

    def test_localhost_host_header_is_accepted(self):
        self.assertEqual(self.request("GET", "/", host=f"localhost:{self.port}")[0], 200)

    def test_foreign_origin_is_forbidden_and_nothing_is_saved(self):
        before = self.read("requirements/REQ-001.md")
        status, _ = self.request("POST", "/api/save", json.dumps({"id": "REQ-001", "status": "承認"}),
                                 {"Content-Type": "application/json", "Origin": "http://evil.example"})
        self.assertEqual(status, 403)
        self.assertEqual(self.read("requirements/REQ-001.md"), before)

    def test_same_origin_save_succeeds_and_returns_latest_data(self):
        status, body = self.request("POST", "/api/save", json.dumps({"id": "REQ-001", "status": "承認"}),
                                    {"Content-Type": "application/json", "Origin": f"http://127.0.0.1:{self.port}"})
        self.assertEqual(status, 200)
        res = json.loads(body)
        self.assertTrue(res["ok"])
        self.assertEqual(next(i for i in res["data"]["items"] if i["id"] == "REQ-001")["status"], "承認")
        self.assertIn("x-rm-status: 承認", self.read("requirements/REQ-001.md"))

    def test_rejected_change_returns_400_with_reason_and_keeps_file(self):
        self.write("wishes/WISH-002.md", item("要望記録", "未参照", "候補", ["x-rm-held: 2026-12-01", "x-rm-from: x"], rationale=False))
        quiet(T.sync, self.root)
        before = self.read("wishes/WISH-002.md")
        status, body = self.save({"id": "WISH-002", "status": "整理済"})
        self.assertEqual(status, 400)
        res = json.loads(body)
        self.assertFalse(res["ok"])
        self.assertTrue(any("整理済だが" in e for e in res["errors"]))
        self.assertEqual(self.read("wishes/WISH-002.md"), before)

    def test_error_messages_do_not_expose_absolute_paths(self):
        self.write("wishes/WISH-002.md", item("要望記録", "未参照", "候補", ["x-rm-held: 2026-12-01", "x-rm-from: x"], rationale=False))
        quiet(T.sync, self.root)
        _, body = self.save({"id": "WISH-002", "status": "整理済"})
        self.assertNotIn(str(self.root), body)

    def test_invalid_json_is_400(self):
        status, body = self.request("POST", "/api/save", "{not json", {"Content-Type": "application/json"})
        self.assertEqual(status, 400)
        self.assertFalse(json.loads(body)["ok"])

    def test_oversized_request_is_rejected_without_reading_the_body(self):
        # サーバは Content-Length が上限を超えると本文を読まずに 400 を返す。
        # 本文を実際に送るとサーバ側が先に閉じて接続リセットになるため、ヘッダの宣言だけを送る。
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            conn.putrequest("POST", "/api/save", skip_host=True)
            conn.putheader("Host", f"127.0.0.1:{self.port}")
            conn.putheader("Content-Type", "application/json")
            conn.putheader("Content-Length", "1000001")
            conn.endheaders()
            res = conn.getresponse()
            status, body = res.status, res.read().decode("utf-8")
        finally:
            conn.close()
        self.assertEqual(status, 400)
        self.assertFalse(json.loads(body)["ok"])

    # --- CR-008: 入力の検証とヘッダ
    def test_negative_content_length_is_rejected_quickly(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            conn.putrequest("POST", "/api/save", skip_host=True)
            conn.putheader("Host", f"127.0.0.1:{self.port}")
            conn.putheader("Content-Type", "application/json")
            conn.putheader("Content-Length", "-1")
            conn.endheaders()
            res = conn.getresponse()  # 本文を待ち続けず、すぐに 400 が返る
            self.assertEqual(res.status, 400)
        finally:
            conn.close()

    def test_malformed_payloads_return_400_not_a_dropped_connection(self):
        for payload in ([1], "text", 5, {"id": 5, "status": "承認"}, {"id": "REQ-001", "body": ["x"]}, {"id": "REQ-001", "status": 1}):
            with self.subTest(payload=payload):
                status, body = self.save(payload)
                self.assertEqual(status, 400)
                self.assertFalse(json.loads(body)["ok"])

    def test_content_type_must_be_json(self):
        before = self.read("requirements/REQ-001.md")
        status, _ = self.request("POST", "/api/save", json.dumps({"id": "REQ-001", "status": "承認"}), {"Content-Type": "text/plain"})
        self.assertEqual(status, 400)
        self.assertEqual(self.read("requirements/REQ-001.md"), before)

    def test_responses_forbid_framing_and_restrict_scripts(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            conn.request("GET", "/", headers={"Host": f"127.0.0.1:{self.port}"})
            res = conn.getresponse()
            res.read()
            self.assertEqual(res.status, 200)
            self.assertEqual(res.getheader("X-Frame-Options"), "DENY")
            self.assertEqual(res.getheader("X-Content-Type-Options"), "nosniff")
            csp = res.getheader("Content-Security-Policy")
            self.assertIn("frame-ancestors 'none'", csp)
            self.assertIn("default-src 'none'", csp)
            self.assertRegex(csp, r"script-src 'sha256-[A-Za-z0-9+/=]+'")
        finally:
            conn.close()

    def test_get_returns_500_when_bundle_is_inconsistent(self):
        self.write("goals/GOAL-009.md", "本文だけ\n")
        status, body = self.request("GET", "/")
        self.assertEqual(status, 500)
        self.assertIn("GOAL-009.md", body)


class TestHardening(Base):
    """コードレビュー（CR-002・004・005・006・007・008）の中の指摘への対応の回帰テスト"""

    # --- CR-002: 型違いでクラッシュせず、エラーとして報告する
    def test_wrong_value_types_are_reported_not_raised(self):
        cases = [("requirements/REQ-001.md", "x-rm-version: 1", "x-rm-version: [1]"),
                 ("requirements/REQ-001.md", "x-rm-created: 2026-12-15", "x-rm-created: [x]"),
                 ("requirements/REQ-001.md", "x-rm-status: 候補", "x-rm-status: [a]"),
                 ("requirements/REQ-001.md", "x-rm-priority: Must", "x-rm-priority: [Must]"),
                 ("code/CODE-001.md", "x-rm-path: src/a.py", "x-rm-path: [src/a.py]")]
        for rel, old, new in cases:
            with self.subTest(new=new):
                self.edit(rel, old, new, sync=False)
                errs = self.errors()  # 例外にならない
                self.assertTrue(any("1 つの値" in e for e in errs), errs)
                self.edit(rel, new, old, sync=False)
        self.assertEqual(self.errors(), [])

    def test_symbols_must_be_a_list_so_the_existence_check_is_not_skipped(self):
        self.edit("code/CODE-001.md", "x-rm-symbols: [foo]", "x-rm-symbols: no_such_symbol", sync=False)
        self.assertErrorContains("x-rm-symbols は [A, B] 形式のリスト")

    def test_link_keys_must_be_lists(self):
        self.edit("requirements/REQ-001.md", "x-rm-derives_from: [GOAL-001]", "x-rm-derives_from: GOAL-001", sync=False)
        self.assertErrorContains("x-rm-derives_from は [A, B] 形式のリスト")

    def test_anchor_is_allowed_only_in_sources(self):
        self.edit("specifications/SPEC-001.md", "x-rm-satisfies: [REQ-001]", "x-rm-satisfies: [REQ-001#1]", sync=False)
        self.assertErrorContains("x-rm-satisfies にアンカー（#番号）は付けられない")

    # --- CR-004: 取り下げた項目は、トレース表・集計から除く
    def test_withdrawn_items_are_excluded_from_trace_rows(self):
        self.edit("acceptance-tests/AT-001.md", "x-rm-status: 候補", "x-rm-status: 取り下げ", sync=False)
        self.edit("acceptance-tests/AT-001.md", "status: draft", "status: deprecated", sync=False)
        items, _ = T.load(self.root)
        self.assertEqual(T.trace_rows(items)[0]["at"], [])
        self.edit("goals/GOAL-001.md", "x-rm-status: 候補", "x-rm-status: 取り下げ", sync=False)
        self.edit("goals/GOAL-001.md", "status: draft", "status: deprecated", sync=False)
        items, _ = T.load(self.root)
        self.assertEqual(T.trace_rows(items), [])

    # --- CR-005: 欠けた必須キーで viewer_data が例外にならない／build は検証エラーで止まる
    def test_viewer_data_tolerates_a_missing_title(self):
        text = self.read("goals/GOAL-001.md")
        (self.root / "goals" / "GOAL-001.md").write_text("\n".join(l for l in text.splitlines() if not l.startswith("title:")) + "\n", encoding="utf-8")
        data = T.viewer_data(self.root)
        self.assertEqual(next(i for i in data["items"] if i["id"] == "GOAL-001")["title"], "")

    def test_missing_title_of_a_referenced_record_is_reported_not_raised(self):
        # title のない記録を、別の記録が参照していても、すべてのコマンドが例外にならず、検証エラーとして報告する（再レビューの指摘 A）
        text = self.read("goals/GOAL-001.md")
        (self.root / "goals" / "GOAL-001.md").write_text("\n".join(l for l in text.splitlines() if not l.startswith("title:")) + "\n", encoding="utf-8")
        self.assertErrorContains("title が空")
        for fn in (T.check, T.sync, T.matrix, T.show_progress):
            with self.subTest(fn=fn.__name__):
                quiet(fn, self.root)  # 例外にならない
        code, _, err = quiet(T.build, self.root, self.repo / "site" / "index.html", True)
        self.assertEqual(code, 0, err)

    def test_build_stops_on_check_errors_unless_allowed(self):
        self.edit("requirements/REQ-001.md", "x-rm-derives_from: [GOAL-001]", "x-rm-derives_from: [GOAL-099]", sync=False)
        out = self.repo / "site" / "index.html"
        code, _, err = quiet(T.build, self.root, out)
        self.assertEqual(code, 1)
        self.assertFalse(out.exists())
        self.assertIn("GOAL-099", err)
        self.assertIn("--allow-errors", err)
        code, _, err = quiet(T.build, self.root, out, True)
        self.assertEqual(code, 0)
        self.assertTrue(out.exists())
        self.assertIn("警告: 検証エラー", err)

    # --- CR-006・008: CSP（実行できるスクリプトを、このページのものだけに限る）
    def test_csp_allows_only_the_pages_own_script_by_hash(self):
        import base64, hashlib, re
        for editable in (False, True):
            html = T.render_html(self.root, editable)
            script = T.MAIN_SCRIPT_RE.search(html).group(1)
            digest = base64.b64encode(hashlib.sha256(script.encode("utf-8")).digest()).decode("ascii")
            meta = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)">', html).group(1)
            self.assertIn(f"script-src 'sha256-{digest}'", meta)
            self.assertNotRegex(meta, r"script-src[^;]*unsafe-inline")
            self.assertIn("default-src 'none'", meta)
            self.assertNotIn("__CSP__", html)

    def test_record_text_is_not_substituted_into_the_page(self):
        # 記録の本文に置換用の目印（__CSP__ など）があっても、置換されずにそのまま表示される
        self.edit("goals/GOAL-001.md", "テスト用。", "テスト用。__CSP__ __EDITABLE__", sync=False)
        html = T.render_html(self.root, False)
        payload = html.split('<script id="data" type="application/json">', 1)[1].split("</script>", 1)[0]
        body = next(i for i in json.loads(payload)["items"] if i["id"] == "GOAL-001")["body"]
        self.assertIn("__CSP__ __EDITABLE__", body)

    # --- CR-007: 保存の排他・アトミックな書き込み・競合時に他者の変更を消さない
    def test_saves_are_serialized_by_a_lock(self):
        import threading
        done = threading.Event()
        T.SAVE_LOCK.acquire()
        try:
            th = threading.Thread(target=lambda: (T.save_item(self.root, "REQ-001", status="承認"), done.set()), daemon=True)
            th.start()
            self.assertFalse(done.wait(0.4), "ロックが保持されている間は、保存が進まない")
        finally:
            T.SAVE_LOCK.release()
        self.assertTrue(done.wait(10))
        self.assertIn("x-rm-status: 承認", self.read("requirements/REQ-001.md"))

    def test_save_leaves_no_temporary_file(self):
        T.save_item(self.root, "REQ-001", status="承認")
        self.assertEqual([p.name for p in self.root.rglob(".*.tmp")], [])

    def test_external_change_before_writing_is_reported_and_not_overwritten(self):
        from unittest import mock
        path = self.root / "requirements" / "REQ-001.md"
        real = T.collect_errors
        def edit_externally(root):  # 読み込み後・書き込み前に、別の手段でファイルが変更される
            path.write_text(path.read_text(encoding="utf-8") + "\n外部の編集\n", encoding="utf-8")
            return real(root)
        with mock.patch.object(T, "collect_errors", side_effect=edit_externally):
            ok, errs = T.save_item(self.root, "REQ-001", status="承認")
        self.assertFalse(ok)
        self.assertIn("別の手段で変更された", errs[0])
        self.assertIn("外部の編集", path.read_text(encoding="utf-8"))
        self.assertNotIn("x-rm-status: 承認", path.read_text(encoding="utf-8"))

    def test_rollback_does_not_discard_a_change_made_by_someone_else(self):
        from unittest import mock
        path = self.root / "requirements" / "REQ-001.md"
        calls = []
        def second_call_fails_after_external_edit(root):
            calls.append(1)
            if len(calls) == 1:
                return []  # baseline
            path.write_text(path.read_text(encoding="utf-8") + "\n外部の編集\n", encoding="utf-8")
            return ["新たなエラー"]
        with mock.patch.object(T, "collect_errors", side_effect=second_call_fails_after_external_edit):
            ok, errs = T.save_item(self.root, "REQ-001", status="承認")
        self.assertFalse(ok)
        self.assertIn("新たなエラー", errs)
        self.assertTrue(any("元に戻さずに残した" in e for e in errs))
        self.assertIn("外部の編集", path.read_text(encoding="utf-8"))

    def test_exception_in_the_verification_after_writing_restores_the_file(self):
        from unittest import mock
        path = self.root / "requirements" / "REQ-001.md"
        before = path.read_text(encoding="utf-8")
        calls = []
        def boom(root):
            calls.append(1)
            if len(calls) == 1:
                return []
            raise RuntimeError("検証が落ちた")
        with mock.patch.object(T, "collect_errors", side_effect=boom):
            ok, errs = T.save_item(self.root, "REQ-001", status="承認")
        self.assertFalse(ok)
        self.assertIn("検証に失敗した", errs[0])
        self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_non_numeric_version_does_not_break_a_body_save(self):
        self.edit("requirements/REQ-001.md", "x-rm-version: 1", "x-rm-version: x", sync=False)
        ok, errs = T.save_item(self.root, "REQ-001", body="## 要求文\n\n新しい本文。")
        self.assertEqual((ok, errs), (True, []))  # 例外にならず、版は整数（1）に直る
        self.assertIn("x-rm-version: 1", self.read("requirements/REQ-001.md"))
        self.assertEqual(self.errors(), [])


if __name__ == "__main__":
    unittest.main()


class TestMermaidEmbedding(Base):
    """DD-005・DD-013: 描画ライブラリの HTML への埋め込みと、CSP のハッシュ"""

    def with_diagram(self):
        self.edit("goals/GOAL-001.md", "## ", "## 図\n\n```mermaid\nflowchart LR\n  A --> B\n```\n\n## ", sync=False)

    def scripts(self, html):
        main = T.MAIN_SCRIPT_RE.search(html).group(1)
        lib = T.LIB_SCRIPT_RE.search(html)
        return main, (lib.group(1) if lib else None)

    def hashes(self, html):
        import re
        return re.search(r"script-src ([^;]+);", T.html_csp(html)).group(1).split()

    def digest(self, text):
        import base64
        import hashlib
        return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode("ascii") + "'"

    def test_vendored_library_is_unmodified(self):
        import hashlib
        recorded = (T.MERMAID_JS.parent / "SHA256").read_text(encoding="utf-8").split()[0]
        self.assertEqual(hashlib.sha256(T.MERMAID_JS.read_bytes()).hexdigest(), recorded)
        self.assertIn(recorded, (T.MERMAID_JS.parent / "README.md").read_text(encoding="utf-8"))
        self.assertTrue((T.MERMAID_JS.parent / "LICENSE").is_file())
        self.assertNotIn("</script", T.MERMAID_JS.read_text(encoding="utf-8").lower())   # HTML に埋め込めること

    def test_library_is_embedded_only_when_a_diagram_exists_or_in_edit_mode(self):
        plain = T.render_html(self.root, False)
        self.assertIsNone(self.scripts(plain)[1])
        self.assertLess(len(plain), 1_000_000)                    # 図がなければ、HTML は軽いまま
        self.assertIsNotNone(self.scripts(T.render_html(self.root, True))[1])   # 編集モードでは、後から図を書いても描画できる
        self.with_diagram()
        html = T.render_html(self.root, False)
        self.assertIsNotNone(self.scripts(html)[1])

    def test_embedded_library_is_the_vendored_file_and_comes_before_the_data(self):
        self.with_diagram()
        html = T.render_html(self.root, False)
        self.assertEqual(self.scripts(html)[1], T.MERMAID_JS.read_text(encoding="utf-8"))
        self.assertLess(html.index('<script id="mermaid-lib">'), html.index('<script id="data"'))

    def test_csp_allows_exactly_the_embedded_scripts_by_hash(self):
        self.with_diagram()
        html = T.render_html(self.root, False)
        main, lib = self.scripts(html)
        self.assertEqual(self.hashes(html), [self.digest(main), self.digest(lib)])
        meta = __import__("re").search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', html).group(1)
        self.assertEqual(meta, T.html_csp(html))                  # meta と、serve のヘッダが同じ内容
        self.assertNotIn("unsafe-eval", meta)
        self.assertNotIn("img-src", meta)                          # 図の中の画像の読み込みは、許可しない（default-src 'none'）
        self.assertNotIn("script-src 'unsafe-inline'", meta)

    def test_csp_has_only_the_main_hash_without_the_library(self):
        html = T.render_html(self.root, False)
        self.assertEqual(len(self.hashes(html)), 1)

    def test_placeholder_words_in_a_record_are_not_substituted(self):
        # 置換は 1 回の走査。記録の中に置換記号と同じ文字列があっても、ライブラリや別の値に置き換わらない
        self.edit("goals/GOAL-001.md", "## ", "__MERMAID__ と __CSP__ と __DATA__ と __EDITABLE__\n\n## ", sync=False)
        html = T.render_html(self.root, False)
        payload = html.split('<script id="data" type="application/json">', 1)[1].split("</script>", 1)[0]
        body = [i for i in json.loads(payload)["items"] if i["id"] == "GOAL-001"][0]["body"]
        self.assertIn("__MERMAID__ と __CSP__ と __DATA__ と __EDITABLE__", body)
        self.assertIsNone(self.scripts(html)[1])

    def test_build_and_serve_use_the_same_page_and_policy(self):
        self.with_diagram()
        out = self.repo / "site" / "index.html"
        code, _, err = quiet(T.build, self.root, out)
        self.assertEqual(code, 0, err)
        html = out.read_text(encoding="utf-8")
        self.assertIn("mermaid", html)
        self.assertEqual(self.hashes(html), self.hashes(T.render_html(self.root, False)))

