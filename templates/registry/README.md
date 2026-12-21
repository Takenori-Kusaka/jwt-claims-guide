<!-- template_version: 0.3.0 -->
# クレームの台帳（v1）

クレームの台帳を、人が読めて機械で検査できる形にしたものです（#3）。v0（#16 の縦の一本）で分かった過不足（[`research/template-design/v0-columns.md`](../../research/template-design/v0-columns.md)）と、#11 のレビュー記録の指摘を反映しました。スキーマの版は `template_version` 0.3.0 です（`$id` の末尾 `/v0.3.0`）。テンプレート一式の最初の公開版（`templates-v1.0.0`）までは 0.y.z で数えるので、「台帳 v1」は 0.2.0 から始まるスキーマを指します。0.3.0（#58）は、複数の IdP と入口での作り直しを書くための任意の列を足した版で、0.2.0 で書いた設計書はそのまま通ります（3.5 の「0.2.0 からの移行」）。

- 1. ファイル
- 2. 縮小 Lite の印
- 3. 列の一覧（台帳・トークン目録・発行方式の選択・ホップ・複数の IdP と入口での作り直し）
- 4. スライド 134 の 12 項目と台帳の列
- 5. 設計のチェックリスト（スライド 61）と台帳の列
- 6. 寿命の 4 つの層
- 7. 発行方式の選択と、台帳で必要になるもの（7.1 値の選び方）
- 8. 改ざん防止と流出防止（JWS と JWE）
- 9. 「何のデータか」の語彙（data_category）
- 10. SD-JWT VC のクレームのメタデータとの対応
- 11. 組織の名前空間の持ち主
- 12. ケーススタディとの照合
- 13. カタログへの回答の書き方（該当／対象外・subject_states・pairwise）
- 14. 作成方法と点検状況

## 1. ファイル

| ファイル | 中身 | 検査 |
| --- | --- | --- |
| `claims.schema.json` | 台帳（`claims.yaml`）の行の形 | JSON Schema 2020-12。どの判断の行でどの列を埋めるかの大部分は claim_lint の R1（規則の ID つきで出すため）。スキーマでも、採用・却下の理由の 2 つ以上、配列の `max_items`、却下の `rejection_kind`、識別子の `identifier_properties`、`confidential_from` に対する `confidentiality_measure` を強制する |
| `token_types.schema.json` | トークン目録（`token_types`）と発行方式の選択（`issuance_profile`）、R8 の入力（`size`） | 同上。`kind` は `templates/catalog/token_kinds.yaml` の 17 種類（`tools/catalog_check.py`） |
| `hops.schema.json` | 経路のホップごとの宣言（`hops.yaml`）。slide:p06-narrow-downstream の「下流ほど絞る」 | 同上。参照の実在は claim_lint の REF |
| `catalog_answers.schema.json` | カタログへの回答（`catalog_answers.yaml`）の節のキーと型（#104） | JSON Schema 2020-12。キーの名前と型だけ。回答の有無・値・理由は claim_lint の網羅の規則（13.） |
| `questions.yaml` | 問いの一覧。台帳の `answers`・`does_not_answer` と、設計書の「問い × 仕組み」（#4）の行 | 文言がスライドの本文と一致することを `tools/tests/test_registry_v1.py` で確かめる |
| `issuance_effects.yaml`・`issuance_effects.schema.json` | 発行方式の選択ごとに、台帳で必要になるもの（#6 の L62〜L64 の入力） | 条件の値がスキーマの列挙にあることをテストで確かめる |

記入例は [`templates/examples/scenario-a/`](../examples/scenario-a/)（`claims.yaml`・`token_types.yaml`・`hops.yaml`・`catalog_answers.yaml`）です。検査は次のとおりです。

```
python tools/claim_lint templates/examples/scenario-a          # スキーマ・R1〜R10・REF・スライドの参照
python tools/casestudy_check.py                                # ORG 行の名前と型、採否とケーススタディの判定の照合
```

YAML の 1 行目は `# template_version: 0.3.0`（0.2.0 で書いた設計書は 0.2.0 のまま）、2 行目が yaml-language-server の modeline です（`templates/CONTRIBUTING.md` の 4.）。

## 2. 縮小 Lite の印

関門 1 の判定「絞る」（`research/template-design/gate1.md` の 10.）で、Lite で手で書く欄を減らしました。列の一覧の右端の列は、その列の扱いです。

| 印 | 意味 |
| --- | --- |
| 手で書く | Lite でも書き手が書く。トークンに載せて受け手が読む行（`採用`・`既定どおり` で `consumers` が空でない行）の欄。R1 が必須にする列を含む |
| 手で書く（却下の行も） | 却下の行でも書く（却下の行は gate1.md の 10. で「今と同じ」） |
| 生成 | 手で書かない。IdP モジュール（#4 の `M_idp_keycloak`）・カタログ・`token_types`・既定の組み合わせから生成する（#19）。既定から外れたときだけ手で書く |
| Full のみ | Lite では書かない（任意の列）。Full の設計書と、その列を入力にする lint を使うときに書く |

ほかに、行の種類で減らす規則があります（gate1.md の 10.）。**列を減らす規則は、縮小 Lite（`claim_lint --profile lite`）だけのものです。Full（`--profile` を付けない）では、既定どおりで `consumers: []` の行にも、トークンに載せる行の必須の列をすべて書きます。**

- **既定どおりで `consumers: []` の行**（IdP が出すが誰も読まない行）：`name`・`namespace`・`type`・`shape`・`decision`・`rationale`・`refs`・`max_bytes`・`pii_category`・`carried_in` だけを書く（R8 の計算に要るもの）。v1 では、これに `data_category`・`confidential_from` を足す（R1 の必須。どちらも値が決まりやすい）
- **トークン目録の却下の行**：`kind`・`decision`・`rationale` だけ（スキーマも理由は `rationale` だけを求める）
- **単一値の `overflow_strategy`**：既定（`上限で固定（超えない値域）`）

`claim_lint --profile lite` の R1 は、この印に合わせて必須の列を減らします（#4。`tools/claim_lint/RULES.md` の「R1 の必須の列」）。

## 3. 列の一覧

根拠の列の書き方は `templates/CONTRIBUTING.md` の 1. によります。`author-proposal（#3）` は筆者の提案で、裏付けを探す追跡 issue が #3 です。ケーススタディの列は `templates/casestudy-mapping.md` の 3. の対応（同じ／一部／意味が違う／列なし）で、台帳の側から引けるように写しました。

### 3.1 台帳（`claims.yaml` の `claims[]`）

#### 定義

| 列 | 見出し | 意味 | ケーススタディの列（区分） | 根拠 | 縮小 Lite |
| --- | --- | --- | --- | --- | --- |
| `id` | 行の ID | `C-` で始まる台帳の行の ID。ほかのファイル（ホップ・トークン目録）から参照する | `id`（列なし。`catalog_refs` で参照） | author-proposal（#3） | 手で書く（却下の行も） |
| `name` | 名前 | JSON に現れる名前（名前空間を除く）。接続元の値は、認証時の値と分かる名前にする | `name`（一部） | slide:p11-registry-fields、slide:p06-access-context | 手で書く（却下の行も） |
| `namespace` | 名前空間 | 名前空間のオブジェクトの名前。最上位は `null`。運び方は最上位の `namespaces[].style` | `name`（一部。`.` で分ける） | slide:p04-namespace、slide:p04-namespace-object-example | 手で書く（却下の行も） |
| `catalog_refs` | ケーススタディの行 | ケーススタディの一覧表の行（コミットつき）。名前と型の正はそちら。記入例ではすべての行に書く（`tools/casestudy_check.py`）。同じ ID を 2 つの行から参照しない。組織の名前空間の行は ORG の行を参照する | `id`（列なし） | `templates/casestudy-mapping.md` の 1.、v0-columns.md の 1. #1、PR #37 の独立点検 | 手で書く（却下の行も） |
| `catalog_refs_reason` | 一覧表に行が無い理由 | `catalog_refs: []` のときの理由（スキーマで必須） | なし | PR #37 の独立点検、author-proposal（#3） | 手で書く（却下の行も） |
| `registered_ref` | 登録の参照 | IANA に登録された名前を使うときの登録の参照 | `source_kind`・`source`・`url`・`is_custom`（一部） | slide:p02-name-categories、IANA JWT Claims registry | 手で書く |
| `idp_defined` | IdP が決めた名前 | 名前を決めたのが組織ではなく IdP の製品であること（Entra の `tid`・`oid`、Okta の `uid`・`cid`、Cognito の `token_use`・`cognito:groups`、Keycloak の `realm_access` など）。`{idp: <catalog_answers.yaml の idp の name>}`。入口がその IdP のトークンから読み、名前のまま下流へ渡さない行に書く。名前空間なしの未登録名でも L1b が error にしない条件は 3.5 | `source_kind`（一部） | slide:p03-entra-oid-tid、slide:p03-cognito-token-use、slide:p03-absorb-idp-differences、RFC 7519 §4.3。名前ごとの出どころ（IdP の文書の URL と確かめた日）は `tools/claim_lint/idp_claims.yaml` | Full のみ |
| `type` | 型 | 1 つの値（配列なら要素）の JSON の型。1 つに固定する | `value_type`（同じ） | slide:p04-type、slide:p11-registry-fields | 手で書く（却下の行も） |
| `shape` | 形 | 単一・配列・空白区切りの文字列（scope）。受け手が読み方をずらさない。配列と空白区切りは `max_items` が必須（スキーマ）。空白区切りの `max_bytes` は文字列全体の上限 | `multiplicity`（一部） | slide:p04-shape、slide:p02-scope、RFC 9068 §2.2.3（scope の形は RFC 8693 §4.2 に委ねている）、RFC 8693 §4.2 | 手で書く |
| `allowed_values` | 形式と許容値 | 正規表現・列挙・最小・最大・形式 | `comparison`・`vocabulary`（列なし） | slide:p11-registry-fields（「形式・許容値」）、NIST SP 800-162 §2.4.2（スライドの引用） | Full のみ |
| `value_vocabulary` | 値の語彙 | 組織が持つ値の語彙（roles・groups・acr の値・authorization_details の type）と持ち主。`levels` は値ごとの水準（acr の `mfa` → AAL2 など）。`used_by` は authorization_details の type ごとに読む受け手（ホップの `to` の名前。R16 が宛先ごとの絞り込みに使う）。採用した acr には `levels` を全値に、authz の roles・groups・entitlements と acr には語彙を R13 が求める | `vocabulary`（列なし） | slide:p02-roles-groups-entitlements、slide:p02-auth-strength-session、RFC 9396 §2 | Full のみ |
| `description` | 意味 | 何を表すか | `purpose`（一部） | slide:p11-registry-fields、slide:p02-check-before-creating | 手で書く |
| `not_meaning` | 意味しないこと | 何を意味しないか（azp は client_id ではない、email_verified は本人確認ではない など） | `purpose`（一部） | slide:p11-registry-fields、slide:p02-registered-claims | 手で書く |
| `absent_semantics` | 無いときの意味 | 無い・null・false・空配列・空文字の意味。上限で消えうるクレームを「所属なし」と読まない | なし | slide:p04-absent-null-false-empty、slide:p03-entra-scp-roles-groups、v0-columns.md の 1. #3 | Full のみ |
| `flat_alias` | フラットな別名 | ネストを扱えない IdP 向けの、同じ内容のフラットな名前 | なし | slide:p04-namespace、slide:p04-namespace-object-example | Full のみ |
| `paired_id` | 対になる ID | 名前のクレームと対で出す、変わらない ID のクレームの行 | なし | slide:p04-immutable-identifiers、slide:p00-incident-signature-valid | Full のみ |
| `composite_format` | 合成の識別子の書式 | 部分・区切り文字・区切り文字の退避。発行者が決めて公開する | なし | slide:p04-immutable-identifiers | Full のみ |
| `value_normalization` | 値の正規化 | 大小・Unicode の正規化・前後の空白。書き手が一度だけ行い、受け手の比べ方を決める | `comparison`（列なし） | slide:p04-case-and-characters | Full のみ |
| `prior_art_search` | 作る前に探した記録 | 探した場所と、近い既存のクレームを使わない理由 | `synonym_group`（列なし。照合の入力になりうる） | slide:p02-check-before-creating | Full のみ（共有クレームは追加前の 25 問で書く） |
| `path` | パス（SD-JWT VC） | SD-JWT VC のクレームのメタデータの `path`。同じ名前・同じ意味 | なし | draft-ietf-oauth-sd-jwt-vc-27 §5.6 | Full のみ |
| `mandatory` | 必須（SD-JWT VC） | 同 `mandatory`（既定 false） | なし | draft-ietf-oauth-sd-jwt-vc-27 §5.6 | Full のみ |
| `sd` | 選択的開示（SD-JWT VC） | 同 `sd`（always・allowed・never。既定 allowed） | なし | draft-ietf-oauth-sd-jwt-vc-27 §5.6 | Full のみ |
| `display` | 表示ラベル（SD-JWT VC） | 同 `display`（locale・label・description・dir。dir は ltr・rtl・auto で、省略時は auto） | なし | draft-ietf-oauth-sd-jwt-vc-27 §5.6.2・§5.5 | Full のみ |
| `embedded_token` | 中に入れたトークン | クレームの値がトークンそのもの（入れ子）なら、そのトークン目録の ID。Txn-Token に外部のアクセストークンを入れるのを L43.embedded が warn にする（draft-ietf-oauth-transaction-tokens-11 §13.4）。2026-12-19 に足した任意の列（core-6 の 2 回目） | なし | slide:p06-transaction-tokens | 手で書く |

#### 判断

