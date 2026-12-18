#!/usr/bin/env python3
"""要求管理の検証・リンク同期・トレーサビリティ表の生成（標準ライブラリのみ）。

知識ベースは OKF（Open Knowledge Format）v0.3 のバンドルとして管理する。
規約は docs/conventions.md を参照。

使い方:
  python3 scripts/trace.py check  [--root DIR]   検証
  python3 scripts/trace.py impact BASE [HEAD] [--format json] [--root DIR]  Git の変更影響を表示
  python3 scripts/trace.py lint [json] [--root DIR]  Must のテスト漏れと曖昧語を報告
  python3 scripts/trace.py sync   [--root DIR]   本文の「関連」リンクを frontmatter から再生成
  python3 scripts/trace.py matrix [--root DIR]   トレーサビリティ表を出力
  python3 scripts/trace.py progress [--root DIR] 要件ごとの実装状況・テスト状況を出力
  python3 scripts/trace.py export {markdown,json} [--root DIR]  検証後に標準出力へ書き出す
  python3 scripts/trace.py build  [--root DIR] [--out FILE]   読み取り専用の HTML ビューアを生成（既定: site/index.html）
  python3 scripts/trace.py serve  [--root DIR] [--port N]     編集機能つきビューアをローカルで起動（127.0.0.1 のみ）

--root の既定は knowledge/（バンドルのルート）。
"""
import argparse
import io
import operator
from decimal import Decimal
import ast
import json
import datetime
import subprocess
import hashlib
import os
import re
import sys
import tempfile
import threading
from pathlib import Path

P = "x-rm-"  # 独自キーの接頭辞（OKF §5.6: x-<producer>-<name>）
OKF_VERSION = "0.3"

PROJECT = Path(__file__).resolve().parent.parent


def read_model(path):
    model = json.loads(path.read_text(encoding="utf-8"))
    kinds = model["kinds"]
    if model["version"] != 1 or not kinds:
        raise ValueError("未対応のメタモデルです")
    for field in ("directory", "type", "template"):
        if len({row[field] for row in kinds.values()}) != len(kinds):
            raise ValueError(f"メタモデルの {field} が重複しています")
    for key, row in kinds.items():
        if (not re.fullmatch("[A-Z]+", key) or not re.fullmatch("[a-z-]+", row["directory"])
                or not re.fullmatch(r"[a-z-]+\.md", row["template"])
                or ("parent" in row) != ("link" in row)
                or (row.get("verification") and not row.get("parent"))):
            raise ValueError(f"{key}: 種別定義が不正です")
        seen = {key}
        parent = row.get("parent")
        while parent is not None:
            if parent in seen or parent not in kinds:
                raise ValueError(f"{key}: 親の循環または未定義の親 {parent}")
            seen.add(parent)
            parent = kinds[parent].get("parent")
    return model


MODEL = read_model(PROJECT / "schemas/metamodel.json")
TYPES = MODEL["kinds"]
KINDS = {k: (v["directory"], v["type"], v.get("link"), v.get("parent")) for k, v in TYPES.items()}
CHECKS = {k for k, v in TYPES.items() if v.get("verification")}
V_PAIRS = [(k, v["parent"]) for k, v in TYPES.items() if "parent" in v and v["parent"] != "GOAL"]
# 本文の「関連」に出すリンクの順序とラベル
LINK_LABELS = {
    "derives_from": "上位の目的",
    "satisfies": "実現する要求",
    "realizes": "実現する要件",
    "refines": "具体化する基本設計",
    "implements": "実装する詳細設計",
    "reviews": "レビューするコード",
    "verifies": "検証する対象",
    "sources": "要望の出典",
    "related": "関連",
    "affects": "影響を受ける項目",
}
STATUS_ORDER = MODEL["default_statuses"]
STATUS_ORDER_BY_KIND = {k: v["statuses"] for k, v in TYPES.items() if "statuses" in v}
STATUS = set(STATUS_ORDER)
STATUS_BY_KIND = {k: set(v) for k, v in STATUS_ORDER_BY_KIND.items()}
# x-rm-status と OKF の status の対応（OKF §5.4: draft | stable | deprecated）
OKF_STATUS = {"候補": "draft", "整理済": "stable", "承認": "stable",
              "実装中": "stable", "検証済": "stable", "取り下げ": "deprecated",
              "未実装": "draft", "一部": "draft", "実装済": "stable"}
PRIORITY = {"Must", "Should", "Could"}
CHANGE_LEVEL = {"目的・ゴール", "要求・業務モデル", "実現手段・要件"}
CHANGE_REASON = {"環境変化", "学習", "初期定義の不備"}
def required_keys(prefix):
    return MODEL["common_required"] + TYPES[prefix]["required"]


ID_RE = re.compile(r"^([A-Z]+)-(\d{3,})$")
LIST_KEYS = set(LINK_LABELS) | {"symbols"}  # frontmatter でリスト形式（[A, B]）にする項目
KEY_RE = re.compile(r"[A-Za-z0-9_-]+")  # frontmatter のキーに許す文字
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FM_RE = re.compile(r"^(---\n.*?\n---\n)(.*)$", re.S)
BLOCK_BEGIN = "<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->"
BLOCK_END = "<!-- trace:end -->"
BLOCK_LABELS = "|".join(map(re.escape, LINK_LABELS.values()))
BLOCK_RE = re.compile(
    rf"^{re.escape(BLOCK_BEGIN)}\n## 関連\n\n"
    rf"(?:- (?:{BLOCK_LABELS}): \[[^\n]+\]\([^\n]+\)\n)+"
    rf"{re.escape(BLOCK_END)}[ \t\n]*\Z",
    re.M,
)


def parse(path):
    """(frontmatter dict, frontmatter 部分の文字列, 本文) を返す。失敗時は (None, None, None)。"""
    return parse_text(path.read_text(encoding="utf-8"))


def parse_text(text):
    m = FM_RE.match(text)
    if not m:
        return None, None, None
    meta = {}
    for line in m.group(1).splitlines()[1:-1]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        k, sep, v = line.partition(":")
        if not sep:
            return None, None, None
        k, v = k.strip(), v.strip()
        if v.startswith("[") and v.endswith("]"):
            meta[k] = [x.strip() for x in v[1:-1].split(",") if x.strip()]
        else:
            meta[k] = v
    return meta, m.group(1), m.group(2)


def get(m, key):
    return m.get(P + key)


def misplaced(path):
    if path.suffix.lower() != ".md" or any(part.startswith(".") for part in path.parts):
        return False
    if path.as_posix() in ("index.md", "log.md"):
        return False
    return (len(path.parts) != 2 or path.suffix != ".md"
            or path.parent.name not in {v[0] for v in KINDS.values()})


def load(root):
    items, errors = {}, []
    for path in sorted(root.rglob("*")):
        if misplaced(path.relative_to(root)) and path.is_file():
            errors.append(f"{path}: 配置違反。記録は定義済み種別ディレクトリの直下に置いてください")
    seen = {}
    for prefix, (dirname, _, _, _) in KINDS.items():
        d = root / dirname
        if not d.is_dir():
            continue
        for p in sorted(d.glob("*.md")):
            if p.name.startswith(".") or p.suffix != ".md":
                continue
            if p.stem in seen:
                errors.append(f"{p}: ID {p.stem} が重複している（{seen[p.stem]}）")
                continue
            seen[p.stem] = p
            meta, _, body = parse(p)
            if meta is None:
                errors.append(f"{p}: frontmatter を読めない")
                continue
            meta["_path"], meta["_prefix"], meta["_id"] = p, prefix, p.stem
            meta["_body"] = split_body(body)[0]
            meta["_numbers"] = set(re.findall(r"(?m)^(\d+)\. ", body))
            items[p.stem] = meta
    return items, errors


def link_values(m, key):
    v = get(m, key)
    return v if isinstance(v, list) else []


def allowed_link_keys(prefix):
    required = KINDS[prefix][2]
    if prefix == "CHG":
        return {"affects"}
    if prefix == "REQ":
        return {required, "sources", "related"}
    return {required, "related"}


