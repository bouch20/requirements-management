"""要求管理ツールの結合テスト（標準ライブラリの unittest のみ）。

単体テスト（test_trace.py）が関数単位なのに対し、こちらは実際のコマンド（scripts/trace.py を別プロセスで起動）と
実際のデータ（knowledge/ の複製）を使い、基本設計（BD）で定めた構成要素どうしのつながりを確認する。

実行: python3 -m unittest discover -s tests -v

  TestIT001Viewer → IT-001（BD-001 ビューアの構成）
  TestIT002CheckSync → IT-002（BD-002 記録の検証と同期）
  TestIT003EditServer → IT-003（BD-003 編集用ローカルサーバと保存フロー）
  TestIT004Git → IT-004（BD-004 Git による版管理）
  TestIT007VModel → IT-007（BD-007 V 字モデルの記録と実装・検証状況の算出）
"""
import http.client
import json
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GIT = shutil.which("git")


def copy_repo(dst):
    """実際のリポジトリの必要な部分（コード・文書・テスト・knowledge・同梱ライブラリ）を、.git 付きの一時ディレクトリに複製する。"""
    dst = Path(dst)
    (dst / ".git").mkdir()
    for name in ("scripts", "docs", "tests", "knowledge", "vendor"):
        shutil.copytree(REPO / name, dst / name, ignore=shutil.ignore_patterns("__pycache__"))
    return dst


def item(typ, title, status, extra=()):
    okf = {"候補": "draft", "取り下げ": "deprecated"}.get(status, "stable")
    lines = [f"type: {typ}", f"title: {title}", f"status: {okf}", f"x-rm-status: {status}", "x-rm-owner: tester",
             "x-rm-created: 2026-12-15", "x-rm-version: 1", "x-rm-rationale: 結合テスト用"] + list(extra)
    return "---\n" + "\n".join(lines) + "\n---\n\n## 内容\n\n結合テスト用の記録。\n"


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.repo = copy_repo(self._tmp.name)
        self.root = self.repo / "knowledge"
        self.cli = [sys.executable, "-I", str(self.repo / "scripts" / "trace.py")]

    def run_cli(self, *args):
        return subprocess.run(self.cli + list(args), capture_output=True, text=True, cwd=self.repo, timeout=60)

    def read(self, rel):
        return (self.root / rel).read_text(encoding="utf-8")

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def embedded_data(self, html):
        payload = html.split('<script id="data" type="application/json">', 1)[1].split("</script>", 1)[0]
        return json.loads(payload)


class TestIT001Viewer(Base):
    """IT-001: 記録 → データ生成 → HTML 出力（BD-001）"""

    def build(self):
        out = self.repo / "site" / "index.html"
        r = self.run_cli("build", "--out", str(out))
        self.assertEqual(r.returncode, 0, r.stderr)
        return out.read_text(encoding="utf-8")

    def test_real_bundle_is_consistent_before_building(self):
        r = self.run_cli("check")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_html_contains_every_record_of_the_bundle(self):
        data = self.embedded_data(self.build())
        files = [p for p in self.root.rglob("*.md") if p.name != "index.md"]
        self.assertEqual(len(data["items"]), len(files))
        self.assertEqual({i["id"] for i in data["items"]}, {p.stem for p in files})

    def test_html_is_self_contained_and_read_only(self):
        html = self.build()
        # 同梱ライブラリ（Mermaid）の中には、SVG の名前空間の URL や CSS の @import などの文字列がある。
        # ビューア自身（ライブラリを除いた部分）が外部を読み込まないことを検査し、ライブラリは、改変されていないことと、
        # CSP で外部への接続・画像の読み込みを許可していないことで守る。
        m = re.search(r'<script id="mermaid-lib">(.*?)</script>\n', html, re.S)
        self.assertIsNotNone(m, "本リポジトリには図があるので、ライブラリが埋め込まれているはず")
        viewer = html.replace(m.group(0), "")
        self.assertIsNone(re.search(r'(src|href)\s*=\s*["\']https?://', viewer), "外部の URL を読み込んでいる")
        self.assertNotIn("@import", viewer)
        self.assertNotIn("<link ", viewer)
        self.assertIn("const EDITABLE = false;", viewer)
        self.assertEqual(m.group(1), (REPO / "vendor" / "mermaid" / "mermaid.min.js").read_text(encoding="utf-8"))
        csp = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', html).group(1)
        self.assertIn("default-src 'none'", csp)
        self.assertIn("connect-src 'self'", csp)
        self.assertNotRegex(csp, r"https?:|unsafe-eval|img-src|script-src[^;]*unsafe-inline")

    def test_trace_rows_in_html_match_matrix_command(self):
        data = self.embedded_data(self.build())
        r = self.run_cli("matrix")
        self.assertEqual(r.returncode, 0, r.stderr)
        table_rows = [l for l in r.stdout.splitlines() if l.startswith("|")][2:]
        self.assertEqual(len(data["rows"]), len(table_rows))

    def test_progress_in_html_matches_progress_command(self):
        data = self.embedded_data(self.build())
        r = self.run_cli("progress")
        self.assertEqual(r.returncode, 0, r.stderr)
        for sid, sp in data["progress"]["specs"].items():
            line = next(l for l in r.stdout.splitlines() if f"| {sid} " in l)
            self.assertIn(f"| {sp['impl']} |", line)

    def test_viewer_has_the_three_screens_and_search(self):
        html = self.build()
        for needle in ("renderMatrix", "renderGraph", "renderProgress", 'type="search"', "トレース表", "グラフ", "実装状況"):
            self.assertIn(needle, html)

    def test_build_refuses_an_unreadable_record_and_writes_nothing(self):
        # frontmatter を解析できない記録があるとき、build は何も書き出さずに終了コード 1 で止まる。
        # 参照切れなど、解析はできるが check でエラーになる不整合では build は止まらない（CR-005 の指摘を参照）。
        self.write("requirements/REQ-001.md", "本文だけで frontmatter がない\n")
        out = self.repo / "site" / "index.html"
        r = self.run_cli("build", "--out", str(out))
        self.assertEqual(r.returncode, 1)
        self.assertFalse(out.exists())
        self.assertIn("REQ-001.md", r.stderr)