| 列 | 見出し | 意味 | ケーススタディの列（区分） | 根拠 | 縮小 Lite |
| --- | --- | --- | --- | --- | --- |
| `decision` | 採否 | 採用・却下・既定どおり（IdP が既定で出すものをそのまま受ける） | `judgement`（一部。`casestudy-mapping.md` の 4.） | #3 の本文、slide:p11-registry-fields | 手で書く（却下の行も） |
| `rejection_kind` | 却下の種類 | 代替あり・不要・禁止・IdP が出さない。却下の行だけ（スキーマで必須） | `judgement` の不採用の 3 つ（一部） | `casestudy-mapping.md` の 4.、v0-columns.md の 1. #14 | 手で書く（却下の行も） |
| `alt` | 代わりのクレーム | 却下・代替ありで代わりに使う行 | `alt`（同じ） | `casestudy-mapping.md` の 4. | Full のみ |
| `rationale` | 理由 | 採用は「どう使うか」、却下は「何ができなくなるか」 | `use_or_loss`（一部） | #3 の本文、#11 の目的（「検討したか」で残す） | 手で書く（却下の行も） |
| `assumption` | 前提 | その判断が成り立つ前提 | `condition`（一部） | #3 の本文、`templates/CONTRIBUTING.md` の 2.「対象外の書き方」 | 手で書く（却下の行も） |
| `revisit_trigger` | 見直しの条件 | 前提が崩れる条件 | `revisit`（同じ） | #3 の本文 | 手で書く（却下の行も） |
| `refs` | 根拠 | 根拠（版付き。ASVS は書かない） | `source`・`url`・`guide_part`（一部） | `templates/CONTRIBUTING.md` の 1. | 手で書く（却下の行も） |

採用（既定からの逸脱）と却下の行は、`refs`・`assumption`・`revisit_trigger` のうち 2 つ以上を書きます（スキーマと R1 の両方で検査する）。

#### 目的

| 列 | 見出し | 意味 | ケーススタディの列（区分） | 根拠 | 縮小 Lite |
| --- | --- | --- | --- | --- | --- |
| `answers` | 答える問い | `questions.yaml` の問いの ID | なし | slide:p05-one-request-carries、slide:p10-four-questions、#18 | Full のみ（Lite は設計書の「問い × 仕組み」で書く） |
| `does_not_answer` | 答えない問い | 答えに使ってはいけない問い（入れ子の act を今の代理者に使わない など） | なし | RFC 8693 §4.1、#18 の L12 | Full のみ |
| `usage` | 用途 | identifier・authz・display・protocol。名前は表示だけに使い、照合は対の ID で行う | `authz_use`（一部） | slide:p02-claims-by-purpose、slide:p04-immutable-identifiers、v0-columns.md の 1. #2 | 手で書く |

#### 発行

| 列 | 見出し | 意味 | ケーススタディの列（区分） | 根拠 | 縮小 Lite |
| --- | --- | --- | --- | --- | --- |
| `issuers` | 付与してよい発行者 | このクレームを付けてよい `iss`。受け手はこれ以外からの値を信じない | なし | slide:p11-registry-fields、slide:p04-single-issuer | 生成 |
| `upstream_issuer` | 上流の発行者 | 中継・ブローカー・宣言的な写像で上流の値を写すときの、上流の `iss` と正規化の規則 | なし | slide:p02-saml-attributes、slide:p03-absorb-idp-differences、slide:p11-translation-layer | Full のみ |
| `authoritative_writer` | 段ごとの書き手 | 書き手の段（`stage`）ごとに 1 つの書き手と、その設定を変えられる者（`configurable_by`） | `writer`（一部） | slide:p00-claims-are-contracts、slide:p06-stage-map、gate1.md の 5.（A01） | 手で書く |
| `stage` | 書き手の段 | クレームを書く段：① 認証時（IdP）・② 発行時のフック・③ 入口・④ サービス間・⑤ 追加認証・⑥ 承認・同意（`authoritative_writer`・`modifiers` の中。対応表の段階（core・full）とは別） | なし | slide:p06-stage-map | 手で書く |
| `writer` | 書き手 | その段で値を書く部品・サービス（IdP・発行時のフック・入口など。`authoritative_writer`・`modifiers` の中） | `writer`（一部） | slide:p06-stage-map | 手で書く |
| `configurable_by` | 設定を変えられる者 | platform・tenant_admin・end_user・client・caller（`authoritative_writer`・`modifiers` の中。トークン目録の `lifetime_set_by` も同じ値） | `writer`（一部） | gate1.md の 5.（A01、L31 の拡張） | 手で書く |
| `writer_ref` | 書き手の発行者 | 書き手がどの発行者か（`authoritative_writer`・`modifiers` の中）。catalog_answers の idp の名前、交換・作り直しの exchanger、入口のホップの行き先のどれか。組織のクレームを発行者でないサービスが書くのを L4.writer_ref が warn にする。2026-12-19 に足した任意の列（core-6 の 2 回目） | `writer`（一部） | slide:p04-single-issuer、slide:p06-flow-multitenant-saas | 手で書く |
| `modifiers` | 追加・抑止・上書きをする者 | 書き手の後に値を足す・消す・上書きする者（フック・入口） | `writer`（一部） | #3 の本文、v0-columns.md の 2. | Full のみ |
| `action` | すること | 追加・抑止・上書きのどれか（`modifiers` の中） | `writer`（一部） | #3 の本文、v0-columns.md の 2. | Full のみ |
| `provenance` | 値の出どころ | 発行者が確かめた値・管理者が設定した値・本人が編集できる値・呼び出し側の申告 | `writer`（一部） | slide:p04-split-by-writer、slide:p11-registry-fields（「書ける者」） | Full のみ |
| `issue_events` | 発行イベント | カタログ（`templates/catalog/issue_events.yaml`）のイベントの ID | なし | #2、slide:p06-stage-map | 生成 |

#### データ源

| 列 | 見出し | 意味 | ケーススタディの列（区分） | 根拠 | 縮小 Lite |
| --- | --- | --- | --- | --- | --- |
| `source_system` | データ源 | 値の権威ある情報源。IdP の手前に元のデータ（人事の台帳など）があるときは、IdP でなく元のデータと、IdP に届くまでの経路（SCIM・人事の連携・人手）を書く。その遅れは `volatility`・`propagation_delay` の秒数に含める（#63。パイロット #9 の O5） | なし | slide:p11-registry-fields（「鮮度」）、slide:p11-ownership | 手で書く |
| `verification_method` | 値の確かめ方 | データ源の値をどう確かめるか（所属はメールのドメインだけで付けない など）。authz・identifier の行でメールのドメインから付けると書けば R17 の warn | なし | slide:p03-keycloak-aud-lightweight、NIST IR 8112 §3.1（スライドの引用） | Full のみ |
| `identity_verified` | 本人確認済みか | 本人確認で確かめた値なら true（任意）。true の行は `path` で verified_claims の下に置く。人の属性（name・birthdate など）を authz・identifier に使う行では R17 が求める（warn） | なし | slide:p02-keys-events-identity-assurance、OpenID Connect for Identity Assurance 1.0 §5.1 | Full のみ |
| `last_verified` | 最後に確かめた日 | データ源の値を確かめた日 | `checked_on`（意味が違う：出典を開いた日） | NIST IR 8112 §3.2.1（スライドの引用）、`casestudy-mapping.md` の 3. | Full のみ |
| `source_max_length` | データ源の長さの上限 | データ源の欄の上限と単位（バイト・UTF-16 の単位・符号位置）。`max_bytes` の根拠 | `limit`（一部） | gate1.md の 5.（A11） | Full のみ |

#### 寿命と鮮度

| 列 | 見出し | 意味 | ケーススタディの列（区分） | 根拠 | 縮小 Lite |
| --- | --- | --- | --- | --- | --- |
| `volatility` | 反映までに許す秒数 | **何の変化を、何秒まで許すか**：このクレームの値の元になる事実（ロールの付与と剥奪、部署の異動、委任・同意の取り消し、テナントの停止など）が出どころ（`source_system`）で変わってから、受け手がもとの値で判断しなくなるまでに、要求が許す最大の秒数（0 以上の整数）。トークンを作り直したかどうかではなく、元になる事実の変化で数える。要求の側の許容で、設計の今の遅れ（`propagation_delay`）とは別の値（要求に数値が無いときの決め方は `templates/00_core.md` の 9.2）。`0` は「変わったら即時に反映が要る」。元になる事実がトークンの寿命の間に変わりえないもの（`exp`・`jti` のようなトークンごとの値、`sub` のような不変の識別子）だけを `never` と書き、`0` と書かない（#19 の PR #39 で分けた）。トークンごとに決まる値でも、元になる許可を取り消せるもの（`scope`・`authorization_details`・`act`）は `never` にせず秒数を書く（#64）。載るトークンの受け入れの上限（`max_lifetime`＋`max_clock_skew`）と比べる（L5） | `mutability`（一部） | slide:p04-token-is-snapshot、slide:p08-four-lifetimes、slide:p08-stale-claims | 手で書く |
| `recompute_trigger` | 再計算の契機 | login・refresh・exchange・reissue・never。リフレッシュ（I02）に「該当」と答えた設計で、その発行の種別に載る独自クレームには R13 が求める（フックが再実行されるかを IdP ごとに確かめて書く） | `freshness`（一部） | slide:p08-stale-claims、slide:p08-reissue-triggers、slide:p02-auth-strength-session | 生成 |
| `propagation_delay` | 反映の遅れ（秒） | 変化が受け手に届くまでの最悪の秒数。経路に約束した上限が無い（人手・期限の無い同期）ときは `unbounded`（上限なし。#104。`volatility` が秒数なら L5 が error） | なし | slide:p08-stale-claims、slide:p11-registry-fields（「反映までの遅れ」） | 生成 |
| `on_revoke` | 剥奪の反映手段 | 剥奪したときにどの手段で反映するか | なし | slide:p01-self-contained-vs-reference、slide:p08-revocation-propagation | 手で書く |

#### 伝搬と照合

| 列 | 見出し | 意味 | ケーススタディの列（区分） | 根拠 | 縮小 Lite |
| --- | --- | --- | --- | --- | --- |
| `carried_in` | 載るトークン種別 | トークン目録の ID。ホップは `hops.yaml` | `token`（一部） | #3 の本文、v0-columns.md の 1. #1 | 手で書く（却下の行は書かない） |
| `consumers` | 許可された受け手 | 読んでよいサービス（契約。誰も読まないなら `[]`） | なし | slide:p11-registry-fields、slide:p11-why-govern | 手で書く |
| `consumer_access_path` | 受け手の読み方 | 受け手がどの部品で読むか（ライブラリ・入口のヘッダー・メッシュ・CEL など） | なし | slide:p04-design-checklist（「ツール」） | Full のみ |
| `consumer` | 受け手 | 値を読むサービスの名前（`consumer_access_path`・`consumers_migration` の中） | なし | slide:p04-design-checklist（「ツール」） | Full のみ |
| `via` | 読む部品 | token_library（トークンのライブラリ）・gateway_header（入口が付けたヘッダー）・mesh_policy（メッシュのポリシー）・cel・jsonpath・sdk・other（`consumer_access_path` の中） | なし | slide:p04-design-checklist（「ツール」） | Full のみ |
| `consumers_migration` | 受け手の移行状況 | 新しい形への移行の、受け手ごとの状態 | なし | slide:p11-change-procedure | Full のみ |
| `on_missing` | 欠落時の挙動 | 拒否・既定値・無視（意味は `absent_semantics`） | なし | slide:p04-reject-missing-required、slide:p04-absent-null-false-empty | 手で書く |
| `restrictive` | 制限のクレームか | true なら、トークンが許すことを狭めるクレーム（`ip_allow`・上限など）。知らない受け手は無視するので（RFC 7519 §4）、無視されると権限が広がる。全受け手の `enforced_at` と `on_missing: 拒否` を求める（claim_lint の L60、warn）。2026-12-19 に足した任意の列 | なし | slide:p11-pre-add-questions-2（問 19）、RFC 7519 §4 | 手で書く |
| `absent_effect` | 無いときに許すこと | 認可のクレームが無いときに拒否しない（`on_missing` が拒否でない）とき、何を許すか：grants_nothing（このクレームの分は何も許さない）・grants_default（既定の権限）・grants_all（すべて）。grants_default・grants_all は fail-open で、L37.absent_effect が warn にする。自由記述の `absent_semantics` を判定できる形にした列。2026-12-19 に足した任意の列（core-6 の 2 回目） | なし | slide:p04-absent-null-false-empty、slide:p03-custom-claim-injection、slide:p07-data-layer-checklist | 手で書く |
| `enforced_at` | 照合する場所 | どのサービスが何と何を照合するか。任意の `against`（何と照合するか：iss・aud・api_config（受け手の側で固定した値）・data_layer（保存データ）・other_claim（`with` に台帳の ID）・format（型と長さだけ））は #6 で足した。L9・L31 は、テナントの管理者などが書ける値を、その人が書けないもの（iss・API の設定・データ層）と照合しているかをこれで見る | `checks`（一部。ケースの ID は `evidence`） | #3 の本文、#18 の L11、#6 の L9・L31（author-proposal、tracking #6） | 手で書く |
| `service` | サービス | 照合するサービスの名前（`enforced_at` の中） | `checks`（一部） | #3 の本文 | 手で書く |
| `check` | 確かめること | そのサービスが何と何を照合するか（文。`enforced_at` の中） | `checks`（一部） | #3 の本文 | 手で書く |
| `against` | 照合の相手 | iss・aud・api_config・data_layer・other_claim・format（`enforced_at` の中。意味は `enforced_at` の行） | なし | #6 の L9・L31（author-proposal、tracking #6） | 手で書く |
| `with` | 照合するクレーム | `against` が other_claim のときの、台帳の行の ID（`enforced_at` の中） | なし | #6 の L9・L31（author-proposal、tracking #6） | 手で書く |

#### サイズ

| 列 | 見出し | 意味 | ケーススタディの列（区分） | 根拠 | 縮小 Lite |
| --- | --- | --- | --- | --- | --- |
| `max_bytes` | 最大バイト数 | 1 つの値の最悪の UTF-8 のバイト数（JSON の退避の後、文字列の引用符を除く） | `limit`（一部） | slide:p04-size-budget、RFC 7515 §2（R8） | 手で書く |
| `max_items` | 最大要素数 | 配列の最悪の要素数（配列ならスキーマで必須） | `limit`（一部） | slide:p04-size-budget、slide:p02-roles-groups-entitlements | 手で書く |
| `typical_items` | 典型の要素数 | 典型の件数。上限に近ければ集約の兆候 | なし | slide:p05-role-explosion | Full のみ |
| `overflow_strategy` | あふれたときの方針 | 発行を失敗させる・問い合わせに切り替える・上限で固定。**切り詰め（truncate）は書けない** | `limit`（一部） | slide:p04-size-budget、slide:p04-carry-or-query、slide:p06-edge-exchange | 手で書く |

#### 保護（JWS と JWE）

