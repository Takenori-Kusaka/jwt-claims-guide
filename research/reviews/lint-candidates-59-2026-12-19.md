# 点検の記録：claim_lint の誤検知の候補と、残す warn の理由（#59、PR #107）

- 点検：作成とは別の LLM のセッション（Claude）が点検した（2026-12-19）。PR のブランチを別の作業ツリーに取り出し、規則の当て直しはパイロットの写しと一時的な差し替えで行い、`research/pilot/` は変えていない
- 渡した資料：issue #59（本文とコメント）・#13、PR #107 の本文と差分、`research/template-design/rules-59.md`、RFC 8705・RFC 9449 の本文（rfc-editor.org）
- 人による点検は未実施（#20）。作成者が 1 日以上空けた見直しも未実施
- 区分は 誤り／過大／不一致／曖昧（`templates/CONTRIBUTING.md` の 2.）

## 点検した件数

| 対象 | 件数 |
| --- | --- |
| #59 の完了基準（完了の定義を除く） | 7/7 を満たす |
| L15 の直しの根拠（RFC 8705 §4・RFC 9449 §5 の「RT の束縛の実装は認可サーバーの裁量」、AT は §3.2・§6 で cnf か introspection） | 2/2 一致 |
| 前後の件数（パイロット B・C、記入例 A・B の full・lite。8acc32c とこのブランチ） | 8/8 が rules-59.md の表と一致。直した L15 を当てた C（53・0・10／0・2・10）も一致 |
| RULES.md の「#59 で決めた書き方」と規則の動き（L62・L1b・L3・L9、パイロット B の写し） | 4/4 一致（テストで確かめた） |
| `accepted_warnings` が error を隠す・重大度を変える経路 | 0 件（warn の内容に理由を足すだけ。error・info・当たらない行・重複・理由なしは ACCEPT の warn） |
| `rules_as_recorded` を通常の設計書が使える経路 | 0 件（`frozen_designs.yaml` の path の完全一致と、catalog_answers・claims・hops・token_types の sha256 の一致が条件。戻すのは直す前の厳しい形だけ） |
| `render --check`（4 設計書）・`build_claims_viewer --check`（zip に新しい core.py と frozen_designs.yaml）・`calibration_check`・`review_check`・`template_check`・`trace_check`（全体と core） | すべて OK（main を取り込んだ後も） |
| テスト：claim_lint・new_design・build_claims_viewer・calibration・template（手元） | main を取り込んだ後に 572 件通過（`test_claim_lint_issue59.py` の 20 件を含む） |
| ブラウザのテスト（`browser.yml` の 5 ファイル、1 回。main を取り込む前） | 77 件通過（取り込んだ後は CI で確かめる） |

## 指摘と反映

| 対象 | 区分 | 指摘 | 直し方 |
| --- | --- | --- | --- |
| （なし） | — | 誤り・過大・不一致・曖昧に当たる指摘は無い | — |

反映しなかった指摘は無い。点検の途中で main に PR #105 が入ったので、main を取り込んだ。`tools/claim_lint/RULES.md` の L8・L9 の行は、main が足した要件 ID（req:p12-antipatterns-2.R5・req:p12-antipatterns-1.R4）とこの PR の L9・L15 の文を両方残した。`docs/claims/` は main を取って作り直し、`build_claims_viewer --check` が OK。取り込んだ後もテストと検査を流し直した（上の表）。その後 PR #106 も入ったので、もう一度取り込んだ。`templates/CHANGELOG.md` は両方の項目を残し、`docs/claims/` は main を取って作り直した（`build_claims_viewer --check`・`render --check`・`review_check`・`template_check`・`trace_check` が OK、#59 のテストと new_design・build_claims_viewer・review_record のテストが通過）。さらに PR #111 が入ったので 3 度目の取り込みをした。`tools/claim_lint/RULES.md` の L3〜L7・L9・L15 の行は、main が足した要件 ID をすべて残し（main にある req: の ID の欠けは 0 件）、この PR の L6・L9・L15 の文を残した。`docs/claims/` は作り直し、`render --check`・`build_claims_viewer --check`・`calibration_check`・`review_check`・`template_check`・`trace_check` が OK、#59 のテスト 20 件が通過。PR #108 が入った後の 4 度目の取り込みも同じ手順で、要件 ID の欠けは 0 件、同じ検査がすべて OK。

## 残ること

- 一部の IdP だけを phantom にする設計での E-phantom.1 は、作成者と同じく試していない
- `modules/M_privacy_minimization.md` の 7. の選択肢に「値のまま」が残る。個人情報でない識別子なら L6 は通るので誤りではないが、選ぶと L6 の error になる場合は括弧の注だけで示している
- L15 の直しは、RT の束縛を発行者が自分の記録で持つという前提に立つ。自己完結の（JWT の）RT は今までどおり cnf の行を求める

- 作成方法：本資料は生成AI（Claude）を使って作成しました。LLM による整理で、人による検証ではありません
