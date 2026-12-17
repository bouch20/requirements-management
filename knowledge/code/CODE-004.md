---
type: コード
title: トレース行・実装状況の算出と表の出力
status: stable
x-rm-rationale: 要件を実現する設計を、コードとして実装する
x-rm-status: 実装済
x-rm-owner: Yoshitomo Oshiro
x-rm-created: 2026-12-15
x-rm-version: 1
x-rm-path: scripts/trace.py
x-rm-symbols: [trace_rows, progress, vmodel, matrix, show_progress]
x-rm-implements: [DD-004]
x-rm-related: []
---

## 内容

目的から要件までの行と、要件に連なる V 字の各段を組み立て、実装状況・検証状況・前後の段への対応の充足を規則どおりに集計する。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実装する詳細設計: [DD-004 トレース行・実装状況・V 字の充足の算出](../detailed-designs/DD-004.md)
<!-- trace:end -->