| 列 | 見出し | 意味 | ケーススタディの列（区分） | 根拠 | 縮小 Lite |
| --- | --- | --- | --- | --- | --- |
| `confidential_from` | 読まれてはいけない相手 | browser・client・gateway・`hop:<サービス>`・logs・analytics・external_rp など。`[]` なら改ざん防止だけで足りる | なし | slide:p09-jws-is-readable、RFC 7519 §11.2 | 手で書く |
| `confidentiality_measure` | 秘匿の手段 | 載せない・派生値・参照・JWE のどれかと理由（`confidential_from` が空でなければスキーマで必須、空なら書けない） | なし | slide:p09-jwe-sd-jwt、slide:p09-minimize-derived | 手で書く |
| `integrity_until` | 署名の保護が外れる場所 | ヘッダー・DB のセッションの文脈・キュー・ログ・キャッシュに写した場所と、写した先の信頼境界 | なし | slide:p07-trust-boundary、slide:p06-header-forwarding、v0-columns.md の 1. #4 | 手で書く |
| `place` | 写した場所 | header・db_session・queue・log・cache・trace（`integrity_until` の中）。trace は W3C Trace Context の traceparent・tracestate とトレースの属性で、個人を識別するクレームを写すのを L6.trace が warn にする（W3C Trace Context §6.2）。trace は 2026-12-19 に足した値 | なし | slide:p06-audit-trail | 手で書く |

#### 個人情報と「何のデータか」

| 列 | 見出し | 意味 | ケーススタディの列（区分） | 根拠 | 縮小 Lite |
| --- | --- | --- | --- | --- | --- |
| `pii_category` | 個人情報の区分 | 個人情報保護法の区分（個人情報・要配慮個人情報・個人関連情報・仮名加工情報・該当なし） | `pii`（一部。語彙が違う） | slide:p09-jws-is-readable、slide:p11-registry-fields | 手で書く |
| `data_category` | 何のデータか | 固定した版の fideslang の data category のキー（または組織の子カテゴリ）。`pii_category` とは別の軸 | なし | `research/claims-as-code/report.md`、fideslang 3.1.4（9.） | 手で書く |
| `identifier_properties` | 識別子の性質 | stable・reassignable・pairwise・id_scheme。`volatility` とは別の性質（`usage: identifier` ならスキーマで必須） | なし | `research/claims-as-code/report.md`、slide:p04-immutable-identifiers、slide:p09-pairwise-identifiers | 手で書く |
| `recipients_external` | 外部の受け手 | 社外の受け手と目的 | なし | #3 の本文、slide:p09-checklist | Full のみ |
| `cross_border` | 越境移転 | 国外に移すか、移す国と根拠 | なし | #3 の本文 | Full のみ |
| `log_policy` | ログの方針 | 記録する・ハッシュ化して記録・記録しない | `log_policy`（一部。向きが違う） | slide:p09-logs-traces、slide:p11-registry-fields | 手で書く |

#### 定義の寿命と根拠

| 列 | 見出し | 意味 | ケーススタディの列（区分） | 根拠 | 縮小 Lite |
| --- | --- | --- | --- | --- | --- |
| `status` | 状態 | proposed・active・deprecated・sunset（定義の寿命）。書かない行は、lint（L72 の追加前の 25 問）では active とみなす（#73）。`claim_lint render` の寿命の表は、どの行にも書いていなければ「状態」の列を出さない | `status`（意味が違う：標準の状態） | slide:p11-registry-fields、slide:p11-change-procedure | 生成 |
| `sunset_on` | 廃止日 | deprecated の行の期限（L18） | なし | slide:p11-change-procedure | Full のみ |
| `owner` | 持ち主 | 意味・値・鮮度に責任を持つ部門 | なし | slide:p11-ownership、slide:p11-registry-fields | 手で書く |
| `change_controller` | 変更の管理者 | 登録名は仕様の発行元、組織のクレームは台帳の持ち主（11.） | `change_controller`（同じ：標準の行） | slide:p11-ownership、IANA JWT Claims registry（Change Controller の欄） | 生成 |
| `evidence` | 検証の記録 | `jwt-claims-casestudy@<コミット>:<ケース>`、テスト、設定へのリンク | `checks`（同じ） | `templates/CONTRIBUTING.md` の 1.（実測は根拠の種類に入れない） | Full のみ |
| `asvs_ids` | ASVS の項目 | 版付きの ASVS の ID（`v5.0.0-8.3.2`）。ASVS はここだけに書き、`refs` に書くとスキーマが拒む | なし | `templates/CONTRIBUTING.md` の 1. | Full のみ |
| `spec_version` | 依存する仕様の版 | 草案に依存する行の版（L14） | `status`（一部：草案の版） | #18 の L14 | Full のみ |
| `note` | 注記 | 機械が読まない補足 | `notes`（列なし） | author-proposal（#3） | Full のみ |

#### 最上位の項目（行ではないもの）

| 項目 | 意味 | 根拠 |
| --- | --- | --- |
| `scenario`・`casestudy_commit` | 記入例のシナリオと、参照するケーススタディのコミット | `casestudy-mapping.md` の 1. |
| `namespaces` | 名前空間ごとの運び方（object・flat_prefix）、持ち主、構造の版のクレーム（`namespace_version`。object ならスキーマで必須）、名前の割り当て方 | slide:p04-namespace、slide:p04-namespace-object-example、slide:p11-reserved-names |
| `data_category_vocabulary` | `data_category` の語彙の固定（fideslang、版・URL・CC BY 4.0・確かめた日） | 9. |
| `data_category_extensions` | 組織の子カテゴリ（`key` は `parent` の子。claim_lint の REF が確かめる） | 9. |

### 3.2 トークン目録（`token_types.yaml` の `token_types[]`）

`templates/catalog/token_kinds.yaml` の全種類に、採用・既定どおり・却下＋理由のどれかを付けます（JWT でないセッション・認可コード・不透明な RT も同じ目録に載せる）。

| 列 | 見出し | 意味 | 根拠 | 縮小 Lite |
| --- | --- | --- | --- | --- |
| `id` | 種別の ID | 台帳の `carried_in`・ホップ・カタログへの回答から参照する ID | author-proposal（#3） | 手で書く（却下の行も） |
| `kind` | 種類 | カタログの種類の ID（17 種類） | #2 の `token_kinds.yaml` | 手で書く（却下の行も） |
| `decision` | 採否 | 採用・却下・既定どおり | #3 の本文（トークン目録） | 手で書く（却下の行も） |
| `rationale` | 理由 | 却下と逸脱は必須 | #3 の本文 | 手で書く（却下の行も） |
| `assumption` | 前提 | 却下の前提（カタログへの回答と同じ前提を書く） | `templates/CONTRIBUTING.md` の 2. | Full のみ |
| `revisit_trigger` | 見直しの条件 | 前提が崩れる条件 | #3 の本文 | Full のみ |
| `refs` | 根拠 | 根拠（版付き） | `templates/CONTRIBUTING.md` の 1. | 手で書く |
| `purpose` | 役割 | 何のためのトークンか | #3 の本文（トークン目録） | 手で書く |
| `issuer` | 発行者 | 誰が発行するか | #3 の本文 | 手で書く |
| `aud` | 宛先 | 誰に向けたものか | #3 の本文、RFC 7519 §4.1.3 | 手で書く |
| `audience_claim` | aud の代わりに確かめるクレーム | IdP の AT が aud を持たないとき、受け手が宛先の確認に使うクレームの名前（Cognito の AT の `client_id`）。`required_claims` にその名前を書き、`aud` は書かない。IdP ごとに使える名前は `tools/claim_lint/idp_claims.yaml` の `audience_claim` に固定してある。L27 が読む（3.5） | Amazon Cognito Developer Guide「Verifying JSON web tokens」の Verify the claims（2026-11-25 に確認）、slide:p03-cognito-token-use | Full のみ |
| `holder` | 持つ者 | 誰が持つか | #3 の本文 | 手で書く |
| `format` | 形式 | jwt・opaque | #3 の本文、slide:p01-self-contained-vs-reference | 手で書く（却下の行も） |
| `subject_type` | sub の種類 | public・pairwise | slide:p09-pairwise-identifiers、OpenID Connect Core 1.0 §8 | Full のみ |
| `typ` | typ | ヘッダーの typ（at+jwt・txntoken+jwt・logout+jwt など）。ヘッダーの値だけを書く（説明の文を入れない）。発行者がヘッダーに typ を出さない種別は `(absent)` と書く（Cognito の AT のヘッダーは kid と alg だけ） | slide:p01-validation-order、RFC 9068 §2.1 | 手で書く |
| `kind_discriminator` | 種類を区別するペイロードの値 | ヘッダーの typ が同じ（か、無い）ほかの種類のトークンと、ペイロードのどの値で区別するか。IdP が typ を決めていて設計で選べないときに書く。要素は `{claim, value}`（その値であること）、`{claim, absent: true}`（無いこと）、`{claim: aud}`（宛先の列 `aud` どうしが重ならないこと）のどれか。L17 が読む（3.5） | RFC 8725 §3.12（必須クレームの値・aud を変えて検証の規則を排他にする）、slide:p03-confusing-differences | Full のみ |
| `alg_allowlist` | 許可する alg | 許可リスト。鍵ごとに 1 つ | slide:p01-dangerous-header-params、RFC 8725 §3.1 | 手で書く |
| `issuers` | 許可する発行者 | 許可する `iss` と、そのメタデータの `jwks_uri` | slide:p00-incident-signature-valid、slide:p01-key-rotation-jwks | 手で書く |
| `key_source` | 鍵の取得元 | 鍵はどこから取るか。ヘッダーの jku・x5u・jwk・x5c はたどらず信頼しない | slide:p01-key-rotation-jwks、slide:p01-dangerous-header-params | 手で書く |
| `required_claims` | 必須クレーム | 無ければ拒否するクレーム（at+jwt は RFC 9068 §2.2 の 7 つ） | RFC 9068 §2.2、slide:p02-registered-claims | 手で書く |
| `max_clock_skew` | 許す時刻のずれ | 秒 | slide:p01-validation-order、RFC 7519 §4.1.4 | 手で書く |
| `max_lifetime` | 寿命の上限 | 秒。セッション・RT では絶対的な上限 | slide:p08-token-types-lifetimes、slide:p08-choosing-lifetime | 手で書く |
| `idle_timeout` | 無操作の期限 | 使われないまま切れるまでの秒数（RT・セッション。絶対的な上限と別の列） | slide:p08-rotation、gate1.md の 5.（A14） | 手で書く |
| `lifetime_refs` | 寿命の根拠 | 寿命の値の根拠 | slide:p08-choosing-lifetime | 手で書く |
| `lifetime_set_by` | 寿命を設定できる者 | platform・tenant_admin など（L23 の拡張） | gate1.md の 5.（A01） | 手で書く |
| `lifetime_exception` | 寿命の例外の承認 | 組織の上限を超えるときの承認 | slide:p08-choosing-lifetime（「例外を認める手順を決める」）、#6 の L23 | Full のみ |
| `refresh` | リフレッシュ | リフレッシュの有無と方法 | #3 の本文 | 手で書く |
| `rt_rotation` | RT のローテーション | ローテーションと、再利用の検知（yes・no・unverified）。ローテーションしないなら、クライアントが新しい RT に置き換えられるか（`client_handles_rotation`、任意。FAPI 2.0 §5.3.3.1）を R16 が求める（warn） | slide:p08-rotation、RFC 9700 §4.14.2 | 手で書く |
| `sender_constraint` | 送信者制約 | none・dpop・mtls | slide:p08-rotation、RFC 9449、RFC 8705 | 手で書く |
| `jti_policy` | jti の扱い | 一意の範囲・再送の拒否・受け入れる期間（DPoP proof） | slide:p02-registered-claims、slide:p01-client-made-jwts、RFC 9449 §11.1 | Full のみ |
| `revocation` | 失効の手段 | 手段（exp まで・イントロスペクション・状態リスト・SSF/CAEP・Back-Channel Logout など）と、受け手が止めるまでの最悪の秒数。`ssf_caep` の行の `correlate_by`（txn・none）は、同じ原因の SET を txn で相関するか（RFC 8417 §2.2。R13 が求める） | slide:p08-revocation-propagation、slide:p08-logout | 手で書く |
| `introspection_cache_ttl` | イントロスペクションのキャッシュ | 応答のキャッシュの秒数（応答の exp を超えない） | RFC 7662 §4、slide:p08-revocation-propagation | Full のみ |
| `long_running` | 長時間の処理での扱い | 非同期・期限の後の下流の呼び出し | slide:p08-async-processing、slide:p08-downstream-after-expiry | Full のみ |
| `max_delegation_depth` | 委任の連鎖の深さ | act の入れ子の上限（組織の規則）。書く行は、`claims.yaml` の `act` の行の `carried_in` に挙げた種別の行のすべて（交換の前後で `act` の有無が変わるトークンは、別の種別の行に分ける）。数え方は、トークンに入れ子で載る `act` の数（最も外側の `act` を 1 と数え、`sub` の利用者は数えない。`act` の無いトークンは 0）。拒む場所は、交換を担う部品（`act` を書く発行者）と受け手の両方。理由は `template:profiles/P4_ai_agent_delegation#delegation-depth` | slide:p10-delegation-chain-depth、RFC 8693 §4.1、筆者の提案（追跡 #100） | Full のみ |
| `tenant_binding` | テナントの束縛 | iss・aud・tid・org_id・クレームのどれでテナントを決めるか（L9） | slide:p05-multitenancy、v0-columns.md の 1. #9 | 手で書く |
| `key_rotation` | 鍵のローテーション | 周期、署名に使う前に公開する時間、古い鍵を外すまでの時間。R11 が、外すまでの時間を種別の受け入れの上限（max_lifetime＋max_clock_skew）と、公開の時間を受け手の取り直しの間隔と比べる | slide:p01-key-rotation-jwks | 手で書く |
| `unknown_kid` | 未知の kid | 取り直しの最短間隔・負のキャッシュ・取り直しに失敗したとき。間隔 0 は R11 の warn。失敗したときに reject なら理由（`on_fetch_failure_reason`、任意）を R16 が求める（warn） | slide:p01-key-rotation-jwks、gate1.md の 5.（A09） | 手で書く |
| `jwks_cache_ttl` | JWKS のキャッシュ TTL | 受け手が JWKS をキャッシュする秒数（更新の周期。知らない kid での取り直しは `unknown_kid`）。採用の JWT の種別に無ければ L17 が error にする（値が十分かは見ない） | slide:p01-key-rotation-jwks | 手で書く |
| `signing_key_scope` | 署名鍵のスコープ | テナントごと・共有・クライアントごと。マルチテナントの設計の AT・内部トークン・Txn-Token には R13 が求める | slide:p05-multitenancy | 手で書く |
| `stored_at` | 保存場所 | browser・bff_server・idp・rp_server・service_memory・none | #3 の本文、slide:p06-flow-browser-to-db | 手で書く |
| `transport` | 運搬経路 | Authorization（Bearer・DPoP）・Cookie・応答の本文など。認可コードと JARM の応答のほかは URL（`redirect_query`）で運べない（スキーマで拒む） | slide:p09-url-browser、slide:p08-copies-outlive-token | 手で書く |
| `on_issuer_unavailable` | 発行者が止まったとき | 内部で作るトークン（internal_token・txn_token）の発行者が止まったときに、要求を拒むか（`action: reject`）、縮退の経路（`action: fallback` と `fallback_hops`）で通すか。縮退の経路が署名の無いヘッダーで利用者を運ぶのを L8.issuer_down が warn にする。2026-12-19 に足した任意の列（core-6 の 2 回目） | slide:p06-header-forwarding、slide:p06-flow-checklist | 手で書く |
| `visible_to` | 読める相手 | そのトークンを手にする・読める相手。`confidential_from` と突き合わせる（L65） | slide:p09-jws-is-readable、v0-columns.md の 1. #6 | 手で書く |
| `jwe` | JWE | 使うか。使うなら署名してから暗号化、宛先ごとの鍵、復号できる相手（スキーマで必須） | slide:p09-jwe-sd-jwt、RFC 7519 §11.2 | 手で書く |
| `log_policy` | トークンのログの方針 | 記録しない・jti だけ・ハッシュ・記録する | slide:p09-logs-traces | Full のみ |
| `size` | サイズの入力 | 署名のアルゴリズムと鍵長、ヘッダーの全パラメータ、発行者の書き出しの空白、経路の上限（R8） | report Q9（`research/template-design/report.md`）、gate1.md の 1. | 手で書く |
| `asvs_ids` | ASVS の項目 | 台帳と同じ | `templates/CONTRIBUTING.md` の 1. | Full のみ |
| `note` | 注記 | 機械が読まない補足 | author-proposal（#3） | Full のみ |