def expected_block(m, items):
    """本文に置く OKF 形式（標準 Markdown リンク）の関連リンクを組み立てる。"""
    lines = []
    allowed = allowed_link_keys(m["_prefix"])
    for key, label in LINK_LABELS.items():
        if key not in allowed:
            continue
        links = []
        for ref in link_values(m, key):
            base = ref.partition("#")[0]
            if base not in items:
                continue
            rel = os.path.relpath(items[base]["_path"], m["_path"].parent)
            links.append(f"[{ref} {items[base].get('title', '')}]({rel})")
        if links:
            lines.append(f"- {label}: " + "、".join(links))
    if not lines:
        return ""
    return f"{BLOCK_BEGIN}\n## 関連\n\n" + "\n".join(lines) + f"\n{BLOCK_END}"


def split_body(body):
    """本文末尾にある正規の自動生成ブロックだけを切り離す。"""
    m = BLOCK_RE.search(body)
    if not m:
        return body.rstrip("\n"), ""
    return body[:m.start()].rstrip("\n"), m.group(0).rstrip()


def find_repo_root(root):
    """バンドルから上へたどり、.git のあるディレクトリ（コードの path の基準）を返す。"""
    for d in [root.resolve(), *root.resolve().parents]:
        if (d / ".git").exists():
            return d
    return None


DECISIONS = ("確認中", "影響あり", "影響なし")


def definition_names(src):
    names = set()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names.add(node.id)
    return names


def closure(seeds, links):
    seen = set(seeds)
    pending = list(seen)
    while pending:
        for target in links.get(pending.pop(), []):
            if target not in seen:
                seen.add(target)
                pending.append(target)
    return seen


def live_links(items):
    live = set(_live(items, items))
    links = {i: set() for i in live}
    for parent, kids in _children(items).items():
        if parent in live:
            links[parent].update(live.intersection(kids))
    return links


def orphans(items, links):
    roots = {i for i in links if items[i]["_prefix"] == "GOAL"}
    return sorted(i for i in links.keys() - closure(roots, links) if KINDS[items[i]["_prefix"]][2])


def exemption(m, child):
    value = get(m, "exempt-" + child.lower())
    if not isinstance(value, str) or child not in CHECKS or KINDS[child][3] != m["_prefix"]:
        return None
    parts = [s.strip() for s in value.split("|")]
    if len(parts) == 4 and all(parts) and DATE_RE.fullmatch(parts[2]):
        try:
            datetime.date.fromisoformat(parts[2])
            if parts[3].isdecimal():
                return value
        except ValueError:
            pass
    return None


def is_excluded(m, child):
    reason = exemption(m, child)
    return bool(reason and reason.split("|")[-1].strip() == get(m, "version"))


def coverage_gaps(items, links):
    result = {"gaps": {}, "excluded": {}}
    for child, parent in V_PAIRS:
        for i in sorted(links):
            if items[i]["_prefix"] != parent or any(items[k]["_prefix"] == child for k in links[i]):
                continue
            if is_excluded(items[i], child):
                result["excluded"].setdefault(i, {})[child] = exemption(items[i], child)
            else:
                result["gaps"].setdefault(i, []).append(child)

    return result


def audit(items):
    links = live_links(items)
    result = {"orphans": orphans(items, links), **coverage_gaps(items, links), "impact": {}, "checks": {}}

    # 変更の候補に、共有設計経由の影響を区別して含める。
    for i in links:
        if items[i]["_prefix"] == "REQ":
            for ref in link_values(items[i], "sources"):
                source = ref.split("#")[0]
                if source in links:
                    links[source].add(i)
    upstream = {}
    for parent, kids in links.items():
        for kid in kids:
            upstream.setdefault(kid, set()).add(parent)
    result["shared"] = {}
    for i in sorted(links):
        m = items[i]
        if m["_prefix"] == "CHG":
            direct = set(link_values(m, "affects")) & links.keys()
            candidates = closure(direct, links) - direct - {i}
            designs = {j for j in candidates | direct if items[j]["_prefix"] in ("BD", "DD", "CODE")}
            ancestors = closure(designs, upstream)
            peers = {j for j in ancestors if items[j]["_prefix"] in ("SPEC", "BD", "DD")}
            peers.update(k for j in ancestors for k in links[j] if items[k]["_prefix"] in CHECKS)
            result["shared"][i] = sorted(peers - candidates - direct)
            candidates.update(result["shared"][i])
            result["impact"][i] = {k: get(m, "impact-" + k) or "確認中" for k in sorted(candidates)}

    # 検証時の対象、その上流、および対象配下の実装を指紋化。共有設計の別の枝は含めない。
    repo = find_repo_root(next(iter(items.values()))["_path"]) if items else None
    hashes, file_hashes = {}, {}
    for i in links:
        m = items[i]
        source = ""
        path = get(m, "path")
        if repo and isinstance(path, str) and path and m["_prefix"] in ("CODE", "UT", "IT"):
            file = (repo / path).resolve()
            if repo in file.parents and file.is_file():
                if file not in file_hashes:
                    file_hashes[file] = hashlib.sha256(file.read_bytes()).hexdigest()
                source = file_hashes[file]
        fields = {k: v for k, v in m.items() if not k.startswith(("_", P+"audit-", P+"impact-", P+"exempt-"))
                  and k not in ("status", P+"status")}
        if m["_prefix"] == "CODE":
            fields["status"] = get(m, "status")
        hashes[i] = body_revision(json.dumps([fields, m["_body"], source], sort_keys=True))
    for i in sorted(links):
        m = items[i]
        if m["_prefix"] not in CHECKS:
            continue
        targets = upstream.get(i, set())
        scope = closure(targets, upstream) | closure(targets, links)
        scope = sorted({j for j in scope if items[j]["_prefix"] not in CHECKS} | {i})
        digest = body_revision(json.dumps([(j, hashes[j]) for j in scope]))
        saved = get(m, "audit-hash")
        state = "未検証"
        if saved and saved != digest:
            state = "再検証必要"
        elif get(m, "audit-result") == "不合格":
            state = "不合格"
        elif get(m, "status") == "検証済":
            state = "検証済" if saved and get(m, "audit-evidence") and get(m, "audit-result") == "合格" else "証跡未登録"
        result["checks"][i] = {"state": state, "hash": digest, "versions": ", ".join(
            f"{j}@{get(items[j], 'version')}" for j in scope)}
    return result


CRITERIA = {
    "AT": {"given": "前提", "when": "操作", "then": "期待結果"},
    "SPEC": {"metric": "測定指標", "condition": "測定条件", "unit": "単位",
             "operator": "比較演算子", "threshold": "閾値"},
}
COMPARISONS = {"lt": operator.lt, "le": operator.le, "eq": operator.eq,
               "ge": operator.ge, "gt": operator.gt}
NUMBER = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")


def criteria_errors(m):
    for prefix, keys in CRITERIA.items():
        if not any(P + key in m for key in keys):
            continue
        if m["_prefix"] != prefix:
            yield f"{', '.join(keys)} は {prefix} 専用"
            continue
        for key in keys:
            if not get(m, key):
                yield f"構造化条件には {P}{key} が必要"
        if prefix == "SPEC":
            if get(m, "operator") not in COMPARISONS:
                yield "x-rm-operator は lt/le/eq/ge/gt のいずれか"
            if not NUMBER.fullmatch(get(m, "threshold") or ""):
                yield "x-rm-threshold は整数または小数"


def evaluate(root, spec, metric, condition, unit, value):
    errors = collect_errors(root)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 2
    m = load(root)[0].get(spec)
    if not m or not get(m, "threshold") or get(m, "status") == "取り下げ":
        print(f"{spec}: 判定対象の数値要件がありません", file=sys.stderr)
        return 2
    for key, actual in (("metric", metric), ("condition", condition), ("unit", unit)):
        if get(m, key) != actual:
            print(f"{spec}: {key} が要件と一致しません", file=sys.stderr)
            return 2
    if not NUMBER.fullmatch(value):
        print("測定値は整数または小数で指定してください", file=sys.stderr)
        return 2
    op, limit = get(m, "operator"), get(m, "threshold")
    passed = COMPARISONS[op](Decimal(value), Decimal(limit))
    print(spec, metric, condition, value, op, limit, unit, "合格" if passed else "不合格")
    return 0 if passed else 1


