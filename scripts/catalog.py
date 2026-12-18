"""管理定義から入力スキーマとプロジェクト索引を生成する。"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

# -I でも標準ライブラリの trace ではなく同梱の CLI を使う。
sys.path.insert(0, str(Path(__file__).resolve().parent))
import trace as rm

ROOT = rm.PROJECT
TEXT = {"type": "string", "pattern": r"\S"}


def input_schema():
    props = {
        "title": TEXT, "type": {"enum": [v["type"] for v in rm.TYPES.values()]},
        "status": {"enum": sorted(set(rm.OKF_STATUS.values()))},
        "x-rm-domain": TEXT,
        "x-rm-version": {"type": "string", "pattern": "^[0-9]+$"},
        "x-rm-created": {"type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"},
        "x-rm-priority": {"enum": sorted(rm.PRIORITY)},
        "x-rm-operator": {"enum": sorted(rm.COMPARISONS)},
        "x-rm-threshold": {"type": "string", "pattern": "^" + rm.NUMBER.pattern + "$"},
    }
    for k in sorted(rm.LIST_KEYS):
        props[rm.P + k] = {"type": "array", "items": TEXT}
    rules = []
    for prefix, row in rm.TYPES.items():
        fields = {"x-rm-status": {"enum": row.get("statuses", rm.STATUS_ORDER)}}
        required = [rm.P + k for k in rm.required_keys(prefix)]
        for key in required:
            if key not in props:
                fields[key] = TEXT
            elif key == "x-rm-symbols":
                fields[key] = {"minItems": 1}
        branch = {"required": required, "properties": fields}
        if "link" in row:
            link = rm.P + row["link"]
            fields[link] = {"items": {"pattern": "^" + row["parent"] + "-[0-9]{3,}$"}}
            branch.update({"if": {"properties": {"x-rm-status": {"const": "取り下げ"}}},
                           "else": {"required": [link], "properties": {link: {"minItems": 1}}}})
        rules.append({"if": {"properties": {"type": {"const": row["type"]}}}, "then": branch})
    for status in sorted(set(rm.OKF_STATUS.values())):
        states = [key for key, value in rm.OKF_STATUS.items() if value == status]
        rules.append({"if": {"properties": {"status": {"const": status}}},
                      "then": {"properties": {"x-rm-status": {"enum": states}}}})
    for prefix, keys in rm.CRITERIA.items():
        group = [rm.P + k for k in keys]
        for key in group:
            props.setdefault(key, TEXT)
        rules.append({"if": {"anyOf": [{"required": [k]} for k in group]},
                      "then": {"required": group, "properties": {"type": {"const": rm.TYPES[prefix]["type"]}}}})
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": "要求管理の記録（trace.parse_text で読み込んだ frontmatter）",
            "type": "object", "required": ["type", "title", "status"], "not": {"required": ["id"]},
            "properties": props, "additionalProperties": {"type": "string"}, "allOf": rules}


def template_errors():
    folder = ROOT / "templates"
    expected = {row["template"] for row in rm.TYPES.values()}
    for path in sorted(folder.glob("*.md")):
        if path.name not in expected:
            yield f"{path}: 未登録のテンプレート"
    for prefix, row in rm.TYPES.items():
        path = folder / row["template"]
        meta = rm.parse(path)[0] if path.is_file() else None
        if not meta or meta.get("type") != row["type"]:
            yield f"{path}: テンプレートがないか type が不一致"
            continue
        for key in ["title", "status"] + [rm.P + k for k in rm.required_keys(prefix)]:
            if key not in meta:
                yield f"{path}: {key} が必要"
        if "link" in row and rm.link_values(meta, row["link"]) != [row["parent"] + "-000"]:
            yield f"{path}: 親リンクが不一致"
        for key, value in meta.items():
            if key.startswith(rm.P) and (key[len(rm.P):] in rm.LIST_KEYS) != isinstance(value, list):
                yield f"{path}: {key} の型が不一致"


def cell(value):
    return re.sub(r"([\\|`*_[\]~])", r"\\\1", html.escape(value, quote=False))


def catalog(items):
    lines = ['---', f'okf_version: "{rm.OKF_VERSION}"', 'title: 要求管理の知識ベース',
             'description: 要望から検証までの記録と変更の索引', '---', '',
             '# 要求管理の知識ベース', '',
             'この索引は自動生成です。各 ID から元の記録を開けます。更新方法は[運用規約](../docs/conventions.md)を参照してください。', '',
             f'全 {len(items)} 件。状態には候補と取り下げも含みます。', '',
             '| 種別 | ディレクトリ | 件数 | 新規作成 |', '|---|---|---:|---|']
    sections = []
    for prefix, row in rm.TYPES.items():
        group = sorted(i for i, m in items.items() if m["_prefix"] == prefix)
        folder = row["directory"]
        lines.append(f'| {row["type"]} | [{folder}](#{prefix.lower()}) | {len(group)} | [テンプレート](../templates/{row["template"]}) |')
        sections.extend(['', f'## {prefix}', '', f'**{row["type"]}** · [記録フォルダ]({folder}/)', ''])
        if not group:
            sections.append("登録なし")
            continue
        sections.extend(['| ID | タイトル | 業務領域 | 優先度 | 状態 |', '|---|---|---|---|---|'])
        for i in group:
            m = items[i]
            fields = [m["title"], rm.get(m, "domain") or "未分類", rm.get(m, "priority") or "—", rm.get(m, "status")]
            sections.append(f'| [{i}]({folder}/{i}.md) | ' + ' | '.join(map(cell, fields)) + ' |')
    return "\n".join(lines + sections) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="更新せず差分があれば失敗する")
    args = parser.parse_args()
    root = ROOT / "knowledge"
    errors = list(template_errors()) + rm.collect_errors(root, check_index=False)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    outputs = {
        root / "index.md": catalog(rm.load(root)[0]),
        ROOT / "schemas/frontmatter.schema.json": json.dumps(input_schema(), ensure_ascii=False, indent=2) + "\n",
    }
    stale = False
    for path, content in outputs.items():
        if path.exists() and path.read_bytes() == content.encode("utf-8"):
            continue
        if args.check:
            print(f"{path}: python3 scripts/catalog.py で再生成してください", file=sys.stderr)
            stale = True
        else:
            path.write_bytes(content.encode("utf-8"))
            print(f"{path} を更新")
    return int(stale)


if __name__ == "__main__":
    sys.exit(main())
