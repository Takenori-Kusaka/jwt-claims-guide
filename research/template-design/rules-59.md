# claim_lint の誤検知の候補と、残す warn の理由（#59）

> **LLM（Claude）による判断と、道具での確かめ。人による検証ではない**（#20）。

- 対象：パイロット（#9）で書き手が「規則と文書が食い違う」「誤検知の候補」と挙げた 6 件と、残す warn の理由の書き場所（`research/template-design/pilot.md` の 3.・7.、`research/pilot/scenario-{b,c}/author-log.md`）
- 作成者の決定（2026-12-16）：(a) 残す warn の理由は `catalog_answers.yaml` の `accepted_warnings` の 1 か所に書く。lint は warn を消さず、理由を付けて出す。今の warn に当たらない行は、それ自体を指摘する。(b) L6 と P4 の 8. は L6 に従う
- 決め方：候補ごとに、パイロットの写し（`research/pilot/` の外の一時ディレクトリ）で規則を当て直し、書き手が試していない書き方も試した。直すのは、正しい設計を正しく書いても出る指摘だけ。規則が求めるとおりに書けば通り、その書き方に理由があるものは「意図どおり」として、書き方を `tools/claim_lint/RULES.md` の「#59 で決めた書き方」に足した
- error の規則の抑止と、error からの重大度の引き下げは 0 件

## 候補ごとの決定

| # | 規則 | 決定 | 理由 | テスト（`tools/tests/test_claim_lint_issue59.py`） |
| --- | --- | --- | --- | --- |
| 1 | L27（Cognito の AT に aud が無い） | **#58 で直っていた**（この PR では変えていない） | #58 が `audience_claim` を足した。Cognito の AT の種別に `audience_claim: client_id` を書き、`required_claims` に `client_id` を入れると、aud の欠けは info になる（`registry/README.md` の 3.5、`RULES.md` の L27） | 既存：`test_claim_lint_multi_idp.py` の `test_l27_cognito_access_token_passes_with_audience_claim` と、条件を欠いた 3 つの不合格 |
| 2 | L15（不透明な RT を mTLS で束縛） | **誤検知。規則を直した** | 不透明なトークンはクレームを持たない。RT は発行者にしか戻らず、束縛した鍵・証明書は発行者が自分の記録で持つ（RFC 8705 §4、RFC 9449 §5）。`kind: refresh_token` で `format` が jwt でない種別には、cnf の行を求めない。JWT の RT と、AT（不透明でも資源サーバーに出す）は今までどおり求める。公開クライアントの RT の検査（L15 の前半）は変えていない | 合格：パイロット C の AGENT_RT の行（`fixtures/claim_lint/pilot-c-agent-rt.yaml` に写した）の mTLS と DPoP。不合格：同じ行を JWT にしたもの、同じ行を AT にしたもの、公開クライアントで束縛もローテーションの検知も無いもの。凍結した記録 C は記録した時の形のまま（下の「凍結した記録」） |
| 3 | L6 と P4 の 8.（監査ログの利用者） | **L6 に従う**（作成者の決定） | 値のままの記録は、ログを読める者すべてに識別子を渡す。`iss`＋`sub` の組を鍵つきのハッシュで記録し、監査では同じ鍵で計算した値で引けば、P4 の「組で記録する」と L6 の両方を満たす。書き方は `RULES.md` の「#59 で決めた書き方」の 2. の 1 か所に書き、P4 の 8. と M_privacy_minimization の 7. はそこを指す | 規則は変えていない（既存の L6 のテスト） |
| 4 | L62 の E-phantom.1（Auth0 の名前空間つきのクレーム） | **意図どおり** | phantom は、クライアントが持つ AT が参照で、クレームを持たない構成。IdP の AT が JWT で組織のクレームを載せるなら、読むのが入口だけでも、クライアントの手元に届くので phantom でない。`at_format: jwt` と作り直しのホップで書く（パイロット B の書き方） | パイロット B の写し：jwt のままなら E-phantom.1 は出ない、phantom にすると warn |
| 5 | L1b（同じ名前の行）と L3（Okta の再利用されうる `sub`） | **意図どおり** | 受け手は名前で意味を決めるので、登録名の行を分けても `description` は登録の意味の同じ文にする。IdP ごとの違いは `identifier_properties`・`not_meaning`・`rationale` に書く。再利用されうる値で利用者を決めると前の持ち主のデータを引くので、L3 の error は正しい。その行は `usage: protocol` にし、利用者は Okta の `uid`（`idp_defined`）で決める | パイロット B の写し：C-sub-unread に `identifier_properties`（reassignable: true）を足しても `usage: protocol` なら L1b・L3 は出ない。`description` を変えると L1b の error、`usage: identifier` にすると L3 の error |
| 6 | L9（Entra の `tid` を `tenant_binding` に書く） | **意図どおり**（メッセージに書き方を添えた） | `tenant_binding` はマルチテナントの宣言で、書くとすべての AT・内部トークンに束縛を求める。自社のテナントだけを受け入れるのは発行者の照合で、種別の `issuers` の `iss`（tid を含む）の完全一致で書く。書き手は試していなかったので試した：ENTRA_AT に `tenant_binding: {by: [iss]}` を足すと、ほかの 6 種別に L9 の error が出た。`lite_criteria.multitenant` が No なのに `tenant_binding` がある設計では、L9 のメッセージにこの書き方を添える（重大度は変えない） | パイロット B の写し：`issuers` の iss で書いたままなら L9 は 0 件、`tenant_binding` を足すと error 6 件（どれも書き方の案内つき）。記入例 A（マルチテナント）には案内を出さない |
| 7 | 残す warn の理由 | **`accepted_warnings` を足した**（作成者の決定） | 理由の置き場所を 1 つにする。warn は消さず、内容の末尾に「（残す理由：…）」を付ける（表・JSON の `accepted_reason`・render の 1. の表・エディタ）。今の warn に当たらない行、error・info に当てた行、同じ warn への 2 行目、`reason` が無いか 10 字未満の行は、それ自体が ACCEPT の warn（古い理由が残り続けないように。error には理由を付けて残せない） | 理由が付き件数が変わらないこと、render の表に出ること、当たらない行・info・error・短い理由・`rule` か `target` の欠け・重複のそれぞれが ACCEPT になること、キーが無い・空の並びで何も変わらないこと |

