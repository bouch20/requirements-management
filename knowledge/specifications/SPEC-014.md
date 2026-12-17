---
type: 要件
title: 画面から状態を変更できる
status: draft
x-rm-kind: システム
x-rm-rationale: 状態の更新を、Markdown の直接編集なしで行えるようにする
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

項目の状態を画面から変更できること。変更すると、`x-rm-status` と OKF の `status` が整合した値で、同時に更新されること。状態の変更では `x-rm-version` を上げないこと。

## 補足

現状: 実装済み（`trace.py serve`）。作業用コピーで動作を確認したが、テスト記録は未作成。
優先度は暫定。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実現する要求: [REQ-006 ビューア上で状態と本文を変更できる](../requirements/REQ-006.md)
<!-- trace:end -->
