---
type: 要件
title: 自己完結の HTML ビューアを生成する
status: draft
x-rm-kind: システム
x-rm-rationale: 関係者が専門ツールなしに確認できるようにする
x-rm-priority: Must
x-rm-status: 候補
x-rm-owner: Yoshitomo Oshiro
x-rm-created: 2026-12-15
x-rm-version: 1
x-rm-verification: テスト
x-rm-satisfies: [REQ-001]
x-rm-related: []
---

## 要件文

`knowledge/` から、1 つの HTML ファイルとしてビューアを生成できること。ブラウザで開くだけで使え、サーバやインストールを必要としないこと。

## 補足

現状: `trace.py build` で実装済み。未検証。
優先度は暫定。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実現する要求: [REQ-001 関係者が専門ツールなしに要求を確認できる](../requirements/REQ-001.md)
<!-- trace:end -->