class TestIT002CheckSync(Base):
    """IT-002: 検証と同期をコマンドで続けて実行する（BD-002）"""

    def test_check_detects_then_sync_repairs_a_changed_link(self):
        self.assertEqual(self.run_cli("check").returncode, 0)
        self.write("goals/GOAL-099.md", item("目的", "追加の目的", "候補"))
        text = self.read("requirements/REQ-001.md").replace("x-rm-derives_from: [GOAL-001]", "x-rm-derives_from: [GOAL-001, GOAL-099]")
        self.write("requirements/REQ-001.md", text)
        bad = self.run_cli("check")
        self.assertEqual(bad.returncode, 1)
        self.assertIn("関連」リンクが frontmatter と一致しない", bad.stderr)
        sync = self.run_cli("sync")
        self.assertEqual(sync.returncode, 0, sync.stderr)
        self.assertIn("../goals/GOAL-099.md", self.read("requirements/REQ-001.md"))
        self.assertEqual(self.run_cli("check").returncode, 0)
        again = self.run_cli("sync")
        self.assertIn("0 件を更新", again.stdout)

    def test_dangling_reference_is_reported_with_exit_code_1(self):
        text = self.read("specifications/SPEC-001.md").replace("x-rm-satisfies: [REQ-001]", "x-rm-satisfies: [REQ-404]")
        self.write("specifications/SPEC-001.md", text)
        r = self.run_cli("check")
        self.assertEqual(r.returncode, 1)
        self.assertIn("REQ-404 が存在しない", r.stderr)

    def test_code_records_are_checked_against_the_real_files(self):
        text = self.read("code/CODE-001.md").replace("x-rm-symbols: [parse, load, split_body]", "x-rm-symbols: [parse, load, no_such_function]")
        self.write("code/CODE-001.md", text)
        r = self.run_cli("check")
        self.assertEqual(r.returncode, 1)
        self.assertIn("'no_such_function'", r.stderr)

    def test_renamed_function_in_the_code_is_detected(self):
        # trace.py 自身の関数名を変えると check 自体が動かなくなるため、別のコード（画面のテンプレート）の関数名を変える
        tpl = self.repo / "scripts" / "viewer_template.html"
        text = tpl.read_text(encoding="utf-8")
        self.assertIn("function renderMatrix(", text)
        # 呼び出し箇所を含め、名前を完全に消す（シンボルの検査は部分一致のため、一部が残ると検出されない: CR-002 の指摘）
        tpl.write_text(text.replace("renderMatrix", "renderTableX"), encoding="utf-8")
        r = self.run_cli("check")
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(r.returncode, 1)
        self.assertIn("'renderMatrix' が scripts/viewer_template.html に見つからない", r.stderr)

    def test_sync_does_not_touch_text_outside_the_generated_block(self):
        before = {p: p.read_text(encoding="utf-8") for p in self.root.rglob("*.md")}
        self.assertEqual(self.run_cli("sync").returncode, 0)
        for p, text in before.items():
            self.assertEqual(p.read_text(encoding="utf-8"), text, p.name)


