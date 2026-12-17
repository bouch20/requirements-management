---
type: コード
title: 担当部署の決定と移管の実装例
status: draft
x-rm-rationale: 担当の誤りを修正し経緯を追えるようにする
x-rm-status: 一部
x-rm-owner: ダミー担当
x-rm-created: 2026-12-17
x-rm-version: 1
x-rm-path: examples/feedback-tool/feedback.py
x-rm-symbols: [submit, transfer]
x-rm-implements: [DD-005]
x-rm-related: []
---

## 内容

受付時のカテゴリから通知先を決定する。担当変更時は移管前後の部署を履歴として保持する。

Pythonのメモリ内で業務規則を再現する。

## 残作業

通知送信、担当部署の権限検査と履歴画面。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実装する詳細設計: [DD-005 担当部署の決定と移管の処理規則](../detailed-designs/DD-005.md)
<!-- trace:end -->
