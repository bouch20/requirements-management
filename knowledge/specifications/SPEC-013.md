---
type: 要件
title: ローカルサーバでビューアを編集モードで提供する
status: draft
x-rm-kind: システム
x-rm-rationale: 編集は担当者の PC 上だけで行い、共有する HTML は読み取り専用に保つため
x-rm-priority: Should
x-rm-status: 候補
x-rm-owner: Yoshitomo Oshiro
x-rm-created: 2026-12-15
x-rm-version: 1
x-rm-verification: テスト
x-rm-satisfies: [REQ-006]
x-rm-related: []
---

## 要件文

`trace.py serve` でローカルサーバを起動し、ビューアを編集モードで表示できること。サーバは自分の PC（127.0.0.1）からのアクセスだけを受け付け、Python の標準ライブラリだけで動作すること。

## 補足

現状: 実装済み（`trace.py serve`）。作業用コピーで動作を確認したが、テスト記録は未作成。
優先度は暫定。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実現する要求: [REQ-006 ビューア上で状態と本文を変更できる](../requirements/REQ-006.md)
<!-- trace:end -->