def collect_errors(root, *, check_index=True):
    items, errors = load(root)
    repo = find_repo_root(root)
    definitions = {}
    for orphan in orphans(items, live_links(items)):
        errors.append(f"{orphan}: 孤立（有効な目的から到達できない）")
    if check_index:
        index = root / "index.md"
        if not index.exists():
            errors.append(f"{index}: バンドルのルートに index.md が必要")
        else:
            meta, _, _ = parse(index)
            if not meta or meta.get("okf_version") != f'"{OKF_VERSION}"':
                errors.append(f'{index}: frontmatter に okf_version: "{OKF_VERSION}" が必要')
    for id_, m in items.items():
        p, prefix = m["_path"], m["_prefix"]
        _, typ, req_key, target = KINDS[prefix]
        err = lambda msg: errors.append(f"{p}: {msg}")
        # --- OKF
        if m.get("type") != typ:
            err(f"type は {typ!r} にする（実際: {m.get('type')!r}）")
        if not m.get("title"):
            err("title が空")
        if "id" in m:
            err("id は frontmatter に書かない（ID はファイル名から決まる）")
        for k, v in m.items():
            if not k.startswith("_") and not KEY_RE.fullmatch(k):
                err(f"キー {k!r} は英数字・`_`・`-` だけにする（画面に表示するため、HTML として解釈される文字を含められない）")
            if not k.startswith("_") and isinstance(v, str) and (": " in v or " #" in v):
                err(f"{k}: 値に ': ' や ' #' を含めない（YAML として解釈が変わる）")
        # --- 値の型（リストにする項目と、1 つの値にする項目。型が違うと後の検査が成り立たないため、報告して次の記録へ）
        type_errors = 0
        for k, v in m.items():
            if k.startswith("_"):
                continue
            is_list_key = k.startswith(P) and k[len(P):] in LIST_KEYS
            if is_list_key and not isinstance(v, list):
                err(f"{k} は [A, B] 形式のリスト")
                type_errors += 1
            elif not is_list_key and isinstance(v, list):
                err(f"{k} は 1 つの値（リストにしない）")
                type_errors += 1
        if type_errors:
            continue
        for error in criteria_errors(m):
            err(error)
        # --- ID
        mm = ID_RE.match(id_)
        if not mm or mm.group(1) != prefix:
            err(f"ファイル名 {id_}.md は {prefix}-NNN.md の形式にする")
        # --- 独自キー
        for key in required_keys(prefix):
            if not get(m, key):
                err(f"必須項目 {P}{key} が空")
        st = get(m, "status")
        allowed = STATUS_BY_KIND.get(prefix, STATUS)
        if st and st not in allowed:
            err(f"{P}status {st!r} は {sorted(allowed)} のいずれか")
        if st in OKF_STATUS and m.get("status") != OKF_STATUS[st]:
            err(f"status は {OKF_STATUS[st]!r} にする（{P}status が {st!r} のため）")
        if P + "domain" in m and not get(m, "domain"):
            err("x-rm-domain は空にせず、未分類ならキーを省略する")
        pri = get(m, "priority")
        if pri and pri not in PRIORITY:
            err(f"{P}priority {pri!r} は {sorted(PRIORITY)} のいずれか")
        created = get(m, "created")
        if created and not DATE_RE.match(created):
            err(f"{P}created は YYYY-MM-DD")
        ver = get(m, "version")
        if ver and not ver.isdecimal():
            err(f"{P}version は整数")
        if prefix == "CHG":
            if get(m, "level") and get(m, "level") not in CHANGE_LEVEL:
                err(f"{P}level は {sorted(CHANGE_LEVEL)} のいずれか")
            if get(m, "reason") and get(m, "reason") not in CHANGE_REASON:
                err(f"{P}reason は {sorted(CHANGE_REASON)} のいずれか")
        if any(key.startswith(P + "audit-") for key in m):
            fields = ("hash", "versions", "time", "commit", "result", "evidence")
            if (prefix not in CHECKS or not all(get(m, "audit-" + k) for k in fields)
                    or get(m, "audit-result") not in ("合格", "不合格")
                    or not re.fullmatch(r"[0-9a-f]{64}", get(m, "audit-hash") or "")):
                err("検証記録の対象・証跡・判定またはハッシュが不正")
        for key in m:
            if key.startswith(P+"exempt-") and not exemption(m, key[len(P+"exempt-"):].upper()):
                err(f"{key}: 対応する検証工程の 理由 | 承認者 | YYYY-MM-DD | 版 が必要")
            if key.startswith(P+"impact-") and (prefix != "CHG" or key[len(P+"impact-"):] not in items or m[key] not in DECISIONS):
                err(f"{key}: 変更の影響判定が不正")
        # --- リンク
        allowed = allowed_link_keys(prefix)
        for key in LINK_LABELS:
            refs = link_values(m, key)
            if refs and key not in allowed:
                err(f"{P}{key} は {prefix}- のリンクには使えない")
                continue
            for ref in refs:
                base, separator, anchor = ref.partition("#")
                if base not in items:
                    err(f"{P}{key} の参照先 {ref} が存在しない")
                    continue
                if separator and key != "sources":
                    err(f"{P}{key} にアンカー（#番号）は付けられない。要望の項目を指す {P}sources だけで使える（{ref}）")
                    continue
                if key == req_key and items[base]["_prefix"] != target:
                    err(f"{P}{key} は {target}- を参照する（{ref}）")
                if key == "related" and items[base]["_prefix"] != prefix:
                    err(f"{P}related は同じ種別（{prefix}-）の項目だけを指す。段をまたぐ関係は、前後の段への必須リンクで表す（{ref}）")
                if key == "sources" and items[base]["_prefix"] != "WISH":
                    err(f"{P}sources は WISH- を参照する（{ref}）")
                if separator and anchor not in items[base]["_numbers"]:
                    err(f"{ref}: {base} に番号付き項目 {anchor}. がない")
        if req_key and get(m, "status") != "取り下げ" and not get(m, req_key):
            err(f"{P}{req_key} が 1 件以上必要")
        # --- コードの参照（実在するファイルと、その中のシンボル）
        if prefix in ("CODE", "UT", "IT") and repo and get(m, "path"):
            path = get(m, "path")
            target_file = repo / path
            if not target_file.is_file():
                err(f"{P}path {path} が存在しない")
            else:
                src = target_file.read_text(encoding="utf-8")
                symbols = src
                if target_file.suffix == ".py":
                    try:
                        if target_file not in definitions:
                            definitions[target_file] = definition_names(src)
                        symbols = definitions[target_file]
                    except SyntaxError as exc:
                        err(f"{path} Python 構文エラー（{exc.lineno} 行）")
                        continue
                for sym in link_values(m, "symbols"):
                    if sym not in symbols:
                        err(f"{P}symbols の {sym!r} が {path} に見つからない")
        # --- 本文の関連リンク（OKF のグラフの辺）
        _, _, body = parse(p)
        _, current = split_body(body)
        if current != expected_block(m, items):
            err("本文の「関連」リンクが frontmatter と一致しない（python3 scripts/trace.py sync で更新）")
    # 整理済の要望記録は、少なくとも 1 件の要求から参照されていること
    cited = {r.partition("#")[0] for m in items.values() if m["_prefix"] == "REQ" for r in link_values(m, "sources")}
    for id_, m in items.items():
        if m["_prefix"] == "WISH" and get(m, "status") == "整理済" and id_ not in cited:
            errors.append(f"{m['_path']}: 整理済だが、どの要求の {P}sources からも参照されていない")
    return errors


def check(root):
    errors = collect_errors(root)
    for e in errors:
        print(e, file=sys.stderr)
    print(f"{len(load(root)[0])} 件を検査、エラー {len(errors)} 件")
    return 1 if errors else 0


AMBIGUOUS = re.compile(r"(?<!不)適切[にな]|迅速[にな]|速やか[にな]|容易[にな]|簡単[にな]|高速[にな]|必要に応じて?|できるだけ|なるべく")
LINT_TARGETS = {"REQ": ("AT", "RM001", "要求文"), "SPEC": ("ST", "RM002", "要件文")}


