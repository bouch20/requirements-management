---
type: コード
title: 月次集計とCSV出力の実装例
status: draft
x-rm-rationale: 移管による重複と識別情報の出力を防ぐ
x-rm-status: 一部
x-rm-owner: ダミー担当
x-rm-created: 2026-12-17
x-rm-version: 1
x-rm-path: examples/feedback-tool/feedback.py
x-rm-symbols: [monthly_csv]
x-rm-implements: [DD-006]
x-rm-related: []
---

## 内容

受付台帳から指定月の投稿を取り出し、カテゴリと現在の状態で集計して管理部門向けCSVに変換する。

Pythonのメモリ内で業務規則を再現する。

## 残作業

管理画面からの出力操作とダウンロード。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実装する詳細設計: [DD-006 月次集計とCSV出力の処理規則](../detailed-designs/DD-006.md)
<!-- trace:end -->
