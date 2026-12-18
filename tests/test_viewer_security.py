"""ビューア（scripts/viewer_template.html）の出力に、記録の値から HTML・スクリプトが混入しないことの回帰テスト。

コードレビュー CR-005・CR-006 の指摘（属性への注入、キー名の未エスケープ、javascript: リンク、`<!--` のエスケープ漏れ）の再発を防ぐ。
ビューアの描画関数を Node で実際に動かし、悪意ある値を持つ記録から出た HTML を Python の HTML パーサで調べる。
Node が使えない環境ではスキップする。

実行: python3 -m unittest discover -s tests -v
"""
import importlib.util
import json
import shutil
import subprocess
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")
_SPEC = importlib.util.spec_from_file_location("req_trace", REPO / "scripts" / "trace.py")
T = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(T)

# 画面の JavaScript の試験では、同梱ライブラリ（3MB 超）を小さな代用品に差し替える（毎回の生成と読み込みが遅くなるため）。
# 実物のライブラリの埋め込みは、tests/test_trace.py の TestMermaidEmbedding で検証する。
_REAL_MERMAID_JS = T.MERMAID_JS
_stub_dir = None


def setUpModule():
    global _stub_dir
    _stub_dir = tempfile.TemporaryDirectory()
    stub = Path(_stub_dir.name) / "mermaid-stub.js"
    stub.write_text("/* stub */", encoding="utf-8")
    T.MERMAID_JS = stub


def tearDownModule():
    T.MERMAID_JS = _REAL_MERMAID_JS
    _stub_dir.cleanup()

# ビューアの描画関数を、最小限の DOM の代用品の上で動かし、各画面の HTML を JSON で出力する
HARNESS = r"""
const vm = require('vm'), fs = require('fs');
const html = fs.readFileSync(process.argv[2], 'utf8');
const editable = process.argv[3] === 'edit';
const data = html.split('<script id="data" type="application/json">')[1].split('</script>')[0];
const code = html.split('</script>\n<script>\n')[1].split('\n</script>')[0];
const els = {};
const el = id => els[id] || (els[id] = {id, innerHTML: '', textContent: id === 'data' ? data : '', value: '', options: [], length: 1,
  style: {}, classList: {toggle() {}}, scrollTo() {}, add() {}, addEventListener() {}, querySelectorAll() { return []; }});
const ctx = {document: {getElementById: el, addEventListener() {}}, Option: function (a, b) { this.text = a; this.value = b; },
  history: {replaceState() {}}, location: {hash: ''}, fetch: async () => ({json: async () => ({})}), console};
vm.createContext(ctx);
vm.runInContext(code.replace('const EDITABLE = ' + (editable ? 'true' : 'false'), 'const EDITABLE = ' + editable), ctx);
const out = vm.runInContext(`(() => {
  const out = {views: {}, details: []};
  ['matrix', 'graph', 'progress', 'audit'].forEach(v => {
    const e = {innerHTML: ''};
    ({matrix: renderMatrix, graph: renderGraph, progress: renderProgress, audit: renderAudit}[v])(e);
    out.views[v] = e.innerHTML;
  });
  out.summary = document.getElementById('summary').innerHTML;
  D.items.forEach(i => {
    sel = i.id; editing = ${editable}; renderDetail();
    out.details.push(document.getElementById('detail').innerHTML);
  });
  return out;
})()`, ctx);
console.log(JSON.stringify(out));
"""

ALLOWED_TAGS = {"table", "thead", "tbody", "tr", "td", "th", "div", "span", "a", "br", "b", "p", "h2", "h3", "input", "ul", "ol", "li", "dl", "dt",
                "dd", "select", "option", "button", "textarea", "code", "pre", "svg", "g", "rect", "text", "path", "line"}