def prose_lines(body, heading):
    """標準見出しがなければ自由記述を対象にする。Markdown の例示は除く。"""
    section = None
    fence = None
    lines = []
    found = False
    for n, line in enumerate(body.splitlines()):
        if fence:
            if re.fullmatch(r" {0,3}" + fence + r"\s*", line):
                fence = None
            continue
        mark = re.match(r" {0,3}(```+|~~~+)", line)
        if mark:
            token = mark[1]
            fence = token[0] + "{" + str(len(token)) + ",}"
            continue
        if line.lstrip().startswith(">") or line.startswith(("    ", "\t")):
            continue
        title = re.match(r"^ {0,3}#{1,2}\s+(.+)$", line)
        if title:
            section = title[1].strip()
            found |= section == heading
            continue
        text = re.sub(r"(`+).*?\1|!?\[[^\]]*\]\([^)]*\)|https?://\S+", " ", line)
        lines.append((section, n, text))
    for section, n, text in lines:
        if not found or section == heading:
            yield n, text


def lint_findings(items, root):
    links = live_links(items)
    gaps = coverage_gaps(items, links)["gaps"]
    for i in sorted(links):
        m = items[i]
        if m["_prefix"] not in LINT_TARGETS:
            continue
        child, rule, heading = LINT_TARGETS[m["_prefix"]]
        path = m["_path"]
        base = {"id": i, "path": path.relative_to(root).as_posix()}
        if get(m, "priority") == "Must" and child in gaps.get(i, []):
            yield dict(base, severity="error", rule=rule, line=1,
                       message=f"Must の{KINDS[m['_prefix']][1]}に有効な{KINDS[child][1]}（{child}）がありません")
        _, head, _ = parse(path)
        for n, line in prose_lines(m["_body"], heading):
            words = list(dict.fromkeys(AMBIGUOUS.findall(line)))
            if words:
                yield dict(base, severity="warning", rule="RM003", line=head.count("\n") + n + 1,
                           message=f"「{'、'.join(words)}」の判断基準が明確か確認してください")


def lint(root, as_json):
    errors = collect_errors(root)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 2
    findings = list(lint_findings(load(root)[0], root))
    count = sum(f["severity"] == "error" for f in findings)
    if as_json:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
    else:
        for f in findings:
            if os.environ.get("GITHUB_ACTIONS") == "true":
                file = os.path.relpath(root / f["path"]).replace("%", "%25").replace(",", "%2C").replace(":", "%3A")
                file = file.replace("\r", "%0D").replace("\n", "%0A")
                print("::{severity} file={file},line={line},title={rule} {id}::{message}".format(file=file, **f))
            else:
                print("{path}:{line} {severity} {rule} {id} {message}".format(**f))
        print(f"エラー {count} 件、警告 {len(findings) - count} 件")
    return int(count > 0)


def sync(root):
    items, errors = load(root)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    changed = 0
    for m in items.values():
        p = m["_path"]
        _, head, body = parse(p)
        text, current = split_body(body)
        block = expected_block(m, items)
        if block == current:
            continue
        new_body = text + ("\n\n" + block if block else "") + "\n"
        p.write_text(head + new_body, encoding="utf-8")
        changed += 1
    print(f"{changed} 件を更新")
    return 0


def _children(items):
    """親 ID → 子 ID のリスト（必須リンクのキーによる）。"""
    children = {}
    for id_, m in items.items():
        _, _, key, _ = KINDS[m["_prefix"]]
        for parent in link_values(m, key) if key else []:
            children.setdefault(parent, []).append(id_)
    return children


def _kids_fn(items):
    children = _children(items)
    return lambda i, prefix: sorted(c for c in children.get(i, []) if items[c]["_prefix"] == prefix)


def _union(ids, kids, prefix):
    return sorted({c for i in ids for c in kids(i, prefix)})


def _live(items, ids):
    """取り下げた項目を除く。トレース表・実装状況・V 字の充足の集計は、取り下げを除いて数える。"""
    return [i for i in ids if get(items[i], "status") != "取り下げ"]


def trace_rows(items):
    """目的 → 要求 → 要件の行を返す。各行に、要件に連なる V 字の各段の項目一覧を持たせる（取り下げた項目は除く）。"""
    kids0 = _kids_fn(items)
    kids = lambda i, prefix: _live(items, kids0(i, prefix))
    rows = []
    for g in _live(items, sorted(i for i, m in items.items() if m["_prefix"] == "GOAL")):
        for r in kids(g, "REQ") or [None]:
            for s in (kids(r, "SPEC") if r else []) or [None]:
                bd = kids(s, "BD") if s else []
                dd = _union(bd, kids, "DD")
                code = _union(dd, kids, "CODE")
                rows.append({"g": g, "r": r, "s": s, "bd": bd, "dd": dd, "code": code,
                             "cr": _union(code, kids, "CR"), "ut": _union(dd, kids, "UT"),
                             "it": _union(bd, kids, "IT"), "st": kids(s, "ST") if s else [],
                             "at": kids(r, "AT") if r else []})
    return rows


def _roll(states):
    """実装状況の集約: すべて実装済 → 実装済、すべて未実装（または空）→ 未実装、それ以外 → 一部。"""
    if not states or all(s == "未実装" for s in states):
        return "未実装"
    if all(s == "実装済" for s in states):
        return "実装済"
    return "一部"


def progress(items):
    """要件ごとの実装状況と検証状況（レビュー・単体・結合・システム）、要求ごとの集計と受入テストの状況を返す。"""
    kids = _kids_fn(items)
    live = lambda ids: _live(items, ids)

    report = audit(items)

    def verif(targets, child):
        """targets の各項目に対する child 種別の確認の状況。検証済 / 未検証 / なし。"""
        per = [live(kids(t, child)) for t in targets if child not in report["excluded"].get(t, {})]
        if targets and not per:
            return "対象外"
        if any(report["checks"][x]["state"] in ("再検証必要", "不合格") for ps in per for x in ps):
            return "未検証"
        if not any(per):
            return "なし"
        if all(per) and all(get(items[x], "status") == "検証済" for ps in per for x in ps):
            return "検証済"
        return "未検証"

    specs = {}
    for s, m in items.items():
        if m["_prefix"] != "SPEC" or get(m, "status") == "取り下げ":
            continue
        bd = live(kids(s, "BD"))
        dd_of = {b: live(kids(b, "DD")) for b in bd}
        dd = sorted({d for ds in dd_of.values() for d in ds})
        dd_state = {d: _roll([get(items[c], "status") for c in live(kids(d, "CODE"))]) for d in dd}
        bd_state = {b: _roll([dd_state[d] for d in dd_of[b]]) for b in bd}
        code = sorted({c for d in dd for c in live(kids(d, "CODE"))})
        specs[s] = {
            "impl": _roll(list(bd_state.values())),
            "bd": bd, "bd_state": bd_state, "dd": dd, "dd_state": dd_state, "code": code,
            "verif": {"cr": verif(code, "CR"), "ut": verif(dd, "UT"), "it": verif(bd, "IT"), "st": verif([s], "ST")},
        }
    reqs = {}
    for r, m in items.items():
        if m["_prefix"] != "REQ" or get(m, "status") == "取り下げ":
            continue
        ss = [s for s in kids(r, "SPEC") if s in specs]
        reqs[r] = {"specs": ss,
                   "impl": {k: sum(1 for s in ss if specs[s]["impl"] == k) for k in ("実装済", "一部", "未実装")},
                   "st": {k: sum(1 for s in ss if specs[s]["verif"]["st"] == k) for k in ("検証済", "未検証", "なし")},
                   "at": verif([r], "AT")}
    return {"specs": specs, "reqs": reqs, "audit": report}


def vmodel(items):
    """V 字の各段の件数と、前後の段への対応の充足（親のうち、子を 1 件以上持つ数）を返す。"""
    kids = _kids_fn(items)
    live = lambda p: [i for i, m in items.items() if m["_prefix"] == p and get(m, "status") != "取り下げ"]
    levels = [{"prefix": p, "label": KINDS[p][1], "count": len(live(p))}
              for p in ("REQ", "SPEC", "BD", "DD", "CODE", "CR", "UT", "IT", "ST", "AT")]
    pairs = []
    for child, parent in V_PAIRS:
        parents = [i for i in live(parent) if not is_excluded(items[i], child) or _live(items, kids(i, child))]
        pairs.append({"child": child, "parent": parent, "total": len(parents),
                      "covered": sum(1 for i in parents if any(get(items[c], "status") != "取り下げ" for c in kids(i, child)))})
    return {"levels": levels, "pairs": pairs}


