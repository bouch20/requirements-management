---
type: 要件
title: ビューアで V 字の各段のトレースと、実装・検証の状況を表示する
status: draft
x-rm-kind: システム
x-rm-rationale: 要求ごとにどこまで実装されているかを、画面で確認できるようにする
x-rm-priority: Must
x-rm-status: 候補
x-rm-owner: Yoshitomo Oshiro
x-rm-created: 2026-12-15
x-rm-version: 3
x-rm-verification: テスト
x-rm-satisfies: [REQ-007, REQ-002]
x-rm-related: []
---

## 要件文

トレース表とグラフに、V 字の各段（基本設計・詳細設計・コード・コードレビュー・単体テスト・結合テスト・システムテスト・受入テスト）の列を設けること。V 字の各段の件数と、前後の段への対応の充足（親のうち、子を持つ数）を示すこと。要件ごとの実装状況（未実装・一部・実装済）と、各段の検証状況（検証済・未検証・なし）を「実装状況」画面に表示し、要求ごとの集計も示すこと。実装状況は、コードの記録の状態から自動で集計すること。

## 補足

現状: 実装済み。テスト記録は未作成。
優先度は暫定。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実現する要求: [REQ-007 要求から各テストまで V 字の前後の段で追跡でき、実装と検証の進捗を確認できる](../requirements/REQ-007.md)、[REQ-002 要求の状態と関係性を一覧でき、漏れを確認できる](../requirements/REQ-002.md)
<!-- trace:end -->
