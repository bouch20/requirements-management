---
type: 要件
title: 保存時に検証し、不整合なら保存を拒否する
status: draft
x-rm-kind: システム
x-rm-rationale: 画面からの変更で、記録の整合性が壊れないようにするため
x-rm-priority: Must
x-rm-status: 候補
x-rm-owner: Yoshitomo Oshiro
x-rm-created: 2026-12-15
x-rm-version: 1
x-rm-verification: テスト
x-rm-satisfies: [REQ-006, REQ-002]
x-rm-related: []
---

## 要件文

保存の前後で検証（`check` と同じ）を行い、保存によって新たな不整合が生じる場合は、変更を元に戻して、保存を拒否し、理由を画面に表示すること。

## 補足

現状: 実装済み（`trace.py serve`）。作業用コピーで動作を確認したが、テスト記録は未作成。
優先度は暫定。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実現する要求: [REQ-006 ビューア上で状態と本文を変更できる](../requirements/REQ-006.md)、[REQ-002 要求の状態と関係性を一覧でき、漏れを確認できる](../requirements/REQ-002.md)
<!-- trace:end -->