### 3.3 発行方式の選択（`token_types.yaml` の `issuance_profile`）

どれも `{value, rationale, refs}` の形です（`forwarded_cert_header` を除く）。値ごとに台帳で必要になるものは 7.、どの構成のときにどの値を書くか（取り違えやすい組、入口で作り直す構成の `at_format`）は 7.1 です。IdP が複数あり、ある IdP だけ値が違うときは、その項目に `exceptions`（`[{idp, value, rationale, refs}]`。`idp` は `catalog_answers.yaml` の `idp` の name、`value` は同じ語彙）を足します（#58。3.5）。

| 列 | 見出し | 意味 | 根拠 | 縮小 Lite |
| --- | --- | --- | --- | --- |
| `client_type` | クライアントの種類 | public・confidential・fapi | slide:p08-rotation、slide:p06-grant-types | 生成 |
| `client_auth` | クライアント認証 | private_key_jwt・tls_client_auth・client_secret_* など | slide:p01-client-made-jwts、OpenID Connect Core 1.0 §9（client_secret_basic・client_secret_post・client_secret_jwt・private_key_jwt・none）、RFC 8705 §2.1・§2.2（tls_client_auth・self_signed_tls_client_auth） | 生成 |
| `grants` | grant | 認可コード＋PKCE・client credentials・token exchange・CIBA・device・refresh・JWT bearer | slide:p06-grant-types | 生成 |
| `sender_constraint` | 送信者制約 | none・dpop・mtls | RFC 9449、RFC 8705、slide:p08-rotation | 生成 |
| `tls_termination` | TLS の終端 | mTLS のとき、入口で終端するか端から端までか（mTLS ならスキーマで必須） | RFC 8705 §6.5（終端してよいことを述べる） | 生成 |
| `forwarded_cert_header` | 証明書を渡すヘッダー | 入口で終端するとき、同名のヘッダーを捨て、入口だけが書く（スキーマで必須）。組織の規則 | slide:p06-header-forwarding、author-proposal（#3）。RFC 8705 §6.5 は、証明書の情報を下流へ安全に渡す方法を範囲外としている | 生成 |
| `at_format` | AT の形式 | JWT・不透明＋イントロスペクション・入口で作り直す phantom token | slide:p01-self-contained-vs-reference、slide:p06-edge-exchange | 生成 |
| `rt_strategy` | RT の方式 | ローテーション＋再利用の検知・ローテーション・送信者制約・なし | RFC 9700 §4.14.2、slide:p08-rotation | 生成 |
| `request_protection` | 要求の保護 | PAR・JAR・RAR・resource indicators | RFC 9396 §2、RFC 8707 §2、FAPI 2.0 Security Profile（Final）§5.3.2.2 | 生成 |
| `conformance_profile` | 準拠するプロファイル | none・fapi2_security・oauth2_1 | FAPI 2.0 Security Profile（Final）§5.3.2.1 | 生成 |

「生成」は、既定の組み合わせ（BFF＋認可コード＋PKCE）から生成し、外れた点だけ手で書く、の意味です（gate1.md の 10.）。

### 3.4 ホップ（`hops.yaml` の `hops[]`）

| 列 | 見出し | 意味 | 根拠 | 縮小 Lite |
| --- | --- | --- | --- | --- |
| `id` | ホップの ID | `H1` など | author-proposal（#3） | 生成 |
| `from` | 送り手 | | slide:p06-narrow-downstream | 生成 |
| `to` | 受け手 | | slide:p06-narrow-downstream | 生成 |
| `kind` | ホップの種類 | entry・service・exchange・reissue・db_connection・broker_connection・browser | slide:p06-edge-exchange、slide:p07-lifetime-mismatch | 生成 |
| `caller_kind` | 呼び出し元の主体の種類（任意） | user・workload・agent・system。agent なら、提示する種別に `act` の採用の行が要る（L55、warn。core-misc-pass2） | slide:p12-antipatterns-2、slide:p10-agent-identity | 手で書く |
| `upstream` | 上流のホップ | 絞り込みを比べる相手。ホップの ID を 1 つ、または配列で複数（IdP ごとの AT を受けて 1 つの内部トークンに作り直すホップ。#58）。L16 は上流の 1 つずつと比べる | slide:p06-narrow-downstream、slide:p06-edge-exchange | 生成 |
| `token_type` | 運ぶトークン | トークン目録の ID（トークンを渡さないホップは null） | #3 の本文（ホップ） | 生成 |
| `aud` | aud | そのホップのトークンの宛先（resource indicator で絞る） | slide:p06-narrow-downstream、RFC 8707 §2 | 生成（交換・作り直しのホップは手で書く） |
| `scope` | scope | そのホップの scope | slide:p06-narrow-downstream | 生成（交換・作り直しのホップは手で書く） |
| `max_lifetime` | 寿命 | そのホップのトークンの寿命。Txn-Token は元より長くてよい（仕様）ので、その場合は `narrowing_exception` に書く | slide:p06-narrow-downstream、draft-ietf-oauth-transaction-tokens-11 §6 | 生成（交換・作り直しのホップは手で書く） |
| `custom_claims` | 運ぶ独自クレーム | 台帳の行の ID | slide:p06-narrow-downstream | 生成（交換・作り直しのホップは手で書く） |
| `added_claims` | 作り直しで足すクレーム | `custom_claims` のうち、上流のトークンに無く、作り直し・交換を担うサービス（`exchanger`）が新しいトークンに足すもの。`{claim, source, reason}` に、`source: external_source`（トークン以外の出どころ。`system` に社員台帳・DB・API の名前）か `source: upstream_claims`（上流のクレームから導く。`from` に台帳の行の ID）を書く。L16 が「上流に無い独自クレーム」から除くのは、ここに書いて条件を満たすものだけ（3.5） | slide:p06-edge-exchange、slide:p03-absorb-idp-differences、author-proposal（#58） | 手で書く（作り直しのホップ） |
| `authorization_details` | 運ぶ authorization_details | 宛先に合わせて絞った type | RFC 9396 §9.1、slide:p05-coarse-fine-layers | 生成（交換・作り直しのホップは手で書く） |
| `exchanger` | 交換を担うサービス | 交換・作り直しを担うサービス（そのまま渡すなら null） | slide:p06-narrow-downstream、slide:p06-edge-exchange | 生成（交換・作り直しのホップは手で書く） |
| `on_behalf` | 代理の交換か | 交換のホップで、エージェント・別のサービス・運用者が利用者のために動くトークンなら true、利用者自身のクライアントの交換なら false（任意）。作る種別に act が無い交換のホップでは R15 が求め、true なら act を求める（warn） | slide:p02-delegation-client、RFC 8693 §4.1 | 手で書く |
| `validates` | 受け手の検証 | 手元で検証するか問い合わせるかと、確かめること | slide:p08-revocation-propagation、slide:p06-validation-split | 生成 |
| `accepts` | 受け入れる種類 | その検証で受け入れるトークン目録の ID（`validates` の中）。種類（kind）の違うトークンを 1 つの検証で受けるのを L17.accepts が warn にする（RFC 9068 §4、RFC 9701 §8.1）。2026-12-19 に足した任意の列（core-6 の 2 回目） | slide:p06-return-results、slide:p06-transaction-tokens | 手で書く |
| `connection_max_lifetime` | 接続の寿命 | DB・ブローカーの接続の寿命（トークンより長く生きる） | slide:p07-lifetime-mismatch、v0-columns.md の 1. #13 | 手で書く |
| `tenant_filter` | 行を絞るテナントの出どころ | DB の接続で行を絞るテナントの値をどこから取るか（`source`：token_claim・request_parameter・none）、どのトークン（`token_type`）のどのクレーム（`claim`）か、接続のロールが BYPASSRLS か（`bypass_rls`）。claim_lint の L9.tenant_filter が、要求の引数・BYPASSRLS・テナントの束縛でないクレーム・受け取らないトークンを warn にする。2026-12-19 に足した任意の列（core-6 の 2 回目） | slide:p03-entra-oid-tid、slide:p06-flow-browser-to-db、PostgreSQL 19 の CREATE ROLE（BYPASSRLS） | 手で書く |
| `transport` | 運搬経路（ホップ） | このホップでトークンを運ぶ経路。値はトークン目録の `transport` と同じ。Txn-Token を Authorization で運ぶホップを L43.hop_transport が warn にする（draft-ietf-oauth-transaction-tokens-11 §12）。2026-12-19 に足した任意の列（core-6 の 2 回目） | slide:p06-transaction-tokens | 手で書く |
| `forwarded_headers` | 転記するヘッダー | ヘッダーに写すクレームと、入口で同名を捨てるか、書ける者、符号化（L8。配列・オブジェクトのクレームを写すときの `encoding` は R13 が求める） | slide:p06-header-forwarding | 手で書く |
| `narrowing_exception` | 絞り込みの例外 | 上流より長くする・aud を置き換える理由（10 字以上）。文字列は Txn-Token の寿命の理由。オブジェクトは `aud`（`aud_replacement` と組で）と `max_lifetime`（Txn-Token だけ）。scope・authorization_details・独自クレームは広げられず、例外も書けない | draft-ietf-oauth-transaction-tokens-11 §6、slide:p06-narrow-downstream | 手で書く |
| `aud_mapping` | 上流の宛先との対応 | 作り直しのホップで、発行者が変わって宛先の名前が上流と違うとき、このホップの aud の値を、上流のどの値が認めているか。`{upstream, aud, via, value}`：`via: aud` は上流の aud の値（Entra の `api://orders` など）、`via: scope` は上流の scope の値（aud が全 API で共通の IdP、aud の無い IdP）。L16 は `value` がその上流のホップの aud・scope にあることを確かめる | slide:p06-narrow-downstream、author-proposal（#58） | 手で書く（作り直しのホップ） |
| `aud_replacement` | aud の置き換え | トークン交換（`kind: exchange`）のホップで、aud をホップの行き先の 1 つの宛先に替える（置き換えによる絞り込み）。上流の aud に交換を求めるサービスがあり、`narrowing_exception.aud` に理由が要る。作り直しのホップでは使えない（L16） | slide:p06-narrow-downstream、RFC 8693 §2.1 | 手で書く（交換のホップ） |
| `note` | 注記 | | author-proposal（#3） | Full のみ |

### 3.5 複数の IdP と、入口での作り直し（#58）

パイロット（#9）のシナリオ B（IdP が 5 つ、入口が IdP の AT を検証して内部トークンに作り直す）で、書き手は台帳に書けないものを回避策で書き、機械の検査が走らない箇所ができました（`research/template-design/pilot.md` の 6.・7.）。0.3.0 で、次の書き方を足しました。書き直した例は [`tools/tests/fixtures/claim_lint/pilot-b-migrated/`](../../tools/tests/fixtures/claim_lint/pilot-b-migrated/)（パイロットの設計書を `migrate.py` で写したもの。パイロットの記録そのものは書き換えていない）です。

#### 設計書の IdP を複数書く（`catalog_answers.yaml` の `idp`）

`idp` は、1 つの IdP なら今までどおりの対応（`{name, version, …}`）、複数なら対応の配列で書きます。配列の要素には、その IdP が出すトークン種別（`token_types`：トークン目録の ID）を書きます。ID トークンのように複数の IdP が出す種別は、それぞれの要素に書きます。

```yaml
idp:
  - {name: keycloak, version: "26.8", token_types: [KC_AT, ID_TOKEN]}
  - {name: entra, version: "v2.0 エンドポイント", token_types: [ENTRA_AT, ID_TOKEN]}
  - name: cognito                      # 一覧あり・カタログにない IdP は、今までどおり trigger_list を書く
    token_types: [COGNITO_AT, ID_TOKEN]
    trigger_list_source: {url: "https://…", verified_on: "2026-11-25"}
    trigger_list: [{trigger: TokenGeneration_HostedAuth, events: [I01]}]
```

