---
type: 要件
title: 画面から本文を編集できる
status: draft
x-rm-kind: システム
x-rm-rationale: 本文の更新を、同じ画面で行えるようにする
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

項目の本文を画面から編集して保存できること。保存すると `x-rm-version` が 1 上がること。自動生成の「関連」リンクのブロックは、保存後も維持されること。

## 補足

現状: 実装済み（`trace.py serve`）。作業用コピーで動作を確認したが、テスト記録は未作成。
優先度は暫定。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実現する要求: [REQ-006 ビューア上で状態と本文を変更できる](../requirements/REQ-006.md)
<!-- trace:end -->