class Collector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags, self.attrs, self.hrefs = [], [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        for k, v in attrs:
            self.attrs.append((tag, k, v))
            if k == "href":
                self.hrefs.append(v or "")

    handle_startendtag = handle_starttag


def item(typ, title, status, extra=(), body="## 内容\n\n本文。"):
    okf = {"候補": "draft"}.get(status, "stable")
    lines = [f"type: {typ}", f"title: {title}", f"status: {okf}", f"x-rm-status: {status}", "x-rm-owner: tester",
             "x-rm-created: 2026-12-15", "x-rm-version: 1", "x-rm-rationale: テスト"] + list(extra)
    return "---\n" + "\n".join(lines) + "\n---\n\n" + body + "\n"


@unittest.skipUnless(NODE, "node が使えない")
class TestViewerOutputIsEscaped(unittest.TestCase):
    EVIL_TITLE = "<img src=x onerror=alert(1)>"
    EVIL_KEY = "x-rm-<img src=x onerror=alert(2)>"
    EVIL_SOURCE = 'a" onmouseover="alert(4)" x="'
    EVIL_REF = 'GOAL-999"><img src=x onerror=alert(5)>'

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.root = self.tmp / "knowledge"
        shutil.copytree(REPO / "knowledge", self.root, ignore=shutil.ignore_patterns("__pycache__"))
        body = ("## 内容\n\n[js](javascript:alert(3)) [data](data:text/html,x) [ok](https://example.com/a) [rel](../goals/GOAL-001.md) "
                "[mail](mailto:a@example.com)\n\n`<b>code</b>` **<i>bold</i>**\n\n```\n<script>alert(6)</script>\n```")
        (self.root / "goals" / "GOAL-900.md").write_text(
            item("目的", self.EVIL_TITLE, "候補", [f"{self.EVIL_KEY}: v"], body), encoding="utf-8")
        req = self.root / "requirements" / "REQ-001.md"
        text = req.read_text(encoding="utf-8")
        text = text.replace("x-rm-sources: [WISH-001#2]", f"x-rm-sources: [WISH-001#2, {self.EVIL_SOURCE}]", 1) \
                   .replace("x-rm-derives_from: [GOAL-001]", f"x-rm-derives_from: [GOAL-001, {self.EVIL_REF}]", 1)
        req.write_text(text, encoding="utf-8")

    def render(self, editable):
        html = T.render_html(self.root, editable)
        path = self.tmp / ("edit.html" if editable else "view.html")
        path.write_text(html, encoding="utf-8")
        harness = self.tmp / "harness.js"
        harness.write_text(HARNESS, encoding="utf-8")
        r = subprocess.run([NODE, str(harness), str(path), "edit" if editable else "view"], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return html, json.loads(r.stdout)

    def ids(self):
        """詳細パネルの出力と同じ順（ID の昇順）の ID 一覧"""
        return sorted(p.stem for p in self.root.rglob("*.md") if p.name != "index.md")

    def detail_of(self, out, id_):
        return out["details"][self.ids().index(id_)]

    def outputs(self, out):
        return [out["summary"], *out["views"].values(), *out["details"]]

    def parse(self, fragment):
        c = Collector()
        c.feed(fragment)
        return c

    def assert_safe(self, out):
        for frag in self.outputs(out):
            c = self.parse(frag)
            self.assertFalse({t for t in c.tags} - ALLOWED_TAGS, f"想定外のタグ: {set(c.tags) - ALLOWED_TAGS}")
            bad = [(t, k) for t, k, _ in c.attrs if k.lower().startswith("on")]
            self.assertEqual(bad, [], f"イベントハンドラ属性が出力された: {bad}")
            for href in c.hrefs:
                self.assertRegex(href, r"^(https?://|mailto:|[^:]*$)", f"安全でない href: {href}")

    def test_view_output_contains_no_injected_tags_or_attributes(self):
        _, out = self.render(False)
        self.assert_safe(out)

    def test_edit_mode_output_is_also_safe(self):
        _, out = self.render(True)
        self.assert_safe(out)
        self.assertTrue(any("<textarea" in d for d in out["details"]))

    def test_harness_really_renders_the_screens(self):
        # 検査が空振りしていないことの確認: 画面と詳細が実際に出力されている
        _, out = self.render(False)
        self.assertIn("<table", out["views"]["matrix"])
        self.assertIn("<svg", out["views"]["graph"])
        self.assertIn("<table", out["views"]["progress"])
        self.assertEqual(len(out["details"]), len(self.ids()))

    def test_malicious_values_are_shown_as_text(self):
        _, out = self.render(False)
        detail = self.detail_of(out, "GOAL-900")
        self.assertIn("&lt;img src=x onerror=alert(1)&gt;", detail)          # タイトル
        self.assertIn("&lt;img src=x onerror=alert(2)&gt;", detail)          # frontmatter のキー名
        self.assertIn("&lt;script&gt;alert(6)&lt;/script&gt;", detail)       # コードブロック

    def test_markdown_links_allow_only_safe_schemes(self):
        _, out = self.render(False)
        text = " ".join(out["details"])
        self.assertIn('href="https://example.com/a"', text)
        self.assertIn('href="mailto:a@example.com"', text)
        # 記録の本文に「javascript:」という文字が書かれていることはある（CR-006 など）ので、リンク（href）にならないことを見る
        self.assertNotRegex(text, r'href="(javascript|data):')
        # 安全でないリンクは、リンクにせず文字（js、data）だけを表示し、安全なリンクはそのまま残る
        self.assertIn('<p>js) data <a href="https://example.com/a"', self.detail_of(out, "GOAL-900"))

    def test_unknown_reference_does_not_break_the_detail_panel(self):
        # 存在しない ID への参照があっても、詳細パネルが例外にならず、ID は文字として表示される（Node が例外なく完走する）
        _, out = self.render(False)
        req = [d for d in out["details"] if "関係者が専門ツールなしに要求を確認できる" in d and "GOAL-999" in d]
        self.assertTrue(req, "存在しない参照が詳細に表示されていない")
        self.assertNotIn("<img", req[0])

    def test_embedded_data_has_no_raw_angle_brackets(self):
        # `</script>` だけでなく `<!--` も、データ用 script の中で特別に扱われるため、`<` を残さない
        (self.root / "goals" / "GOAL-901.md").write_text(item("目的", "x<!--<script>y</script>z", "候補"), encoding="utf-8")
        html, _ = self.render(False)
        payload = html.split('<script id="data" type="application/json">', 1)[1].split("</script>", 1)[0]
        self.assertNotIn("<", payload)
        data = json.loads(payload)
        self.assertIn("x<!--<script>y</script>z", [i["title"] for i in data["items"]])  # 復号すると元の値に戻る

    def test_check_rejects_frontmatter_keys_that_are_not_plain_names(self):
        errors = T.collect_errors(self.root)
        self.assertTrue(any("GOAL-900.md" in e and "キー" in e for e in errors), errors)


# 任意の操作（JavaScript）を、描画関数と同じ環境で動かして結果を JSON で返す
DRIVER = r"""
const vm = require('vm'), fs = require('fs');
const html = fs.readFileSync(process.argv[2], 'utf8');
const data = html.split('<script id="data" type="application/json">')[1].split('</script>')[0];
const code = html.split('</script>\n<script>\n')[1].split('\n</script>')[0];
const els = {};
const el = id => els[id] || (els[id] = {id, innerHTML: '', textContent: id === 'data' ? data : '', value: '', options: [], length: 1,
  style: {}, classList: {toggle() {}}, scrollTo() {}, add() {}, addEventListener() {}, querySelectorAll() { return []; }});
const ctx = {document: {getElementById: el, addEventListener() {}}, Option: function (a, b) { this.text = a; this.value = b; },
  history: {replaceState() {}}, location: {hash: ''}, fetch: async () => ({json: async () => ({})}), console};
vm.createContext(ctx);
vm.runInContext(code, ctx);
Promise.resolve(vm.runInContext(fs.readFileSync(process.argv[3], 'utf8'), ctx)).then(r => console.log(JSON.stringify(r)));
"""


class NodeCase(unittest.TestCase):
    """ビューアの JavaScript を Node で動かす試験の土台（自身は試験を持たない）"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        shutil.copytree(REPO / "knowledge", self.tmp / "knowledge", ignore=shutil.ignore_patterns("__pycache__"))
        (self.tmp / "page.html").write_text(T.render_html(self.tmp / "knowledge", True), encoding="utf-8")
        (self.tmp / "driver.js").write_text(DRIVER, encoding="utf-8")

    def run_js(self, snippet):
        (self.tmp / "snippet.js").write_text(snippet, encoding="utf-8")
        r = subprocess.run([NODE, str(self.tmp / "driver.js"), str(self.tmp / "page.html"), str(self.tmp / "snippet.js")],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)


@unittest.skipUnless(NODE, "node が使えない")
class TestViewerFilters(NodeCase):
    def test_audit_lists_partial_gaps_and_separates_coverage(self):
        out = self.run_js("""(() => {
          const e={}; auditGroup='対応漏れ'; renderAudit(e);
          const table={}; renderMatrix(table);
          return [e.innerHTML,table.innerHTML];
        })()""")
        for id_ in ("DD-012", "CODE-013"):
            self.assertIn(id_, out[0])
            self.assertIn(id_+" 未登録", out[1])
        for label in ("工程登録", "コード実装済", "単体テスト 検証済", "証跡未登録"):
            self.assertIn(label, out[0])

    def test_matrix_and_progress_reverse_lookup_for_each_stage(self):
        counts = self.run_js(r"""['UT','CR','IT','ST','AT','CODE','BD','DD','GOAL','WISH'].map(k=>{
          q.value=k+'-001';
          let a={}, b={}; renderMatrix(a); renderProgress(b);
          return [a,b].map(e=>e.innerHTML.match(/行中 (\d+) 行/)?.[1]);
        })""")
        for a,b in counts:
            self.assertTrue(a)
            self.assertEqual(a,b)

    def test_route_hides_sibling_and_marks_inferred_edges(self):
        graph = self.run_js("""(() => {
          route.checked=true; sel='SPEC-001';
          const el={querySelector(){return null}}; renderGraph(el);
          return el.innerHTML;
        })()""")
        self.assertIn('data-id="ST-001"', graph)
        self.assertNotIn('data-id="ST-002"', graph)
        self.assertIn('edge derived', graph)
        self.assertIn('工程順から推定', graph)

    def test_incoming_related_is_visible_and_clickable(self):
        html = self.run_js("""(() => {
          D.edges.push({kind:'related',s:'REQ-002',t:'REQ-001'});
          sel='REQ-001'; renderDetail();
          return document.getElementById('detail').innerHTML;
        })()""")
        self.assertIn("関連の参照元", html)
        self.assertIn('data-id="REQ-002"', html)


    def test_graph_follows_the_selected_requirement_through_shared_design(self):
        out = self.run_js("""(() => {
          const pairs = graphEdges.filter(e => e.kind === 'trace').map(e => [e.s, e.t]);
          return {pairs, forward: [...processSelection('SPEC-001')],
                  reverse: [...processSelection('ST-001')],
                  direct: [...parents.get('ST-001')]};
        })()""")
        path = ['SPEC-001', 'BD-001', 'DD-001', 'CODE-001', 'CR-001',
                'UT-001', 'IT-001', 'ST-001', 'AT-001']
        for source, target in zip(path, path[1:]):
            self.assertEqual(out['pairs'].count([source, target]), 1)
        for selected in (out['forward'], out['reverse']):
            self.assertTrue(set(path).issubset(selected))
            self.assertNotIn('ST-002', selected)
        self.assertEqual(out['direct'], ['SPEC-001'])
        for source, target in out['pairs']:
            self.assertNotIn((source.split('-')[0], target.split('-')[0]),
                             [('REQ', 'AT'), ('SPEC', 'ST'), ('BD', 'IT'), ('DD', 'UT')])

    def test_graph_bridges_missing_review_and_unit_test_on_the_same_branch(self):
        out = self.run_js("""(() => {
          D.edges = D.edges.filter(e => !['CR-001', 'UT-001'].includes(e.t));
          indexEdges();
          return graphEdges.filter(e => e.s === 'CODE-001').map(e => e.t);
        })()""")
        self.assertIn('IT-001', out)

    def test_column_selection_and_detail_visibility(self):
        out = self.run_js("""(() => {
          const panel = document.getElementById('detail');
          const initiallyHidden = panel.hidden;
          columnList.onchange({target: {checked: false, value: 'g'}});
          const table = document.getElementById('view').innerHTML;
          select('REQ-001');
          const opened = !panel.hidden && panel.innerHTML.includes('閉じる');
          select(null);
          return {initiallyHidden, table, opened, closed: panel.hidden};
        })()""")
        self.assertTrue(out['initiallyHidden'] and out['opened'] and out['closed'])
        self.assertIn('<th>要求</th>', out['table'])
        self.assertNotIn('<th>目的</th>', out['table'])

    def test_graph_hides_empty_stages_and_fits_both_dimensions(self):
        out = self.run_js("""(() => {
          const el = {clientWidth: 639, clientHeight: 300};
          zoom = 'fit';
          renderGraph(el);
          const compact = el.innerHTML;
          showEmpty.checked = true;
          renderGraph(el);
          return {compact, expanded: el.innerHTML};
        })()""")
        self.assertNotIn('>変更</text>', out['compact'])
        self.assertIn('>変更</text>', out['expanded'])
        for html in out.values():
            svg = Collector()
            svg.feed(html)
            size = {key: float(value) for tag, key, value in svg.attrs
                    if tag == 'svg' and key in ('width', 'height')}
            self.assertTrue(0 < size['width'] <= 639)
            self.assertTrue(0 < size['height'] <= 300)

    def test_matrix_matches_numbered_wishes_and_their_status(self):
        out = self.run_js("""(() => {
          const view = document.getElementById('view');
          q.value = 'wish-001#2';
          stSel.value = items.get('WISH-001').status;
          renderMatrix(view);
          const match = view.innerHTML;
          stSel.value = '承認';
          renderMatrix(view);
          return {match, excluded: view.innerHTML};
        })()""")
        self.assertIn('WISH-001#2', out['match'])
        self.assertNotIn('WISH-001#1<', out['match'])
        self.assertIn('該当する行がありません', out['excluded'])

    def test_progress_filters_siblings_and_reports_empty_results(self):
        out = self.run_js("""(() => {
          const view = document.getElementById('view');
          q.value = 'SPEC-001';
          renderProgress(view);
          const match = view.innerHTML;
          q.value = 'SPEC-99999';
          renderProgress(view);
          return {match, empty: view.innerHTML};
        })()""")
        self.assertIn('data-id="SPEC-001"', out['match'])
        self.assertNotIn('data-id="SPEC-002"', out['match'])
        self.assertIn('該当する行がありません', out['empty'])


@unittest.skipUnless(NODE, "node が使えない")
class TestEditorKeepsTheDraft(NodeCase):
    """CR-009: 保存に失敗しても、検索欄に入力しても、編集中の本文が消えない"""

    def test_body_save_response_preserves_a_new_editor_and_its_original_revision(self):
        out = self.run_js("""(async () => {
          select('REQ-001'); editBody(); draft = '最初の要求の本文';
          let reply;
          fetch = () => new Promise(resolve => { reply = resolve; });
          const pending = save({id: sel, body: draft});
          select('REQ-002'); editBody(); draft = '次の要求の下書き';
          const initialRevision = items.get(sel).body_revision;
          const data = JSON.parse(JSON.stringify(D));
          data.items.find(i => i.id === sel).body_revision = 'newer revision';
          reply({json: async () => ({ok: true, data})});
          await pending;
          const preserved = editing && draft === '次の要求の下書き';
          let submitted;
          fetch = async (_, options) => {
            submitted = JSON.parse(options.body);
            return {json: async () => ({ok: false, errors: ['本文が変更されました']})};
          };
          await save({id: sel, body: draft});
          return {preserved, initialRevision, submitted, draft, editing};
        })()""")
        self.assertTrue(out["preserved"])
        self.assertRegex(out["initialRevision"], r"^[0-9a-f]{64}$")
        self.assertEqual(out["submitted"]["body_revision"], out["initialRevision"])
        self.assertEqual(out["submitted"]["id"], "REQ-002")
        self.assertEqual(out["draft"], "次の要求の下書き")
        self.assertTrue(out["editing"])

    def test_draft_is_shown_in_the_editor_and_survives_a_failed_save(self):
        out = self.run_js("""(async () => {
          sel = 'REQ-001'; editing = true; draft = '入力中の本文<b>';
          fetch = async () => ({json: async () => ({ok: false, errors: ['拒否された理由']})});
          renderDetail();
          const before = document.getElementById('detail').innerHTML;
          await save({id: 'REQ-001', body: draft});
          return {before, after: document.getElementById('detail').innerHTML, editing, draft, message};
        })()""")
        self.assertIn("入力中の本文&lt;b&gt;</textarea>", out["before"])
        self.assertIn("入力中の本文&lt;b&gt;</textarea>", out["after"])   # 失敗後も入力が残る（エスケープされて表示）
        self.assertIn("拒否された理由", out["after"])
        self.assertTrue(out["editing"])
        self.assertEqual(out["draft"], "入力中の本文<b>")

    def test_changing_only_the_status_keeps_the_body_being_edited(self):
        # 再レビューの指摘 F: 状態の保存が成功しても、編集中の本文（未保存）を消さない
        out = self.run_js("""(async () => {
          sel = 'REQ-001'; editing = true; draft = '未保存の下書き';
          const data = JSON.parse(JSON.stringify(D));
          fetch = async () => ({json: async () => ({ok: true, data})});
          await save({id: 'REQ-001', status: '承認'});
          return {editing, draft, html: document.getElementById('detail').innerHTML};
        })()""")
        self.assertTrue(out["editing"])
        self.assertEqual(out["draft"], "未保存の下書き")
        self.assertIn("未保存の下書き</textarea>", out["html"])

    def test_saving_the_body_leaves_the_editor(self):
        out = self.run_js("""(async () => {
          sel = 'REQ-001'; editing = true; draft = '保存する本文';
          const data = JSON.parse(JSON.stringify(D));
          fetch = async () => ({json: async () => ({ok: true, data})});
          await save({id: 'REQ-001', body: draft});
          return {editing, draft};
        })()""")
        self.assertFalse(out["editing"])
        self.assertIsNone(out["draft"])

    def test_error_is_not_shown_on_another_item_selected_during_the_save(self):
        out = self.run_js("""(async () => {
          sel = 'REQ-001'; editing = false;
          fetch = async () => { sel = 'REQ-002'; return {json: async () => ({ok: false, errors: ['REQ-001 の保存エラー']})}; };
          await save({id: 'REQ-001', status: '承認'});
          return {html: document.getElementById('detail').innerHTML, message};
        })()""")
        self.assertNotIn("REQ-001 の保存エラー", out["html"])
        self.assertEqual(out["message"], "")

    def test_link_scheme_check_cannot_be_bypassed_with_control_characters(self):
        # 再レビューの指摘 D: ブラウザは URL 中のタブ・改行を無視するので、「java<TAB>script:」を安全と誤判定しない
        out = self.run_js(r"""(async () => {
          const cases = ['java\tscript:alert(1)', 'java\nscript:alert(1)', ' javascript:alert(1)', '\u0001javascript:alert(1)',
                         'JaVaScRiPt:alert(1)', 'data:text/html,x', '//evil.example/x', 'vbscript:x'];
          const ok = ['https://example.com/a', 'mailto:a@example.com', '../goals/GOAL-001.md#x', 'docs/a.md'];
          const html = s => md('[t](' + s + ')');
          return {bad: cases.map(html), good: ok.map(html)};
        })()""")
        for h in out["bad"]:
            self.assertNotIn("<a ", h.replace('class="ref"', ""), f"リンクになった: {h!r}")
            self.assertNotIn("href=", h)
        self.assertTrue(all("href=" in h for h in out["good"]), out["good"])   # 安全なリンクは、そのままリンクになる

    def test_draft_survives_a_network_failure(self):
        out = self.run_js("""(async () => {
          sel = 'REQ-001'; editing = true; draft = '下書き';
          fetch = async () => { throw new Error('offline'); };
          await save({id: 'REQ-001', body: draft});
          return {html: document.getElementById('detail').innerHTML, editing, draft, saving};
        })()""")
        self.assertIn("サーバに接続できませんでした", out["html"])
        self.assertIn("下書き</textarea>", out["html"])
        self.assertTrue(out["editing"])
        self.assertFalse(out["saving"])  # 失敗しても、次の保存を受け付けられる

    def test_successful_save_leaves_the_editor_and_clears_the_draft(self):
        out = self.run_js("""(async () => {
          sel = 'REQ-001'; editing = true; draft = '保存する本文';
          fetch = async () => ({json: async () => ({ok: true, data: D})});
          await save({id: 'REQ-001', body: draft});
          return {editing, draft, message};
        })()""")
        self.assertEqual(out, {"editing": False, "draft": None, "message": ""})

    def test_typing_in_the_search_box_does_not_rebuild_the_detail_panel(self):
        out = self.run_js("""(() => {
          sel = 'REQ-001'; editing = true; draft = '編集中';
          renderDetail();
          const detail = document.getElementById('detail').innerHTML;
          document.getElementById('detail').innerHTML = detail + '<!--touched-->';   // 作り直されたら、この目印が消える
          q.value = 'ビューア'; q.oninput();
          return {touched: document.getElementById('detail').innerHTML.includes('<!--touched-->'),
                  filtered: document.getElementById('view').innerHTML.length > 0};
        })()""")
        self.assertTrue(out["touched"], "検索欄への入力で、詳細パネル（編集中の本文）が作り直された")

    def test_selecting_another_item_discards_the_draft(self):
        out = self.run_js("""(() => {
          sel = 'REQ-001'; editing = true; draft = '編集中';
          select('GOAL-001');
          return {editing, draft, sel};
        })()""")
        self.assertEqual(out, {"editing": False, "draft": None, "sel": "GOAL-001"})

    def test_a_second_save_while_saving_is_ignored(self):
        out = self.run_js("""(async () => {
          sel = 'REQ-001'; editing = true; draft = 'x'; let calls = 0;
          fetch = async () => { calls++; await new Promise(r => setTimeout(r, 50)); return {json: async () => ({ok: false, errors: ['e']})}; };
          const a = save({id: 'REQ-001', body: 'x'}), b = save({id: 'REQ-001', body: 'x'});
          await Promise.all([a, b]);
          return {calls};
        })()""")
        self.assertEqual(out["calls"], 1)


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(NODE, "node が使えない")
class TestMermaidDiagrams(NodeCase):
    """DD-013: 本文の mermaid ブロックを図として描画する。描画できなくても、他の表示を妨げない"""

    def test_mermaid_fence_becomes_a_placeholder_and_other_fences_stay_plain(self):
        out = self.run_js(r"""(async () => {
          diagrams.length = 0;
          const html = md('本文\n\n```mermaid\nflowchart LR\n  A[\"<b>x</b>\"] --> B\n```\n\n```js\nconst a = 1;\n```\n\n```\nplain\n```');
          return {html, diagrams: diagrams.slice()};
        })()""")
        self.assertEqual(out["diagrams"], ['flowchart LR\n  A["<b>x</b>"] --> B'])
        self.assertIn('<div class="diagram" data-diagram="0">', out["html"])
        self.assertIn("&lt;b&gt;x&lt;/b&gt;", out["html"])            # ソースはエスケープして表示する
        self.assertNotIn("<b>x</b>", out["html"])
        self.assertIn("<pre><code>const a = 1;</code></pre>", out["html"])   # mermaid 以外のコードブロックは、そのまま
        self.assertEqual(out["html"].count('class="diagram"'), 1)

    def test_diagram_is_replaced_by_the_svg_and_keeps_the_source(self):
        out = self.run_js(r"""(async () => {
          let calls = 0, inits = [];
          globalThis.mermaid = {initialize(c) { inits.push(c); }, render: async (id, src) => { calls++; return {svg: '<svg id="' + id + '"></svg>'}; }};
          diagrams.length = 0; diagrams.push('flowchart LR\n A-->B');
          const node = {dataset: {diagram: '0'}, innerHTML: 'orig', isConnected: true};
          await renderDiagrams({querySelectorAll: () => [node]});
          return {html: node.innerHTML, calls, inits};
        })()""")
        self.assertIn('<div class="svgbox"><svg id="mmd1"></svg></div>', out["html"])
        self.assertIn("<summary>ソース</summary>", out["html"])
        self.assertIn("flowchart LR\n A--&gt;B", out["html"])
        self.assertEqual(len(out["inits"]), 1)
        self.assertEqual(out["inits"][0]["securityLevel"], "strict")        # 図の中の HTML・リンクを無効にする設定
        self.assertFalse(out["inits"][0]["startOnLoad"])

    def test_syntax_error_is_shown_with_the_source_and_does_not_stop_other_diagrams(self):
        out = self.run_js(r"""(async () => {
          globalThis.mermaid = {initialize() {}, render: async (id, src) => { if (src.includes('bad')) throw new Error('Parse error <b>on</b> line 2'); return {svg: '<svg></svg>'}; }};
          diagrams.length = 0; diagrams.push('bad diagram', 'flowchart LR\n A-->B');
          const n = [0, 1].map(k => ({dataset: {diagram: String(k)}, innerHTML: 'orig', isConnected: true}));
          await renderDiagrams({querySelectorAll: () => n});
          return {bad: n[0].innerHTML, good: n[1].innerHTML};
        })()""")
        self.assertIn("図を描画できません", out["bad"])
        self.assertIn("Parse error &lt;b&gt;on&lt;/b&gt; line 2", out["bad"])    # エラーの文面もエスケープ
        self.assertNotIn("<b>on</b>", out["bad"])
        self.assertIn("bad diagram", out["bad"])                                   # ソースも表示する
        self.assertIn("<svg></svg>", out["good"])                                  # 次の図は描画される

    def test_same_source_is_rendered_once(self):
        out = self.run_js(r"""(async () => {
          let calls = 0;
          globalThis.mermaid = {initialize() {}, render: async () => { calls++; return {svg: '<svg></svg>'}; }};
          for (let k = 0; k < 3; k++) {
            diagrams.length = 0; diagrams.push('flowchart LR\n A-->B');
            await renderDiagrams({querySelectorAll: () => [{dataset: {diagram: '0'}, innerHTML: '', isConnected: true}]});
          }
          return {calls};
        })()""")
        self.assertEqual(out["calls"], 1)

    def test_detached_node_is_not_written(self):
        # 描画の途中で別の項目に移ったとき、古い図を新しい画面に書き込まない
        out = self.run_js(r"""(async () => {
          globalThis.mermaid = {initialize() {}, render: async () => ({svg: '<svg></svg>'})};
          diagrams.length = 0; diagrams.push('flowchart LR\n A-->B');
          const node = {dataset: {diagram: '0'}, innerHTML: 'orig', isConnected: false};
          await renderDiagrams({querySelectorAll: () => [node]});
          return {html: node.innerHTML};
        })()""")
        self.assertEqual(out["html"], "orig")

    def test_source_is_kept_when_the_library_is_missing(self):
        out = self.run_js(r"""(async () => {
          diagrams.length = 0; diagrams.push('flowchart LR\n A-->B');
          const node = {dataset: {diagram: '0'}, innerHTML: 'orig', isConnected: true};
          await renderDiagrams({querySelectorAll: () => [node]});
          return {html: node.innerHTML, type: typeof mermaid};
        })()""")
        self.assertEqual(out["type"], "undefined")
        self.assertIn("ライブラリがこの HTML に入っていない", out["html"])
        self.assertIn("flowchart LR\n A--&gt;B", out["html"])

    def test_failed_render_removes_the_leftover_work_element(self):
        out = self.run_js(r"""(async () => {
          let removed = null;
          const getById = document.getElementById;
          document.getElementById = id => /^dmmd/.test(id) ? {remove() { removed = id; }} : getById(id);
          globalThis.mermaid = {initialize() {}, render: async () => { throw new Error('x'); }};
          diagrams.length = 0; diagrams.push('bad');
          await renderDiagrams({querySelectorAll: () => [{dataset: {diagram: '0'}, innerHTML: '', isConnected: true}]});
          return {removed};
        })()""")
        self.assertEqual(out["removed"], "dmmd1")