- R3 は IdP ごとに契機の一覧を確かめます（指摘の対象は `idp[<name>]`。1 つの対応で書いた設計書では今までどおり `idp`）。採用した AT・ID トークンの種別は、どれかの IdP の `token_types` に書きます（どこにも無いと error。IdP ごとの検査がその種別を見なくなるため）。AT の種別は IdP ごとに分けます（2 つ以上の IdP に書くと warn）。種別は、それを出す IdP の要素に書きます（目録の `issuers` の `iss` が、その IdP のほかの種別と合わないと warn）。
- R3b と L2 は、IdP ごとに、その IdP の `token_types` に載るクレームだけを見ます。R3b の `hook_checked` は、IdP が複数なら IdP の名前を含む文か、`{auth0: "…"}` のような IdP ごとの対応で書きます（Keycloak について確かめた文は、Auth0 の確認にならない）。
- Lite の既定の回答の引き継ぎ（`inherit: idp-default`）は、IdP が 1 つの設計書だけで使えます（止める設定が IdP ごとに違うため）。
- `claim_lint drift`（Keycloak の設定との比較）は、`keycloak` の要素の `token_types` だけを比べます。

#### 組織が自分で作る発行者（`kind: self_built`）

製品ではない発行者（組織の STS、内部トークンを作る入口など）は、`idp` の要素に `kind: self_built` を書きます（パイロットのシナリオ C の迷い 5）。契機の一覧を決めるのは設計書なので、`trigger_list` に発行者が受ける grant・要求の全項目を書き、`trigger_list_source` には公開の URL の代わりに、一覧を定める文書（`document`：設計書の節・仕様書のパスか名前）と、決めた・確かめた日（`verified_on`）を書きます。まだ作っていない発行者は `planned: true` を足します。存在しない URL を書く必要はありません。R3b（フックが呼ばれるか）と L2（製品が書き換えを許さないクレーム）は、この発行者では見ません。製品の IdP を別の名前で self_built と書くと、その 2 つが黙るので、名前が製品の名前を語として含む（`auth0-tenant` など）と warn です。

```yaml
idp:
  - name: org-sts
    kind: self_built
    token_types: [AGENT_AT]
    trigger_list_source: {document: "design.md の 4.（STS が受ける grant の一覧）", verified_on: "2026-11-25", planned: true}
    trigger_list:
      - {trigger: "grant_type=urn:ietf:params:oauth:grant-type:token-exchange", events: [I06]}
```

#### IdP が決めた名前を、入口だけが読む行として書く（`idp_defined`）

入口が照合・名寄せに使う IdP 固有のクレームは、組織のクレームの `upstream_issuer.source_attribute` やホップの `validates.checks` の文に埋めず、台帳の行にします。行にすると、`on_missing`・`identifier_properties`（`usage: identifier` ならスキーマで必須）・`enforced_at` が付き、IdP の AT の `required_claims` と、`render` が作る受け手向けの JSON Schema に反映されます。

L1b は、名前空間なしの未登録名を error にします。`idp_defined` の行は、次のすべてを満たすときだけ info にします。1 つでも欠けると error のままです。

1. `idp_defined.idp` が `catalog_answers.yaml` の `idp` にある
2. 名前が `tools/claim_lint/idp_claims.yaml` の、その IdP の一覧にある（一次資料で確かめた名前だけを、URL と確かめた日つきで固定している。一覧にない名前は、文書で確かめてから一覧に足す PR を出す。草案の名前の `draft_claims.yaml` と同じ扱い）
3. `carried_in` が、その IdP が出す AT・ID トークンの種別だけである（内部トークンなど下流の種別に、IdP の名前のまま載せない）
4. どのホップも、その IdP のトークン以外で運ばず、ヘッダーにも転記しない
5. `consumers` のすべてが、その種別を入口のホップ（`kind: entry`）で受け取り、組織のトークンに作り直す入口（reissue・exchange のホップの `exchanger`）である。ID トークンに載る行では、その IdP のトークンを持つクライアント（BFF。ID トークンの `aud` の名前か、その IdP の AT を運ぶホップの `from`）も受け手にできる。IdP の AT を直接受け取るサービス（入口の無い設計の API）が IdP の名前を読む行は、この列では書けない（今までどおり、組織の名前空間に写す）

同じ名前を 2 つの IdP が別の形で定めている場合（Entra の `scp` は空白区切りの文字列、Okta の `scp` は配列）は、IdP ごとに行を分けます。「同じ名前の行は型と意味をそろえる」の検査は、`idp_defined` の行では同じ IdP の中だけで行います。

確かめた IdP と名前（2026-11-25。詳細は `idp_claims.yaml`）：

| IdP | 一覧にある名前 | 出どころ |
| --- | --- | --- |
| entra | `tid`・`oid`・`scp`・`ver`・`idp`・`wids`・`hasgroups`・`uti`・`appid`・`appidacr`・`azpacr`・`acrs`・`xms_cc`・`aio`・`rh`・`unique_name` | Microsoft identity platform「Access token claims reference」 |
| okta | `cid`・`uid`・`scp`・`ver` | Okta Developer「OpenID Connect & OAuth 2.0 API」の Access token |
| cognito | `token_use`・`cognito:groups`・`username`・`device_key`・`version`・`origin_jti`・`event_id` | Amazon Cognito Developer Guide「Understanding the access token」（`version`・`event_id` は見本のペイロードにあるだけで、説明の項は無い） |
| keycloak | `realm_access`・`resource_access`・`typ`（ペイロード） | 文書ではなく実測（26.8.0 の新しいレルムの既定のマッパーと発行したトークン）。`typ` の値（Bearer・ID）は Keycloak のソース（26.8.0 のタグの `TokenUtil.java`）で読んだ |
| auth0 | `gty`・`permissions`・`org_id`・`org_name` | Auth0 Docs「Access Token Profiles」（https://auth0.com/docs/secure/tokens/access-tokens/access-token-profiles ）。Actions で足す独自クレームは名前空間つきなので、この列は要らない |

Entra のグループの超過の印（`_claim_names`・`_claim_sources`）は IANA の登録名（OpenID Connect Core 1.0 §5.6.2）なので、`registered_ref` で書きます。

L74（warn）は、ホップの `validates.checks` が、そのホップのトークンを出す IdP の一覧にある名前を名指ししているのに、台帳に行が無いことを拾います（パイロットの指摘 B-R1 F01・B-R2 R2-03 に当たる欠け）。拾えるのは、IdP を `token_types` つきで宣言していて、名前が一覧にあり、検証の文にその名前がそのまま書いてある場合だけです。ふつうの語として出る idp・ver・version・username は探しません（`tools/claim_lint/RULES.md` の L74）。

#### 入口で作り直すホップ（`upstream` の配列・`added_claims`・`aud_mapping`）

IdP ごとの AT を受けて 1 つの内部トークンを作るホップは、`upstream` に入口のホップを配列で書きます。L16（下流ほど絞る）は、上流の 1 つずつと aud・scope・authorization_details・寿命・独自クレームを比べます。

```yaml
- id: H7
  from: gateway
  to: orders
  kind: reissue
  upstream: [H2, H3, H4, H5, H6]          # IdP ごとの入口のホップ
  token_type: INTERNAL_TOKEN
  aud: [orders]
  custom_claims: [C-roles, C-department]
  added_claims:
    - {claim: C-roles, source: upstream_claims, from: [C-kc-realm-access, C-groups, C-cognito-groups, C-auth0-roles],
       reason: IdP ごとのロール・グループを、入口が組織のロールの語彙に替える}
    - {claim: C-department, source: external_source, system: 社員台帳（人事）, reason: 部署は IdP の AT に無く、入口が社員台帳から引く}
  aud_mapping:
    - {upstream: H3, aud: orders, via: aud, value: "api://orders"}   # Entra は宛先の名前が違う
    - {upstream: H4, aud: orders, via: scope, value: orders}        # Okta の aud は全 API で共通
  exchanger: gateway
```

- `added_claims` を書けるのは、新しいトークンを作るホップ（`kind` が reissue・exchange で `exchanger` がある）だけです。書いたクレームは `custom_claims` にあり、台帳でそのホップの種別に載る行でなければなりません。`upstream_claims` の `from` は、上流のホップの `custom_claims` にある行です。どれかの上流が `from` を 1 つも運ばなければ warn です（その IdP の利用者では値の出どころが無い）。条件を欠くと、今までどおり「独自クレームが上流に無い」の error です。
- `aud_mapping` で対応づけられるのは、ホップの行き先（`to`）と同じ aud だけです（1 つの上流の値で、いくつもの宛先を足せない）。対応づけは info に出ます。権限のクレーム（roles・groups・scope など）を `external_source` で足すと warn です。
- `aud_mapping` は作り直しのホップだけで使えます。トークン交換のホップで aud を替えるときは、今までどおり `aud_replacement` と `narrowing_exception.aud` です。
- 発行されたトークンで同じことを確かめる実行テスト（`tools/runtime_tests/narrowing.py`）は、上流が 1 つの前提のままです（この版では変えていない）。

#### ヘッダーの typ が同じ種別（`kind_discriminator`）と、aud の無い AT（`audience_claim`）

- **typ**：`typ` の列にはヘッダーの値だけを書きます。Keycloak と Entra は、AT と ID トークンのヘッダーの typ がどちらも `JWT` です（Entra は文書で「always JWT」。Keycloak は実測）。Cognito の AT のヘッダーには typ がありません（`(absent)` と書く）。L17 は、種類の違う種別が同じ typ を使うと error にします。同じ typ の種別のすべてに `kind_discriminator` があれば、L17 は種類の違う組ごとに、宣言から排他と言えるかを見ます：同じクレームに別の `value`（その種別に載る台帳の行があり、`on_missing` が拒否で、値を行の `allowed_values.enum` か `value_vocabulary.values` に書いてあるもの。`iss` は種別の `issuers` にある値。時刻・乱数のクレームは使えない）、片方が `absent`（その種別の `required_claims` にも台帳の行にも無いもの）、重ならない `aud`。すべての組で言えれば info、言えない組が 1 つでもあれば error のままです（列を書いただけでは下がりません）（RFC 8725 §3.12 は、明示的な typ のほかに、必須クレームの値・aud・鍵・発行者を変える方法を挙げ、新しい用途には typ を勧めている）。`(absent)` どうしも同じ typ として扱います。typ の無い種別の検証が、typ のある別の種類のトークンを受けないことは、機械では見ていません。
- **aud の無い AT**：Cognito の AT は、リソースの束縛を求めないかぎり aud を持たず、`client_id` を持ちます。その種別には `audience_claim: client_id` を書き、`required_claims` に `client_id` を入れます（`aud` は入れない）。L27 が aud の欠けを error にしないのは、その種別を出す IdP（`catalog_answers.yaml` の `idp` の `token_types`）のすべてについて `idp_claims.yaml` の `audience_claim` に同じ名前があり、その種別に aud の台帳の行もホップの aud も無いときだけです（リソースの束縛を求めた Cognito の AT は aud を持つので、aud を必須にする）。`typ: at+jwt` の種別では使えません（RFC 9068 §2.2 は aud を REQUIRED とする）。

#### 発行方式の値の、IdP ごとの例外（`exceptions`）

`issuance_profile` の各項目の `value` は設計書の既定で、ある IdP だけ違う値は `exceptions` に書きます（理由は `rationale`）。L62〜L64・L15 と `render` は、`value` か、どれかの例外の値が条件に当たれば、その選択から導かれる要件（7.）が要るものとして読みます（1 つの IdP でも選んでいれば要件が生じる、という保守的な読み方）。要件のうち発行方式そのものを見るもの（FAPI 2.0 の送信者制約、公開クライアントの PKCE など）は、`value` と例外の値のすべてが満たすときだけ合格です。設計書の IdP のすべてに例外を書くと error です（`value` を使う IdP が無いので、`value` を変える）。`exceptions` の `idp` が `catalog_answers.yaml` の `idp` に無い、値が `value` と同じ、同じ IdP が 2 回ある、は L62 の warn です。IdP ごとに発行方式を丸ごと分ける書き方（`issuance_profile` を IdP の数だけ持つ）は採りませんでした。パイロットで違ったのは 1 項目だけで、丸ごと分けると同じ値と理由を IdP の数だけ書くことになるためです。

#### 0.2.0 からの移行

足したのは任意の列と、`upstream`・`idp` に配列の書き方を許す変更だけです。0.2.0 で書いた設計書（記入例のシナリオ A・B、パイロットの 2 つの設計書）は、書き換えずに検査を通り、指摘も変わりません（`tools/tests/test_claim_lint_multi_idp.py`）。新しい書き方を使うときの手順は次のとおりです。

| 今の書き方（回避策） | 0.3.0 の書き方 |
| --- | --- |
| `idp` に主な IdP を 1 つ書き、ほかは `outside_enumeration.searched` に URL を書く | `idp` を配列にし、IdP ごとに `token_types` を書く。R3 が求めるもの（Cognito の `trigger_list`、Entra・Okta の文書を探した記録）を IdP ごとにそろえる |
| IdP 固有のクレームを `upstream_issuer.source_attribute` と `validates.checks` の文に書く | `idp_defined` の行を足し、`on_missing`・`enforced_at`（識別子は `identifier_properties`）を書く。拒否する名前を IdP の AT の `required_claims` に足す |
| 作り直しのホップの `upstream` を外し、`note` に理由を書く | `upstream` に入口のホップを配列で書き、`added_claims` と、必要なら `aud_mapping` を書く |
| aud の無い AT の `required_claims` を書かない | `audience_claim` を書き、`required_claims` を書く |
| `typ` の欄に区別の仕方の文を書く | `typ` をヘッダーの値に戻し、`kind_discriminator` を書く |
| IdP ごとの例外を `rationale` の文に書く | その項目に `exceptions` を足す |

1 行目の `# template_version` は、新しい列を使うときに 0.3.0 に変えます。

<a id="slide-134-map"></a>
## 4. スライド 134 の 12 項目と台帳の列

<!-- req:p11-registry-fields.R13 req:p11-registry-fields.R12 -->
slide:p11-registry-fields（#3 の本文でいう「スライド 134」。#10 でスライドを足したので、いまの番号は 141）の「クレームごとに決める 12 の項目」と、台帳 v1 の列の対応です。各項目の「決めること」を、列の値で表せます。1〜11 はトークンに載せる行（`採用`・`既定どおり`）の必須の列に入っていて、欠けると claim_lint の R1 が error にします。

