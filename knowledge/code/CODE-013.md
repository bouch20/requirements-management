---
type: コード
title: Mermaid 図の描画（ビューア）
status: stable
x-rm-rationale: 要件を実現する設計を、コードとして実装する
x-rm-status: 実装済
x-rm-owner: Yoshitomo Oshiro
x-rm-created: 2026-12-17
x-rm-version: 1
x-rm-path: scripts/viewer_template.html
x-rm-symbols: [diagramBox, initMermaid, diagramView, renderDiagrams]
x-rm-implements: [DD-013]
x-rm-related: []
---

## 内容

本文の mermaid ブロックを置き場として出力し（`diagramBox`）、同梱ライブラリで SVG に置き換える（`initMermaid`、`renderDiagrams`、`diagramView`）。HTML への埋め込みと CSP のハッシュは、CODE-005（`render_html`、`html_csp`）が担う。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実装する詳細設計: [DD-013 Mermaid 図の描画（ビューア）](../detailed-designs/DD-013.md)
<!-- trace:end -->
