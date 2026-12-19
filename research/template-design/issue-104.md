# #104 の決め方（catalog_answers のスキーマ、行列の行、種別ごとの発行方式、上限なし、IdP ごとの client_auth）

> **LLM（Claude）による判断と、道具での確かめ。人による検証ではない**（#20）。

- 出どころ：#64 の確かめ（`issue-64-walkthrough.md`）で、案内だけでは直せないと分かった 5 つの欠け
- 選び方：issue が選択を残したところは、**機械で確かめられ、人（レビュアー・作成者）に渡す判断が増えない方**を選んだ
- 作成者の決定（#64、2026-12-16）：`subject_states` は対策の**後**の姿を書き、`basis` にその対策を書く。足した 2 つの状態も同じ

## 結果

| # | 欠け | 決めたこと | 理由 |
| --- | --- | --- | --- |
| 1 | `catalog_answers.yaml` にスキーマが無い | `templates/registry/catalog_answers.schema.json` を足した。claim_lint（SCHEMA）とエディター（`schemas.js`）が検査し、`new_design.py` の骨組みと記入例に modeline を置いた | **キーの名前と型だけ**を見る。回答の有無・値の選択肢・理由の長さは、すでに規則（R2・R4・R6・R9・L13・L73・ACCEPT）が規則の ID と重大度（Lite で warn）つきで出す。スキーマでも見ると、同じ欠けが 2 度出て、Lite の warn が SCHEMA の error に変わる。骨組みの空の値（null・空文字）もスキーマを通す（TODO の指摘が 1 行ごとに増えない）。`questions` の各問いの中だけは知らないキーを許した（凍結した測定の記録 control-b・seeded-d に、`note` の「: 」で分かれたキーがある） |
| 2 | 行列にログアウト・委任の取り消しの行が無い | **足した**：`subject-states/logout`・`subject-states/delegation-revoked`（9 状態・63 セル）。マイナーの版（0.3.0）で足した行として `asked_from` と一覧の `_added` を持たせ、R4 は台帳の版が 0.3.0 の間は未回答を warn、次のマイナーの版から error（イベントの R2 と同じ。`catalog_check.py` の ASKED が `_added` の外の `asked_from` を拒む） | パイロットの中心の脅威（B12・C9）で、R4 のセルとして機械で網羅を確かめられる。足さないと、書く場所が 00_core の 9.1・9.2 と目録に散り、網羅は人が見るしかない |
| 3 | 発行方式が設計書に 1 つで、種別ごとに書けない | **足さない** | 種別ごとに違った発行は、今の列で書けて、規則が見る：IdP ごとの違いは `exceptions`、入口の作り直しは `kind: reissue` のホップと内部トークンの行、交換は `grants` と `kind: exchange` のホップ（L16・L56・L62〜L64）、送信者制約は目録の行の `sender_constraint`。種別ごとの列を足すと同じ事実を 2 か所に書けて、食い違いを見る規則とレビューの手間が増える。`registry/README.md` の 7.1 に書いた |
| 4 | 「上限なし」を表す値が無い | `propagation_delay` に `unbounded` を足した（任意の値の追加でマイナー）。L5 は、`volatility` が秒数なら error | 人手の経路のように上限の約束が無い遅れを、大きな秒数で書く・空にする、の迷いが無くなり、許す時間との比較は L5 が機械で行う。`max_lifetime` には足さない（寿命の上限は L23 が求めるもので、上限の無いトークンは設計として認めない） |
| 5 | IdP ごとの `client_auth` の一覧が無い | **載せた**：`tools/claim_lint/idp_client_auth.yaml`（Keycloak・Entra ID・Okta・Cognito・Auth0。文書の URL と確かめた日 2026-12-19）。新しい規則 L75（warn）が、IdP で使う方式（`exceptions` を含む）が一覧に無いと指摘する | 一覧があれば、書き手が文書を探す手間と、レビュアーが方式を確かめる手間が減り、照合は機械が行う。文書に無い方式（`not_found`）を製品が拒むとは限らないので warn。プランなどの条件（`conditions`）は見ない |

## 当てた結果

| 設計書 | 前（main） | 後 | 差 |
| --- | --- | --- | --- |
| 記入例 A（Full） | error 0・warn 3・info 6 | 同じ | 足した 2 状態を答えた（使う 5 層 × 2）。L75 の機会 1（指摘 0） |
| 記入例 B | error 0・warn 7・info 31 | 同じ | 足した 2 状態を答えた（7 層 × 2）。L75 の機会 1（指摘 0） |
| パイロット B・C（凍結） | — | 同じ | 記録の版 0.2.0 より後の状態を問わない（FROZEN の info に名前を出す）。`render --check` も通る |
| 測定の 8 つの設計書（`calibration_check.py`） | — | warn +2 ずつ（R4 の 2 状態） | 測った後の規則として `LINT_LATER` と `RENDER_DRIFT`（design.md の sha256）に載せた。組 2 は design.md だけを載せられるようにした |
| スキーマ | — | 13 の `catalog_answers` のファイルと骨組みが通る | — |

## 残したこと

- 台帳の版を 0.4.0 に上げると、足した 2 状態の未回答が error になる。そのとき、測定の 8 つの設計書（変えられない）は C2 の「error 0」を満たさなくなるので、版を上げる PR で、測定の記録の扱い（凍結の記録と同じく問わないか）を決める
- 足した 2 状態の製品の列（Keycloak 26.8・Auth0）は「文書で確かめていない」。確かめたら行列を直す
- IdP ごとの一覧は LLM のセッションが読んだ文書の要約から作った（Okta の mTLS の条件は、ページの原文でなく要約から）。人による確かめは #20