| # | 項目 | 決めること（スライド） | 列 | R1 で必須 |
| --- | --- | --- | --- | --- |
| 1 | 名前 | 名前空間つきの完全な名前 | `name`・`namespace`（最上位は `null`）。運び方は `namespaces[].style` | はい |
| 2 | 型 | JSON の型を 1 つ。形式・許容値 | `type`・`shape`。形式と許容値は `allowed_values`・`value_vocabulary`（任意） | はい（`type`・`shape`） |
| 3 | 意味 | 何を表すか。何を意味しないか | `description`・`not_meaning` | はい |
| 4 | 発行者 | どの発行者だけが付与するか | `issuers` | はい |
| 5 | 書ける者 | 管理者か、本人か、呼び出し側か | `authoritative_writer`（段階と書き手と `configurable_by`）・`provenance`（任意） | はい（`authoritative_writer`） |
| 6 | 許可された受け手 | どのサービスが読んでよいか | `consumers`（読む受け手がいなければ `[]`） | はい（キーを書くこと） |
| 7 | 上限 | 最大の長さ・件数。超えたときの挙動 | `max_bytes`・`max_items`（配列）・`overflow_strategy`（切り詰めは書けない） | はい |
| 8 | 個人情報の区分 | ログ・転送してよいか | `pii_category`・`log_policy`。「何のデータか」は `data_category`、転送は `recipients_external`・`cross_border` | はい（`pii_category`・`log_policy`・`data_category`） |
| 9 | 持ち主 | 意味と値に責任を持つ部門 | `owner` | はい |
| 10 | 鮮度 | 値の出どころと、反映までの遅れ | `source_system`・`volatility`・`propagation_delay` | はい |
| 11 | 状態 | 提案・有効・廃止予定・廃止 | `status`（proposed・active・deprecated・sunset）・`sunset_on` | はい（`status`） |
| 12 | 変更履歴 | いつ、誰が、何を変えたか（来歴） | **列にしない。台帳のファイルの Git の履歴で持つ**（コミットの日時・作者・差分）。変更の承認は PR で行う | — |

却下の行（トークンに載せない行）では、1〜11 を必須にしていません。載せない行に上限や受け手を書かせても、答えようがないためです。

<a id="slide-61-map"></a>
## 5. 設計のチェックリスト（スライド 61）と台帳の列

<!-- req:p04-design-checklist.R1 req:p04-design-checklist.R9 req:p04-design-checklist.R11 req:p04-design-checklist.R12 req:p04-design-checklist.R2 req:p04-design-checklist.R4 req:p04-design-checklist.R5 req:p04-design-checklist.R7 req:p04-design-checklist.R8 req:p04-design-checklist.R10 req:p04-design-checklist.R3 req:p04-design-checklist.R6 req:p04-design-checklist.R13 -->
slide:p04-design-checklist（#3 の対応表でいう「スライド 61」。いまの番号は 63）の 12 の観点と、答えを残す列です。観点書（#5）の `review:perspectives#design-checklist` が 12 の観点を問い、答えはこの表の列に残します。列の多くは任意ですが、採用した**組織の名前空間のクレーム**では、claim_lint の R13（#3。warn）が「既存」`prior_art_search`・「ツール」`consumer_access_path` を求め、`usage` が authz・identifier の行には「書き手」`provenance`・「比較」`value_normalization`（文字列）・「欠落」`absent_semantics` の absent と null（配列なら empty_array、真偽値なら false も）を求めます。「型」の ID を文字列にしているか（`usage: identifier` の number・integer）は R14 が見ます（案 L24 の代わり）。答えの中身が正しいか（本当に探したか、申告の値と分けたか）は機械では決めず、観点書の問いで見ます。「名前」は L34（予約名の照合。core-misc で作った）、「形」は R17（scope 以外の空白区切りと、一覧のクレームの 1 つの文字列。core-3 の 2 回目、`research/template-design/core-3-pass2.md`）が見ます。連結・文字列化した複数値の全体（案 L36）は full の段で後回しです（前の判断は `research/template-design/core-3-registry.md`・`research/template-design/trace-3.md`、`research/reviews/trace-3-2026-12-19.md`）。

| 観点 | 確認すること（スライド） | 列 |
| --- | --- | --- |
| 載せるか | 認可に使い、寿命の間に変わらないか | `usage`・`volatility` |
| 既存 | 登録名・IdP の既存クレームで足りないか | `registered_ref`・`prior_art_search`（組織の名前空間の行は R13 が求める。名前空間の下の登録名と同じ名前は R14） |
| 名前 | 自社の名前空間か。予約名と照合したか | `namespace`（名前空間の無い独自の名前は L1b、IdP の予約名・予約の名前空間との衝突は L34。どちらも warn 以上） |
| ツール | 受け手の全ツールで参照できるか | `consumer_access_path`（R13。`consumers` の全員を覆う。全員が同じなら `consumer: "*"`） |
| 型 | 型は 1 つか。ID は文字列か | `type`（識別子の number・integer は R14） |
| 形 | 複数値は配列か。連結・文字列化していないか | `shape`（scope 以外の空白区切りと、roles・groups・entitlements・amr の 1 つの文字列は R17。連結・JSON の文字列化は案 L36 で full の段） |
| 欠落 | 無い・null・false・空配列の意味を決めたか | `absent_semantics`・`on_missing`（認可・識別子の組織のクレームは R13。上限で消えうるクレームは R14） |
| 比較 | 大小の扱いを決め、完全一致で比べるか | `value_normalization`（認可・識別子の文字列は R13） |
| 識別子 | 名前ではなく、変わらない ID か | `paired_id`・`identifier_properties` |
| 書き手 | 誰が書けるか。申告の値と分けたか | `authoritative_writer`・`provenance`（認可・識別子の組織のクレームは R13。申告の値は L31） |
| サイズ | 上限と、超えたときの挙動を決めたか | `max_bytes`・`max_items`・`overflow_strategy` |
| 必須 | 欠けたら拒否するか。発行者は 1 つか | `on_missing`・`issuers`（トークン目録の `required_claims`） |

**1 つでも答えられない項目があれば載せない**（スライド 61 の最後の行）：答えの列の多くは、トークンに載せる行（`decision` が `採用`・`既定どおり`）だけに R1（error）が求めます。答えが揃わない行は載せる行にせず、`status: proposed` のまま（載せないと決めたら `却下`）にします。答えはこの表の列に残り、読む受け手は `consumers` に登録して共有します（観点書の `dc-gate`）。限界：「既存」「ツール」「書き手」「比較」「欠落」の一部と「名前」「形」は warn の規則（R13・L34・R17）が見るので、欠けても載せる行のまま通ります。warn を残すなら `accepted_warnings` に理由を書きます（core-pass3、`research/template-design/core-pass3.md`）

<a id="lifetime-layers"></a>
## 6. 寿命の 4 つの層

slide:p08-four-lifetimes の 4 つの層を、どの列・宣言で表すかと、記入例（シナリオ A）での値です。

| 層 | 列・宣言 | 記入例での値 |
| --- | --- | --- |
| トークンの寿命（種類ごと・ホップごと） | トークン目録の `max_lifetime`・`max_clock_skew`・`lifetime_set_by`・`lifetime_exception`、ホップの `max_lifetime` | `token_types.yaml`：AT 300 秒（ずれ 30 秒、寿命はテナントの管理者も変えられる）、IDT 300 秒、CODE 60 秒。`hops.yaml`：H2 は 300 秒、H3 はトークンなし（null） |
| クレームの値の鮮度（`volatility` と `max_lifetime` の関係、剥奪の反映） | 台帳の `volatility`・`recompute_trigger`・`propagation_delay`・`on_revoke`、トークン目録の `revocation`（手段と遅れ） | `claims.yaml`：`roles` は volatility 330 秒＝AT の受け入れの上限（300＋30）。`tenant_id` の停止は DB の確認で 0 秒（`revocation` の `db_lookup`）。`name`・`email` は 86400 秒。`iss`・`sub`・`exp`・`tenant_id` など、トークンの寿命の間に変わらない 15 行は `never` |
| セッションと RT の寿命（ローテーション・失効・ログアウト） | トークン目録の `kind: session`・`refresh_token` の行の `max_lifetime`（絶対）・`idle_timeout`・`rt_rotation`・`revocation`。DB の接続はホップの `connection_max_lifetime` | `token_types.yaml`：RT・BFFSESSION・SSO は idle 1800 秒・最大 36000 秒。RT はローテーションあり、再利用の検知は unverified。失効は RP-Initiated Logout とセッションの削除（0 秒）、リフレッシュの失敗（330 秒）。`hops.yaml`：H3 の接続の寿命は決めていない（null。設計書の 12. の自信のない点） |
| クレームの定義の寿命（提案→有効→廃止予定→廃止） | 台帳の `status`・`sunset_on`・`owner`・`change_controller`・`consumers_migration`、最上位の `namespaces[].namespace_version`。変更履歴は Git | `claims.yaml`：すべて `active`。名前空間の構造の版は `C-v`（`namespaces[].namespace_version`）。廃止予定の行はないので、`sunset_on` と `consumers_migration` は書いていない（書ける形はスキーマにある） |

定義の寿命の層で、廃止予定（deprecated）の行を記入例で示すのは、#4 の Full の記入例（P1＋P4＋P5）で行います。

## 7. 発行方式の選択と、台帳で必要になるもの

`issuance_profile` の選択ごとに、台帳で必要になるものを [`issuance_effects.yaml`](issuance_effects.yaml) に定義しました。#6 の L62〜L64 は、この表を入力にして台帳を検査します（この PR では規則を作っていない）。

| 行 | 選択 | 台帳で必要になるもの（要約） |
| --- | --- | --- |
| `E-dpop` | DPoP | AT に `cnf.jkt`。受け手すべての `enforced_at` に DPoP proof（htm・htu・iat・jti・ath）の照合。目録で DPoP proof（`dpop+jwt`）を採用。サイズに cnf。Authorization は `DPoP` |
| `E-mtls`・`E-mtls-entry` | mTLS | AT に `cnf.x5t#S256`。`tls_termination`。入口で終端するなら `forwarded_cert_header`（同名を捨てる・入口だけが書く） |
| `E-opaque` | 不透明＋イントロスペクション | `carried_in` はイントロスペクションの応答。AT は R8 の対象外。`introspection_cache_ttl` |
| `E-phantom` | phantom token | 外の AT に組織のクレームを載せない。内部トークンを目録の別の行に。作り直すホップと `exchanger` |
| `E-client-credentials` | client credentials | 利用者のクレームを載せない。sub はクライアント（区別の手段を書く） |
| `E-token-exchange` | token exchange | `act`・`may_act`。交換のホップで下流ほど絞る（L16） |
| `E-rar` | RAR | `authorization_details` の type の語彙、宛先ごとの絞り込み、サイズ |
| `E-rt-sender-constrained` | RT を送信者制約で守る | RT のローテーションは不要（RFC 9700 §4.14.2） |
| `E-fapi-no-rotation` | FAPI 対象 | RT をローテーションしない（FAPI 2.0 Security Profile §5.3.2.1） |
| `E-public-no-sender-constraint` | 公開クライアントで送信者制約なし | RT のローテーションと再利用の検知が必須（RFC 9700 §2.2.2・§4.14.2） |
| `E-public-pkce`・`E-fapi2` | 公開クライアント・FAPI 2.0 | 認可コード＋PKCE。FAPI 2.0 は送信者制約と PAR（L63） |

シナリオ A の選択（機密の BFF、送信者制約なし、JWT の AT、ローテーション）では、どの行の条件も成り立ちません。

<a id="choosing-issuance-values"></a>
### 7.1 値の選び方と、取り違えやすい組（#64）

パイロット（#9）で、書き手が `at_format`・`client_auth`・`grants` の値に迷いました（`research/template-design/pilot.md` の 6.）。項目ごとに、どの構成のときにどの値かを書きます。`issuance_profile` は設計書に 1 つで、トークン種別ごとには書きません。対象は、クライアントが発行者（IdP・組織の STS）からトークンを得るところです。値は「この設計のクライアントと発行者が実際に使うもの」で、使えるが使わないものは書きません。入口が内部トークンを作り直す発行はホップ（`kind: reissue`）と目録の内部トークンの行で、ツールやサービスがトークン交換で下流のトークンを得る発行は `grants` の token_exchange と交換のホップ（`kind: exchange`）で表します。目録の行ごとに書ける発行方式は `sender_constraint` だけです（3.2。種別ごとに送信者制約が違う設計、たとえばポータルの AT は Bearer でエージェントの AT は DPoP、を表す）。ほかの項目は設計書に 1 つです。**種別ごとの発行方式の列は足さないと決めました**（#104）。パイロットで種別ごとに違った発行（B の外部の IdP の AT と内部トークン、C のツールの交換）は、IdP ごとの違いは `exceptions`（`idp` つき）、入口の作り直しは `kind: reissue` のホップと内部トークンの行、交換は `grants` の token_exchange と `kind: exchange` のホップ、送信者制約は目録の行の `sender_constraint` で、どれも今の列で書けて、claim_lint（L62〜L64・L16・L56）が検査します。同じ事実を種別ごとの列にも書けると、2 か所の食い違いを見る規則とレビューの手間が増えるためです。

