# 点検の記録：パイロットのテンプレート外の指摘を、カタログ・観点書・テンプレートに戻す（#63、PR #79）

- 点検：PR #79 は、作成とは別の LLM のセッション（Claude）が点検と再点検をした（2026-11-27。[点検](https://github.com/Takenori-Kusaka/jwt-claims-guide/pull/79#issuecomment-7205498430)・[再点検](https://github.com/Takenori-Kusaka/jwt-claims-guide/pull/79#issuecomment-7205886975)。下の表に写した）。根拠の一次資料は、別のセッションが確かめた（`research/template-design/feedback-63.md` の 5.）。この記録のために、作成とは別の LLM のセッション（Claude）が、成果物の事実を読むだけで点検し直した（2026-12-16、origin/main `d3aa98c` の写し）。リポジトリは変えていない
- 人による点検は未実施（#20）。作成者が 1 日以上空けた見直しも未実施
- 区分は 誤り／過大／不一致／曖昧（`templates/CONTRIBUTING.md` の 2.）

## 点検した件数

| 対象 | 件数 |
| --- | --- |
| #63 の完了基準（完了の定義を除く） | 7/7 を満たす。ただし `pilot.md` の 4. の表に、コミットへのリンクは無い（下の表） |
| PR #79 の点検・再点検の指摘（11 件。「一部」に同意しただけの 4 件は除く） | 反映した 9/9 を main で確かめた。反映しなかった 2 件は下に書いた |
| 戻した項目の場所（アンカー 9 個、足した行の見出し 11 個、カタログの U29・U30） | 22/22 が main にある。節の番号も `feedback-63.md`・`pilot.md` の 4. と合う |
| 規則の案 N19〜N23 | 5/5 が `templates/review/triage.yaml` の `proposed_rules` にある |
| `escaped_defects.md` の P- の行 | 12/12 がある。状態は 12/12 が「戻し中」のまま（下の表） |
| 検査：`catalog_check.py`、`test_catalog_check.py`、`test_claim_lint.py` の版と凍結のテスト | OK、31/31 件、11/11 件通過 |
| X1 の「一部誤り」の根拠（`q-via` の回答） | 1/1 を確かめた（`research/pilot/scenario-b/catalog_answers.yaml` の 28 行目） |

根拠の一次資料（RFC・NIST・ASVS など 13 件）は、`feedback-63.md` の 5. と PR #79 の点検（8 件の抜き取り）で確かめてあり、この点検では開き直していない。

## 指摘と反映

| 対象 | 区分 | 指摘 | 直し方 |
| --- | --- | --- | --- |
| `tools/claim_lint/core.py`（`asked_from`） | 誤り | 版は `catalog_answers.yaml` の 1 行目のコメントから読むので、書き手が古い版を書けば新しいイベントに答えずに済む | 版を理由に外すのは、`frozen_designs.yaml` に sha256 で載せた凍結した記録だけにした。外したときは FROZEN の info を出す（`9dc714c`） |
| `tools/catalog_check.py` | 誤り | 既存の行（U01）に `asked_from: "9.9.9"` を付けると、R2 の error が消え、catalog_check も通る | ASKED の検査を足した。`_added` に載る末尾の行だけが `asked_from` を持てる。テストあり（`9dc714c`） |
| `core.py`・`RULES.md` | 曖昧 | 「次のメジャーの版で error」を思い出させる仕組みが無い | 猶予をマイナーの版 1 つにし、コードで比べる（`missing_severity`）（`9dc714c`） |
| `templates/catalog/use_events.yaml` | 曖昧 | 「カタログ 0.2.0」と台帳の版 0.3.0 の 2 つの版の軸が並ぶ | 版の軸を台帳の版だけにした（`9dc714c`） |
| `feedback-63.md`（O7） | 過大 | 「はい」は強すぎる。消費の後に処理が失敗したときの扱いを問うていない | P4 の 5. に「消費と処理の一方だけが成功したとき」を足し、判定を「一部」にした（`9dc714c`） |
| `feedback-63.md`（Q2） | 不一致 | Q1 と同じ弱さと書きながら「はい」 | 「一部」にそろえた（`9dc714c`） |
| `feedback-63.md` の 5.（MCP の版） | 不一致 | 2026-07-28 版を「未確認」としていたが、Versioning のページで今の版と確かめられる | 確かめた日を書き、「未確認」を外した（`9dc714c`） |
| `tools/claim_lint/frozen_designs.yaml`（再点検） | 曖昧 | 自分の設計書を `frozen_designs.yaml` に足せば外れる。機械では止めていない | 載せてよいパスを、パイロットの 2 つにテストで固定した（`e2c1ec1`） |
| `templates/CONTRIBUTING.md` の semver の表（再点検） | 曖昧 | 1.0 の後は、マイナーの版で既存の設計書が error になり、表と食い違う | 表に例外の行を足した（`e2c1ec1`） |
| `research/template-design/pilot.md` の 4. の表（この点検） | 不一致 | #63 の完了基準は「戻したコミットへのリンク」を求めるが、「状態」の列は `feedback-63.md` へのリンクだけ | この記録の PR で直した |
| `templates/review/escaped_defects.md:29-40`（この点検） | 不一致 | PR #79 のマージの後も、12 行とも「戻し中（#63 の PR）」。同じファイルの「戻し方」の 3. は、マージしたら「戻し済み」にすると決めている | この記録の PR で直した |
| `research/template-design/pilot.md:276`（B-8、この点検） | 不一致 | 「行なし。検討した記録も無い」「監査で追う値を問う欄・問いが無い」。#63 で確かめると `00_core` の 6. の `q-via` があり、この設計書は入口の監査ログに IdP の `iss` を残すと答えていた（`feedback-63.md` の X1、`escaped_defects.md` の P-X1 は「欄が無い（一部）」） | この記録の PR で直した |

## 反映しなかった指摘

- PR #79 の点検の補足（任意）：CSRB の勧告 6 の「Linkable tokens」を、P5 の「作り直しで消える値」（X1）の根拠に足せる。対応のコメントは触れておらず、理由の記録は無い。任意の補足で、今の根拠（`q-via`）で行は成り立つので、この点検でも止めない
- 再点検の注意：U01 を `_added` に載せたとき、claim_lint だけでは warn になる。止めているのは CI の `catalog_check` で、再点検もそれで足りるとした

## 残ること

- 6.1 で「一部」とした 6 つ（O5・O6・O7・O8・Q1・Q2）は、書き手の欄だけでは届かない部分が残る。開いた問い・優先 1 の問い（人の側）が受ける
- 足した欄で指摘が見つかるかは、別のセッションの 1 回の確かめだけ
- 規則の案 N19〜N23 は実装していない（#68）
- 点検は、上の表の範囲だけで、全件ではない

- 作成方法：本資料は生成AI（Claude）を使って作成しました。LLM による整理で、人による検証ではありません