def body_revision(body):
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def viewer_data(root, editable=False):
    """ビューアに渡すデータ（項目・辺・トレース行・状態の選択肢）を返す。"""
    items, errors = load(root)
    if errors:
        raise ValueError("\n".join(errors))
    data_items, edges = [], []
    for id_, m in sorted(items.items()):
        _, _, body = parse(m["_path"])
        text, _ = split_body(body)
        fields = {k[len(P):]: v for k, v in m.items() if k.startswith(P)}
        data_items.append({
            "id": id_, "prefix": m["_prefix"], "type": m.get("type", ""), "title": m.get("title", ""),
            "status": fields.get("status", ""), "fields": fields,
            "body": text, "path": os.path.relpath(m["_path"], root),
        })
        if editable:
            data_items[-1]["record_revision"] = body_revision(m["_path"].read_text(encoding="utf-8"))
            data_items[-1]["body_revision"] = body_revision(text)
        _, _, key, _ = KINDS[m["_prefix"]]
        for k in ([key] if key else []) + (["sources"] if m["_prefix"] == "REQ" else []):
            for ref in link_values(m, k):
                edges.append({"s": ref.partition("#")[0], "t": id_, "kind": "trace", "ref": ref})
        aux = "affects" if m["_prefix"] == "CHG" else "related"
        for ref in link_values(m, aux):
            edges.append({"s": id_, "t": ref.partition("#")[0], "kind": aux})
    rows = [{"wishes": link_values(items[r["r"]], "sources") if r["r"] else [], **r} for r in trace_rows(items)]
    statuses = {p: STATUS_ORDER_BY_KIND.get(p, STATUS_ORDER) for p in KINDS}
    return {"items": data_items, "edges": edges, "rows": rows, "statuses": statuses,
            "progress": progress(items), "vmodel": vmodel(items)}


MAIN_SCRIPT_RE = re.compile(r"<script>(.*?)</script>", re.S)  # 属性のない script（データ用の script は id と type を持つ）
LIB_SCRIPT_RE = re.compile(r'<script id="mermaid-lib">(.*?)</script>', re.S)
MERMAID_JS = Path(__file__).resolve().parent.parent / "vendor" / "mermaid" / "mermaid.min.js"
FENCE_MERMAID = "```mermaid"


def csp_for(*scripts):
    """ビューアの Content-Security-Policy。実行できるスクリプトを、このページのスクリプト（ハッシュで指定）だけに限る。"""
    import base64
    sources = " ".join("'sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode("ascii") + "'" for s in scripts)
    return (f"default-src 'none'; script-src {sources}; style-src 'unsafe-inline'; connect-src 'self'; "
            "base-uri 'none'; form-action 'none'")


def html_csp(html):
    """生成した HTML に含まれるスクリプト（本体と、あれば同梱ライブラリ）を、ハッシュで許可する CSP を返す。"""
    scripts = [MAIN_SCRIPT_RE.search(html).group(1)]
    lib = LIB_SCRIPT_RE.search(html)
    if lib:
        scripts.append(lib.group(1))
    return csp_for(*scripts)


def render_html(root, editable, evidence=None):
    """ビューアの HTML を作る。本文に Mermaid の図があるとき（編集モードでは常に）、描画ライブラリを同梱する。"""
    import json
    data = viewer_data(root, editable=editable)
    if evidence:
        data["evidence"] = evidence
    template = (Path(__file__).resolve().parent / "viewer_template.html").read_text(encoding="utf-8")
    template = template.replace("__EDITABLE__", "true" if editable else "false")
    lib = ""
    if editable or any(FENCE_MERMAID in (i.get("body") or "") for i in data["items"]):
        lib_text = MERMAID_JS.read_text(encoding="utf-8")
        if "</script" in lib_text.lower():
            raise ValueError("同梱ライブラリに `</script` が含まれており、HTML に埋め込めない")
        lib = f'<script id="mermaid-lib">{lib_text}</script>\n'
    scripts = [MAIN_SCRIPT_RE.search(template).group(1)] + ([lib_text] if lib else [])
    csp = csp_for(*scripts)
    # `<` をすべてエスケープする（`</script>` だけでなく `<!--` も script の中で特別に扱われるため）。
    # 置換は 1 回の走査で行う。置換後の値（記録の内容やライブラリ）の中に、別の置換記号と同じ文字列があっても、再び置換されない
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    values = {"__CSP__": csp, "__MERMAID__": lib, "__DATA__": payload}
    return re.sub("__CSP__|__MERMAID__|__DATA__", lambda m: values[m.group(0)], template)


def warn_if_inconsistent(root):
    """検証（check）でエラーになる記録があるまま出力・起動するときに、警告を出す（出力は止めない）。"""
    n = len(collect_errors(root))
    if n:
        print(f"警告: 検証エラーが {n} 件あります（python3 scripts/trace.py check で確認）。不整合のある記録を含んだまま出力します。", file=sys.stderr)


def build(root, out, allow_errors=False, evidence=None):
    """自己完結の HTML ビューア（読み取り専用）を out に書き出す。

    共有用の出力なので、検証（check）でエラーになる記録があるときは書き出さずに止まる。
    allow_errors=True のときは、警告だけを出して書き出す（作業中の確認用）。
    """
    errors = collect_errors(root)
    if errors and not allow_errors:
        print("\n".join(errors), file=sys.stderr)
        print(f"検証エラーが {len(errors)} 件あるため、書き出しを中止した（作業中の確認なら --allow-errors）", file=sys.stderr)
        return 1
    try:
        html = render_html(root, False, evidence)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 1
    warn_if_inconsistent(root)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"{out} を生成")
    return 0


SAVE_LOCK = threading.Lock()


def _write_atomic(path, text):
    """同じディレクトリの一時ファイルに書いてから置き換える（書き込みの途中でファイルが壊れた状態にならない）。"""
    fd, tmp = tempfile.mkstemp(prefix="." + path.name + ".", suffix=".tmp", dir=path.parent)   # 名前は毎回変える（衝突させない）
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        try:
            os.chmod(tmp, path.stat().st_mode & 0o7777)     # 元のファイルの権限を引き継ぐ
        except OSError:
            pass
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)                                  # 失敗したら一時ファイルを残さない
        except OSError:
            pass
        raise


def set_frontmatter_value(head, key, value):
    """parse_text と同じ空白の扱いで、最後に定義された値を書き換える。"""
    lines = head.splitlines(keepends=True)
    for index in range(len(lines) - 2, 0, -1):
        name, separator, old_value = lines[index].removesuffix("\n").partition(":")
        if separator and name.strip() == key:
            content = old_value.lstrip()
            leading = old_value[:len(old_value) - len(content)] or " "
            trailing = content[len(content.rstrip()):]
            lines[index] = f"{name}:{leading}{value}{trailing}\n"
            break
    else:
        lines.insert(-1, f"{key}: {value}\n")
    return "".join(lines)