| 項目 | 構成と値 | 取り違えやすい組 | 根拠 |
| --- | --- | --- | --- |
| `client_type` | トークンをサーバー側（BFF・サービス）で持つ → confidential。ブラウザ・端末の中のアプリが持つ → public。FAPI の対象のクライアント → fapi | BFF の裏のブラウザを public と書く（トークンを持つのは BFF なので confidential） | RFC 6749 §2.1、slide:p06-grant-types |
| `client_auth` | 機密のクライアントがトークン端点で使う方式を 1 つ書く。public なら none。鍵を登録して署名する → private_key_jwt。PKI の証明書で mTLS → tls_client_auth。登録した自己署名の証明書で mTLS → self_signed_tls_client_auth。共有の秘密 → client_secret_*。IdP が複数で、ある IdP だけ方式が違うときは、多くの IdP で使う方式を `value` に、違う IdP を `exceptions` に書く（3.5）。**選ぶ基準**：非対称の鍵の方式（private_key_jwt か、mTLS の tls_client_auth・self_signed_tls_client_auth）が推奨（RFC 9700 §2.5。RECOMMENDED で、共有の秘密を禁じてはいない）。共有の秘密（client_secret_*）を選ぶなら、選んだ理由（IdP がそれしか受けない、鍵の配布の仕組みがまだ無い など）を `rationale` に書く。ある IdP だけ共有の秘密になるなら、その IdP を `exceptions` に書く。FAPI 2.0 に準拠するなら mTLS か private_key_jwt のどちらか（必須）。mTLS の 2 つは、組織の認証局（PKI）がワークロードに証明書を出しているなら tls_client_auth、そうでなければ self_signed_tls_client_auth。どちらか決まらないときは、どちらの前提かを `rationale` と 12. に書く。IdP ごとに使える方式は `tools/claim_lint/idp_client_auth.yaml`（#104。Keycloak・Entra ID・Okta・Cognito・Auth0 の文書の URL と確かめた日つき。プランなどの条件も）にあり、IdP で使う方式が一覧に無ければ L75 が warn にする。一覧に無い IdP は、その IdP の文書で確かめて `refs` に URL と確かめた日を書く | private_key_jwt と client_secret_jwt（どちらも JWT を作るが、前者はクライアントの秘密鍵、後者は共有の秘密の HMAC）。tls_client_auth と self_signed_tls_client_auth（証明書の鎖を検証するか、登録した証明書と一致させるか）。`client_auth: tls_client_auth` と `sender_constraint: mtls`（前者はクライアント認証、後者はトークンを証明書に束縛すること。別々に使える） | OpenID Connect Core 1.0 §9、RFC 8705 §2.1・§2.2・§4、RFC 9700 §2.5、FAPI 2.0 Security Profile（Final）§5.3.2.1 |
| `grants` | この設計の発行者が受け、クライアントが使う grant をすべて並べる（配列）。利用者がブラウザでログインする → authorization_code_pkce。RT を出す → refresh_token も。ワークロードが自分の権限でトークンを得る → client_credentials。手に持っているトークンを別の宛先・別の主体のトークンに替える → token_exchange | エージェントの最初のトークンを token_exchange で得るか authorization_code_pkce で得るか：**エージェントが利用者のトークンをすでに手に持っている**（ポータルなどから受け取る）なら token_exchange（交換の要求には、主体を表すトークン `subject_token` が必須）。エージェントが利用者のトークンを受け取らない構成で、利用者がエージェントのクライアントに同意する画面を通すなら authorization_code_pkce。エージェントに利用者のトークンを渡さない方針（借用の元を作らない）なら後者になる。3 つ目の場合として、利用者がその場にいない（エージェントが動き出してから、利用者が別の端末・ポータルで承認する）なら ciba（Client-Initiated Backchannel Authentication。利用者の承認を、エージェントではなく発行者が利用者に直接求める） | RFC 8693 §2.1、RFC 6749 §4.1、OpenID Connect Client-Initiated Backchannel Authentication Flow - Core 1.0 §1、slide:p06-grant-types |
| `sender_constraint` | 漏れた AT をそのまま使われては困る → mtls（クライアントと受け手の間を、クライアント証明書の TLS でつなげる経路）か dpop（それ以外。ブラウザ・端末のクライアントでも、サーバーのワークロードでも使える）。種別ごとに違えば、目録の行の `sender_constraint` に書く（3.2）。どちらも使わない → none。宛先の絞り込み（`aud`）は「どこで使えるか」を狭めるだけで、宛先の受け手で漏れた AT が使われることは防がない。要求が「盗んだトークンの再利用」を防ぐ対象に挙げていれば、none にしない（筆者の提案）。一部の IdP だけが対応するときは、対応する方式を `value` に、対応しない IdP を `exceptions` に書き、その IdP の AT で残る危険を 12. に書く | 送信者制約（AT の束縛）と、クライアント認証の mTLS（上の行） | RFC 9449 §1、RFC 8705 §3 |
| `tls_termination` | mtls のとき、入口で TLS を終端して証明書をヘッダーで渡す → at_entry。受け手まで TLS が届く → end_to_end。mtls でない → not_applicable | — | RFC 8705 §6.5 |
| `at_format` | **クライアントが持ち、入口に送る AT の形式**で決める。クライアントの AT が JWT で、受け手（入口を含む）が手元で検証する → jwt。クライアントの AT が不透明で、受け手がイントロスペクションする → opaque_introspection。クライアントの AT が不透明で、**入口がイントロスペクションして内部の JWT に差し替える** → phantom | **入口で作り直す構成**：IdP の AT が JWT で、入口がそれを検証して内部トークンを発行し直すなら、phantom ではなく jwt と書き、作り直しはホップ（`kind: reissue`。`exchanger`・`added_claims`）と目録の内部トークンの行（`kind: internal_token`）で表す。phantom と書くと、E-phantom.1「外に出す AT に組織のクレームを載せない」が、JWT の AT に載る IdP のクレームにも当たる。phantom は、クライアントに不透明なトークンしか渡らない構成だけに使う。`volatility` が `0` のクレーム（00_core の 9.2）を受け手が都度問い合わせられないとき、また AT そのものを即時に止めたいときは、opaque_introspection を候補にする（受け手が毎回発行者に問い合わせる。筆者の提案） | slide:p06-edge-exchange、slide:p01-self-contained-vs-reference |
| `rt_strategy` | 公開クライアントの RT は、送信者制約（sender_constrained）かローテーション（rotation_reuse_detection）のどちらかが要る。機密のクライアントの RT は、AS が RT とクライアントの結びつきを確かめるので（クライアント認証）、ローテーションをしない none も選べる（その理由を書く）。RT を出さないときも none | rotation と rotation_reuse_detection（後者は、古い RT の再利用を見つけたら系列を失効させる）。sender_constrained を選んだらローテーションは必須ではない。送信者制約を見送った機密のクライアントで迷ったら、rotation_reuse_detection を選ぶ（漏れた RT の再利用を見つけられる。筆者の提案） | RFC 9700 §2.2.2・§4.14.2、RFC 6749 §10.4 |
| `request_protection` | 認可要求をブラウザの URL に載せたくない → par。要求に署名する → jar。細かい権限（支払いの承認など）を要求で運ぶ → rar。AT の宛先を要求で絞る → resource_indicators。どれも使わないなら空の配列。1 つの発行者が 2 つ以上の受け手（API）に AT を出し、AT を 1 つの受け手に絞りたい（AT は受け手ごとに宛先を絞るべき）のに、発行者が scope などほかの方法で宛先を決められないなら resource_indicators | rar（要求で権限の詳細を運ぶ）と resource_indicators（宛先を絞る） | RFC 9126 §1、RFC 9396 §2、RFC 8707 §2、RFC 9700 §2.3 |
| `conformance_profile` | 規制・業界の要求で FAPI 2.0 に準拠する → fapi2_security。OAuth 2.1 の草案にそろえるだけ → oauth2_1。どちらも無い → none | — | FAPI 2.0 Security Profile（Final）§5.3.2.1 |

`at_format` の 3 つの構成を、クライアントの手元のトークンで並べると次のとおりです。

| 構成 | クライアントが持つ AT | 入口がすること | `at_format` | 台帳・目録で足すもの |
| --- | --- | --- | --- | --- |
| そのまま渡す | JWT | 検証して、同じ AT を内側へ渡す | jwt | — |
| 入口で作り直す（パイロットのシナリオ B） | JWT（IdP ごとに形が違ってよい） | 検証し、内部トークンを発行し直す | jwt | 目録の内部トークンの行、`kind: reissue` のホップ（3.5） |
| phantom token | 不透明 | イントロスペクションし、内部の JWT に差し替える | phantom | E-phantom の 3 つ（7.） |

根拠の書き方：上の表の「この構成ならこの値」は、仕様の定義（列の根拠）からの当てはめです。`grants` の「エージェントに利用者のトークンを渡さないなら認可コード」と、`at_format` の「作り直しは jwt と書く」は、この台帳の書き方の決まりで、筆者の提案です（追跡 #64）。

## 8. 改ざん防止と流出防止（JWS と JWE）

JWS が守るのは改ざんだけで、トークンを手にした者は中身を読めます（slide:p09-jws-is-readable）。そこで次の 3 つを宣言し、#6 の L65〜L67 で突き合わせます。

- クレームごとの `confidential_from`（読まれてはいけない相手）と `confidentiality_measure`（slide:p09-jwe-sd-jwt の順に、載せない → 派生値 → 参照 → JWE のどれに落ち着いたか）
- トークン種別ごとの `visible_to`（手にする・読める相手）と `jwe`（使うか。使うなら署名してから暗号化、宛先ごとの鍵、復号できる相手）
- クレームごとの `integrity_until`（署名の保護が外れる場所と、写した先の信頼境界）

記入例では、`name`・`email`・`email_verified` が `confidential_from: [browser]` で、「載せない」（ブラウザに届くものに載せない。IDT は BFF のサーバーに留める）に落ち着きました。IDT の `visible_to` は `[bff]` で、browser を含みません。`tenant_id` の `integrity_until` は、Postgres のセッション変数に写した場所です。

## 9. 「何のデータか」の語彙（data_category）

`data_category` は、そのクレームが「何のデータか」を、fideslang の data category のキーで表します。`pii_category`（個人情報保護法の区分）とは別の軸です。

- **語彙は写さない。** fideslang は CC BY 4.0 なので、CC0 の `templates/` には語彙（キーの一覧や説明文）を写しません（`research/claims-as-code/report.md`、`templates/CONTRIBUTING.md` の 4.）。台帳の最上位の `data_category_vocabulary` に、版・URL・ライセンス・確かめた日を書いて参照します。記入例は fideslang 3.1.4（https://github.com/ethyca/fideslang/blob/3.1.4/data_files/data_categories.csv、2026-11-22 に確かめた）です。
- **スキーマが確かめるのは形だけ**（小文字の英数字と `_` を `.` でつないだもの）。キーが固定した版に実在するかは確かめません（語彙を写さないため）。
- **足りない区分は、組織の子カテゴリとして足す**（`data_category_extensions`。`key` は `parent` の子で、claim_lint の REF が確かめる）。記入例では `system.operations.tenant`（テナントの識別子）を足しました。

## 10. SD-JWT VC のクレームのメタデータとの対応

SD-JWT VC の Type Metadata のクレームのメタデータ（draft-ietf-oauth-sd-jwt-vc-27 §5.6）の 4 つを、同じ名前・同じ意味で台帳の列にしました。Type Metadata は知らないプロパティを無視する決まり（同草案 §5.2）なので、台帳の独自の列と両立します。`svg_id` は描画のための参照なので入れていません。

| SD-JWT VC | 台帳の列 | 型 | 既定（SD-JWT VC） |
| --- | --- | --- | --- |
| `path` | `path` | 文字列・整数・null の配列 | なし（必須） |
| `mandatory` | `mandatory` | 真偽値 | false |
| `sd` | `sd` | always・allowed・never | allowed |
| `display` | `display` | locale・label・description・dir（ltr・rtl・auto）の配列 | dir は auto（§5.5） |

記入例では `name` に `display`（日本語と英語のラベル）を書きました。

<a id="namespace-owner"></a>
## 11. 組織の名前空間の持ち主

<!-- req:p11-reserved-names.R2 req:p11-ownership.R1 -->
組織の名前空間（記入例では `https://claims.example.com/`）は、台帳の最上位の `namespaces` に持ち主と割り当ての規則を書きます。

- **持ち主**：台帳・名前空間・スキーマを持つ中央の 1 チーム（`namespaces[].owner`）。登録を承認する（slide:p11-ownership）
- **割り当て**：名前空間の下の名前は、この台帳への登録（PR と、共有クレームなら追加前の 25 問）でだけ割り当てる（`namespaces[].assignment`。slide:p11-reserved-names）
- **変更の管理者**：組織のクレームの `change_controller` は、この持ち主（記入例では「SaaS 基盤チーム」）。登録名のクレームの `change_controller` は仕様の発行元
- 変更の承認は PR で行い、履歴は Git で持つ（4. の 12）。名前空間の下の名前が台帳に登録されているかを、規則（claim_lint の L）はまだ確かめません。L1b が見るのは、台帳の行の名前空間が `namespaces` に宣言されているかまでです。発行の設定に台帳に無いクレームがあるかの規則（案 L61）と、予約名との照合（案 L34）は未実装です。Keycloak だけは、`claim_lint drift` の D1 が、設定が出すのに台帳に無いクレームを検出します（`tools/claim_lint/DRIFT.md`）

## 12. ケーススタディとの照合

`tools/casestudy_check.py` が、記入例の台帳を、固定したケーススタディ（`tools/casestudy_pin.json` のコミットと各ファイルの sha256）と照合します。CI（`.github/workflows/claims.yml`）で動きます。

- **ORG 行の名前と型**：`catalog_refs` が ORG 行を指す台帳の行は、`namespace` + `.` + `name` と `type`・`shape` が `catalog/catalog.json` と同じでなければ失敗する
- **採否と判定**：`catalog_refs` のすべての行（CLM・ORG）で、記入例の「載せる／載せない」とケーススタディのシナリオの判定が違えば、`templates/casestudy-deviations.yaml` に `kind: carry` で載っていなければ失敗する。載っているのに一致している行も失敗する。`kind: condition` は、ケーススタディが条件付き採用で記入例が載せる行だけに書ける。条件の使い方が違うかは文の読みなので、機械では確かめない
- **漏れ**：ケーススタディがそのシナリオで「載せる」と判定した行は、記入例のどれかの行の `catalog_refs` にあるか、`casestudy-deviations.yaml` に `kind: not_in_example` で理由とともに載っていなければ失敗する（記入例から行や参照を消して食い違いを隠せないように）
- **参照の書き方**：記入例の行はすべて `catalog_refs` を書く（一覧表に無い行は `[]` と `catalog_refs_reason`）。組織の名前空間の行は ORG の行を参照する。同じ ID を 2 つの行が参照すれば、両方の行を名指しして失敗する
- ファイルはコミットの完全な SHA で raw.githubusercontent.com から取り、sha256 を確かめてから使う（同じ固定のまま中身が変わらない）

### `templates/casestudy-mapping.md` の 8.（#3 への引き継ぎ）への回答