class ServerBase(Base):
    def start_server(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        self.proc = subprocess.Popen(self.cli + ["serve", "--port", str(self.port)], cwd=self.repo,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.addCleanup(self._stop)
        for _ in range(100):
            try:
                if self.http("GET", "/")[0] == 200:
                    return
            except OSError:
                time.sleep(0.1)
        self.fail("サーバが起動しなかった")

    def _stop(self):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        for f in (self.proc.stdout, self.proc.stderr):
            f.close()

    def http(self, method, path, payload=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        h = dict(headers or {})
        body = None
        if payload is not None:
            body = json.dumps(payload)
            h["Content-Type"] = "application/json"
        try:
            conn.request(method, path, body=body, headers=h)
            res = conn.getresponse()
            return res.status, res.read().decode("utf-8")
        finally:
            conn.close()


class TestIT003EditServer(ServerBase):
    """IT-003: 実サーバ → 保存 → 検証 → ファイル → 再生成の流れ（BD-003）"""

    def test_status_change_flows_to_the_file_the_check_and_the_next_build(self):
        self.start_server()
        status, page = self.http("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("const EDITABLE = true;", page)
        status, body = self.http("POST", "/api/save", {"id": "REQ-001", "status": "承認"})
        self.assertEqual(status, 200, body)
        self.assertTrue(json.loads(body)["ok"])
        self.assertIn("x-rm-status: 承認", self.read("requirements/REQ-001.md"))
        self.assertEqual(self.run_cli("check").returncode, 0)
        out = self.repo / "site" / "index.html"
        self.assertEqual(self.run_cli("build", "--out", str(out)).returncode, 0)
        data = self.embedded_data(out.read_text(encoding="utf-8"))
        self.assertEqual(next(i for i in data["items"] if i["id"] == "REQ-001")["status"], "承認")

    def test_body_change_bumps_the_version_and_keeps_the_links(self):
        self.start_server()
        version = int(re.search(r"^x-rm-version: (\d+)$", self.read("requirements/REQ-001.md"), re.M).group(1))
        _, page = self.http("GET", "/")
        data = self.embedded_data(page)
        revision = next(i["body_revision"] for i in data["items"] if i["id"] == "REQ-001")
        status, body = self.http("POST", "/api/save", {
            "id": "REQ-001", "body": "## 要求文\n\n結合テストで書き換えた。", "body_revision": revision,
        })
        self.assertEqual(status, 200, body)
        text = self.read("requirements/REQ-001.md")
        self.assertIn("結合テストで書き換えた。", text)
        self.assertIn(f"x-rm-version: {version + 1}", text)
        self.assertIn("[GOAL-001 ", text)
        self.assertEqual(self.run_cli("check").returncode, 0)

    def test_stale_body_save_preserves_the_first_edit(self):
        self.start_server()
        item_id = "REQ-001"
        rel = "requirements/REQ-001.md"
        tabs = [self.embedded_data(self.http("GET", "/")[1]) for _ in range(2)]
        revisions = [next(i["body_revision"] for i in tab["items"] if i["id"] == item_id) for tab in tabs]
        self.assertEqual(revisions[0], revisions[1])
        status, response = self.http("POST", "/api/save", {
            "id": item_id, "body": "最初の編集。", "body_revision": revisions[0],
        })
        self.assertEqual(status, 200, response)
        saved = self.read(rel)
        self.assertIn("最初の編集。", saved)
        status, response = self.http("POST", "/api/save", {
            "id": item_id, "body": "古い画面での編集。", "body_revision": revisions[1],
        })
        self.assertEqual(status, 400)
        self.assertIn("画面を開いた後に変更", json.loads(response)["errors"][0])
        self.assertEqual(self.read(rel), saved)
        status, _ = self.http("POST", "/api/save", {"id": item_id, "body": "版情報のない編集。"})
        self.assertEqual(status, 400)
        self.assertEqual(self.read(rel), saved)

    def test_rejected_save_returns_400_and_leaves_every_file_unchanged(self):
        self.start_server()
        before = {p: p.read_bytes() for p in self.root.rglob("*.md")}
        status, body = self.http("POST", "/api/save", {"id": "REQ-001", "status": "整理済"})  # 要求には使えない状態
        self.assertEqual(status, 400)
        self.assertFalse(json.loads(body)["ok"])
        self.assertEqual({p: p.read_bytes() for p in self.root.rglob("*.md")}, before)

    def test_foreign_origin_and_host_are_refused_without_saving(self):
        self.start_server()
        before = self.read("requirements/REQ-001.md")
        status, _ = self.http("POST", "/api/save", {"id": "REQ-001", "status": "承認"}, {"Origin": "http://evil.example"})
        self.assertEqual(status, 403)
        status, _ = self.http("GET", "/", headers={"Host": "evil.example"})
        self.assertEqual(status, 403)
        self.assertEqual(self.read("requirements/REQ-001.md"), before)

    def test_server_listens_on_loopback_only(self):
        self.start_server()
        out = subprocess.run(["lsof", "-nP", f"-iTCP:{self.port}", "-sTCP:LISTEN"], capture_output=True, text=True)
        if out.returncode not in (0, 1) or not out.stdout:
            self.skipTest("lsof が使えない")
        self.assertIn("127.0.0.1:", out.stdout)
        self.assertNotIn("*:", out.stdout)


@unittest.skipUnless(GIT, "git が使えない")
class TestIT004Git(ServerBase):
    """IT-004: 画面からの保存が、Git の差分と履歴として追える（BD-004）。変更理由の記録（コミットメッセージの書式）は対象外。"""

    def git(self, *args):
        r = subprocess.run([GIT, "-c", "user.name=tester", "-c", "user.email=tester@example.com", *args],
                           capture_output=True, text=True, cwd=self.repo, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_saved_change_is_a_single_file_diff_that_shows_version_and_status(self):
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "初期状態")
        self.start_server()
        _, page = self.http("GET", "/")
        revision = next(i["body_revision"] for i in self.embedded_data(page)["items"] if i["id"] == "REQ-002")
        status, body = self.http("POST", "/api/save", {
            "id": "REQ-002", "status": "承認", "body": "## 要求文\n\n版管理の確認。", "body_revision": revision,
        })
        self.assertEqual(status, 200, body)
        changed = self.git("status", "--porcelain").splitlines()
        self.assertEqual(len(changed), 1, changed)
        self.assertIn("knowledge/requirements/REQ-002.md", changed[0])
        diff = self.git("diff")
        self.assertIn("-x-rm-status: 候補", diff)
        self.assertIn("+x-rm-status: 承認", diff)
        self.assertRegex(diff, r"\+x-rm-version: \d+")
        self.assertIn("+版管理の確認。", diff)

    def test_history_of_one_record_is_traceable_after_commits(self):
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "初期状態")
        self.start_server()
        for st in ("承認", "実装中"):
            self.assertEqual(self.http("POST", "/api/save", {"id": "REQ-003", "status": st})[0], 200)
            self.git("commit", "-q", "-am", f"REQ-003 を {st} にする")
        log = self.git("log", "--format=%s", "--", "knowledge/requirements/REQ-003.md").splitlines()
        self.assertEqual(log, ["REQ-003 を 実装中 にする", "REQ-003 を 承認 にする", "初期状態"])
        old = self.git("show", "HEAD~2:knowledge/requirements/REQ-003.md")
        self.assertIn("x-rm-status: 候補", old)


class TestIT007VModel(Base):
    """IT-007: V 字の全段をつないだ記録を、コマンドで検証・集計する（BD-007）"""

    CHAIN = {
        "requirements/REQ-100.md": ("要求", "V 字の確認用の要求", "候補", ["x-rm-kind: 業務", "x-rm-source: テスト", "x-rm-priority: Must", "x-rm-derives_from: [GOAL-001]", "x-rm-related: []"]),
        "specifications/SPEC-100.md": ("要件", "V 字の確認用の要件", "候補", ["x-rm-kind: システム", "x-rm-priority: Must", "x-rm-verification: テスト", "x-rm-satisfies: [REQ-100]", "x-rm-related: []"]),
        "basic-designs/BD-100.md": ("基本設計", "確認用の基本設計", "候補", ["x-rm-kind: 構成", "x-rm-realizes: [SPEC-100]", "x-rm-related: []"]),
        "detailed-designs/DD-100.md": ("詳細設計", "確認用の詳細設計", "候補", ["x-rm-refines: [BD-100]", "x-rm-related: []"]),
        "code/CODE-100.md": ("コード", "確認用のコード", "実装済", ["x-rm-path: scripts/trace.py", "x-rm-symbols: [parse]", "x-rm-implements: [DD-100]", "x-rm-related: []"]),
        "code-reviews/CR-100.md": ("コードレビュー", "確認用のレビュー", "検証済", ["x-rm-reviews: [CODE-100]", "x-rm-related: []"]),
        "unit-tests/UT-100.md": ("単体テスト", "確認用の単体テスト", "検証済", ["x-rm-path: tests/test_trace.py", "x-rm-symbols: [TestParse]", "x-rm-verifies: [DD-100]", "x-rm-related: []"]),
        "integration-tests/IT-100.md": ("結合テスト", "確認用の結合テスト", "検証済", ["x-rm-verifies: [BD-100]", "x-rm-related: []"]),
        "system-tests/ST-100.md": ("システムテスト", "確認用のシステムテスト", "検証済", ["x-rm-verifies: [SPEC-100]", "x-rm-related: []"]),
        "acceptance-tests/AT-100.md": ("受入テスト", "確認用の受入テスト", "検証済", ["x-rm-verifies: [REQ-100]", "x-rm-related: []"]),
    }

    def add_chain(self, skip=()):
        for rel, (typ, title, st, extra) in self.CHAIN.items():
            if Path(rel).stem not in skip:
                self.write(rel, item(typ, title, st, extra))
        r = self.run_cli("sync")
        self.assertEqual(r.returncode, 0, r.stderr)

    def spec_line(self, stdout):
        return next(l for l in stdout.splitlines() if "SPEC-100 " in l)

    def test_full_chain_is_valid_and_reported_as_implemented_and_verified(self):
        self.add_chain()
        self.assertEqual(self.run_cli("check").returncode, 0, self.run_cli("check").stderr)
        r = self.run_cli("progress")
        self.assertEqual(r.returncode, 0, r.stderr)
        cells = [c.strip() for c in self.spec_line(r.stdout).strip("|").split("|")]
        # 要求 | 要件 | 基本設計 | 実装 | レビュー | 単体 | 結合 | システム | 受入
        self.assertEqual(cells[2:], ["BD-100", "実装済", "検証済", "検証済", "検証済", "検証済", "検証済"])

    def test_trace_matrix_lists_every_stage_on_one_row(self):
        self.add_chain()
        r = self.run_cli("matrix")
        self.assertEqual(r.returncode, 0, r.stderr)
        row = next(l for l in r.stdout.splitlines() if "SPEC-100" in l)
        for ident in ("REQ-100", "SPEC-100", "BD-100", "DD-100", "CODE-100", "CR-100", "UT-100", "IT-100", "ST-100", "AT-100"):
            self.assertIn(ident, row)

    def test_missing_stage_is_reported_as_unmet_not_hidden(self):
        self.add_chain(skip=("CR-100", "IT-100", "AT-100"))
        self.assertEqual(self.run_cli("check").returncode, 0)
        cells = [c.strip() for c in self.spec_line(self.run_cli("progress").stdout).strip("|").split("|")]
        self.assertEqual(cells[3:], ["実装済", "なし", "検証済", "なし", "検証済", "なし"])

    def test_unverified_test_keeps_the_stage_unverified(self):
        self.add_chain()
        text = self.read("unit-tests/UT-100.md").replace("x-rm-status: 検証済", "x-rm-status: 候補").replace("status: stable", "status: draft")
        self.write("unit-tests/UT-100.md", text)
        cells = [c.strip() for c in self.spec_line(self.run_cli("progress").stdout).strip("|").split("|")]
        self.assertEqual(cells[5], "未検証")

    def test_skipping_a_stage_is_rejected_by_the_check_command(self):
        self.add_chain()
        self.write("acceptance-tests/AT-101.md", item("受入テスト", "段を飛ばす", "候補", ["x-rm-verifies: [SPEC-100]", "x-rm-related: []"]))
        r = self.run_cli("check")
        self.assertEqual(r.returncode, 1)
        self.assertIn("x-rm-verifies は REQ- を参照する", r.stderr)

    def test_v_model_counts_in_progress_match_the_files(self):
        self.add_chain()
        out = self.run_cli("progress").stdout
        line = next(l for l in out.splitlines() if l.startswith("V 字の各段の件数"))
        names = {"要求": "requirements", "要件": "specifications", "基本設計": "basic-designs", "詳細設計": "detailed-designs",
                 "コード": "code", "コードレビュー": "code-reviews", "単体テスト": "unit-tests", "結合テスト": "integration-tests",
                 "システムテスト": "system-tests", "受入テスト": "acceptance-tests"}
        for label, d in names.items():
            expected = len(list((self.root / d).glob("*.md")))
            self.assertRegex(line, rf"(^|[ /]){label} {expected}( |$)", f"{label}: 件数がファイル数 {expected} と一致しない: {line}")


if __name__ == "__main__":
    unittest.main()