`accepted_warnings` は `tools/new_design.py` の骨組みに空の並びで入れた（エディタの「空の雛形から始める」も同じ）。`catalog_answers.yaml` には JSON Schema が無いので、形は claim_lint（ACCEPT）が確かめる。

## 凍結した記録

L15 を直すと、パイロット C の AGENT_RT の warn が消え、記録の design.md（生成の区間に lint の結果がある）と食い違って `render --check` が落ちる。#68 の `rules_not_run`（後から足した規則の指摘を出さない）の逆向きとして、`frozen_designs.yaml` に `rules_as_recorded` を足した。凍結した記録は、そこに書いた規則を記録した時の形で当てる（`core.rules_as_recorded`、`semantic.Ctx.as_recorded`）。条件は `rules_not_run` と同じ sha256 の一致で、C は L15 が読む `claims.yaml` も固定した。FROZEN の info に「後に直した規則 L15 を、記録した時の形で当てる」と出す。記録の写し（凍結していない）には直した規則が当たる。

## パイロットと記入例の前後の件数

前は `origin/main`（8acc32c）、後はこのブランチ。「後（直した規則）」は、凍結の `rules_as_recorded` を外して、直した L15 を当てた値（パイロットの記録は書き換えていない）。info には FROZEN の 1 件を含む。

| 設計書 | プロファイル | 前（error・warn・info） | 後（記録のまま） | 後（直した規則） | warn の差 |
| --- | --- | --- | --- | --- | --- |
| パイロット B | full | 0・2・17 | 0・2・17 | 0・2・17 | なし（L69 C-groups・L11 C-sub-unread） |
| パイロット B | lite | 0・5・17 | 0・5・17 | 0・5・17 | なし |
| パイロット C | full | 53・1・10 | 53・1・10 | 53・0・10 | L15 token_type AGENT_RT が消える |
| パイロット C | lite | 0・3・10 | 0・3・10 | 0・2・10 | L15 token_type AGENT_RT が消える（書き手の記録の warn 3 → 2） |
| 記入例 A | full | 0・3・6 | 0・3・6 | — | なし |
| 記入例 B | full | 0・7・31 | 0・7・31 | — | なし |

パイロット B の残る warn 2 件（L69・L11）と C の L73 は、パイロットの指摘 B-R1 F08 のとおり理由が要るものだが、記録は書き換えないので `accepted_warnings` は足していない。新しい設計書では、そこに理由を書く。

## 確かめたこと（2026-12-19、手元）

- claim_lint のテスト（`test_claim_lint*.py`・`test_new_design.py`）：498 件通過。`test_claim_lint_issue59.py`：20 件通過。`test_build_claims_viewer.py`・`test_calibration_check.py`・`test_template_check.py`・`test_count_lite_fields.py`：通過
- `render --check`（記入例 A・B、パイロット B・C）・`build_claims_viewer.py --check`・`calibration_check.py check`・`template_check`・`review_check`・`trace_check`：OK（測定の設計書の期待件数は変わらず、`LINT_LATER` は足していない）

## 限界

- 候補 4 の、`at_format` の IdP ごとの例外（`exceptions`）で一部の IdP だけを phantom にする設計は試していない。E-phantom.1 は設計書のすべての AT を見るので、phantom でない IdP の AT のクレームでも warn になるはず（パイロット B は 0.2.0 の単一の `idp` で、例外を書けない）
- 候補 3 の書き方（鍵つきハッシュでの検索）は文書だけで、ログの側を機械で確かめる入力は無い（L6 は `log_policy` の値だけを見る）
- `accepted_warnings` の `target` は claim_lint の出力の文字列と完全一致で比べる。規則のメッセージや対象の書き方が変わると当たらなくなり、ACCEPT の warn になる（古い理由が残らない側に倒した）