| 項目 | 回答 |
| --- | --- |
| ORG 行の名前と型を、固定したコミットの `catalog.json` と照合する CI | **実装した**。`tools/casestudy_check.py` の ORG（上）。シナリオ A の ORG の参照 5 件で食い違い 0 件 |
| 記入例の採否を、ケーススタディの判定と照合する CI と、`casestudy-deviations.yaml` の形式 | **実装した**。`tools/casestudy_check.py` の CARRY と COVER。形式は #16 で作った `casestudy-deviations.yaml` に `kind: not_in_example` を足した。#16 の 32 件の参照では carry 7 件・condition 1 件で、#16 の手作業の数と一致した。PR #37 の独立点検の後、同じクレームの RFC 7519 などの行 9 件を参照に足し（41 件。carry は CLM-0404 を足して 8 件）、ケーススタディが載せるとした 54 件のうち記入例が参照しない 20 件を not_in_example に理由とともに載せた |
| 一覧表の ID を参照する列（`catalog_ref`）を足すか | **足した**（#16 の v0 で配列の `catalog_refs` にした。v1 でも同じ）。一覧表は出典ごとに行が分かれるので、単数ではなく配列 |
| `alt`、`comparison`・`uniqueness`・`vocabulary`、`synonym_group` を足すか | `alt` は**足した**（却下・代替ありの代わりの行）。`vocabulary` は `value_vocabulary`、`comparison` は `value_normalization.compare` として**足した**。`uniqueness` は**足さない**：一意性はトークン種別の `jti_policy`（jti）と `identifier_properties`（識別子）で表し、クレームごとの汎用の列にする用途がシナリオ A になかった。`synonym_group` は**足さない**：一覧表の分類で、台帳では `prior_art_search` に探した結果を書く。重なりの検査（#6）で入力に要れば、`catalog_refs` から一覧表を引く |
| `decision` の値を細かくするか（代替あり・不要・禁止） | **別の列で持つ**ことにした。`decision` は 3 値のまま、却下の行に `rejection_kind`（代替あり・不要・禁止・IdP が出さない）をスキーマで必須にした。`decision` を細かくすると、R1 などの「載せる行」の判定が値の増加に引きずられるため |
| 台帳の README の列ごとの説明に、3. の対応を載せる | **載せた**。3.1 の「ケーススタディの列（区分）」 |
| ASVS を `asvs_ids` に書き、`refs` に書かない、をスキーマで確かめる | **実装した**。`refs` の `id` が ASVS で始まればスキーマの誤り（`claims.schema.json` の `$defs/ref`）。テスト：`test_asvs_is_not_written_in_refs` |

<a id="catalog-answers"></a>
## 13. カタログへの回答の書き方（`catalog_answers.yaml`。#64）

パイロット（#9）で、書き手が「該当」と「対象外」の線引き、`subject_states` の結果、`pairwise` の主体の数え方に迷いました（`research/template-design/pilot.md` の 6.）。どの欄も、機械（claim_lint の R2・R4・R6）は形と理由の長さだけを見て、中身はレビューで見ます。ここで、書き手とレビュアーが同じ物差しを使うための決まりを書きます。**この節の決まりは筆者の提案です（追跡 #64）。**

`catalog_answers.yaml` のキーと値の形（`answers`・`subject_states`・`pairwise`・`idp`・`questions`・`outside_enumeration`、直さずに残す warn の理由の `accepted_warnings`（#59。`[{rule, target, reason}]`。claim_lint の ACCEPT））は、[`catalog_answers.schema.json`](catalog_answers.schema.json)（#104）で決めています。見本は `tools/claim_lint/RULES.md` の「網羅の規則の入力」と、`python tools/new_design.py` が作る骨組み（キーが入り、値だけが空）です。スキーマが見るのは**キーの名前と値の型だけ**です（知らないキーや型の違いは claim_lint の SCHEMA の error。エディターも同じスキーマで検査する）。回答があるか、値が選択肢のどれか、理由の長さは、規則（R2・R3・R4・R6・R9・L13・L73・ACCEPT）が規則の ID と重大度（Lite で warn になるものを含む）つきで出すので、スキーマでは重ねて見ません（同じ欠けを 2 度出さない。骨組みの空の値もスキーマを通り、規則が指摘する）。`questions` の各問いの中だけは、知らないキーを許します（凍結した測定の記録に、`note` の中の「: 」で分かれたキーがあるため）。

### 13.1 「該当」と「対象外」の線引き

**問いは「このイベントは、この設計で起こりうるか」です。「この設計がそのイベントの仕組みを使うか」でも「対策を入れたか」でもありません。**

- **該当**：起こりうる。設計が選ばなくても、外からの入力・攻撃者・製品の既定・利用者の操作で起こりうるものを含む。対策は回答の `note` と、台帳・目録の行に書く
- **対象外**：この設計では起こりえない。理由は次の 4 つのどれかで、`assumption` にどれかを書く：(1) イベントの担い手（カタログの `actor`・`issuer`）がこの設計に無い、(2) イベントで出る・使うトークンの種類（`tokens_issued`・`tokens_used`）を目録ですべて却下した、(3) 設定で止めた（止めた設定の名前と場所を書く）、(4) 設計のコードが行うときだけ起きる動作で、この設計はそれをしない。ただし (4) は、カタログの行（`lifetime_impact.note` など）が外からの入力への対策を求めていて、その入力がこの設計にも届き、この設計のどれかの部品がそれを読みうるときは使えない（該当にする）。届いても読む部品が無いときは (4) を使い、`assumption` に「読む部品が無い」ことを書く。`breaks_when` には、その前提が崩れる変更（部品を足す、種類を採用する、設定を戻す、その動作を実装する）を書く
- カタログの行の担い手が `issuer: idp` のとき、「IdP」は利用者を認証してトークンを出す発行者のすべてを指す（製品の IdP でも、`kind: self_built` の組織の発行者でも）。この設計が受け入れるトークンを出す発行者のどれかでそのイベントが起きれば、該当にする（例：組織の STS はパスワードを扱わなくても、STS が受け入れるポータルの AT を出す IdP で資格情報を変えられるなら、I26 は該当）
- 要求に部品の記述が無く、起こりうるかが決まらないときは、置いた前提を `assumption`（対象外なら）か `note`（該当なら）と、設計書の 12. に書く

迷いの出た 3 つの型を、この決まりで決めると次のとおりです。

| 型 | パイロットでの例 | 決め手 | 回答 |
| --- | --- | --- | --- |
| 対策として当たるイベント | U11（入口がヘッダーに転記して内側へ渡す）。新しい設計は転記しないが、外から同名のヘッダーが届くので、入口で消す必要がある | 入口（担い手）があり、カタログの行は「利用者が送った同名のヘッダーを消す」を求める。同名のヘッダーは外からの入力で届くので、(4) は使えない | 該当。`note` に「転記しない。外から来る同名のヘッダーは入口で消す」と、その宣言（ホップの `forwarded_headers`）を書く |
| 設計が選ばなければ起きない仕組み | U02（DB の文脈を SET LOCAL で設定して行を絞る）。設計は、アプリの照会で持ち主を条件にして絞り、DB の文脈を使わない | DB の文脈の設定は、設計のコードが書かない限り起きない（(4)）。外からの入力では起こせない | 対象外。`assumption` に「DB の文脈を設定しない（照会の条件で絞る）」、`breaks_when` に「RLS・接続プールで文脈を設定する実装に変える」。データ層の照合そのものは台帳の `enforced_at`（`against: data_layer`）に書く |
| 起きるが、扱い方を設計で選ぶもの | I26（資格情報の変更の後の発行）。その後に、すでにある委任（I06 で交換したトークン）を続けるか、一括で取り消すかを決める必要がある | 利用者が IdP でパスワードや MFA を変えられるなら、イベントは起きる。扱い方の選択は該当・対象外を変えない | 該当。続けるか取り消すかは `note` に書き、結果は `subject_states` の `subject-states/credential-change` の行に書く（13.2） |

### 13.2 `subject_states`：対策を入れた後の、この設計での結果

**`subject_states` の各セルには、この設計で実際に起きる結果を書きます。つまり、この設計の対策を入れた後の姿です。** `basis`（根拠）には、その結果にしている対策を、台帳・目録・ホップの ID で書きます（例：目録の `revocation` の手段、台帳の `on_revoke`・`enforced_at`、db_lookup の `note`）。対策が無いセルは、カタログの行列の結果と同じになります。そのときは `basis` に、カタログの根拠と、許す遅れ（何秒まで古い値を受け入れるか）を書きます。

- カタログの行列（`templates/catalog/subject_state_matrix.md`）は、対策を入れる**前**の姿です。設計書の `subject_states` は、それを出発点にして、対策で変わったセルを書き換えたもの（**後**の姿）です
- レビュアーは、結果がカタログの行列と違うセルについて、`basis` が名指しした対策が台帳・目録・ホップに実在するかを確かめます（名指しが無い、または実在しない対策で結果を変えていれば指摘する）
- 例：停止（`subject-states/suspended`）の AT は、カタログでは「影響なし」（exp まで受理される）。設計が入口で利用者の台帳を毎回引いて止めるなら、結果は「失効」で、`basis` にその照合（台帳の行の ID と `enforced_at`）を書く
- **対策が一部の操作にしか効かない**とき（経理台帳の API だけが都度問い合わせる など）は、対策の効かない操作での結果（弱いほうの結果）を書き、`basis` に「どの操作では、どの対策で止まるか」を書く。4 つの結果の値は、層ごとに 1 つしか書けないため
- **使わない層**（RT を出さない設計の RT など）は、セルに結果を書かず、`unused_layers` にその層と理由を書く（R4）
- ログアウト（`subject-states/logout`）と委任の取り消し（`subject-states/delegation-revoked`）は、#104 で行列に足した状態です（台帳の版 0.3.0。この版の間は回答が無くても warn で、次のマイナーの版から error。R4）。ほかの状態と同じく、対策の後の結果と、その対策の ID を書く（例：ログアウトの RP・BFF のセッションは、Logout Token を受けて消すなら目録の `revocation` の back_channel_logout。委任の取り消しの AT は、受け手が委任の記録を引くなら db_lookup）。秒数の決め方は、ログアウトは 00_core の 9.1（失効の手段と、剥奪が届くまでの秒数）、委任の取り消しは `act`・`authorization_details` の行の `volatility`・`on_revoke` と 00_core の 9.2

### 13.3 `pairwise` の主体の数え方

**数える単位は種類（利用者・ワークロード・システムの 3 つ）です。** 種類ごとに「該当」か「対象外」を答え、行為者の数は数えません（2 つのエージェントがいても、ワークロードは 1 つの「該当」）。個々の行為者は、`combinations` の `note` に名前で書きます。**ある種類が該当かは、この設計で発行・交換されるトークンの主体（`sub`、委任なら `act` の行為者）として現れるかで決めます。** 部品がある（サービスとして動いている）だけでは該当にしません。

| 部品 | ワークロードとして数えるとき | 数えないとき |
| --- | --- | --- |
| 入口（ゲートウェイ） | 自分の権限でトークンを得る（client credentials で社員台帳の API を呼ぶ、交換の要求者として自分のトークンを出す） | 利用者のトークンを検証し、利用者を主体とする内部トークンを作り直すだけ（入口は発行者で、主体ではない） |
| ポータル・BFF | 自分の権限でトークンを得る（client credentials） | 利用者の代わりに認可コードでトークンを得て持つだけ（主体は利用者。トークン端点でのクライアント認証は主体に数えない） |
| AI エージェント | 委任のトークンの `act` に現れる、または自分の権限でトークンを得る | — |
| MCP のツール（ツールのサーバー） | 下流の API を呼ぶトークンを、自分の権限（client credentials）か、交換の要求者・行為者（`act`）として得る | 届いたトークンを検証して読むだけ（受け手で、主体ではない） |
| 管理コンソール | 運用者が他人・他のテナントのデータを扱うトークン（2.2 の場面。`act` に運用者）→ システム | 管理者が自分の権限でログインして使うだけ → 利用者として数える（ワークロードではない） |
| バッチ・運用者 | システムとして数える（2.2 の場面） | — |

主体の種類を「対象外」にするときは、`reason` に「その種類が主体のトークンを、この設計のどの発行者も出さない」ことと、その前提が崩れる変更を書きます。

<a id="config-writers"></a>
### 13.4 `idp[].config_writers`：発行の設定を変えられる者

<!-- req:p11-ownership.R3 -->
slide:p11-ownership の「発行の設定を変えられるのは発行者の運用者だけにする」は、IdP の管理の権限（ロールの割り当て）と、設定をコードで置くリポジトリの CODEOWNERS で決まり、台帳の行には表れません（台帳の `authoritative_writer.configurable_by` は値を決める設定の書き手で、クライアントが作る JWT・本人が編集する値と区別できない。`research/template-design/core-3-pass2.md`）。そこで、`idp` の要素ごとに次を書きます（任意の列。core-pass3）。

| キー | 書くこと |
| --- | --- |
| `roles` | マッパー・フック・クレームやスコープの設定を変えられる、IdP の管理のロールかチーム（Keycloak ならそのレルムの realm-admin など）。誰でも（`*`・all・全員）は書かない |
| `codeowners_path` | 発行の設定をコードで置くパス（CODEOWNERS のパターン）。その持ち主が発行者の運用者になっていること |
| `codeowners` | そのパスに CODEOWNERS が与える持ち主（`@org/team`）。任意 |
| `note` | 受け手のチームが変更を求めるときの流れ（PR で提案し、運用者が承認する など） |

claim_lint の R18（warn）は、独自クレームを載せる IdP の要素に `config_writers` が無い、`roles` か `codeowners_path` が空、`roles` に誰でもがある、を出します。**書いたロールが本当に運用者のものか、CODEOWNERS のファイルと IdP の権限の割り当てが書いたとおりかは見ません**（リポジトリと IdP の設定で確かめる）。台帳から CODEOWNERS を作ること（`deferred:codeowners`）は #7 で後回しです。

## 14. 作成方法と点検状況

本資料は生成AI（Claude）を使って作成し、筆者が確認して公開しています。

> 人による点検は未実施。作成とは別の LLM のセッションで点検した。作成者の 1 日以上空けた見直しは未実施（記録：`research/reviews/registry-v1-2026-11-23.md`。対応表の実装済みの見直しは `research/reviews/registry-v1-trace-review.md`）。