def audit_update(root, items, id_, action):
    """保存できる診断項目を限定し、画面を開いた後の対象変更も検出する。"""
    if not isinstance(action, dict) or not all(isinstance(v, str) for v in action.values()):
        raise ValueError("診断の入力形式が不正")
    report = audit(items)
    kind, target = action.get("kind"), action.get("target")
    value = action.get("value", "").strip()
    if kind == "impact" and target in report["impact"].get(id_, {}) and value in DECISIONS:
        return {"impact-" + target: value}, None
    now = datetime.datetime.now().astimezone()
    if kind == "exclude" and target in CHECKS:
        key = "exempt-" + target.lower()
        if target in report["excluded"].get(id_, {}):
            return {key: None}, None
        if target in report["gaps"].get(id_, []):
            approver = action.get("approver", "").strip()
            if not value or not approver or "|" in value + approver:
                raise ValueError("理由と承認者が必要（縦線は使用不可）")
            return {key: f"{value} | {approver} | {now.date()} | {get(items[id_], 'version')}"}, None
    if kind == "verify" and id_ in report["checks"] and value in ("合格", "不合格"):
        check = report["checks"][id_]
        if action.get("hash") != check["hash"]:
            raise ValueError("検証対象が変更されたため再読み込みが必要")
        evidence = action.get("evidence", "").strip()
        if not evidence:
            raise ValueError("検証の証跡が必要")
        repo = find_repo_root(root)
        commit = "不明"
        if repo:
            try:
                commit = subprocess.check_output(["git", "rev-parse", "--verify", "HEAD"], cwd=repo,
                                                 stderr=subprocess.DEVNULL, timeout=5, text=True).strip()
            except (OSError, subprocess.SubprocessError):
                pass
        return {"audit-hash": check["hash"], "audit-versions": check["versions"],
                "audit-commit": commit, "audit-time": now.isoformat(timespec="seconds"),
                "audit-result": value, "audit-evidence": evidence}, "検証済" if value == "合格" else "実装中"
    raise ValueError("診断の対象または判定が不正")


def save_item(root, id_, status=None, body=None, *, expected_revision=None, action=None):
    """状態・本文・診断記録を更新する。新たな不整合が生じる場合は元に戻す。(ok, errors) を返す。

    保存は 1 件ずつ直列に処理する。読んでから書くまでの間にファイルが別の手段で変更されたときは、
    他者の変更を消さないよう、保存せずに競合として報告する。
    """
    with SAVE_LOCK:
        return _save_item(root, id_, status, body, expected_revision, action)


def _save_item(root, id_, status, body, expected_revision, action):
    items, load_errors = load(root)
    if load_errors:
        return False, load_errors
    if id_ not in items:
        return False, [f"{id_} は存在しない"]
    m = items[id_]
    p, prefix = m["_path"], m["_prefix"]
    if action is None and status is None and body is None:
        return False, ["変更する内容がない"]
    if status is not None and status not in STATUS_BY_KIND.get(prefix, STATUS):
        return False, [f"状態 {status!r} はこの種別では使えない"]
    if body is not None and ("trace:begin" in body or "trace:end" in body):
        return False, ["本文に自動生成ブロックの目印（trace:begin / trace:end）は書けない"]
    old_text = p.read_text(encoding="utf-8")
    meta, head, old_body = parse_text(old_text)
    if meta is None:
        return False, [f"{id_}: frontmatter を読めない"]
    text, block = split_body(old_body)
    if expected_revision is not None and expected_revision != body_revision(text):
        return False, [f"{id_} の本文は画面を開いた後に変更された。入力内容を控え、画面を再読み込みしてから変更を反映する"]
    if action is not None:
        if status is not None or body is not None or not isinstance(action, dict) or action.get("revision") != body_revision(old_text):
            return False, ["診断の保存には最新の記録が必要。再読み込みしてください"]
        try:
            updates, status = audit_update(root, items, id_, action)
        except ValueError as exc:
            return False, [str(exc)]
        for key, value in updates.items():
            if value is None:
                head = re.sub(rf"(?m)^[ \t]*{re.escape(P+key)}[ \t]*:.*\n", "", head)
            elif len(value.splitlines()) != 1 or value != value.strip() or value.startswith(("[", "#")) or ": " in value or " #" in value:
                return False, ["診断項目は改行や YAML の特殊記号を含まない文字列にしてください"]
            else:
                head = set_frontmatter_value(head, P + key, value)
    baseline = set(collect_errors(root))
    if status is not None:
        head = set_frontmatter_value(head, P + "status", status)
        head = set_frontmatter_value(head, "status", OKF_STATUS[status])
    new_body = old_body
    if body is not None:
        if body.strip() != text.strip():
            cur = get(meta, "version")
            ver = (int(cur) if isinstance(cur, str) and cur.isdecimal() else 0) + 1
            head = set_frontmatter_value(head, P + "version", ver)
            new_body = "\n" + body.strip() + ("\n\n" + block if block else "") + "\n"
    new_text = head + new_body
    if new_text == old_text:
        return True, []
    if p.read_text(encoding="utf-8") != old_text:
        return False, [f"{id_} が、読み込んだあとに別の手段で変更された。画面を読み込み直してからやり直す"]
    _write_atomic(p, new_text)
    try:
        new_errors = [e for e in collect_errors(root) if e not in baseline]
    except Exception as e:  # 検証が落ちた場合も、書き込んだ内容を残さない
        new_errors = [f"保存後の検証に失敗した: {type(e).__name__}: {e}"]
    if new_errors:
        if p.read_text(encoding="utf-8") == new_text:
            _write_atomic(p, old_text)
        else:
            new_errors.append(f"{id_} が保存の途中で別の手段で変更されたため、元に戻さずに残した。内容を確認する")
        return False, new_errors
    return True, []


