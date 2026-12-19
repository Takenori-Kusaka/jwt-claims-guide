# 点検の記録：claim_lint import／drift（Keycloak の設定と台帳のずれ）（#30、PR #47）

- 点検：作成とは別の LLM のセッション（Claude）が、読むだけの点検をした（2026-12-16）。対象は main の d3aa98c。`git archive` の写しで drift を流し、リポジトリは変えていない
- PR #47 の独立点検（2026-11-23）は、PR のコメントにある。この記録は、その指摘と反映を写し、上の点検を足したもの
- 人による点検は未実施（#20）。作成者が 1 日以上空けた見直しも未実施
- 区分は 誤り／過大／不一致／曖昧（`templates/CONTRIBUTING.md` の 2.）

## 点検した件数

| 対象 | 件数 |
| --- | --- |
| #30 の完了基準（完了の定義を除く） | 2/2 を満たす |
| シナリオ A の drift を写しで流し直した（error・warn・info の件数、D13 の 4 つのクライアント） | 1/1 一致（error 0・warn 0・info 1） |
| DRIFT.md の 3. の規則 D0〜D14 と `drift.py` の規則 | 15/15 一致 |
| Keycloak 26.8.0 の実測の値（AT 300 秒・認可コード 60 秒・SSO Idle 1800 秒・SSO Max 36000 秒・Revoke Refresh Token false・Max Reuse 0・既定の署名 RS256）と `fresh-realm.*.json` | 7/7 一致 |
| K2・K10 の実測（`templates-mvp-facts.md`）と `fresh-realm.defaults.json` | 2/2 一致 |
| K15（D10 の根拠）と Keycloak 26.8.0 の文書の原文（`con-role-scope-mappings.adoc`、タグ 26.8.0） | 1/1 一致（非推奨・全クライアントで無効に・Full Scope Disabled の executor） |
| 仕様の節（`C-at-hash` の OpenID Connect Core 1.0 §3.1.3.6・§3.1.3.8 とアンカー） | 2/2 正しい |
| 数値（`C-at-hash` の max_bytes 43 = SHA-512 の左半分 32 バイトの base64url、見本 22 文字 = 保存した ID トークンの at_hash） | 2/2 正しい |
| 保存したトークン 3 つのヘッダー（RS256・`at+jwt`／`JWT`）と寿命（exp − iat = 300） | 3/3 一致 |
| DRIFT.md が引く調査（`claims_as_code_design.md` の 5.） | 1/1 あり（drift のリスクの節） |
| DRIFT.md のパス | 8/8 あり |
| PR #47 の独立点検の指摘 | 8/8 を反映か範囲として明記（下の表） |

IdP の値は Keycloak だけ。Auth0・Entra などの値は、この成果物に無い。

## 指摘と反映

PR #47 の独立点検（[判定：要修正](https://github.com/Takenori-Kusaka/jwt-claims-guide/pull/47#issuecomment-7094195182)）。反映は 5301f15（[対応の表](https://github.com/Takenori-Kusaka/jwt-claims-guide/pull/47#issuecomment-7094561728)）。**対応の後の再点検は無い。**

| 対象 | 区分 | 指摘 | 直し方 |
| --- | --- | --- | --- |
| `drift.py`（Audience の値） | 誤り | Audience マッパーを既定のスコープに移す・値を変えると、AT の比較が黙って外れる | スコープのマッパーからも aud を読み、ID トークンの宛先は AT の比較にも入れた。`test_audience_mapper_moved_to_a_default_scope_still_compares_the_at`・`test_audience_value_change_is_detected_and_the_at_stays_compared`・`test_no_client_for_an_access_token_type_is_d0`（5301f15） |
| `drift.py`（D9） | 誤り | 受け手の saas-api で Standard token exchange を ON にしても info だけ | AT の aud にある受け手のクライアントでも D9 を見る。`test_token_exchange_on_the_resource_client_is_detected`（5301f15） |
| `drift.py`（D4） | 不一致 | aud の値を比べていない。発行側スキーマの aud が maxLength だけ | aud の値の集合を比べ、発行側スキーマの aud を enum にした（5301f15） |
| `drift.py`（D5） | 不一致 | Remember Me で寿命が延びても出ない | `*RememberMe` を取り込んだ。`test_remember_me_extends_the_compared_lifetimes`（5301f15） |
| `drift.py`（D3・D4） | 曖昧 | クライアントのロールのマッパー、属性の読み元の変更を見ない | D4・D3 で見る。`test_client_role_mapper_values_are_checked`・`test_source_attribute_change_is_detected`（5301f15） |
| `drift.py`・DRIFT.md | 曖昧 | 無効なクライアント、軽量 AT の cnf の誤検知、固定値・属性の中身の変更 | 前の 2 つは直した（`test_disabled_clients_are_not_compared`・`test_lightweight_token_does_not_expect_cnf_without_sender_constraint`）。後の 2 つは DRIFT.md の 4. に、静的にも D14 でも見ないと書いた |
| DRIFT.md:45（当時） | 過大 | 「1 つずつ一致することをテストで確かめた」は、マッパーなしのクレームでは循環した確かめ | 独立した確かめはマッパーの部分と再現だけ、と書き直した（DRIFT.md の 1.） |
| `templates/examples/scenario-a/claims.yaml` の `C-at-hash` | 不一致 | `configurable_by` と note の食い違い | note に、載せるかは誰も変えられず、platform・tenant_admin は値の長さ（署名のアルゴリズム）を変えられる、と書いた |

この点検での新しい指摘は無い。

## 反映しなかった指摘

- tenant_id の固定値（t1 → t2）と、属性の名前を変えない中身の変更は、検出しない。台帳に値とレルムの対応を書く列が無いため。DRIFT.md の 4. に範囲として書いた（独立点検は「範囲の明記で足りる」とした）

## 残ること

- 対応（5301f15）の後の、別のセッションによる再点検は無い。この点検は対応の結果をテストの名前と DRIFT.md で確かめただけで、変異を入れて再現はしていない
- 比べたのは Keycloak 26.8.0 のレルム t1 だけ。誤検知の率はこの 1 件でしか測っていない（DRIFT.md の 6.）
- K2 の管理画面での新規作成の既定値は、確かめていない
- `keycloak_implicit.yaml` は版が変われば変わりうる。版を上げたら測り直す

- 作成方法：本資料は生成AI（Claude）を使って作成しました。LLM による整理で、人による検証ではありません