def make_server(root, port):
    """編集機能つきビューアのサーバを作る（127.0.0.1 のみ。port=0 なら空きポート）。"""
    import json
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    allowed_hosts = set()

    class Handler(BaseHTTPRequestHandler):
        timeout = 10  # 読み取りが止まったままのリクエストで、スレッドを占有し続けない

        def _send(self, code, body, ctype, csp=None):
            data = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")  # 他のサイトの iframe に入れて、画面の操作を誘導されないようにする
            self.send_header("Referrer-Policy", "no-referrer")
            if csp:
                self.send_header("Content-Security-Policy", csp + "; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(data)

        def _host_ok(self):
            return self.headers.get("Host") in allowed_hosts

        def do_GET(self):
            if not self._host_ok():
                return self._send(403, "forbidden", "text/plain; charset=utf-8")
            if self.path.split("?")[0] not in ("/", "/index.html"):
                return self._send(404, "not found", "text/plain; charset=utf-8")
            try:
                html = render_html(root, True)
                self._send(200, html, "text/html; charset=utf-8", html_csp(html))
            except ValueError as e:
                self._send(500, "記録に不整合があります。check で確認してください。\n\n" + str(e), "text/plain; charset=utf-8")
            except Exception as e:   # 同梱ライブラリが読めないなど。接続を切らずに、理由を返す
                self._send(500, f"ビューアを生成できませんでした（{type(e).__name__}: {e}）", "text/plain; charset=utf-8")

        def do_POST(self):
            origin = self.headers.get("Origin")
            if not self._host_ok() or (origin and origin.split("//", 1)[-1] not in allowed_hosts):
                return self._send(403, "forbidden", "text/plain; charset=utf-8")
            if self.path != "/api/save":
                return self._send(404, "not found", "text/plain; charset=utf-8")
            try:
                if not (self.headers.get("Content-Type") or "").lower().startswith("application/json"):
                    raise ValueError("Content-Type は application/json にする")
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 <= length <= 1_000_000:
                    raise ValueError("本文の大きさは 0〜1,000,000 バイトにする")
                req = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(req, dict):
                    raise ValueError("JSON のオブジェクトが必要")
                id_, status, body = req.get("id"), req.get("status"), req.get("body")
                if not isinstance(id_, str) or any(v is not None and not isinstance(v, str) for v in (status, body)):
                    raise ValueError("id は文字列、status と body は文字列または省略にする")
                revision = req.get("body_revision")
                if body is not None and (not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{64}", revision)):
                    raise ValueError("本文を保存するには画面で取得した body_revision が必要")
                ok, errs = save_item(root, id_, status, body, expected_revision=revision if body is not None else None, action=req.get("action"))
                code = 200 if ok else 400
                res = {"ok": ok, "errors": [e.replace(str(root) + os.sep, "") for e in errs]}
                if ok:
                    res["data"] = viewer_data(root, editable=True)
            except (ValueError, TypeError, KeyError, AttributeError, TimeoutError) as e:
                code, res = 400, {"ok": False, "errors": [f"リクエストが不正: {e}"]}
            except Exception as e:   # 書き込み権限・ディスク・想定外の不具合でも、応答なしで接続を切らずに理由を返す
                code, res = 500, {"ok": False, "errors": [f"サーバ内部のエラー（{type(e).__name__}: {e}）。保存が完了していた可能性があるので、画面を再読み込みして確認してください"]}
            self._send(code, json.dumps(res, ensure_ascii=False), "application/json; charset=utf-8")

        def log_message(self, fmt, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    actual = server.server_address[1]
    allowed_hosts.update({f"127.0.0.1:{actual}", f"localhost:{actual}"})
    return server


def serve(root, port):
    """編集機能つきのビューアをローカルで提供する（127.0.0.1 のみ）。"""
    warn_if_inconsistent(root)
    server = make_server(root, port)
    print(f"編集モードで起動: http://127.0.0.1:{server.server_address[1]}/  （終了: Ctrl+C）")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n終了")
    return 0


LEVEL_COLS = [("bd", "基本設計"), ("dd", "詳細設計"), ("code", "コード"), ("cr", "コードレビュー"),
              ("ut", "単体テスト"), ("it", "結合テスト"), ("st", "システムテスト"), ("at", "受入テスト")]


def matrix(root):
    items, errors = load(root)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    title = lambda i: f"{i} {items[i].get('title', '')}" if i else "**未対応**"
    many = lambda ids: "<br>".join(title(i) for i in ids) if ids else "**未対応**"
    print("| 要望 | 目的 | 要求 | 要件 | " + " | ".join(l for _, l in LEVEL_COLS) + " |")
    print("|" + "------|" * (4 + len(LEVEL_COLS)))
    for row in trace_rows(items):
        wishes = ", ".join(link_values(items[row["r"]], "sources")) if row["r"] else ""
        print(f"| {wishes or '-'} | {title(row['g'])} | {title(row['r'])} | {title(row['s'])} | "
              + " | ".join(many(row[k]) for k, _ in LEVEL_COLS) + " |")
    return 0


def evidence_source(repo):
    """HEAD に加えて、未追跡を含む Git 管理対象候補の内容を照合する。"""
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo)

    commit = git("rev-parse", "--verify", "HEAD").decode().strip()
    digest = hashlib.sha256()
    names = git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
    for name in sorted(set(names.split(b"\0")) - {b""}):
        path = repo / os.fsdecode(name)
        if path.is_symlink():
            value = b"link:" + os.fsencode(os.readlink(path))
        elif path.is_file():
            value = b"file:" + hashlib.sha256(path.read_bytes()).digest()
        else:
            value = b"absent"
        digest.update(name + b"\0" + hashlib.sha256(value).digest())
    return {"commit": commit, "dirty": bool(git("status", "--porcelain", "--untracked-files=normal")),
            "tree": digest.hexdigest()}


def evidence_digest(run):
    payload = {k: v for k, v in run.items() if k != "digest"}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def read_evidence(path, root):
    try:
        run = json.loads(path.read_text(encoding="utf-8"))
        if (run["version"] != 1 or run["complete"] is not True or run["digest"] != evidence_digest(run)
                or not run["tests"] or run["suite"] not in ("合格", "不合格", "未完了")):
            raise ValueError("証跡が未完了、破損、または未対応の形式です")
        source = run["source"]
        current = source == evidence_source(PROJECT)
        checks = audit(load(root)[0])["checks"]
        rows = {}
        for key, check in checks.items():
            if not key.startswith(("UT-", "IT-")):
                continue
            row = run["records"].get(key)
            state = "未実施"
            if row:
                state = row["result"]
                if state not in ("合格", "未実施", "不合格") or (state == "合格" and not row["tests"]):
                    raise ValueError("証跡の判定が不正です")
                if state != "未実施" and (not current or row["hash"] != check["hash"]):
                    state = "再検証必要"
            rows[key] = {"state": state, "count": len(row["tests"]) if row else 0,
                         "previous": row["result"] if row else "未実施"}
        return {"commit": source["commit"], "dirty": source["dirty"], "finished": run["finished"],
                "suite": run["suite"] if current else "再検証必要", "records": rows}
    except (OSError, TypeError, AttributeError, KeyError, ValueError, subprocess.CalledProcessError) as exc:
        raise ValueError(f"自動検証証跡を読み込めません: {exc}") from exc


def show_progress(root, evidence=None):
    items, errors = load(root)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    pr = progress(items)
    if evidence:
        dirty = " + 未コミット変更" if evidence["dirty"] else ""
        print(f"## 自動検証 {evidence['suite']} · {evidence['commit'][:12]}{dirty} · {evidence['finished']}")
        print("\n| ID | 現在の判定 | 実行時の結果 | 対応テスト数 |\n|---|---|---|---:|")
        for key, row in evidence["records"].items():
            print(f"| {key} | {row['state']} | {row['previous']} | {row['count']} |")
        print("\n## 管理記録の状態（自動判定とは別に集計）\n")
    print("| 要求 | 要件 | 基本設計 | 実装 | レビュー | 単体 | 結合 | システム | 受入（要求） |")
    print("|------|------|----------|------|----------|------|------|----------|------|")
    for r, info in pr["reqs"].items():
        for s in info["specs"] or [None]:
            if s is None:
                print(f"| {r} {items[r].get('title', '')} | **要件なし** | - | - | - | - | - | - | {info['at']} |")
                continue
            sp, v = pr["specs"][s], pr["specs"][s]["verif"]
            print(f"| {r} {items[r].get('title', '')} | {s} {items[s].get('title', '')} | {', '.join(sp['bd']) or '**なし**'} | {sp['impl']} | "
                  f"{v['cr']} | {v['ut']} | {v['it']} | {v['st']} | {info['at']} |")
    n = lambda k: sum(1 for s in pr["specs"].values() if s["impl"] == k)
    print(f"\n要件 {len(pr['specs'])} 件: 実装済 {n('実装済')} / 一部 {n('一部')} / 未実装 {n('未実装')}")
    vm = vmodel(items)
    print("\nV 字の各段の件数: " + " / ".join(f"{l['label']} {l['count']}" for l in vm["levels"]))
    print("前後の段への対応（親のうち、子を持つ数）:")
    for p in vm["pairs"]:
        print(f"  {KINDS[p['parent']][1]} → {KINDS[p['child']][1]}: {p['covered']} / {p['total']}")
    return 0


def review_markdown(data):
    """目的、要求、要件と確認方法を ID ごとに一度だけ掲載する。"""
    adjacent = {}
    for edge in data["edges"]:
        if edge["kind"] == "trace":
            adjacent.setdefault(edge["s"], []).append(edge["t"])
    lines = ["# 要求・要件レビュー資料", "", "自動生成。修正は各 ID の元記録に反映してください。"]
    for prefix in ("GOAL", "REQ", "SPEC", "AT", "ST"):
        records = [m for m in data["items"] if m["prefix"] == prefix]
        if not records:
            continue
        lines.extend(["", "## " + KINDS[prefix][1]])
        for m in records:
            fields = m["fields"]
            lines.extend(["", f"### {m['id']} {m['title']}", "", f"- 状態　{m['status']}"])
            for key, label in (("priority", "優先度"), ("rationale", "根拠"), ("verification", "検証方法")):
                if fields.get(key):
                    lines.append(f"- {label}　{fields[key]}")
            for key, label in CRITERIA.get(prefix, {}).items():
                if fields.get(key):
                    lines.append(f"- {label}　{fields[key]}")
            for key in ("sources", KINDS[prefix][2]):
                if key and fields.get(key):
                    lines.append(f"- {LINK_LABELS[key]}　" + "、".join(fields[key]))
            for child in {"REQ": ("SPEC", "AT"), "SPEC": ("ST",)}.get(prefix, ()):
                ids = [x for x in adjacent.get(m["id"], []) if x.startswith(child + "-")]
                lines.append(f"- {KINDS[child][1]}　" + ("、".join(ids) or "記録なし"))
            lines.append("")
            fenced = False
            for line in m["body"].strip().splitlines():
                if line.startswith(("```", "~~~")):
                    fenced = not fenced
                if not fenced:
                    line = re.sub(r"^#{1,3} ", "#### ", line)
                lines.append(line)
    return "\n".join(lines)


def export_bundle(root, fmt):
    errors = collect_errors(root)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    data = viewer_data(root)
    if fmt == "json":
        payload = {"schema_version": 1, "items": data["items"], "edges": data["edges"]}
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(review_markdown(data))
    return 0


def git_snapshot(repo, root, revision):
    """作業ツリーを変更せず、コミットにある記録と参照先の blob を取得する。"""
    def git(*args, data=None):
        return subprocess.run(["git", *args], cwd=repo, input=data, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, check=True).stdout

    commit = git("rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()
    blobs = {}
    for entry in git("ls-tree", "-rz", commit).split(b"\0"):
        if entry:
            info, name = entry.split(b"\t", 1)
            mode, kind, oid = info.split()
            if kind == b"blob":
                blobs[os.fsdecode(name)] = (mode, oid)
    if (root / "index.md").as_posix() not in blobs:
        raise ValueError(f"{revision}: {root}/index.md がありません")
    folders = {root / v[0]: k for k, v in KINDS.items()}
    paths = []
    for name in blobs:
        path = Path(name)
        if root not in path.parents or path.suffix.lower() != ".md":
            continue
        if misplaced(path.relative_to(root)):
            raise ValueError(f"{revision}: 配置違反 {path}")
        if path.parent in folders and not path.name.startswith("."):
            paths.append(path)
    batch = b"".join(blobs[p.as_posix()][1] + b"\n" for p in paths)
    stream = io.BytesIO(git("cat-file", "--batch", data=batch))
    items = {}
    for path in paths:
        _, _, size = stream.readline().split()
        raw = stream.read(int(size))
        stream.read(1)
        m, _, body = parse_text(raw.decode("utf-8"))
        prefix = folders[path.parent]
        if (not m or path.stem in items or not ID_RE.fullmatch(path.stem)
                or not path.stem.startswith(prefix + "-") or m.get("type") != KINDS[prefix][1]):
            raise ValueError(f"{revision}: 記録の形式または ID が不正です {path}")
        m.update(_prefix=prefix, _body=split_body(body)[0])
        items[path.stem] = m
    return commit, items, blobs


def impact_links(items):
    links = live_links(items)
    for i in links:
        m = items[i]
        if m["_prefix"] == "REQ":
            for ref in link_values(m, "sources"):
                source = ref.partition("#")[0]
                if source in links:
                    links[source].add(i)
        elif m["_prefix"] == "CHG":
            links[i].update(set(link_values(m, "affects")) & links.keys())
    return links


def affected_ids(items, links, seeds):
    # 上流をたどった後に別の機能へ降りない。上流の直接の検証工程だけを加える。
    reverse = {}
    for parent, children in links.items():
        for child in children:
            reverse.setdefault(child, set()).add(parent)
    active = seeds & links.keys()
    # 変更記録が設計やコードを指す場合も、その対象から要求へ逆引きする。
    targets = {j for i in active if items[i]["_prefix"] == "CHG" for j in links[i]}
    upstream = closure(active | targets, reverse)
    affected = upstream | closure(active, links)
    affected.update(c for i in upstream for c in links[i] if items[c]["_prefix"] in CHECKS)
    return affected


def compare_snapshots(before, after):
    base, old, old_files = before
    head, new, new_files = after
    added, removed = new.keys() - old.keys(), old.keys() - new.keys()
    modified = {i for i in old.keys() & new.keys() if old[i] != new[i]}
    referenced = set()
    for items in (old, new):
        for i, m in items.items():
            path = get(m, "path")
            if m["_prefix"] in ("CODE", "UT", "IT") and isinstance(path, str) and path:
                key = os.path.normpath(path)
                if old_files.get(key) != new_files.get(key):
                    referenced.add(i)
    seeds = added | removed | modified | referenced
    first, last = impact_links(old), impact_links(new)
    affected = affected_ids(old, first, seeds) | affected_ids(new, last, seeds)
    def edges(graph):
        return {(i, j) for i, children in graph.items() for j in children}
    return {
        "base": base, "head": head, "added": sorted(added), "removed": sorted(removed),
        "modified": sorted(modified), "referenced": sorted(referenced),
        "removed_links": sorted(edges(first) - edges(last)),
        "requirements": sorted(i for i in affected if i.startswith("REQ-")),
        "recheck": sorted(i for i in affected & last.keys() if new[i]["_prefix"] in CHECKS),
    }


def impact(root, base, head, fmt):
    repo = find_repo_root(root)
    if not repo:
        print("Git リポジトリが見つかりません", file=sys.stderr)
        return 2
    folder = root.resolve().relative_to(repo)
    try:
        report = compare_snapshots(git_snapshot(repo, folder, base), git_snapshot(repo, folder, head))
    except subprocess.CalledProcessError as exc:
        print("Git の版を取得できません。履歴と指定した版を確認してください。", exc.stderr.decode(errors="replace"), file=sys.stderr)
        return 2
    except (ValueError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 2
    if fmt == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"## 変更影響  {report['base'][:12]} → {report['head'][:12]}\n")
        print("| 区分 | 件数 | 対象 ID |\n|---|---:|---|")
        for key, label in (("added", "追加"), ("removed", "削除"), ("modified", "変更"),
                           ("referenced", "参照ファイル変更"), ("removed_links", "消えた関係"),
                           ("requirements", "影響を受ける要求（旧版含む）"), ("recheck", "再検証候補")):
            values = report[key]
            if key == "removed_links":
                values = [f"{a} → {b}" for a, b in values]
            suffix = " …（全件は JSON）" if len(values) > 100 else ""
            print(f"| {label} | {len(values)} | {', '.join(values[:100]) or '—'}{suffix} |")
    return 0


def main():
    if sys.argv[1:2] == ["impact"]:
        parser = argparse.ArgumentParser(prog="trace.py impact", description="2コミットの変更影響を表示する")
        parser.add_argument("base")
        parser.add_argument("head", nargs="?", default="HEAD")
        parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent / "knowledge")
        parser.add_argument("--format", dest="fmt", choices=("markdown", "json"), default="markdown")
        sys.exit(impact(**vars(parser.parse_args(sys.argv[2:]))))
    if sys.argv[1:2] == ["evaluate"]:
        parser = argparse.ArgumentParser(prog="trace.py evaluate", description="数値要件を判定（記録は変更しない）")
        parser.add_argument("spec")
        parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent / "knowledge")
        for key in ("metric", "condition", "unit", "value"):
            parser.add_argument("--" + key, required=True)
        sys.exit(evaluate(**vars(parser.parse_args(sys.argv[2:]))))
    ap = argparse.ArgumentParser(epilog="変更影響は trace.py impact --help、数値判定は trace.py evaluate --help", description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=["check", "sync", "matrix", "progress", "build", "serve", "export", "lint"])
    ap.add_argument("format", nargs="?", choices=["markdown", "json"])
    ap.add_argument("--evidence", type=Path, help="progress/build に表示する自動検証証跡")
    ap.add_argument("--port", type=int, default=8765, help="serve のポート")
    ap.add_argument("--allow-errors", action="store_true", help="build: 検証エラーがあっても、警告だけで書き出す（作業中の確認用）")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent / "knowledge"))
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "site" / "index.html"),
                    help="build の出力先")
    a = ap.parse_args()
    root = Path(a.root)
    evidence = None
    if a.evidence:
        if a.command not in ("progress", "build") or root.resolve() != PROJECT / "knowledge":
            ap.error("--evidence は本プロジェクトの progress/build で使用してください")
        try:
            evidence = read_evidence(a.evidence, root)
        except ValueError as exc:
            ap.error(str(exc))
    if a.command == "lint":
        if a.format == "markdown":
            ap.error("lint の出力形式は json のみ指定できます")
        sys.exit(lint(root, a.format == "json"))
    if a.command == "export":
        if not a.format:
            ap.error("export には markdown または json を指定してください")
        sys.exit(export_bundle(root, a.format))
    if a.format:
        ap.error("形式の指定は export と lint のみです")
    if a.command == "build":
        sys.exit(build(root, Path(a.out), a.allow_errors, evidence))
    if a.command == "progress":
        sys.exit(show_progress(root, evidence))
    if a.command == "serve":
        sys.exit(serve(root, a.port))
    sys.exit({"check": check, "sync": sync, "matrix": matrix}[a.command](root))


if __name__ == "__main__":
    main()
